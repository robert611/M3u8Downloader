"""Dark, technical theme of the application: colors, fonts, icons and QSS."""

import sys
from pathlib import Path
from string import Template

from PySide6.QtCore import (
    Qt,
    QByteArray,
    QRectF,
)

from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QPainter,
    QPixmap,
)

from PySide6.QtSvg import QSvgRenderer

# Built app (PyInstaller): assets are unpacked into sys._MEIPASS
BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))

# Colors
BG = "#0E1013"
HEADER = "#121418"
SURFACE = "#16191E"
SURFACE_2 = "#1C2026"
LINE = "#23272E"
LINE_STRONG = "#2A2F37"
TEXT = "#ECEEF1"
MUTED = "#A0A8B3"
FAINT = "#808A96"

ACCENT = "#C6F432"
ACCENT_HOVER = "#D4F86A"
ACCENT_SOFT = "rgba(198, 244, 50, 0.14)"
ACCENT_LINE = "rgba(198, 244, 50, 0.40)"
ON_ACCENT = "#0E1013"

ERROR = "#FF8A65"

# Pill colors per content kind: (background, text, dot)
PILL_DOT_COLORS = {
    "video": "#7A95FF",
    "both": ACCENT,
    "audio": "#FF9F43",
    "unknown": FAINT,
}

# Fonts (both ship with every Windows version)
FONT = "Segoe UI"
FONT_MONO = "Consolas"

ICONS_DIR = BASE_DIR / "assets" / "icons"

def svg_pixmap(svg_text, size, scale=2):
    renderer = QSvgRenderer(QByteArray(svg_text.encode("utf-8")))

    pixmap = QPixmap(size * scale, size * scale)
    pixmap.fill(Qt.transparent)

    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()

    pixmap.setDevicePixelRatio(scale)

    return pixmap


def icon_pixmap(name, color, size=18):
    # Icons in assets/icons draw with stroke="currentColor", painted here in the requested color
    svg_text = (ICONS_DIR / f"{name}.svg").read_text(encoding="utf-8")

    return svg_pixmap(svg_text.replace("currentColor", color), size)


def icon(name, color, size=18):
    return QIcon(icon_pixmap(name, color, size))


def logo_pixmap(size=20, color=ACCENT):
    # Application icon (assets/icons/small-icon.svg) painted in the accent color
    svg_text = (ICONS_DIR / "small-icon.svg").read_text(encoding="utf-8")
    svg_text = svg_text.replace('fill="white"', f'fill="{color}"')

    return svg_pixmap(svg_text, size)


def app_icon():
    # Window / taskbar icon: accent camera on a dark rounded tile,
    # readable on both light and dark title bars
    svg_text = (ICONS_DIR / "small-icon.svg").read_text(encoding="utf-8")
    svg_text = svg_text.replace('fill="white"', f'fill="{ACCENT}"')

    renderer = QSvgRenderer(QByteArray(svg_text.encode("utf-8")))

    result = QIcon()

    for size in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        # Tile
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(SURFACE_2))
        radius = size * 0.22
        painter.drawRoundedRect(QRectF(0, 0, size, size), radius, radius)

        # Camera, a bit larger on tiny sizes so it stays legible
        padding = size * (0.12 if size <= 24 else 0.18)
        renderer.render(painter, QRectF(padding, padding, size - 2 * padding, size - 2 * padding))

        painter.end()

        result.addPixmap(pixmap)

    return result


def field_label_font():
    # Small uppercase labels above the inputs ("ADRES STRUMIENIA")
    font = QFont(FONT)
    font.setPixelSize(12)
    font.setWeight(QFont.Medium)
    font.setLetterSpacing(QFont.AbsoluteSpacing, 0.7)

    return font


def build_stylesheet():
    tokens = {
        "BG": BG,
        "HEADER": HEADER,
        "SURFACE": SURFACE,
        "SURFACE_2": SURFACE_2,
        "LINE": LINE,
        "LINE_STRONG": LINE_STRONG,
        "TEXT": TEXT,
        "MUTED": MUTED,
        "FAINT": FAINT,
        "ACCENT": ACCENT,
        "ACCENT_HOVER": ACCENT_HOVER,
        "ACCENT_SOFT": ACCENT_SOFT,
        "ACCENT_LINE": ACCENT_LINE,
        "ON_ACCENT": ON_ACCENT,
    }

    stylesheet = (BASE_DIR / "assets" / "qss" / "style.qss").read_text(encoding="utf-8")

    return Template(stylesheet).substitute(tokens)


def apply_theme(app):
    font = QFont(FONT)
    font.setPixelSize(14)
    app.setFont(font)

    app.setStyleSheet(build_stylesheet())


def repolish(widget):
    # Re-applies the stylesheet after a dynamic property (e.g. "kind") changed
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()
