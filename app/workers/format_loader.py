import json
import subprocess
import os
import sys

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

class FormatLoaderThread(QThread):
    video_info_loaded = Signal(dict)
    error = Signal(str)

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        try:
            yt_dlp_path = os.path.join(
                BASE_DIR,
                "yt-dlp" + EXE_SUFFIX,
            )

            result = subprocess.run(
                # -J prints all video information as JSON, without downloading
                [yt_dlp_path, "-J", "--no-playlist", self.url],
                capture_output=True,
                text=True,
                encoding="utf-8",
                # A windowed exe has no console, so without this every yt-dlp run opens one
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )

            if result.returncode != 0:
                self.error.emit(result.stderr)
                return

            video_info = json.loads(result.stdout)

            self.video_info_loaded.emit(video_info)

        except Exception as e:
            self.error.emit(str(e))
