"""Карточка распознанного или подтверждённого факта задачи."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

_STATUS_TEXT = {
    "assumption": "предположение",
    "confirmed": "подтверждено",
    "unknown": "не указано",
}


class FactCard(QFrame):
    cleared = Signal()

    def __init__(self, label: str, editor: QWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("factCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.editor = editor
        self.editor.setAccessibleName(label)
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)
        title = QLabel(label)
        title.setObjectName("factLabel")
        header.addWidget(title)
        header.addStretch(1)
        self.status = QLabel()
        self.status.setObjectName("factStatus")
        header.addWidget(self.status)
        clear = QToolButton()
        clear.setText("×")
        clear.setObjectName("factClear")
        clear.setToolTip("Очистить факт и не подставлять его автоматически")
        clear.setFixedSize(24, 24)
        clear.clicked.connect(self.cleared)
        header.addWidget(clear)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(5)
        layout.addLayout(header)
        layout.addWidget(self.editor)
        self.set_status("unknown")

    def set_status(self, status: str) -> None:
        self.status.setText(_STATUS_TEXT.get(status, status))
        self.status.setProperty("state", status)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
