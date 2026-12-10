"""Окно редактирования существующих шаблонов базы знаний."""

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from triz_dss.infrastructure.template_editor import list_templates, update_template


class TemplateDialog(QDialog):
    def __init__(self, engine: Engine) -> None:
        super().__init__()
        self.engine = engine
        self.setWindowTitle("Шаблоны решений")
        self.resize(650, 520)
        self.selector = QComboBox()
        self.title_field = QLineEdit()
        self.text_field = QTextEdit()
        self.risks_field = QTextEdit()
        self.enabled_field = QCheckBox("Включён")
        self.source = QLabel()
        self.source.setWordWrap(True)
        form = QFormLayout()
        form.addRow("Шаблон", self.selector)
        form.addRow("Название", self.title_field)
        form.addRow("Рекомендация", self.text_field)
        form.addRow("Риски", self.risks_field)
        form.addRow("Происхождение", self.source)
        form.addRow(self.enabled_field)
        save = QPushButton("Сохранить")
        save.clicked.connect(self.save)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(save)
        with Session(self.engine) as session:
            for item in list_templates(session):
                self.selector.addItem(f"{item.id}: {item.title}", item.id)
        self.selector.currentIndexChanged.connect(self.load_selected)
        self.load_selected()

    def load_selected(self) -> None:
        template_id = self.selector.currentData()
        if template_id is None:
            return
        from triz_dss.infrastructure.models import SolutionTemplate

        with Session(self.engine) as session:
            item = session.get(SolutionTemplate, template_id)
            if item is None:
                return
            self.title_field.setText(item.title)
            self.text_field.setPlainText(item.recommendation)
            self.risks_field.setPlainText(item.risks)
            self.enabled_field.setChecked(item.enabled)
            self.source.setText(item.provenance)

    def save(self) -> None:
        template_id = self.selector.currentData()
        if template_id is None:
            return
        try:
            with Session(self.engine) as session:
                update_template(session, template_id, self.title_field.text(), self.text_field.toPlainText(),
                                self.risks_field.toPlainText(), self.enabled_field.isChecked())
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка сохранения", str(exc))
            return
        self.selector.setItemText(self.selector.currentIndex(), f"{template_id}: {self.title_field.text().strip()}")
