import pytest

from format_info import (
    FormatInfo,
    describe_content,
    describe_label,
    describe_size,
    format_bytes,
    format_sort_key,
    is_video_or_audio_format,
)


@pytest.mark.parametrize("size, expected", [
    (0, "0.00 B"),
    (512, "512.00 B"),
    (1536, "1.50 KiB"),
    (5 * 1024 ** 2, "5.00 MiB"),
    (2 * 1024 ** 4, "2.00 TiB"),
])
def test_format_bytes(size, expected):
    assert format_bytes(size) == expected


@pytest.mark.parametrize("video_format, duration, expected", [
    ({"filesize": 1024 ** 2}, 0, "1.00 MiB"),
    ({"filesize_approx": 2048}, 0, "~2.00 KiB"),
    # 800 kbit/s * 60 s = 6 000 000 B
    ({"tbr": 800}, 60, "~5.72 MiB"),
    ({"tbr": 800}, None, "Nieznany"),
    ({}, 60, "Nieznany"),
])
def test_describe_size(video_format, duration, expected):
    assert describe_size(video_format, duration) == expected


@pytest.mark.parametrize("video_format, expected", [
    ({"vcodec": "none", "acodec": "mp4a"}, "Tylko dźwięk"),
    ({"vcodec": "avc1", "acodec": "none"}, "Tylko obraz"),
    ({"vcodec": "avc1", "acodec": "mp4a"}, "Obraz + dźwięk"),
    ({}, "Nieznana"),
])
def test_describe_content(video_format, expected):
    assert describe_content(video_format) == expected


@pytest.mark.parametrize("video_format, expected", [
    ({"vcodec": "none", "height": 720}, "Audio"),
    ({"vcodec": "avc1", "height": 1080}, "1080p"),
    ({"vcodec": "avc1", "resolution": "1280x720"}, "1280x720"),
    ({}, "Nieznana"),
])
def test_describe_label(video_format, expected):
    assert describe_label(video_format) == expected


@pytest.mark.parametrize("protocol, expected", [
    ("https", True),
    ("http_dash_segments", True),
    ("m3u8_native", True),
    ("mhtml", False),
    ("", False),
])
def test_is_video_or_audio_format(protocol, expected):
    assert is_video_or_audio_format({"protocol": protocol}) is expected


def test_is_video_or_audio_format_without_protocol():
    assert is_video_or_audio_format({}) is False


def test_from_yt_dlp_video_with_dimensions():
    info = FormatInfo.from_yt_dlp(
        {
            "format_id": "137", "vcodec": "avc1", "acodec": "none",
            "width": 1920, "height": 1080, "ext": "mp4",
            "filesize": 1024 ** 2, "tbr": 4500.5,
        },
        duration=60,
    )

    assert info == FormatInfo(
        format_id="137",
        label="1080p",
        detail="1920×1080 · mp4",
        content="Tylko obraz",
        kind="video",
        size="1.00 MiB",
        height=1080,
        bitrate=4500.5,
    )


def test_from_yt_dlp_audio():
    info = FormatInfo.from_yt_dlp(
        {"format_id": "140", "vcodec": "none", "acodec": "mp4a", "ext": "m4a", "tbr": 128},
        duration=None,
    )

    assert info.label == "Audio"
    assert info.detail == "m4a"
    assert info.kind == "audio"
    assert info.size == "Nieznany"
    assert info.height == 0
    assert info.bitrate == 128


def test_from_yt_dlp_falls_back_to_resolution_and_zero_bitrate():
    info = FormatInfo.from_yt_dlp(
        {"format_id": "hls-1", "vcodec": "avc1", "acodec": "mp4a",
         "resolution": "1280x720", "ext": "mp4"},
        duration=60,
    )

    assert info.label == "1280x720"
    assert info.detail == "1280x720 · mp4"
    assert info.kind == "both"
    assert info.height == 0
    assert info.bitrate == 0


def test_from_yt_dlp_unknown_content():
    info = FormatInfo.from_yt_dlp({"format_id": "x"}, duration=None)

    assert info.content == "Nieznana"
    assert info.kind == "unknown"
    assert info.detail == ""


def make_info(kind, height=0, bitrate=0):
    return FormatInfo("id", "label", "detail", "content", kind, "size", height, bitrate)


def test_format_sort_key_orders_video_then_audio_then_unknown():
    formats = [
        make_info("unknown"),
        make_info("audio", bitrate=128),
        make_info("video", height=720, bitrate=2000),
        make_info("audio", bitrate=256),
        make_info("both", height=1080, bitrate=1000),
        make_info("video", height=720, bitrate=3000),
    ]

    result = [(f.kind, f.height, f.bitrate) for f in sorted(formats, key=format_sort_key)]

    assert result == [
        ("both", 1080, 1000),
        ("video", 720, 3000),
        ("video", 720, 2000),
        ("audio", 0, 256),
        ("audio", 0, 128),
        ("unknown", 0, 0),
    ]
