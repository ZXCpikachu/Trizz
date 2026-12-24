"""Typed inputs for a single clarification, with explicit skipped states."""

import math
from enum import Enum
from typing import Any

from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import (
    QBoxLayout,
    QButtonGroup,
    QComboBox,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)


class Skip(Enum):
    NA = "Не применимо"


class BooleanAnswer(QWidget):
    """Независимый выбор для одного условия, включая явный пропуск."""

    currentIndexChanged = Signal(int)
    values = (None, True, False, Skip.NA)

    def __init__(self, previous: object = None) -> None:
        super().__init__()
        self.group = QButtonGroup(self)
        self.rows = QVBoxLayout(self)
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.rows.setSpacing(4)
        for position, (title, index) in enumerate((
            ("Да", 1), ("Нет", 2), ("Неизвестно", 0), (Skip.NA.value, 3)
        )):
            button = QRadioButton(title)
            button.setObjectName("answerRadio")
            self.group.addButton(button, index)
            if position % 2 == 0:
                pair = QHBoxLayout()
                pair.setSpacing(4)
                self.rows.addLayout(pair)
            pair.addWidget(button)
        self.rows.addStretch()
        self.group.idToggled.connect(self._selection_changed)
        self.setCurrentIndex(self.values.index(previous) if previous in self.values else 0)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        width = sum(button.sizeHint().width() for button in self.group.buttons()) + 24
        self.rows.setDirection(
            QBoxLayout.Direction.LeftToRight if event.size().width() >= width
            else QBoxLayout.Direction.TopToBottom
        )

    def _selection_changed(self, index: int, checked: bool) -> None:
        if checked:
            self.currentIndexChanged.emit(index)

    def setCurrentIndex(self, index: int) -> None:
        self.group.button(index).setChecked(True)

    def currentData(self) -> object:
        return self.values[self.group.checkedId()]


class TypedAnswer(QWidget):
    changed = Signal()

    def __init__(self, spec: dict[str, Any], previous: object = None) -> None:
        super().__init__()
        self.kind = spec["kind"]
        self.mode = QComboBox()
        self.mode.addItem("Неизвестно", None)
        self.mode.addItem(Skip.NA.value, Skip.NA)
        self.entry = QLineEdit()
        self.items = QListWidget()
        self.items.setMaximumHeight(110)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.mode)
        layout.addWidget(self.entry)
        layout.addWidget(self.items)
        self.entry.setVisible(self.kind in ("text", "number"))
        self.items.setVisible(self.kind == "multiple")
        if self.kind == "single":
            for choice in spec["options"]:
                self.mode.addItem(choice, choice)
        else:
            self.mode.addItem("Указать ответ", True)
        if previous is Skip.NA:
            self.mode.setCurrentIndex(1)
        elif previous is not None:
            self.mode.setCurrentIndex(self.mode.findData(previous) if self.kind == "single" else 2)
        if self.kind == "multiple":
            for choice in spec["options"]:
                item = QListWidgetItem(choice, self.items)
                selected = isinstance(previous, list) and choice in previous
                item.setCheckState(Qt.CheckState.Checked if selected else Qt.CheckState.Unchecked)
            self.items.itemChanged.connect(self._edited)
        elif self.kind in ("text", "number"):
            self.entry.setPlaceholderText("Введите число" if self.kind == "number" else "Введите ответ")
            if previous is not None and previous is not Skip.NA:
                self.entry.setText(str(previous))
            self.entry.textChanged.connect(self._edited)
        self.mode.currentIndexChanged.connect(self._mode_changed)
        self._mode_changed()

    def _mode_changed(self) -> None:
        if self.mode.currentIndex() < 2:
            with QSignalBlocker(self.entry), QSignalBlocker(self.items):
                self.entry.clear()
                for row in range(self.items.count()):
                    self.items.item(row).setCheckState(Qt.CheckState.Unchecked)
        enabled = self.mode.currentIndex() != 1
        self.entry.setEnabled(enabled)
        self.items.setEnabled(enabled)
        self.changed.emit()

    def _edited(self) -> None:
        self.mode.setCurrentIndex(2)
        self.changed.emit()

    def currentData(self) -> object:
        if self.mode.currentIndex() < 2 or self.kind == "single":
            return self.mode.currentData()
        if self.kind == "multiple":
            return [self.items.item(i).text() for i in range(self.items.count())
                    if self.items.item(i).checkState() == Qt.CheckState.Checked] or None
        text = self.entry.text().strip()
        if not text or self.kind == "text":
            return text or None
        try:
            number = float(text.replace(",", "."))
        except ValueError:
            raise ValueError("Введите число, например 12,5, или выберите «Неизвестно».") from None
        if not math.isfinite(number):
            raise ValueError("Укажите конечное число.")
        return number
