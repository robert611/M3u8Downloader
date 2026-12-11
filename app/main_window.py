from PySide6.QtCore import (
    Qt,
    QDir,
    QSize,
    QStandardPaths,
)

from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
    QFileDialog,
)

import theme

from format_info import FormatInfo
from widgets.format_cards import FormatCard, FormatGrid
from widgets.panels import EmptyState, ProgressPanel, StatusBanner
from workers.download_worker import DownloadWorker
from workers.format_loader import FormatLoaderThread

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Content kinds used by the cards' pills
CONTENT_KINDS = {
    "Tylko obraz": "video",
    "Obraz + dźwięk": "both",
    "Tylko dźwięk": "audio",
}

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.setObjectName("Root")
        self.setWindowTitle("M3u8 Downloader")
        self.setWindowIcon(theme.app_icon())
        self.setMinimumSize(600, 520)

        self.formats = {}

        self.build_ui()
        self.fit_to_screen(960, 760)

    def fit_to_screen(self, width, height):
        # Preferred size, but never larger than the screen's free area
        # (taskbar excluded), e.g. with 125% / 150% scaling in Windows
        screen = self.screen() or QApplication.primaryScreen()

        if screen is None:
            self.resize(width, height)
            return

        available = screen.availableGeometry()

        # Room for the window's title bar and frame
        width = min(width, int(available.width() * 0.9))
        height = min(height, int(available.height() * 0.9) - 40)

        self.resize(max(width, self.minimumWidth()), max(height, self.minimumHeight()))

        frame = self.frameGeometry()
        frame.moveCenter(available.center())
        self.move(frame.topLeft())

    def build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self.build_header())

        # Scrollable body, content centered and at most 1200 px wide
        body = QWidget()
        body.setObjectName("Body")

        content = QWidget()
        content.setMaximumWidth(1200)

        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.addWidget(content)

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(28, 28, 28, 28)
        content_layout.setSpacing(24)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_area.setWidget(body)

        layout.addWidget(scroll_area)

        # Source and output folder
        self.source_panel = self.build_source_panel()

        # Success / error message
        self.status_banner = StatusBanner()

        # Download progress
        self.progress_panel = ProgressPanel()

        content_layout.addWidget(self.source_panel)
        content_layout.addWidget(self.status_banner)
        content_layout.addWidget(self.progress_panel)
        content_layout.addLayout(self.build_formats_section(), 1)

    def build_header(self):
        header = QFrame()
        header.setObjectName("Header")

        logo = QLabel()
        logo.setObjectName("LogoTile")
        logo.setFixedSize(36, 36)
        logo.setAlignment(Qt.AlignCenter)
        logo.setPixmap(theme.logo_pixmap(20))

        title = QLabel("M3u8 Downloader")
        title.setObjectName("AppTitle")

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(28, 14, 28, 14)
        header_layout.setSpacing(12)
        header_layout.addWidget(logo)
        header_layout.addWidget(title)
        header_layout.addStretch()

        return header

    def build_source_panel(self):
        panel = QFrame()
        panel.setObjectName("Panel")

        # URL
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Wklej URL do m3u8…")
        self.url_input.addAction(
            theme.icon("link", theme.FAINT),
            QLineEdit.LeadingPosition,
        )
        self.url_input.returnPressed.connect(
            lambda: self.load_formats()
        )

        self.load_button = QPushButton(" Pokaż formaty")
        self.load_button.setObjectName("Primary")
        self.load_button.setCursor(Qt.PointingHandCursor)
        self.load_button.setIcon(theme.icon("layers", theme.ON_ACCENT))
        self.load_button.setIconSize(QSize(18, 18))
        self.load_button.clicked.connect(
            lambda: self.load_formats()
        )

        # Output folder
        self.output_folder_input = QLineEdit(self.default_output_folder())
        self.output_folder_input.setReadOnly(True)
        self.output_folder_input.addAction(
            theme.icon("folder", theme.FAINT),
            QLineEdit.LeadingPosition,
        )

        self.choose_folder_button = QPushButton("Zmień folder")
        self.choose_folder_button.setObjectName("Secondary")
        self.choose_folder_button.setCursor(Qt.PointingHandCursor)
        self.choose_folder_button.clicked.connect(
            lambda: self.choose_output_folder()
        )

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(20, 20, 20, 20)
        panel_layout.setSpacing(16)
        panel_layout.addLayout(
            self.build_field("ADRES STRUMIENIA", self.url_input, self.load_button)
        )
        panel_layout.addLayout(
            self.build_field("ZAPISZ W", self.output_folder_input, self.choose_folder_button)
        )

        return panel

    def build_field(self, caption, line_edit, button):
        label = QLabel(caption)
        label.setObjectName("FieldLabel")
        label.setFont(theme.field_label_font())
        label.setBuddy(line_edit)

        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(line_edit, 1)
        row.addWidget(button)

        field = QVBoxLayout()
        field.setSpacing(8)
        field.addWidget(label)
        field.addLayout(row)

        return field

    def build_formats_section(self):
        title = QLabel("Dostępne formaty")
        title.setObjectName("SectionTitle")

        self.count_badge = QLabel()
        self.count_badge.setObjectName("CountBadge")
        self.count_badge.hide()

        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        title_row.addWidget(title)
        title_row.addWidget(self.count_badge)
        title_row.addStretch()

        self.empty_state = EmptyState()

        self.format_grid = FormatGrid()
        self.format_grid.hide()

        section = QVBoxLayout()
        section.setSpacing(12)
        section.addLayout(title_row)
        section.addWidget(self.empty_state, 1)
        section.addWidget(self.format_grid)
        section.addStretch()

        return section

    def default_output_folder(self):
        # System "Downloads" folder, e.g. C:\Users\<user>\Downloads
        folder = QStandardPaths.writableLocation(QStandardPaths.DownloadLocation)

        return QDir.toNativeSeparators(folder)

    def choose_output_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Wybierz folder do zapisu",
            self.output_folder_input.text(),
        )

        # Empty when the dialog was closed without choosing a folder
        if folder:
            self.output_folder_input.setText(QDir.toNativeSeparators(folder))

    def show_error(self, title, details=""):
        self.status_banner.show_error(title, details)

    def hide_status(self):
        self.status_banner.hide()

    def clear_formats(self):
        self.formats = {}
        self.format_grid.set_cards([])
        self.format_grid.hide()
        self.count_badge.hide()
        self.empty_state.show()

    def load_formats(self):
        if not self.load_button.isEnabled():
            return

        self.clear_formats()
        self.progress_panel.hide()
        self.hide_status()

        url = self.url_input.text().strip()

        if not url:
            self.empty_state.set_message()
            self.show_error("Podaj adres strumienia")
            return

        self.load_button.setText(" Ładowanie...")
        self.load_button.setEnabled(False)
        self.empty_state.set_message(
            "Wczytywanie formatów…",
            "yt-dlp sprawdza, jakie jakości są dostępne dla tego adresu.",
        )

        self.format_loader = FormatLoaderThread(url)

        self.format_loader.video_info_loaded.connect(
            self.on_video_info_loaded
        )

        self.format_loader.error.connect(
            self.on_format_loader_error
        )

        self.format_loader.finished.connect(
            self.on_loads_format_thread_finished
        )

        self.format_loader.start()

    def on_format_loader_error(self, text):
        self.empty_state.set_message()
        self.show_error("Nie udało się wczytać formatów", text.strip())

    def on_loads_format_thread_finished(self):
        self.load_button.setEnabled(True)
        self.load_button.setText(" Pokaż formaty")

    def on_video_info_loaded(self, video_info):
        self.clear_formats()

        duration = video_info.get("duration")

        formats = []

        for video_format in video_info.get("formats", []):
            if self.is_video_or_audio_format(video_format):
                format_info = self.describe_format(video_format, duration)
                formats.append(format_info)

        if not formats:
            self.empty_state.set_message(
                "Brak formatów do pokazania",
                "yt-dlp nie zwrócił żadnych formatów obrazu ani dźwięku dla tego adresu.",
            )
            return

        # Best quality first: video by height and bitrate, then audio
        formats.sort(key=self.format_sort_key)

        best_format_id = next(
            (format.format_id for format in formats if format.kind in ("video", "both")),
            None,
        )

        cards = []

        for format_info in formats:
            card = FormatCard(format_info, best=format_info.format_id == best_format_id)
            card.download_requested.connect(self.download_format)
            cards.append(card)

            self.formats[format_info.format_id] = format_info

        self.empty_state.hide()
        self.format_grid.show()
        self.format_grid.set_cards(cards)

        self.count_badge.setText(str(len(cards)))
        self.count_badge.show()

    def download_format(self, format_id):
        # Cards and self.formats are filled together, so every card's ID is here
        format_info = self.formats[format_id]

        details = format_id

        # The worker downloads "<format>+bestaudio", so video-only formats get sound
        if format_info.kind == "video":
            details += " + najlepszy dźwięk"

        self.hide_status()
        self.progress_panel.start(
            format_info.label,
            details,
            self.output_folder_input.text(),
        )
        self.toggle_ui_blockade(True, format_id)

        self.worker = DownloadWorker(
            self.url_input.text().strip(),
            format_id,
            self.output_folder_input.text(),
        )

        self.worker.progress.connect(
            self.progress_panel.set_progress
        )

        self.worker.log.connect(
            lambda msg: print(msg)
        )

        self.worker.error.connect(self.on_download_error)

        self.worker.download_succeeded.connect(self.on_download_succeeded)

        self.worker.finished.connect(self.on_download_thread_finished)

        self.worker.start()

        print(f"Pobieranie: {format_id}")

    def on_download_succeeded(self):
        self.status_banner.show_success(self.output_folder_input.text())

    def on_download_error(self, text):
        # Worker errors look like "Pobieranie nie powiodło się.\n<yt-dlp errors>"
        first_line, _, rest = text.strip().partition("\n")

        if rest:
            self.show_error(first_line.rstrip("."), rest.strip())
        else:
            self.show_error("Pobieranie nie powiodło się", first_line)

    def on_download_thread_finished(self):
        self.progress_panel.hide()
        self.toggle_ui_blockade(False)

    def toggle_ui_blockade(self, locked, active_format_id=None):
        self.load_button.setEnabled(not locked)
        self.url_input.setEnabled(not locked)
        self.choose_folder_button.setEnabled(not locked)
        self.format_grid.set_locked(locked, active_format_id)

        if locked:
            effect = QGraphicsOpacityEffect(self.source_panel)
            effect.setOpacity(0.55)
            self.source_panel.setGraphicsEffect(effect)
        else:
            self.source_panel.setGraphicsEffect(None)

    def is_video_or_audio_format(self, video_format):
        # Skips formats that are not real media, e.g. YouTube storyboards
        # (thumbnail previews downloaded with the "mhtml" protocol)
        protocol = video_format.get("protocol", "")

        return protocol.startswith(("http", "m3u8"))

    def describe_format(self, video_format, duration) -> FormatInfo:
        content = self.describe_content(video_format)
        ext = video_format.get("ext", "")

        width = video_format.get("width")
        height = video_format.get("height")

        if width and height:
            detail = f"{width}×{height} · {ext}"
        elif video_format.get("vcodec") != "none" and video_format.get("resolution"):
            detail = f"{video_format['resolution']} · {ext}"
        else:
            detail = ext

        return FormatInfo(
            format_id=video_format["format_id"],
            label=self.describe_label(video_format),
            detail=detail,
            content=content,
            kind=CONTENT_KINDS.get(content, "unknown"),
            size=self.describe_size(video_format, duration),
            height=height or 0,
            bitrate=video_format.get("tbr") or 0,
        )

    def describe_label(self, video_format):
        if video_format.get("vcodec") == "none":
            return "Audio"

        height = video_format.get("height")

        if height:
            return f"{height}p"

        return video_format.get("resolution") or "Nieznana"

    def format_sort_key(self, format_info: FormatInfo):
        kind_order = {"video": 0, "both": 0, "audio": 1, "unknown": 2}

        return (
            kind_order[format_info.kind],
            -format_info.height,
            -format_info.bitrate,
        )

    def describe_content(self, video_format):
        video_codec = video_format.get("vcodec")
        audio_codec = video_format.get("acodec")

        if video_codec == "none":
            return "Tylko dźwięk"

        if audio_codec == "none":
            return "Tylko obraz"

        if video_codec and audio_codec:
            return "Obraz + dźwięk"

        return "Nieznana"

    def describe_size(self, video_format, duration):
        if video_format.get("filesize"):
            return self.format_bytes(video_format["filesize"])

        if video_format.get("filesize_approx"):
            return "~" + self.format_bytes(video_format["filesize_approx"])

        # For streams (e.g. HLS) yt-dlp often knows only the bitrate,
        # so we estimate the size the same way "yt-dlp -F" does
        bitrate_kbps = video_format.get("tbr")

        if bitrate_kbps and duration:
            bytes_per_second = bitrate_kbps * 1000 / 8
            return "~" + self.format_bytes(bytes_per_second * duration)

        return "Nieznany"

    def format_bytes(self, size_in_bytes):
        size = float(size_in_bytes)

        for unit in ("B", "KiB", "MiB", "GiB"):
            if size < 1024:
                return f"{size:.2f} {unit}"

            size /= 1024

        return f"{size:.2f} TiB"
