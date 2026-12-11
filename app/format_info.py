from dataclasses import dataclass
from typing import Literal

FormatKind = Literal["video", "audio", "both", "unknown"]

@dataclass(frozen=True)
class FormatInfo:
    """One downloadable format, as shown on a FormatCard."""
    format_id: str  # yt-dlp format ID, e.g. "137"
    label: str  # e.g. "1080p", "Audio"
    detail: str  # e.g. "1920×1080 · mp4", or just "m4a" for audio
    content: str  # e.g. "Tylko obraz", "Obraz + dźwięk"
    kind: FormatKind
    size: str  # e.g. "~45.20 MiB", "Nieznany" when unknown
    height: int  # 0 when unknown (e.g. audio)
    bitrate: float  # total bitrate in kbit/s, 0 when unknown
