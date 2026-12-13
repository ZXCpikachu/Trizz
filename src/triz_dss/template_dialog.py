"""Окно редактирования существующих шаблонов базы знаний."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QInputDialog,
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

from triz_dss.engine.synthesis import FIELDS, validate_text
from triz_dss.evaluation_dialog import EvaluationDialog
from triz_dss.infrastructure.models import SolutionTemplate
from triz_dss.infrastructure.template_editor import (
    create_template,
    delete_template,
    list_templates,
    update_template,
)
from triz_dss.style import STYLE


class TemplateDialog(QDialog):
    def __init__(self, engine: Engine) -> None:
        super().__init__()
        self.engine = engine
        self.setStyleSheet(STYLE)
        self.setWindowTitle("Шаблоны решений")
        self.resize(760, 700)
        self.selector = QComboBox()
        self.title_field = QLineEdit()
        self.text_field = QTextEdit()
        self.risks_field = QTextEdit()
        self.enabled_field = QCheckBox("Включён")
        self.source = QLabel()
        self.principle_field = QComboBox()
        self.rule_field = QComboBox()
        self.source.setWordWrap(True)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        form.addRow("Шаблон", self.selector)
        form.addRow("Название", self.title_field)
        form.addRow("Приём", self.principle_field)
        form.addRow("Правило", self.rule_field)
        form.addRow("Рекомендация", self.text_field)
        form.addRow("Риски", self.risks_field)
        form.addRow("Происхождение", self.source)
        form.addRow(self.enabled_field)
        self.text_field.setMinimumHeight(110)
        self.risks_field.setMinimumHeight(90)
        save = QPushButton("Сохранить")
        save.clicked.connect(self.save)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)
        layout.addLayout(form)
        expert = QPushButton("Экспертные оценки и обоснование выбранного шаблона")
        expert.clicked.connect(self.edit_evaluation)
        layout.addWidget(expert)
        generation = QPushButton("Параметры, запреты и совместимость выбранного шаблона")
        generation.clicked.connect(self.edit_generation)
        layout.addWidget(generation)
        self.text_field.setToolTip("Переменные: " + ", ".join("{" + k + "}" for k in FIELDS)
                                   + "\nНеобязательный блок: [[resource|Используйте {resource}.]]")
        layout.addWidget(save)
        add = QPushButton("Создать по введённым данным")
        add.clicked.connect(self.create_template)
        remove = QPushButton("Удалить шаблон")
        remove.clicked.connect(self.delete)
        layout.addWidget(add)
        layout.addWidget(remove)
        from sqlalchemy import select

        from triz_dss.infrastructure.models import Principle, ProductionRule

        with Session(self.engine) as session:
            for principle in session.scalars(select(Principle).order_by(Principle.id)):
                self.principle_field.addItem(f"{principle.id}. {principle.name}", principle.id)
            for rule in session.scalars(select(ProductionRule).order_by(ProductionRule.id)):
                self.rule_field.addItem(rule.id, rule.id)
            for template in list_templates(session):
                self.selector.addItem(f"{template.id}: {template.title}", template.id)
        self.selector.currentIndexChanged.connect(self.load_selected)
        self.load_selected()

    def edit_generation(self) -> None:
        key = self.selector.currentData()
        if not key:
            return
        with Session(self.engine) as db:
            item = db.get(SolutionTemplate, key)
            if item is None:
                return
            values = item.evaluation or {}
            config = values.get("generation", {})
            dialog = QDialog(self)
            dialog.setWindowTitle(f"Формирование решения · {key}")
            form = QFormLayout(dialog)
            domain = QLineEdit(config.get("domain", ""))
            domain.setPlaceholderText("Любая область в пределах правила")
            form.addRow("Ограничить область", domain)
            mandatory = {}
            for name, label in FIELDS.items():
                box = QCheckBox(label + "  {" + name + "}")
                box.setChecked(name in config.get("required", []))
                mandatory[name] = box
                form.addRow("Обязательно", box)
            blocker = QComboBox()
            blocker.addItem("Нет запрета", "")
            for i in range(self.rule_field.count()):
                rid = self.rule_field.itemData(i)
                if rid != item.rule_id:
                    blocker.addItem(rid, rid)
            selected = config.get("blocked_by", "")
            if blocker.findData(selected) < 0:
                blocker.addItem("Недоступно · " + selected, selected)
            blocker.setCurrentIndex(blocker.findData(selected))
            form.addRow("Запрет при срабатывании правила", blocker)
            from triz_dss.infrastructure.expert_knowledge import load_expert_knowledge

            _, active = load_expert_knowledge(db)
            current = next((t for t in active if t.id == key), None)
            defaults = current.partners if current else ()
            group = QLineEdit(config.get("action_group", current.action_group if current else ""))
            group.setPlaceholderText("Одинаковый код для равнозначных действий")
            form.addRow("Группа дубликатов", group)
            partners = QLineEdit(", ".join(config.get("partners", defaults)))
            partners.setPlaceholderText("Идентификаторы через запятую")
            form.addRow("Совместимые шаблоны", partners)
            hint = QLabel("Для совместного испытания укажите связь в обоих шаблонах. "
                          "Условный текст можно добавить в рекомендацию, например "
                          "[[resource|Используйте {resource}.]]")
            hint.setWordWrap(True)
            form.addRow(hint)
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
            buttons.accepted.connect(dialog.accept)
            buttons.rejected.connect(dialog.reject)
            form.addRow(buttons)
            while dialog.exec():
                ids = sorted({v.strip() for v in partners.text().split(",") if v.strip()})
                if key in ids or any(self.selector.findData(v) < 0 for v in ids):
                    QMessageBox.warning(self, "Проверка", "Укажите только существующие другие шаблоны.")
                    continue
                item.evaluation = {**values, "generation": {
                    "domain": domain.text().strip(), "blocked_by": blocker.currentData(),
                    "action_group": group.text().strip(),
                    "required": [k for k, box in mandatory.items() if box.isChecked()], "partners": ids}}
                try:
                    db.commit()
                except SQLAlchemyError as exc:
                    QMessageBox.warning(self, "Ошибка сохранения", str(exc))
                break

    def edit_evaluation(self) -> None:
        key = self.selector.currentData()
        if key is None:
            return
        try:
            with Session(self.engine) as db:
                item = db.get(SolutionTemplate, key)
                if item is None:
                    return
                values = item.evaluation or {}
                dialog = EvaluationDialog(self, item.title, values.get("scores", {}),
                                          details=values.get("details", {}))
                if dialog.exec():
                    details = {k: v.text().strip() for k, v in dialog.texts.items() if v.text().strip()}
                    validate_text(*details.values())
                    item.evaluation = {**values, "scores": dialog.scores(), "details": details}
                    db.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка сохранения", str(exc))

    def load_selected(self) -> None:
        template_id = self.selector.currentData()
        if template_id is None:
            return

        with Session(self.engine) as session:
            item = session.get(SolutionTemplate, template_id)
            if item is None:
                return
            self.title_field.setText(item.title)
            self.text_field.setPlainText(item.recommendation)
            self.risks_field.setPlainText(item.risks)
            self.enabled_field.setChecked(item.enabled)
            self.source.setText(item.provenance)
            self.principle_field.setCurrentIndex(self.principle_field.findData(item.principle_id))
            self.rule_field.setCurrentIndex(self.rule_field.findData(item.rule_id))

    def save(self) -> None:
        template_id = self.selector.currentData()
        if template_id is None:
            return
        try:
            with Session(self.engine) as session:
                update_template(session, template_id, self.title_field.text(), self.text_field.toPlainText(),
                                self.risks_field.toPlainText(), self.enabled_field.isChecked(),
                                self.principle_field.currentData(), self.rule_field.currentData())
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка сохранения", str(exc))
            return
        self.selector.setItemText(self.selector.currentIndex(), f"{template_id}: {self.title_field.text().strip()}")

    def create_template(self) -> None:
        template_id, accepted = QInputDialog.getText(self, "Новый шаблон", "Уникальный идентификатор:")
        if not accepted:
            return
        try:
            with Session(self.engine) as session:
                create_template(session, template_id, self.title_field.text(), self.principle_field.currentData(),
                                self.rule_field.currentData(), self.text_field.toPlainText(),
                                self.risks_field.toPlainText())
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка создания", str(exc))
            return
        template_id = template_id.strip()
        self.selector.addItem(f"{template_id}: {self.title_field.text().strip()}", template_id)
        self.selector.setCurrentIndex(self.selector.count() - 1)

    def delete(self) -> None:
        template_id = self.selector.currentData()
        if template_id is None:
            return
        answer = QMessageBox.question(self, "Удаление", f"Удалить шаблон {template_id}?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            with Session(self.engine) as session:
                delete_template(session, template_id)
                session.commit()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка удаления", str(exc))
            return
        self.selector.removeItem(self.selector.currentIndex())
