import os
import threading
import subprocess
import re

import psutil

from PySide6.QtCore import (
    QThread,
    Signal,
)

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# yt-dlp prints this warning when it can't merge video and audio
# (e.g. ffmpeg is missing) and leaves them as two separate files
FORMATS_NOT_MERGED_WARNING = "The formats won't be merged"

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
        # Re-entrant: run() calls set_suspended() while holding it
        self.suspend_lock = threading.RLock()

    def run(self):
        try:
            yt_dlp_path = os.path.join(
                BASE_DIR,
                "yt-dlp.exe"
            )

            ffmpeg_path = os.path.join(
                BASE_DIR,
                "ffmpeg.exe"
            )

            # Starting yt-dlp and a pause click must not interleave,
            # or the process could be suspended twice and need two resumes
            with self.suspend_lock:
                self.process = subprocess.Popen(
                    [
                        yt_dlp_path,
                        "-f", f"{self.format_id}+bestaudio/{self.format_id}",
                        "--no-playlist",
                        "-P", self.output_folder,
                        "--downloader", "ffmpeg",
                        "--hls-use-mpegts",
                        "--ffmpeg-location", ffmpeg_path,
                        "--newline",
                        self.url,
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8"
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

            if self.process.returncode != 0:
                reason = "\n".join(error_messages) or "Nie zidentyfikowano szczegółów błędu."
                self.error.emit(f"Pobieranie nie powiodło się.\n{reason}")
                return

            if formats_not_merged:
                self.error.emit(
                    "Obraz i dźwięk zostały pobrane jako osobne pliki, "
                    "bo nie udało się ich połączyć. "
                    "Sprawdź, czy ffmpeg.exe znajduje się w katalogu aplikacji."
                )
                return

            self.progress.emit(100)
            self.download_succeeded.emit()

        except Exception as e:
            self.error.emit(str(e))

    def pause(self):
        self.set_suspended(True)

    def resume(self):
        self.set_suspended(False)

    def set_suspended(self, suspended):
        # Suspends (not kills) yt-dlp and its ffmpeg child: with --downloader ffmpeg
        # a restarted download starts from zero, a suspended one keeps its progress
        with self.suspend_lock:
            self.paused = suspended

            if self.process is None or self.process.poll() is not None:
                return

            try:
                parent = psutil.Process(self.process.pid)
                processes = [parent, *parent.children(recursive=True)]
            except psutil.NoSuchProcess:
                return

            for process in processes:
                try:
                    process.suspend() if suspended else process.resume()
                except psutil.NoSuchProcess:
                    pass

    def time_to_seconds(self, t):
        h, m, s = t.split(":")
        return int(h)*3600 + int(m)*60 + float(s)
