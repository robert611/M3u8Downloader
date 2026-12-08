import os

from PySide6.QtCore import (
    Qt,
    QDir,
    QStandardPaths,
)

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QProgressBar,
    QFileDialog,
)

from PySide6.QtGui import (
    QIcon,
)

from workers.download_worker import DownloadWorker
from workers.format_loader import FormatLoaderThread

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("M3u8 Downloader")
        self.setWindowIcon(QIcon(os.path.join(BASE_DIR, "assets/small-icon.svg")))
        self.resize(600, 400)

        self.build_ui()

    def build_ui(self):
        layout = QVBoxLayout()

        # Top layout
        top_layout = QHBoxLayout()

        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Wklej URL do m3u8...")

        self.load_button = QPushButton("Pokaż formaty")
        self.load_button.clicked.connect(
            lambda: self.load_formats()
        )

        top_layout.addWidget(self.url_input)
        top_layout.addWidget(self.load_button)

        # Output folder layout
        output_folder_layout = QHBoxLayout()

        self.output_folder_input = QLineEdit(self.default_output_folder())
        self.output_folder_input.setReadOnly(True)

        self.choose_folder_button = QPushButton("Wybierz folder")
        self.choose_folder_button.clicked.connect(
            lambda: self.choose_output_folder()
        )

        output_folder_layout.addWidget(QLabel("Zapisz w:"))
        output_folder_layout.addWidget(self.output_folder_input)
        output_folder_layout.addWidget(self.choose_folder_button)

        # Success box
        self.success_box = QLabel()
        self.success_box.setStyleSheet("""
            background-color: #2b2b2b;
            color: #1f883d;
            border: 1px solid #444;
            padding: 5px;
        """)
        self.success_box.setWordWrap(True)
        self.success_box.hide()

        # Error box
        self.error_box = QLabel()
        self.error_box.setStyleSheet("""
            background-color: #2b2b2b;
            color: #ff5555;
            border: 1px solid #444;
            padding: 5px;
        """)
        self.error_box.setWordWrap(True)
        self.error_box.hide()

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.hide()

        # layout
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.NoSelection)
        self.table.setFocusPolicy(Qt.NoFocus)
        self.table.setHorizontalHeaderLabels([
            "ID",
            "EXT",
            "Rozdzielczość",
            "Zawartość",
            "Rozmiar",
            "Akcja",
        ])

        layout.addLayout(top_layout)
        layout.addLayout(output_folder_layout)
        layout.addWidget(self.error_box)
        layout.addWidget(self.success_box)
        layout.addWidget(self.progress_bar)
        layout.addWidget(QLabel("Dostępne formaty:"))
        layout.addWidget(self.table)

        self.setLayout(layout)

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

    def show_error(self, text):
        self.error_box.setText(text)
        self.error_box.show()

    def hide_error(self):
        self.error_box.hide()

    def load_formats(self):
        self.table.setRowCount(0)
        self.progress_bar.hide()
        self.hide_error()
        self.success_box.hide()

        url = self.url_input.text()

        if not url:
            self.show_error("Podaj URL")
            return

        self.load_button.setText("Ładowanie...")
        self.load_button.setEnabled(False)

        self.format_loader = FormatLoaderThread(url)

        self.format_loader.video_info_loaded.connect(
            self.on_video_info_loaded
        )

        self.format_loader.error.connect(
            self.show_error
        )

        self.format_loader.finished.connect(
            self.on_loads_format_thread_finished
        )

        self.format_loader.start()

    def on_loads_format_thread_finished(self):
        self.load_button.setEnabled(True)
        self.load_button.setText("Pokaż formaty")

    def on_video_info_loaded(self, video_info):
        self.table.setRowCount(0)

        duration = video_info.get("duration")

        for video_format in video_info.get("formats", []):
            if not self.is_video_or_audio_format(video_format):
                continue

            format_id = video_format["format_id"]
            ext = video_format.get("ext", "")
            resolution = video_format.get("resolution") or "Nieznana"
            content = self.describe_content(video_format)
            size = self.describe_size(video_format, duration)

            row = self.table.rowCount()

            self.table.insertRow(row)

            self.table.setItem(
                row,
                0,
                QTableWidgetItem(format_id)
            )

            self.table.setItem(
                row,
                1,
                QTableWidgetItem(ext)
            )

            self.table.setItem(
                row,
                2,
                QTableWidgetItem(resolution)
            )

            self.table.setItem(
                row,
                3,
                QTableWidgetItem(content)
            )

            self.table.setItem(
                row,
                4,
                QTableWidgetItem(size)
            )

            button = QPushButton("Pobierz")

            button.clicked.connect(
                lambda checked=False, f=format_id:
                self.download_format(f)
            )

            self.table.setCellWidget(
                row,
                5,
                button
            )

    def download_format(self, format_id):
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.hide_error()
        self.success_box.hide()
        self.toggle_ui_blockade(True)

        self.worker = DownloadWorker(
            self.url_input.text(),
            format_id,
            self.output_folder_input.text(),
        )

        self.worker.progress.connect(
            self.progress_bar.setValue
        )

        self.worker.log.connect(
            lambda msg: print(msg)
        )

        self.worker.error.connect(self.show_error)

        self.worker.download_succeeded.connect(self.on_download_succeeded)

        self.worker.finished.connect(self.on_download_thread_finished)

        self.worker.start()

        print(f"Pobieranie: {format_id}")

    def on_download_succeeded(self):
        self.success_box.setText(
            f"Pobieranie zakończone. Plik zapisano w folderze: {self.output_folder_input.text()}"
        )
        self.success_box.show()

    def on_download_thread_finished(self):
        self.toggle_ui_blockade(False)

    def toggle_ui_blockade(self, locked):
        self.load_button.setEnabled(not locked)
        self.url_input.setEnabled(not locked)
        self.choose_folder_button.setEnabled(not locked)
        self.table.setDisabled(locked)

    def is_video_or_audio_format(self, video_format):
        # Skips formats that are not real media, e.g. YouTube storyboards
        # (thumbnail previews downloaded with the "mhtml" protocol)
        protocol = video_format.get("protocol", "")

        return protocol.startswith(("http", "m3u8"))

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
