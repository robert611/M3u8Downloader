import subprocess
from unittest.mock import patch

import pytest

from workers.format_loader import BASE_DIR, EXE_SUFFIX, FormatLoaderThread

URL = "https://example.com/stream.m3u8"


@pytest.fixture
def loader():
    """A FormatLoaderThread whose signals are recorded in plain lists."""
    thread = FormatLoaderThread(URL)
    thread.loaded, thread.errors = [], []
    thread.video_info_loaded.connect(thread.loaded.append)
    thread.error.connect(thread.errors.append)
    return thread


def completed(returncode=0, stdout="", stderr=""):
    return subprocess.CompletedProcess(args=[], returncode=returncode, stdout=stdout, stderr=stderr)


# run() is called directly (not start()), so it executes synchronously in the test thread
@patch("workers.format_loader.subprocess.run")
def test_emits_video_info_on_success(run_mock, loader):
    run_mock.return_value = completed(stdout='{"title": "Film", "formats": []}')

    loader.run()

    assert loader.loaded == [{"title": "Film", "formats": []}]
    assert loader.errors == []


@patch("workers.format_loader.subprocess.run")
def test_calls_yt_dlp_with_url(run_mock, loader):
    run_mock.return_value = completed(stdout="{}")

    loader.run()

    run_mock.assert_called_once()
    args = run_mock.call_args.args[0]
    assert args == [str(BASE_DIR / f"yt-dlp{EXE_SUFFIX}"), "-J", "--no-playlist", URL]


@patch("workers.format_loader.subprocess.run")
def test_emits_stderr_when_yt_dlp_fails(run_mock, loader):
    run_mock.return_value = completed(returncode=1, stderr="ERROR: Unsupported URL")

    loader.run()

    assert loader.errors == ["ERROR: Unsupported URL"]
    assert loader.loaded == []


@patch("workers.format_loader.subprocess.run")
def test_emits_error_on_invalid_json(run_mock, loader):
    run_mock.return_value = completed(stdout="not json")

    loader.run()

    assert len(loader.errors) == 1
    assert loader.loaded == []


@patch("workers.format_loader.subprocess.run", side_effect=FileNotFoundError("yt-dlp.exe not found"))
def test_emits_error_when_yt_dlp_is_missing(run_mock, loader):
    loader.run()

    assert loader.errors == ["yt-dlp.exe not found"]
    assert loader.loaded == []
