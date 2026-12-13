"""Редактор безопасных языковых конструкций с заполнителями {X} и {Y}."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from triz_dss.engine.constructions import KINDS
from triz_dss.infrastructure.construction_repository import (
    create_construction,
    delete_construction,
    list_constructions,
    update_construction,
)
from triz_dss.infrastructure.models import LanguageConstruction
from triz_dss.style import STYLE


class ConstructionDialog(QDialog):
    def __init__(self, engine: Engine) -> None:
        super().__init__()
        self.engine = engine
        self.setStyleSheet(STYLE)
        self.setWindowTitle("Языковые конструкции")
        self.resize(720, 440)
        self.selector = QComboBox()
        self.template = QLineEdit()
        self.template.setPlaceholderText("например: снизить {X} при сохранении {Y}")
        self.kind = QComboBox()
        for name in KINDS:
            self.kind.addItem(name, name)
        self.enabled = QCheckBox("Конструкция включена")
        self.source = QLabel()
        self.source.setWordWrap(True)
        hint = QLabel(
            "Используйте ровно один {X} и один {Y}. Это не regex: шаблон "
            "сравнивается как текст, а заполнители ограничены одной фразой."
        )
        hint.setWordWrap(True)
        hint.setObjectName("hint")
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        form.addRow("Конструкция", self.selector)
        form.addRow("Шаблон", self.template)
        form.addRow("Тип", self.kind)
        form.addRow("Происхождение", self.source)
        form.addRow(self.enabled)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)
        layout.addWidget(hint)
        layout.addLayout(form)
        for label, slot in (("Сохранить", self.save),
                            ("Добавить конструкцию", self.add),
                            ("Удалить конструкцию", self.remove)):
            button = QPushButton(label)
            button.clicked.connect(slot)
            layout.addWidget(button)
        self.selector.currentIndexChanged.connect(self.load_selected)
        self._refresh()
        self.load_selected()

    def _refresh(self, select_id: int | None = None) -> None:
        with Session(self.engine) as session:
            items = list_constructions(session)
        current = select_id if select_id is not None else self.selector.currentData()
        self.selector.blockSignals(True)
        self.selector.clear()
        for item in items:
            self.selector.addItem(f"{item.template} · {item.kind}", item.id)
        self.selector.blockSignals(False)
        if current is not None:
            self.selector.setCurrentIndex(max(self.selector.findData(current), 0))
        if self.selector.count() == 0:
            self.template.clear()
            self.source.clear()
            self.enabled.setChecked(True)
        self.load_selected()

    def load_selected(self) -> None:
        item_id = self.selector.currentData()
        if item_id is None:
            return
        with Session(self.engine) as session:
            item = session.get(LanguageConstruction, item_id)
            if item is None:
                return
            self.template.setText(item.template)
            self.kind.setCurrentIndex(max(self.kind.findData(item.kind), 0))
            self.enabled.setChecked(item.enabled)
            self.source.setText(item.provenance)

    def save(self) -> None:
        item_id = self.selector.currentData()
        if item_id is None:
            return
        try:
            with Session(self.engine) as session:
                update_construction(session, item_id, self.template.text(),
                                    self.kind.currentData(), self.enabled.isChecked())
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка сохранения", str(exc))
            return
        self._refresh(item_id)

    def add(self) -> None:
        try:
            with Session(self.engine) as session:
                item = create_construction(session, self.template.text(),
                                           self.kind.currentData())
                item_id = item.id
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка создания", str(exc))
            return
        self._refresh(item_id)

    def remove(self) -> None:
        item_id = self.selector.currentData()
        if item_id is None:
            return
        answer = QMessageBox.question(self, "Удаление", "Удалить выбранную конструкцию?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            with Session(self.engine) as session:
                delete_construction(session, item_id)
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка удаления", str(exc))
            return
        self._refresh()
