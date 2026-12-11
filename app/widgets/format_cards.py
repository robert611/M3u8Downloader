from PySide6.QtCore import (
    Qt,
    QSize,
    Signal,
)

from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

import theme

from format_info import FormatInfo


class FormatCard(QFrame):
    """One quality card: label, resolution, content pill, size, ID and the download button."""

    download_requested = Signal(str)

    def __init__(self, format_info: FormatInfo, best=False):
        super().__init__()

        self.format_id = format_info.format_id
        self.label = format_info.label
        self.kind = format_info.kind

        self.setObjectName("FormatCard")
        self.setProperty("best", "true" if best else "false")
        self.setAttribute(Qt.WA_Hover)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        # Label (np.: "1080p")
        title_row = QHBoxLayout()
        title_row.setSpacing(8)

        label = QLabel(format_info.label)
        label.setObjectName("CardLabel")
        title_row.addWidget(label)
        title_row.addStretch()

        if best:
            tag = QLabel("NAJWYŻSZA")
            tag.setObjectName("BestTag")
            tag.setFixedHeight(22)
            tag.setAlignment(Qt.AlignCenter)
            tag.setToolTip("Najwyższa dostępna jakość obrazu")
            title_row.addWidget(tag)

        detail = QLabel(format_info.detail)
        detail.setObjectName("Mono")

        heading = QVBoxLayout()
        heading.setSpacing(2)
        heading.addLayout(title_row)
        heading.addWidget(detail)

        layout.addLayout(heading)

        # Content pill ("Tylko obraz" / "Obraz + dźwięk" / "Tylko dźwięk")
        pill_row = QHBoxLayout()
        pill_row.addWidget(make_pill(format_info.content, self.kind))
        pill_row.addStretch()

        layout.addLayout(pill_row)

        # Divider, then size and format ID
        divider = QFrame()
        divider.setObjectName("Divider")

        size = QLabel(format_info.size)
        size.setObjectName("CardSize")

        format_id = QLabel(self.format_id)
        format_id.setObjectName("MonoFaint")
        format_id.setTextInteractionFlags(Qt.TextSelectableByMouse)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(12)
        meta_row.addWidget(size)
        meta_row.addStretch()
        meta_row.addWidget(format_id)

        meta = QVBoxLayout()
        meta.setSpacing(14)
        meta.addWidget(divider)
        meta.addLayout(meta_row)

        layout.addLayout(meta)

        # Download button: the best quality gets the accent button
        self.button_icon = theme.icon(
            "download", theme.ON_ACCENT if best else theme.TEXT, size=16
        )

        self.button = QPushButton(" Pobierz")
        self.button.setObjectName("Primary" if best else "Secondary")
        self.button.setProperty("downloading", "false")
        self.button.setCursor(Qt.PointingHandCursor)
        self.button.setIcon(self.button_icon)
        self.button.setIconSize(QSize(16, 16))
        self.button.clicked.connect(
            lambda checked=False: self.download_requested.emit(self.format_id)
        )

        layout.addWidget(self.button)

    def set_downloading(self, downloading):
        self.button.setText(" W toku…" if downloading else " Pobierz")
        self.button.setEnabled(not downloading)
        self.button.setIcon(
            theme.icon("download", theme.ACCENT, size=16)
            if downloading else self.button_icon
        )
        self.button.setProperty("downloading", "true" if downloading else "false")
        theme.repolish(self.button)

    def set_dimmed(self, dimmed):
        if dimmed:
            effect = QGraphicsOpacityEffect(self)
            effect.setOpacity(0.45)
            self.setGraphicsEffect(effect)
        else:
            self.setGraphicsEffect(None)


class FormatGrid(QWidget):
    """Responsive grid of FormatCards: as many columns as fit (min. card width 260 px)."""

    MIN_CARD_WIDTH = 260
    SPACING = 16

    def __init__(self):
        super().__init__()

        self.cards = []
        self.columns = 0

        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(self.SPACING)

    def set_cards(self, cards):
        self.clear()
        self.cards = cards

        for card in cards:
            card.setParent(self)

        self.columns = 0
        self.relayout()

    def clear(self):
        for card in self.cards:
            self.grid.removeWidget(card)
            card.deleteLater()

        self.cards = []

    def card(self, format_id):
        return next((card for card in self.cards if card.format_id == format_id), None)

    def set_locked(self, locked, active_format_id=None):
        for card in self.cards:
            active = card.format_id == active_format_id

            # The card being downloaded stays bright, the rest are dimmed and blocked
            card.setEnabled(not locked or active)
            card.set_downloading(locked and active)
            card.set_dimmed(locked and not active)

    def column_count(self):
        width = self.width() or self.MIN_CARD_WIDTH

        return max(1, (width + self.SPACING) // (self.MIN_CARD_WIDTH + self.SPACING))

    def relayout(self):
        columns = self.column_count()

        if columns == self.columns:
            return

        for card in self.cards:
            self.grid.removeWidget(card)

        for column in range(max(columns, self.columns)):
            self.grid.setColumnStretch(column, 1 if column < columns else 0)

        for index, card in enumerate(self.cards):
            self.grid.addWidget(card, index // columns, index % columns)
            card.show()

        self.columns = columns

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.relayout()


def make_pill(text, kind):
    dot = theme.PILL_DOT_COLORS.get(kind, theme.PILL_DOT_COLORS["unknown"])

    pill = QLabel(f'<span style="color:{dot}">●</span>&nbsp;&nbsp;{text}')
    pill.setObjectName("Pill")
    pill.setProperty("kind", kind)
    pill.setTextFormat(Qt.RichText)

    return pill
