"""Окно редактирования существующих шаблонов базы знаний."""

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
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

from triz_dss.evaluation_dialog import EvaluationDialog
from triz_dss.infrastructure.models import SolutionTemplate
from triz_dss.infrastructure.template_editor import (
    create_template,
    delete_template,
    list_templates,
    update_template,
)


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
        self.principle_field = QComboBox()
        self.rule_field = QComboBox()
        self.source.setWordWrap(True)
        form = QFormLayout()
        form.addRow("Шаблон", self.selector)
        form.addRow("Название", self.title_field)
        form.addRow("Приём", self.principle_field)
        form.addRow("Правило", self.rule_field)
        form.addRow("Рекомендация", self.text_field)
        form.addRow("Риски", self.risks_field)
        form.addRow("Происхождение", self.source)
        form.addRow(self.enabled_field)
        save = QPushButton("Сохранить")
        save.clicked.connect(self.save)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        expert = QPushButton("Экспертные оценки и обоснование выбранного шаблона")
        expert.clicked.connect(self.edit_evaluation)
        layout.addWidget(expert)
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
                    item.evaluation = {"scores": dialog.scores(), "details": details}
                    db.commit()
        except SQLAlchemyError as exc:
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
