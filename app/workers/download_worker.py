import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading

import psutil

from PySide6.QtCore import (
    QThread,
    Signal,
)

from pathlib import Path

# Built app (PyInstaller): yt-dlp and ffmpeg sit next to its executable, so they can be replaced
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent.parent
# yt-dlp and ffmpeg binaries are named "yt-dlp.exe" on Windows and just "yt-dlp" elsewhere
EXE_SUFFIX = ".exe" if os.name == "nt" else ""

# yt-dlp prints this warning when it can't merge video and audio
# (e.g. ffmpeg is missing) and leaves them as two separate files
FORMATS_NOT_MERGED_WARNING = "The formats won't be merged"

def free_path(folder, name):
    """folder/name if it's free, otherwise the first free "stem (n).ext", like browsers do."""
    stem, ext = os.path.splitext(name)
    path = os.path.join(folder, name)
    number = 1

    while os.path.exists(path):
        path = os.path.join(folder, f"{stem} ({number}){ext}")
        number += 1

    return path


class DownloadWorker(QThread):
    progress = Signal(int)
    log = Signal(str)
    download_succeeded = Signal()
    error = Signal(str)

    def __init__(self, url, format_id, output_folder):
        super().__init__()
        self.url = url
        self.format_id = format_id
        self.output_folder = output_folder
        self.process = None
        self.paused = False
        self.cancelled = False
        self.process_lock = threading.RLock()

    def run(self):
        temp_folder = None
        # Set while a finished download is still in temp_folder, so it is never deleted
        finished_files_in_temp_folder = False

        try:
            yt_dlp_path = os.path.join(
                BASE_DIR,
                "yt-dlp" + EXE_SUFFIX
            )

            ffmpeg_path = os.path.join(
                BASE_DIR,
                "ffmpeg" + EXE_SUFFIX
            )

            os.makedirs(self.output_folder, exist_ok=True)

            # yt-dlp downloads only here, so deleting this folder deletes every partial file.
            # Being empty, it also stops yt-dlp from skipping a file that already exists in
            # output_folder; move_to_output_folder() then saves it as "name (1).ext".
            # Inside output_folder, so that the final move is a rename on the same drive
            temp_folder = tempfile.mkdtemp(prefix=".m3u8downloader-", dir=self.output_folder)

            # Starting yt-dlp and a pause click must not interleave,
            # or the process could be suspended twice and need two resumes
            with self.process_lock:
                # Cancelled before yt-dlp started
                if self.cancelled:
                    return

                self.process = subprocess.Popen(
                    [
                        yt_dlp_path,
                        "-f", f"{self.format_id}+bestaudio/{self.format_id}",
                        "--no-playlist",
                        "-P", temp_folder,
                        "--downloader", "ffmpeg",
                        "--hls-use-mpegts",
                        "--ffmpeg-location", ffmpeg_path,
                        "--newline",
                        self.url,
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    # A windowed exe has no console, so without this every yt-dlp run opens one
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )

                # Pause clicked before yt-dlp started
                if self.paused:
                    self.set_suspended(True)

            duration = None
            formats_not_merged = False
            error_messages = []

            while True:
                line = self.process.stdout.readline()

                if not line:
                    break

                self.log.emit(line.strip())

                if FORMATS_NOT_MERGED_WARNING in line:
                    formats_not_merged = True

                # yt-dlp starts each line describing a failure with "ERROR:"
                if line.startswith("ERROR:"):
                    error_messages.append(line.strip())

                # duration
                duration_match = re.search(r"Duration:\s(\d+:\d+:\d+\.\d+)", line)
                if duration_match:
                    duration = self.time_to_seconds(duration_match.group(1))

                # progress reported by ffmpeg (time-based),
                # e.g. "size=131kB time=00:00:03.00 bitrate=..."
                time_match = re.search(r"time=(\d+:\d+:\d+\.\d+)", line)
                if time_match and duration:
                    current = self.time_to_seconds(time_match.group(1))
                    percent = (current / duration) * 100
                    self.progress.emit(int(percent))

                # progress reported by yt-dlp when it downloads without ffmpeg,
                # e.g. "[download]  43.6% of ~71.18KiB at 0.00B/s ETA Unknown"
                percent_match = re.search(r"\[download\]\s+(\d+(\.\d+)?)%", line)
                if percent_match:
                    percent = float(percent_match.group(1))
                    self.progress.emit(int(percent))

            self.process.wait()

            if self.cancelled:
                return

            if self.process.returncode != 0:
                reason = "\n".join(error_messages) or "Nie zidentyfikowano szczegółów błędu."
                self.error.emit(f"Pobieranie nie powiodło się.\n{reason}")
                return

            finished_files_in_temp_folder = True

            try:
                self.move_to_output_folder(temp_folder)
            except OSError as e:
                self.error.emit(
                    "Nie udało się przenieść pobranego pliku do folderu docelowego.\n"
                    f"Plik pozostał w folderze: {temp_folder}\n{e}"
                )
                return

            finished_files_in_temp_folder = False

            if formats_not_merged:
                self.error.emit(
                    "Obraz i dźwięk zostały pobrane jako osobne pliki, "
                    "bo nie udało się ich połączyć. "
                    "Sprawdź, czy ffmpeg znajduje się w katalogu aplikacji."
                )
                return

            self.progress.emit(100)
            self.download_succeeded.emit()

        except Exception as e:
            self.error.emit(str(e))

        finally:
            # Empty after a successful download; partial files after a failure or cancel
            if temp_folder is not None and not finished_files_in_temp_folder:
                shutil.rmtree(temp_folder, ignore_errors=True)

    def move_to_output_folder(self, temp_folder):
        """Moves the finished file(s) to output_folder without overwriting existing ones."""
        for name in os.listdir(temp_folder):
            # On Windows rename fails instead of overwriting, if the name got taken meanwhile
            os.rename(os.path.join(temp_folder, name), free_path(self.output_folder, name))

    def pause(self):
        self.set_suspended(True)

    def resume(self):
        self.set_suspended(False)

    def set_suspended(self, suspended):
        # Suspends (not kills) yt-dlp and its ffmpeg child: with --downloader ffmpeg
        # a restarted download starts from zero, a suspended one keeps its progress
        with self.process_lock:
            self.paused = suspended

            for process in self.process_tree():
                try:
                    process.suspend() if suspended else process.resume()
                except psutil.NoSuchProcess:
                    pass

    def cancel(self):
        """Stops the download for good; run() then deletes its partial files.

        Blocks until yt-dlp and ffmpeg are gone, so their files can be deleted.
        """
        with self.process_lock:
            # Already finished: the file is complete, nothing to cancel
            if self.process is not None and self.process.poll() is not None:
                return

            self.cancelled = True

            processes = self.process_tree()

            # Works on suspended processes too, so a paused download can be cancelled
            for process in processes:
                try:
                    process.kill()
                except psutil.NoSuchProcess:
                    pass

            psutil.wait_procs(processes, timeout=5)

    def process_tree(self):
        """yt-dlp and every process it started (e.g. ffmpeg), or [] when not running."""
        if self.process is None or self.process.poll() is not None:
            return []

        try:
            parent = psutil.Process(self.process.pid)
            return [parent, *parent.children(recursive=True)]
        except psutil.NoSuchProcess:
            return []

    def time_to_seconds(self, t):
        h, m, s = t.split(":")
        return int(h)*3600 + int(m)*60 + float(s)
