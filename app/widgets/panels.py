from html import escape

from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
)

import theme


class EmptyState(QFrame):
    """Dashed box shown instead of the cards when there is nothing to list."""

    DEFAULT_TITLE = "Brak formatów do pokazania"
    DEFAULT_TEXT = (
        "Wklej adres strumienia .m3u8 i kliknij „Pokaż formaty”. "
        "Pojawią się tu wszystkie dostępne jakości obrazu i dźwięku."
    )

    def __init__(self):
        super().__init__()

        self.setObjectName("EmptyState")
        self.setMinimumHeight(260)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)

        icon = QLabel()
        icon.setObjectName("EmptyIcon")
        icon.setFixedSize(56, 56)
        icon.setAlignment(Qt.AlignCenter)
        icon.setPixmap(theme.icon_pixmap("film", theme.MUTED, size=24))

        self.title = QLabel()
        self.title.setObjectName("EmptyTitle")
        self.title.setAlignment(Qt.AlignCenter)

        self.title.setWordWrap(True)

        # Wrapped text is added WITHOUT an alignment flag: only then the layout
        # gives it the height of all its lines. Its width (max. 400 px) is
        # limited by the side margins instead, see resizeEvent.
        self.text = QLabel()
        self.text.setObjectName("Muted")
        self.text.setAlignment(Qt.AlignCenter)
        self.text.setWordWrap(True)

        self.box_layout = QVBoxLayout(self)
        self.box_layout.setContentsMargins(32, 32, 32, 32)
        self.box_layout.setSpacing(12)
        self.box_layout.addStretch()
        self.box_layout.addWidget(icon, 0, Qt.AlignHCenter)
        self.box_layout.addWidget(self.title)
        self.box_layout.addWidget(self.text)
        self.box_layout.addStretch()

        self.set_message()

    TEXT_WIDTH = 400

    def resizeEvent(self, event):
        side = max(32, (self.width() - self.TEXT_WIDTH) // 2)
        self.box_layout.setContentsMargins(side, 32, side, 32)

        super().resizeEvent(event)

    def set_message(self, title=DEFAULT_TITLE, text=DEFAULT_TEXT):
        self.title.setText(title)
        self.text.setText(text)


class StatusBanner(QFrame):
    """Success or error message shown above the formats."""

    def __init__(self):
        super().__init__()

        self.setObjectName("Banner")
        self.setProperty("kind", "success")

        self.icon = QLabel()
        self.icon.setObjectName("BannerIcon")
        self.icon.setFixedSize(32, 32)
        self.icon.setAlignment(Qt.AlignCenter)

        self.title = QLabel()
        self.title.setObjectName("BannerTitle")
        self.title.setWordWrap(True)

        self.body = QLabel()
        self.body.setObjectName("Muted")
        self.body.setWordWrap(True)
        self.body.setTextFormat(Qt.RichText)
        self.body.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.details = QLabel()
        self.details.setObjectName("ErrorDetails")
        self.details.setWordWrap(True)
        self.details.setTextFormat(Qt.PlainText)
        self.details.setTextInteractionFlags(Qt.TextSelectableByMouse)

        text_column = QVBoxLayout()
        text_column.setSpacing(6)
        text_column.addWidget(self.title)
        text_column.addWidget(self.body)
        text_column.addWidget(self.details)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(14)
        layout.addWidget(self.icon, 0, Qt.AlignTop)
        layout.addLayout(text_column, 1)

        self.hide()

    def show_success(self, folder):
        self.set_kind("success")
        self.icon.setPixmap(theme.icon_pixmap("check", theme.ACCENT, size=18))
        self.title.setText("Pobieranie zakończone")
        self.body.setText(
            "Plik zapisano w folderze: "
            f'<span style="font-family:\'{theme.FONT_MONO}\'; color:{theme.TEXT}">{escape(folder)}</span>'
        )
        self.body.show()
        self.details.hide()
        self.show()

    def show_error(self, title, details=""):
        self.set_kind("error")
        self.icon.setPixmap(theme.icon_pixmap("alert", theme.ERROR, size=18))
        self.title.setText(title)
        self.body.hide()
        self.details.setText(details)
        self.details.setVisible(bool(details))
        self.show()

    def set_kind(self, kind):
        self.setProperty("kind", kind)
        self.icon.setProperty("kind", kind)
        theme.repolish(self)
        theme.repolish(self.icon)


class ProgressPanel(QFrame):
    """Download progress: what is being downloaded, percent, bar and target folder."""

    def __init__(self):
        super().__init__()

        self.setObjectName("Panel")
        self.setProperty("active", "true")

        caption = QLabel("POBIERANIE")
        caption.setObjectName("FieldLabel")
        caption.setFont(theme.field_label_font())

        self.title = QLabel()
        self.title.setObjectName("ProgressTitle")

        self.details = QLabel()
        self.details.setObjectName("Mono")

        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        title_row.addWidget(self.title)
        title_row.addWidget(self.details)
        title_row.addStretch()

        left = QVBoxLayout()
        left.setSpacing(4)
        left.addWidget(caption)
        left.addLayout(title_row)

        self.percent = QLabel("0%")
        self.percent.setObjectName("Percent")

        top_row = QHBoxLayout()
        top_row.setSpacing(16)
        top_row.addLayout(left, 1)
        top_row.addWidget(self.percent, 0, Qt.AlignBottom)

        # Checked = paused; MainWindow connects toggled to the worker
        self.pause_button = QPushButton("Wstrzymaj")
        self.pause_button.setObjectName("Secondary")
        self.pause_button.setCursor(Qt.PointingHandCursor)
        self.pause_button.setCheckable(True)
        self.pause_button.toggled.connect(
            lambda paused: self.pause_button.setText("Wznów" if paused else "Wstrzymaj")
        )
        top_row.addWidget(self.pause_button, 0, Qt.AlignBottom)

        # MainWindow connects clicked to the worker
        self.cancel_button = QPushButton("Przerwij")
        self.cancel_button.setObjectName("Secondary")
        self.cancel_button.setCursor(Qt.PointingHandCursor)
        top_row.addWidget(self.cancel_button, 0, Qt.AlignBottom)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)

        self.folder = QLabel()
        self.folder.setObjectName("MonoFaint")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)
        layout.addLayout(top_row)
        layout.addWidget(self.bar)
        layout.addWidget(self.folder)

        self.hide()

    def start(self, title, details, folder):
        self.title.setText(title)
        self.details.setText(details)
        self.folder.setText(f"Zapis do: {folder}")
        self.set_progress(0)
        self.pause_button.setChecked(False)
        self.set_buttons_enabled(True)
        self.show()

    def set_buttons_enabled(self, enabled):
        self.pause_button.setEnabled(enabled)
        self.cancel_button.setEnabled(enabled)

    def set_progress(self, value):
        value = max(0, min(100, int(value)))

        self.bar.setValue(value)
        self.percent.setText(f"{value}%")
