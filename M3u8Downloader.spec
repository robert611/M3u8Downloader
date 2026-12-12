# Build: pyinstaller --noconfirm M3u8Downloader.spec
#   Windows/Linux -> dist/M3u8Downloader/ (M3u8Downloader[.exe] inside)
#   macOS         -> dist/M3u8Downloader.app
# Expects yt-dlp and ffmpeg (yt-dlp.exe and ffmpeg.exe on Windows) in the project folder.
import os
import shutil
import subprocess
import sys
from pathlib import Path

NAME = "M3u8Downloader"
EXE_SUFFIX = ".exe" if os.name == "nt" else ""

a = Analysis(["app/main.py"], pathex=["app"], datas=[("assets", "assets")])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, exclude_binaries=True, name=NAME, console=False)
coll = COLLECT(exe, a.binaries, a.datas, name=NAME)

if sys.platform == "darwin":
    app = BUNDLE(coll, name=f"{NAME}.app")
    exe_dir = Path(DISTPATH) / f"{NAME}.app" / "Contents" / "MacOS"
else:
    exe_dir = Path(DISTPATH) / NAME

# Next to the executable, not bundled, so yt-dlp can be updated by replacing its file
for tool in ("yt-dlp", "ffmpeg"):
    shutil.copy2(tool + EXE_SUFFIX, exe_dir)
    os.chmod(exe_dir / (tool + EXE_SUFFIX), 0o755)

if sys.platform == "darwin":
    # Files added after BUNDLE break its signature, and Apple Silicon refuses to run unsigned code
    for tool in ("yt-dlp", "ffmpeg"):
        subprocess.run(["codesign", "--force", "--sign", "-", str(exe_dir / tool)], check=True)
    subprocess.run(["codesign", "--force", "--sign", "-", str(exe_dir.parent.parent)], check=True)
