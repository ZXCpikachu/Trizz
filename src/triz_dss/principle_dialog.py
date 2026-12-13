"""Просмотр классических приёмов и пользовательских описаний."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)
from sqlalchemy import Engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from triz_dss.infrastructure.models import KnowledgeSource, Principle, PrincipleReference
from triz_dss.style import STYLE


class PrincipleDialog(QDialog):
    def __init__(self, engine: Engine) -> None:
        super().__init__()
        self.engine = engine
        self.setStyleSheet(STYLE)
        self.setWindowTitle("Изобретательские приёмы")
        self.resize(700, 520)
        self.selector = QComboBox()
        self.reference = QLabel()
        self.reference.setWordWrap(True)
        self.source = QLabel()
        self.source.setWordWrap(True)
        self.description = QTextEdit()
        self.description.setMinimumHeight(160)
        self.enabled = QCheckBox("Включён")
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        form.addRow("Приём", self.selector)
        form.addRow("Справочное описание", self.reference)
        form.addRow("Источник", self.source)
        form.addRow("Ваше описание", self.description)
        form.addRow(self.enabled)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)
        layout.addLayout(form)
        save = QPushButton("Сохранить")
        save.clicked.connect(self.save)
        layout.addWidget(save)
        with Session(engine) as session:
            for item in session.scalars(select(Principle).order_by(Principle.id)):
                self.selector.addItem(f"{item.id}. {item.name}", item.id)
        self.selector.currentIndexChanged.connect(self.load_selected)
        self.load_selected()

    def load_selected(self) -> None:
        number = self.selector.currentData()
        if number is None:
            return
        with Session(self.engine) as session:
            item = session.get(Principle, number)
            reference = session.get(PrincipleReference, number)
            if item is None:
                return
            self.description.setPlainText(item.description)
            self.enabled.setChecked(item.enabled)
            self.reference.setText(reference.description if reference else "Описание отсутствует")
            source = session.get(KnowledgeSource, reference.source_id) if reference else None
            self.source.setText(source.reference if source else "Источник отсутствует")

    def save(self) -> None:
        number = self.selector.currentData()
        if number is None:
            return
        try:
            with Session(self.engine) as session:
                item = session.get(Principle, number)
                if item is None:
                    raise ValueError("Приём не найден.")
                item.description = self.description.toPlainText().strip()
                item.enabled = self.enabled.isChecked()
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка сохранения", str(exc))
