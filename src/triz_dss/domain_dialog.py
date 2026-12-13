"""Редактор словарных признаков предметных областей."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from triz_dss.infrastructure.domain_repository import (
    create_domain,
    delete_domain,
    list_domains,
    update_domain,
)
from triz_dss.infrastructure.models import Domain
from triz_dss.style import STYLE


class DomainDialog(QDialog):
    def __init__(self, engine: Engine) -> None:
        super().__init__()
        self.engine = engine
        self.setStyleSheet(STYLE)
        self.setWindowTitle("Предметные области")
        self.resize(680, 460)
        self.selector = QComboBox()
        self.keywords = QTextEdit()
        self.enabled = QCheckBox("Область включена")
        self.source = QLabel()
        self.source.setWordWrap(True)
        self.keywords.setMinimumHeight(120)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        form.addRow("Область", self.selector)
        form.addRow("Ключевые слова в начальной форме, через запятую", self.keywords)
        form.addRow("Происхождение", self.source)
        form.addRow(self.enabled)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)
        layout.addLayout(form)
        for label, slot in (("Сохранить", self.save), ("Добавить область", self.add_domain),
                            ("Удалить область", self.remove_domain)):
            button = QPushButton(label)
            button.clicked.connect(slot)
            layout.addWidget(button)
        with Session(engine) as session:
            for item in list_domains(session):
                self.selector.addItem(item.name, item.id)
        self.selector.currentIndexChanged.connect(self.load_selected)
        self.load_selected()

    def load_selected(self) -> None:
        domain_id = self.selector.currentData()
        if domain_id is None:
            return
        with Session(self.engine) as session:
            item = session.get(Domain, domain_id)
            if item is not None:
                self.keywords.setPlainText(", ".join(sorted(keyword.term for keyword in item.keywords)))
                self.enabled.setChecked(item.enabled)
                self.source.setText(item.provenance)

    def save(self) -> None:
        domain_id = self.selector.currentData()
        if domain_id is None:
            return
        try:
            with Session(self.engine) as session:
                update_domain(session, domain_id, self.keywords.toPlainText(), self.enabled.isChecked())
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка сохранения", str(exc))

    def add_domain(self) -> None:
        name, accepted = QInputDialog.getText(self, "Новая область", "Название области:")
        if not accepted:
            return
        try:
            with Session(self.engine) as session:
                item = create_domain(session, name, self.keywords.toPlainText())
                domain_id, label = item.id, item.name
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка создания", str(exc))
            return
        self.selector.addItem(label, domain_id)
        self.selector.setCurrentIndex(self.selector.count() - 1)

    def remove_domain(self) -> None:
        domain_id = self.selector.currentData()
        if domain_id is None:
            return
        answer = QMessageBox.question(self, "Удаление", "Удалить выбранную область?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            with Session(self.engine) as session:
                delete_domain(session, domain_id)
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка удаления", str(exc))
            return
        self.selector.removeItem(self.selector.currentIndex())
