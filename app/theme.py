"""Dark, technical theme of the application: colors, fonts, icons and QSS."""

from pathlib import Path

from PySide6.QtCore import (
    Qt,
    QByteArray,
    QRectF,
)

from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QPainter,
    QPixmap,
)

from PySide6.QtSvg import QSvgRenderer

BASE_DIR = Path(__file__).resolve().parent.parent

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
PILL_COLORS = {
    "video": ("#1F2740", "#B4C4FF", "#7A95FF"),
    "both": ("#252A31", TEXT, ACCENT),
    "audio": ("#36281A", "#FFC48A", "#FF9F43"),
    "unknown": ("#252A31", MUTED, FAINT),
}

# Font families; the first installed one wins (see apply_theme).
# Inter, Space Grotesk and JetBrains Mono can be put into assets/fonts
# (.ttf / .otf), otherwise Windows fonts are used.
FONT_CANDIDATES = {
    "body": ["Inter", "Segoe UI Variable Text", "Segoe UI"],
    "heading": ["Space Grotesk", "Segoe UI Variable Display", "Segoe UI Semibold", "Segoe UI"],
    "mono": ["JetBrains Mono", "Cascadia Mono", "Consolas"],
}

FONTS = {
    "body": "Segoe UI",
    "heading": "Segoe UI",
    "mono": "Consolas",
}

# Stroke icons (24x24 grid)
ICON_PATHS = {
    "link": '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/>'
            '<path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
    "folder": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "layers": '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/>',
    "download": '<path d="M12 4v11"/><path d="m7 10 5 5 5-5"/><path d="M5 20h14"/>',
    "film": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m10 9 5 3-5 3z"/>',
    "check": '<path d="m5 12 5 5 9-10"/>',
    "alert": '<path d="M12 7v6"/><path d="M12 17h.01"/><circle cx="12" cy="12" r="9"/>',
}


def svg_pixmap(svg_text, size, scale=2):
    renderer = QSvgRenderer(QByteArray(svg_text.encode("utf-8")))

    pixmap = QPixmap(size * scale, size * scale)
    pixmap.fill(Qt.transparent)

    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()

    pixmap.setDevicePixelRatio(scale)

    return pixmap


def icon_svg(name, color, stroke=1.75):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">'
        f'{ICON_PATHS[name]}</svg>'
    )


def icon_pixmap(name, color, size=18, stroke=1.75):
    return svg_pixmap(icon_svg(name, color, stroke), size)


def icon(name, color, size=18, stroke=1.75):
    return QIcon(icon_pixmap(name, color, size, stroke))


def logo_pixmap(size=20, color=ACCENT):
    # Application icon (assets/small-icon.svg) painted in the accent color
    svg_text = (BASE_DIR / "assets" / "small-icon.svg").read_text(encoding="utf-8")
    svg_text = svg_text.replace('fill="white"', f'fill="{color}"')

    return svg_pixmap(svg_text, size)


def app_icon():
    # Window / taskbar icon: accent camera on a dark rounded tile,
    # readable on both light and dark title bars
    svg_text = (BASE_DIR / "assets" / "small-icon.svg").read_text(encoding="utf-8")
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
    font = QFont(FONTS["body"])
    font.setPixelSize(12)
    font.setWeight(QFont.Medium)
    font.setLetterSpacing(QFont.AbsoluteSpacing, 0.7)

    return font


def load_bundled_fonts():
    fonts_dir = BASE_DIR / "assets" / "fonts"

    if not fonts_dir.is_dir():
        return

    for font_file in fonts_dir.iterdir():
        if font_file.suffix.lower() in (".ttf", ".otf"):
            QFontDatabase.addApplicationFont(str(font_file))


def resolve_fonts():
    installed = set(QFontDatabase.families())

    for role, candidates in FONT_CANDIDATES.items():
        FONTS[role] = next(
            (family for family in candidates if family in installed),
            candidates[-1],
        )


STYLESHEET = """
QWidget#Root { background: @BG; }
QWidget#Body { background: @BG; }
QLabel { color: @TEXT; background: transparent; }

QFrame#Header { background: @HEADER; border: none; border-bottom: 1px solid @LINE; }
QLabel#LogoTile { background: @ACCENT_SOFT; border-radius: 10px; }
QLabel#AppTitle { font-family: "@HEADING"; font-size: 17px; font-weight: 600; }

QScrollArea { background: @BG; border: none; }

QFrame#Panel { background: @SURFACE; border: 1px solid @LINE; border-radius: 14px; }
QFrame#Panel[active="true"] { border-color: @ACCENT_LINE; }
QLabel#FieldLabel { color: @MUTED; }

QLineEdit {
    background: @BG;
    border: 1px solid @LINE_STRONG;
    border-radius: 10px;
    padding: 0 10px;
    min-height: 46px;
    color: @TEXT;
    font-family: "@MONO";
    font-size: 13px;
    selection-background-color: @ACCENT_LINE;
    selection-color: @TEXT;
}
QLineEdit:focus { border-color: @FAINT; }
QLineEdit:disabled { color: @FAINT; }

QPushButton {
    min-height: 46px;
    border-radius: 10px;
    padding: 0 18px;
    font-size: 14px;
}
QPushButton#Primary { background: @ACCENT; color: @ON_ACCENT; border: none; font-weight: 600; padding: 0 20px; }
QPushButton#Primary:hover { background: @ACCENT_HOVER; }
QPushButton#Primary:disabled { background: #3B4719; color: #7C8A4A; }
QPushButton#Secondary { background: @SURFACE_2; color: @TEXT; border: 1px solid @LINE_STRONG; font-weight: 500; }
QPushButton#Secondary:hover { background: #232830; border-color: #3A404A; }
QPushButton#Secondary:disabled { background: #181B20; color: #5D6570; }
QPushButton#Primary[downloading="true"]:disabled, QPushButton#Secondary[downloading="true"]:disabled { background: @ACCENT_SOFT; color: @ACCENT; border: 1px solid @ACCENT_LINE; }

QLabel#SectionTitle { font-family: "@HEADING"; font-size: 16px; font-weight: 600; }
QLabel#CountBadge {
    background: @SURFACE_2;
    border: 1px solid @LINE_STRONG;
    border-radius: 11px;
    padding: 0 8px;
    min-height: 20px;
    color: @MUTED;
    font-family: "@MONO";
    font-size: 12px;
}

QFrame#EmptyState { background: @HEADER; border: 1px dashed @LINE_STRONG; border-radius: 14px; }
QLabel#EmptyIcon { background: @SURFACE_2; border-radius: 28px; }
QLabel#EmptyTitle { font-size: 16px; font-weight: 600; }
QLabel#Muted { color: @MUTED; font-size: 14px; }

QLabel#Mono { color: @MUTED; font-family: "@MONO"; font-size: 13px; }
QLabel#MonoFaint { color: @FAINT; font-family: "@MONO"; font-size: 12px; }

QFrame#FormatCard { background: @SURFACE; border: 1px solid @LINE; border-radius: 14px; }
QFrame#FormatCard:hover { border-color: #3A404A; }
QFrame#FormatCard[best="true"] { border-color: @ACCENT_LINE; }
QLabel#CardLabel { font-family: "@HEADING"; font-size: 28px; font-weight: 600; }
QLabel#BestTag {
    color: @ACCENT;
    border: 1px solid @ACCENT_LINE;
    border-radius: 11px;
    padding: 0 8px;
    min-height: 20px;
    font-size: 11px;
    font-weight: 600;
}
QLabel#CardSize { font-family: "@MONO"; font-size: 14px; }
QFrame#Divider { background: @LINE; border: none; min-height: 1px; max-height: 1px; }

QLabel#Pill { border-radius: 12px; padding: 0 10px; min-height: 24px; font-size: 12px; font-weight: 500; }
QLabel#Pill[kind="video"] { background: #1F2740; color: #B4C4FF; }
QLabel#Pill[kind="both"] { background: #252A31; color: @TEXT; }
QLabel#Pill[kind="audio"] { background: #36281A; color: #FFC48A; }
QLabel#Pill[kind="unknown"] { background: #252A31; color: @MUTED; }

QLabel#ProgressTitle { font-size: 16px; font-weight: 600; }
QLabel#Percent { color: @ACCENT; font-family: "@MONO"; font-size: 32px; font-weight: 500; }
QProgressBar { background: @LINE; border: none; border-radius: 4px; min-height: 8px; max-height: 8px; }
QProgressBar::chunk { background: @ACCENT; border-radius: 4px; }

QFrame#Banner[kind="success"] { background: @SURFACE; border: 1px solid @ACCENT_LINE; border-radius: 14px; }
QFrame#Banner[kind="error"] { background: #1B1413; border: 1px solid #5A2E22; border-radius: 14px; }
QLabel#BannerIcon[kind="success"] { background: @ACCENT_SOFT; border-radius: 16px; }
QLabel#BannerIcon[kind="error"] { background: #3A1E17; border-radius: 16px; }
QLabel#BannerTitle { font-size: 15px; font-weight: 600; }
QLabel#ErrorDetails {
    background: @BG;
    border: 1px solid @LINE_STRONG;
    border-radius: 8px;
    padding: 10px 12px;
    color: #FFB49A;
    font-family: "@MONO";
    font-size: 12px;
}

QScrollBar:vertical { background: transparent; width: 10px; margin: 4px 2px; }
QScrollBar::handle:vertical { background: @LINE_STRONG; border-radius: 3px; min-height: 32px; }
QScrollBar::handle:vertical:hover { background: #3A404A; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }

QToolTip { background: @SURFACE_2; color: @TEXT; border: 1px solid @LINE_STRONG; padding: 4px 8px; }
"""


def build_stylesheet():
    tokens = {
        "@ACCENT_HOVER": ACCENT_HOVER,
        "@ACCENT_SOFT": ACCENT_SOFT,
        "@ACCENT_LINE": ACCENT_LINE,
        "@ACCENT": ACCENT,
        "@ON_ACCENT": ON_ACCENT,
        "@HEADER": HEADER,
        "@SURFACE_2": SURFACE_2,
        "@SURFACE": SURFACE,
        "@LINE_STRONG": LINE_STRONG,
        "@LINE": LINE,
        "@TEXT": TEXT,
        "@MUTED": MUTED,
        "@FAINT": FAINT,
        "@BG": BG,
        "@HEADING": FONTS["heading"],
        "@MONO": FONTS["mono"],
    }

    stylesheet = STYLESHEET

    # Longer tokens first, so "@ACCENT" doesn't break "@ACCENT_LINE"
    for token in sorted(tokens, key=len, reverse=True):
        stylesheet = stylesheet.replace(token, tokens[token])

    return stylesheet


def apply_theme(app):
    load_bundled_fonts()
    resolve_fonts()

    font = QFont(FONTS["body"])
    font.setPixelSize(14)
    app.setFont(font)

    app.setStyleSheet(build_stylesheet())


def repolish(widget):
    # Re-applies the stylesheet after a dynamic property (e.g. "kind") changed
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()
