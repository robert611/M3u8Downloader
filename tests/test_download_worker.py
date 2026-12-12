import io
import os
import threading
from unittest.mock import MagicMock, patch

import pytest

from workers.download_worker import BASE_DIR, EXE_SUFFIX, FORMATS_NOT_MERGED_WARNING, DownloadWorker, free_path

URL = "https://example.com/stream.m3u8"


@pytest.fixture
def worker(tmp_path):
    """A DownloadWorker whose signals are recorded in plain lists."""
    # run() creates its temp folder inside the output folder
    thread = DownloadWorker(URL, "137", str(tmp_path))
    thread.progresses, thread.logs, thread.errors, thread.successes = [], [], [], []
    thread.progress.connect(thread.progresses.append)
    thread.log.connect(thread.logs.append)
    thread.error.connect(thread.errors.append)
    thread.download_succeeded.connect(lambda: thread.successes.append(True))
    return thread


def fake_process(output_lines, returncode=0):
    """Stands in for subprocess.Popen's result: stdout yields the given lines."""
    process = MagicMock()
    process.stdout = io.StringIO("".join(line + "\n" for line in output_lines))
    process.returncode = returncode
    return process


# run() is called directly (not start()), so it executes synchronously in the test thread
@patch("workers.download_worker.subprocess.Popen")
def test_calls_yt_dlp_with_format_folder_and_url(popen_mock, worker):
    popen_mock.return_value = fake_process([])

    worker.run()

    args = popen_mock.call_args.args[0]
    assert args[0] == str(BASE_DIR / f"yt-dlp{EXE_SUFFIX}")
    assert args[args.index("-f") + 1] == "137+bestaudio/137"
    # yt-dlp downloads to a temp folder inside the output folder
    assert os.path.dirname(args[args.index("-P") + 1]) == worker.output_folder
    assert args[args.index("--ffmpeg-location") + 1] == str(BASE_DIR / f"ffmpeg{EXE_SUFFIX}")
    assert args[-1] == URL


@patch("workers.download_worker.subprocess.Popen")
def test_reports_yt_dlp_percent_progress_and_success(popen_mock, worker):
    popen_mock.return_value = fake_process([
        "[download]  43.6% of ~71.18KiB at 0.00B/s ETA Unknown",
        "[download] 100% of 71.18KiB",
    ])

    worker.run()

    assert worker.progresses == [43, 100, 100]
    assert worker.logs == [
        "[download]  43.6% of ~71.18KiB at 0.00B/s ETA Unknown",
        "[download] 100% of 71.18KiB",
    ]
    assert worker.successes == [True]
    assert worker.errors == []


@patch("workers.download_worker.subprocess.Popen")
def test_reports_ffmpeg_time_progress_relative_to_duration(popen_mock, worker):
    popen_mock.return_value = fake_process([
        "  Duration: 00:01:40.00, start: 0.000000, bitrate: 800 kb/s",
        "size=131kB time=00:00:25.00 bitrate=42.9kbits/s",
        "size=262kB time=00:01:15.50 bitrate=42.9kbits/s",
    ])

    worker.run()

    assert worker.progresses == [25, 75, 100]
    assert worker.successes == [True]


@patch("workers.download_worker.subprocess.Popen")
def test_ignores_ffmpeg_time_before_duration_is_known(popen_mock, worker):
    popen_mock.return_value = fake_process(["size=131kB time=00:00:25.00 bitrate=42.9kbits/s"])

    worker.run()

    assert worker.progresses == [100]


@patch("workers.download_worker.subprocess.Popen")
def test_emits_error_lines_when_yt_dlp_fails(popen_mock, worker):
    popen_mock.return_value = fake_process(
        ["[generic] Extracting URL", "ERROR: Unsupported URL", "ERROR: Second problem"],
        returncode=1,
    )

    worker.run()

    assert worker.errors == ["Pobieranie nie powiodło się.\nERROR: Unsupported URL\nERROR: Second problem"]
    assert worker.successes == []
    assert 100 not in worker.progresses


@patch("workers.download_worker.subprocess.Popen")
def test_emits_generic_error_when_failure_has_no_error_lines(popen_mock, worker):
    popen_mock.return_value = fake_process(["something went wrong"], returncode=1)

    worker.run()

    assert worker.errors == ["Pobieranie nie powiodło się.\nNie zidentyfikowano szczegółów błędu."]
    assert worker.successes == []


@patch("workers.download_worker.subprocess.Popen")
def test_emits_error_when_formats_were_not_merged(popen_mock, worker):
    popen_mock.return_value = fake_process([
        f"WARNING: You have requested merging of multiple formats but ffmpeg is not installed. {FORMATS_NOT_MERGED_WARNING}",
    ])

    worker.run()

    assert len(worker.errors) == 1
    assert "ffmpeg" in worker.errors[0]
    assert worker.successes == []
    assert worker.progresses == []


@patch("workers.download_worker.subprocess.Popen", side_effect=FileNotFoundError("yt-dlp.exe not found"))
def test_emits_error_when_yt_dlp_is_missing(popen_mock, worker):
    worker.run()

    assert worker.errors == ["yt-dlp.exe not found"]
    assert worker.successes == []


@pytest.mark.parametrize("time, expected", [
    ("00:00:00.00", 0),
    ("00:00:03.50", 3.5),
    ("01:02:03.25", 3723.25),
])
def test_time_to_seconds(worker, time, expected):
    assert worker.time_to_seconds(time) == expected


def running_process_tree(psutil_mock):
    """yt-dlp (still running) with one ffmpeg child, as psutil sees them."""
    parent, child = MagicMock(), MagicMock()
    parent.children.return_value = [child]
    psutil_mock.Process.return_value = parent
    process = MagicMock()
    process.poll.return_value = None
    return process, parent, child


@patch("workers.download_worker.psutil")
def test_pause_and_resume_suspend_the_whole_process_tree(psutil_mock, worker):
    worker.process, parent, child = running_process_tree(psutil_mock)

    worker.pause()

    assert worker.paused
    parent.suspend.assert_called_once()
    child.suspend.assert_called_once()

    worker.resume()

    assert not worker.paused
    parent.resume.assert_called_once()
    child.resume.assert_called_once()


@patch("workers.download_worker.psutil")
def test_pause_does_nothing_to_a_finished_process(psutil_mock, worker):
    worker.process = MagicMock()
    worker.process.poll.return_value = 0

    worker.pause()

    psutil_mock.Process.assert_not_called()


@patch("workers.download_worker.psutil")
@patch("workers.download_worker.subprocess.Popen")
def test_pause_before_start_suspends_yt_dlp_once_it_starts(popen_mock, psutil_mock, worker):
    process, parent, _ = running_process_tree(psutil_mock)
    process.stdout = io.StringIO("")
    process.returncode = 0
    popen_mock.return_value = process

    worker.pause()
    worker.run()

    parent.suspend.assert_called_once()


@patch("workers.download_worker.subprocess.Popen")
def test_pause_clicked_while_yt_dlp_starts_waits_for_the_start(popen_mock, worker):
    # A pause from the GUI thread during Popen must not get the lock
    pause_could_interleave = []

    def start_yt_dlp(*args, **kwargs):
        gui_thread = threading.Thread(
            target=lambda: pause_could_interleave.append(worker.process_lock.acquire(blocking=False))
        )
        gui_thread.start()
        gui_thread.join()
        return fake_process([])

    popen_mock.side_effect = start_yt_dlp

    worker.run()

    assert pause_could_interleave == [False]
    assert worker.successes == [True]


def yt_dlp_temp_folder(popen_mock):
    """The folder yt-dlp downloads to ("-P <folder>")."""
    args = popen_mock.call_args.args[0]
    return args[args.index("-P") + 1]


@patch("workers.download_worker.subprocess.Popen")
def test_partial_files_go_to_a_temp_folder_removed_after_download(popen_mock, worker):
    def start_yt_dlp(*args, **kwargs):
        temp_folder = yt_dlp_temp_folder(popen_mock)
        # Same drive as the output folder, so yt-dlp's final move is a rename
        assert os.path.dirname(temp_folder) == worker.output_folder
        assert os.path.isdir(temp_folder)
        return fake_process([])

    popen_mock.side_effect = start_yt_dlp

    worker.run()

    assert not os.path.exists(yt_dlp_temp_folder(popen_mock))
    assert worker.successes == [True]


@patch("workers.download_worker.subprocess.Popen")
def test_failed_download_removes_partial_files(popen_mock, worker):
    def start_yt_dlp(*args, **kwargs):
        open(os.path.join(yt_dlp_temp_folder(popen_mock), "video.f137.mp4.part"), "w").close()
        return fake_process(["ERROR: Connection reset"], returncode=1)

    popen_mock.side_effect = start_yt_dlp

    worker.run()

    assert not os.path.exists(yt_dlp_temp_folder(popen_mock))
    assert os.listdir(worker.output_folder) == []


@patch("workers.download_worker.psutil")
@patch("workers.download_worker.subprocess.Popen")
def test_cancel_kills_yt_dlp_and_removes_partial_files_silently(popen_mock, psutil_mock, worker):
    process, parent, child = running_process_tree(psutil_mock)
    # A killed yt-dlp ends its output and exits with an error code
    process.stdout = io.StringIO("[download] Destination: video.f137.mp4\n[download]  10.0%\n")
    process.returncode = 1

    def start_yt_dlp(*args, **kwargs):
        open(os.path.join(yt_dlp_temp_folder(popen_mock), "video.f137.mp4.part"), "w").close()
        return process

    popen_mock.side_effect = start_yt_dlp
    # Cancel clicked while the download runs
    worker.log.connect(lambda line: worker.cancel() if not worker.cancelled else None)

    worker.run()

    parent.kill.assert_called_once()
    child.kill.assert_called_once()
    psutil_mock.wait_procs.assert_called_once_with([parent, child], timeout=5)
    assert os.listdir(worker.output_folder) == []
    assert worker.errors == []
    assert worker.successes == []


@patch("workers.download_worker.subprocess.Popen")
def test_cancel_before_start_does_not_start_yt_dlp(popen_mock, worker):
    worker.cancel()
    worker.run()

    popen_mock.assert_not_called()
    assert os.listdir(worker.output_folder) == []
    assert worker.errors == []
    assert worker.successes == []


@patch("workers.download_worker.psutil")
def test_cancel_after_download_finished_keeps_it(psutil_mock, worker):
    worker.process = MagicMock()
    worker.process.poll.return_value = 0

    worker.cancel()

    assert not worker.cancelled
    psutil_mock.Process.assert_not_called()


def downloads_file(popen_mock, name, content="new"):
    """Popen side effect: yt-dlp finishes with one file named name in its folder."""
    def start_yt_dlp(*args, **kwargs):
        with open(os.path.join(yt_dlp_temp_folder(popen_mock), name), "w") as file:
            file.write(content)
        return fake_process([])

    return start_yt_dlp


def read(path):
    with open(path) as file:
        return file.read()


@patch("workers.download_worker.subprocess.Popen")
def test_finished_file_is_moved_to_output_folder(popen_mock, worker):
    popen_mock.side_effect = downloads_file(popen_mock, "video [id].mp4")

    worker.run()

    assert os.listdir(worker.output_folder) == ["video [id].mp4"]
    assert worker.successes == [True]


@patch("workers.download_worker.subprocess.Popen")
def test_existing_file_is_kept_and_new_one_gets_a_number(popen_mock, worker):
    for name in ("video [id].mp4", "video [id] (1).mp4"):
        with open(os.path.join(worker.output_folder, name), "w") as file:
            file.write("old")
    popen_mock.side_effect = downloads_file(popen_mock, "video [id].mp4")

    worker.run()

    assert read(os.path.join(worker.output_folder, "video [id].mp4")) == "old"
    assert read(os.path.join(worker.output_folder, "video [id] (1).mp4")) == "old"
    assert read(os.path.join(worker.output_folder, "video [id] (2).mp4")) == "new"
    assert len(os.listdir(worker.output_folder)) == 3
    assert worker.successes == [True]


@patch("workers.download_worker.os.rename", side_effect=PermissionError("file in use"))
@patch("workers.download_worker.subprocess.Popen")
def test_file_that_cannot_be_moved_stays_in_temp_folder(popen_mock, rename_mock, worker):
    popen_mock.side_effect = downloads_file(popen_mock, "video [id].mp4")

    worker.run()

    temp_folder = yt_dlp_temp_folder(popen_mock)
    assert os.listdir(temp_folder) == ["video [id].mp4"]
    assert len(worker.errors) == 1
    assert temp_folder in worker.errors[0]
    assert worker.successes == []


@pytest.mark.parametrize("name, taken, expected", [
    ("a.mp4", [], "a.mp4"),
    ("a.mp4", ["a.mp4"], "a (1).mp4"),
    ("a.mp4", ["a.mp4", "a (1).mp4", "a (2).mp4"], "a (3).mp4"),
    ("video.f137.mp4", ["video.f137.mp4"], "video.f137 (1).mp4"),
])
def test_free_path(tmp_path, name, taken, expected):
    for taken_name in taken:
        (tmp_path / taken_name).touch()

    assert free_path(str(tmp_path), name) == str(tmp_path / expected)
