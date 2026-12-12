### Requirements

- Windows, Linux or macOS, with `yt-dlp` and `ffmpeg` in the project folder (`yt-dlp.exe` and `ffmpeg.exe` on Windows)
- Python 3.10

### Create isolated virtual environment

```shell
python -m venv venv
```

### Start application

```shell
# Powershell
venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app/main.py

# Cmd
venv\Scripts\activate.bat
pip install -r requirements.txt
python app/main.py

# Linux / macOS (bash/zsh)
source venv/bin/activate
pip install -r requirements.txt
python app/main.py
```

### Run tests

```shell
pip install -r requirements-dev.txt
pytest
```

### Download yt-dlp and ffmpeg

1. https://github.com/yt-dlp/yt-dlp/releases (`yt-dlp.exe`, `yt-dlp_linux` or `yt-dlp_macos`, renamed to `yt-dlp`)
2. https://github.com/BtbN/FFmpeg-Builds/releases (Windows, Linux), https://ffmpeg.martin-riedl.de (macOS)

On Linux and macOS make both executable: `chmod +x yt-dlp ffmpeg`.

Please note that it is important to download **latest versions** of both files to ensure proper behavior of the program.

### Build the app

On the system you build for (PyInstaller can't build for other systems), with yt-dlp and ffmpeg in the project folder:

```shell
pip install -r requirements-dev.txt
pyinstaller --noconfirm M3u8Downloader.spec
```

- Windows: `dist/M3u8Downloader/`, zip the whole folder to share it, `M3u8Downloader.exe` starts it
- Linux: `dist/M3u8Downloader/`, share it as `.tar.gz` (a zip loses the executable bits), `M3u8Downloader` starts it. On Ubuntu it needs `sudo apt install libxcb-cursor0`
- macOS: `dist/M3u8Downloader.app`. It isn't signed by Apple, so on first start right-click it and choose Open, or run `xattr -cr M3u8Downloader.app`

GitHub Actions builds all three: run the **Build** workflow from the Actions tab (or push a `v*` tag) and download the archives from the run's artifacts.

### Free m3u8 streams

1. https://gist.github.com/Fazzani/8f89546e188f8086a46073dc5d4e2928
