from dataclasses import dataclass
from typing import Literal

FormatKind = Literal["video", "audio", "both", "unknown"]

# Content kinds used by the cards' pills
CONTENT_KINDS = {
    "Tylko obraz": "video",
    "Obraz + dźwięk": "both",
    "Tylko dźwięk": "audio",
}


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

    @classmethod
    def from_yt_dlp(cls, video_format, duration) -> "FormatInfo":
        """Builds a FormatInfo from one entry of yt-dlp's "formats" list."""
        content = describe_content(video_format)
        ext = video_format.get("ext", "")

        width = video_format.get("width")
        height = video_format.get("height")

        if width and height:
            detail = f"{width}×{height} · {ext}"
        elif video_format.get("vcodec") != "none" and video_format.get("resolution"):
            detail = f"{video_format['resolution']} · {ext}"
        else:
            detail = ext

        return cls(
            format_id=video_format["format_id"],
            label=describe_label(video_format),
            detail=detail,
            content=content,
            kind=CONTENT_KINDS.get(content, "unknown"),
            size=describe_size(video_format, duration),
            height=height or 0,
            bitrate=video_format.get("tbr") or 0,
        )


def is_video_or_audio_format(video_format):
    # Skips formats that are not real media, e.g. YouTube storyboards
    # (thumbnail previews downloaded with the "mhtml" protocol)
    protocol = video_format.get("protocol", "")

    return protocol.startswith(("http", "m3u8"))


def format_sort_key(format_info: FormatInfo):
    kind_order = {"video": 0, "both": 0, "audio": 1, "unknown": 2}

    return (
        kind_order[format_info.kind],
        -format_info.height,
        -format_info.bitrate,
    )


def describe_label(video_format):
    if video_format.get("vcodec") == "none":
        return "Audio"

    height = video_format.get("height")

    if height:
        return f"{height}p"

    return video_format.get("resolution") or "Nieznana"


def describe_content(video_format):
    video_codec = video_format.get("vcodec")
    audio_codec = video_format.get("acodec")

    if video_codec == "none":
        return "Tylko dźwięk"

    if audio_codec == "none":
        return "Tylko obraz"

    if video_codec and audio_codec:
        return "Obraz + dźwięk"

    return "Nieznana"


def describe_size(video_format, duration):
    if video_format.get("filesize"):
        return format_bytes(video_format["filesize"])

    if video_format.get("filesize_approx"):
        return "~" + format_bytes(video_format["filesize_approx"])

    # For streams (e.g. HLS) yt-dlp often knows only the bitrate,
    # so we estimate the size the same way "yt-dlp -F" does
    bitrate_kbps = video_format.get("tbr")

    if bitrate_kbps and duration:
        bytes_per_second = bitrate_kbps * 1000 / 8
        return "~" + format_bytes(bytes_per_second * duration)

    return "Nieznany"


def format_bytes(size_in_bytes):
    size = float(size_in_bytes)

    for unit in ("B", "KiB", "MiB", "GiB"):
        if size < 1024:
            return f"{size:.2f} {unit}"

        size /= 1024

    return f"{size:.2f} TiB"
