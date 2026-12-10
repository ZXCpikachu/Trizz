"""Форма управления правилами для поддерживаемых серверных фактов."""

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)
from sqlalchemy import Engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from triz_dss.infrastructure.models import ProductionRule
from triz_dss.infrastructure.rule_editor import FACTS, create_rule, delete_rule, set_rule_enabled


class RuleDialog(QDialog):
    def __init__(self, engine: Engine) -> None:
        super().__init__()
        self.engine = engine
        self.setWindowTitle("Правила сервера")
        self.resize(600, 300)
        self.selector = QComboBox()
        self.fact = QComboBox()
        self.value = QComboBox()
        self.enabled = QCheckBox("Правило включено")
        self.source = QLabel()
        self.source.setWordWrap(True)
        for key, label in FACTS.items():
            self.fact.addItem(label, key)
        self.value.addItem("Да", True)
        self.value.addItem("Нет", False)
        form = QFormLayout()
        form.addRow("Существующее правило", self.selector)
        form.addRow(self.enabled)
        form.addRow("Происхождение", self.source)
        form.addRow("Факт для нового правила", self.fact)
        form.addRow("Требуемое значение", self.value)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Новые правила применяются только к задачам об ИТ-сервере."))
        layout.addLayout(form)
        for label, slot in (("Создать правило", self.add_rule), ("Сохранить состояние", self.save),
                            ("Удалить правило", self.remove_rule)):
            button = QPushButton(label)
            button.clicked.connect(slot)
            layout.addWidget(button)
        with Session(self.engine) as session:
            for rule in session.scalars(select(ProductionRule).order_by(ProductionRule.id)):
                self.selector.addItem(rule.id, rule.id)
        self.selector.currentIndexChanged.connect(self.load_selected)
        self.load_selected()

    def load_selected(self) -> None:
        rule_id = self.selector.currentData()
        if rule_id is None:
            return
        with Session(self.engine) as session:
            rule = session.get(ProductionRule, rule_id)
            if rule is not None:
                self.enabled.setChecked(rule.enabled)
                self.source.setText(rule.provenance)

    def add_rule(self) -> None:
        rule_id, accepted = QInputDialog.getText(self, "Новое правило", "Уникальный идентификатор:")
        if not accepted:
            return
        try:
            with Session(self.engine) as session:
                create_rule(session, rule_id, self.fact.currentData(), self.value.currentData())
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка создания", str(exc))
            return
        rule_id = rule_id.strip()
        self.selector.addItem(rule_id, rule_id)
        self.selector.setCurrentIndex(self.selector.count() - 1)

    def save(self) -> None:
        rule_id = self.selector.currentData()
        if rule_id is None:
            return
        try:
            with Session(self.engine) as session:
                set_rule_enabled(session, rule_id, self.enabled.isChecked())
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка сохранения", str(exc))

    def remove_rule(self) -> None:
        rule_id = self.selector.currentData()
        if rule_id is None:
            return
        if QMessageBox.question(self, "Удаление", f"Удалить правило {rule_id}?") != QMessageBox.StandardButton.Yes:
            return
        try:
            with Session(self.engine) as session:
                delete_rule(session, rule_id)
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка удаления", str(exc))
            return
        self.selector.removeItem(self.selector.currentIndex())
