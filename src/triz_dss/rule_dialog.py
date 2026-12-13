"""Форма управления правилами для поддерживаемых серверных фактов."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QInputDialog,
    QLabel,
    QLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)
from sqlalchemy import Engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from triz_dss.infrastructure.models import Domain, ProductionRule
from triz_dss.infrastructure.rule_editor import FACTS, create_rule, delete_rule, set_rule_enabled
from triz_dss.style import STYLE


class RuleDialog(QDialog):
    def __init__(self, engine: Engine) -> None:
        super().__init__()
        self.engine = engine
        self.setStyleSheet(STYLE)
        self.setWindowTitle("Правила")
        self.resize(720, 560)
        self.selector = QComboBox()
        self.fact = QComboBox()
        self.value = QComboBox()
        self.domain = QComboBox()
        self.object_name = QLineEdit("сервер")
        self.question = QLineEdit()
        self.question.setPlaceholderText("Укажите вопрос и единицы измерения, если нужны")
        self.enabled = QCheckBox("Правило включено")
        self.source = QLabel()
        self.source.setWordWrap(True)
        for key, label in FACTS.items():
            self.fact.addItem(label, key)
        self.value.addItem("Да", True)
        self.value.addItem("Нет", False)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        form.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        form.addRow("Существующее правило", self.selector)
        form.addRow(self.enabled)
        form.addRow("Происхождение", self.source)
        form.addRow("Область нового правила", self.domain)
        form.addRow("Объект нового правила", self.object_name)
        form.addRow("Факт для нового правила", self.fact)
        form.addRow("Вопрос для собственного условия", self.question)
        form.addRow("Требуемое значение", self.value)
        self.kind = QComboBox()
        for code, name in (("boolean", "Да / нет"), ("text", "Свободный текст"),
                           ("number", "Число"), ("single", "Один вариант"), ("multiple", "Несколько вариантов")):
            self.kind.addItem(name, code)
        self.options = QLineEdit()
        self.options.setPlaceholderText("Например, Память; Диск; Время")
        self.expected = QLineEdit()
        self.comparison = QComboBox()
        for code, symbol in (("gte", "≥"), ("gt", ">"), ("equals", "="), ("lte", "≤"), ("lt", "<")):
            self.comparison.addItem(symbol, code)
        form.addRow("Тип ответа", self.kind)
        form.addRow("Варианты через точку с запятой", self.options)
        form.addRow("Сравнение с порогом", self.comparison)
        form.addRow("Условие срабатывания", self.expected)

        def refresh_fields() -> None:
            custom = self.fact.currentData() == "custom_condition"
            kind = self.kind.currentData() if custom else "boolean"
            form.setRowVisible(self.question, custom)
            form.setRowVisible(self.kind, custom)
            form.setRowVisible(self.value, kind == "boolean")
            form.setRowVisible(self.comparison, kind == "number")
            form.setRowVisible(self.options, kind in ("single", "multiple"))
            form.setRowVisible(self.expected, kind != "boolean")
            self.expected.setPlaceholderText({"text": "Искомый фрагмент с учётом регистра",
                                              "number": "Числовой порог"}.get(kind, "Один из вариантов"))

        self.fact.currentIndexChanged.connect(refresh_fields)
        self.kind.currentIndexChanged.connect(refresh_fields)
        refresh_fields()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)
        hint = QLabel("Для нового правила укажите область, объект и условие.")
        hint.setWordWrap(True)
        hint.setMaximumHeight(40)
        layout.addWidget(hint)
        layout.addLayout(form)
        for label, slot in (("Создать правило", self.add_rule), ("Сохранить состояние", self.save),
                            ("Удалить правило", self.remove_rule)):
            button = QPushButton(label)
            button.clicked.connect(slot)
            layout.addWidget(button)
        with Session(self.engine) as session:
            for item in session.scalars(select(Domain).where(Domain.enabled.is_(True)).order_by(Domain.name)):
                self.domain.addItem(item.name, item.name)
            default_index = self.domain.findData("информационные технологии")
            if default_index >= 0:
                self.domain.setCurrentIndex(default_index)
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
                create_rule(session, rule_id, self.fact.currentData(), self.value.currentData(),
                            domain=self.domain.currentData() or "", object_name=self.object_name.text(),
                            question=self.question.text(), options=self.options.text(),
                            kind=self.kind.currentData() if self.fact.currentData() == "custom_condition" else "boolean",
                            expected=self.expected.text(), comparison=self.comparison.currentData())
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
