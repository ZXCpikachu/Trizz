"""Явные оценки пользователя и эксперта без начальных догадок."""

from math import isfinite

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from triz_dss.engine.assessment import QUESTIONS
from triz_dss.engine.constraints import Requirement
from triz_dss.style import STYLE

DETAIL_FIELDS = {
    "benefit": "Ожидаемое преимущество", "limitations": "Недостатки и ограничения",
    "resources": "Необходимые ресурсы", "steps": "План реализации",
    "rationale": "Обоснование", "success": "Проверка результата",
}


class EvaluationDialog(QDialog):
    def __init__(self, parent: QWidget, title: str, scores: dict[str, float], *,
                 requirements: tuple[Requirement, ...] = (),
                 confirmations: dict[str, bool] | None = None,
                 prompts: dict[str, str] | None = None,
                 effect: tuple[float, float, float] | None = None,
                 details: dict[str, str] | None = None) -> None:
        super().__init__(parent)
        self.setStyleSheet(STYLE)
        self.setWindowTitle("Оценка решения" if details is None else "Данные эксперта")
        self.resize(760, 800)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        heading = QLabel()
        heading.setTextFormat(Qt.TextFormat.PlainText)
        heading.setText(title)
        heading.setWordWrap(True)
        layout.addWidget(heading)
        note = QLabel(
            "Шкала от 0 до 100. Для затрат, сложности и риска 100 означает максимум нагрузки. "
            "Для остальных критериев 100 — лучший результат. Пустая оценка сохраняет автоматический расчёт. "
            "Подтверждения из сценария меняются на основной форме."
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        area = QScrollArea()
        area.setWidgetResizable(True)
        page = QWidget()
        form = QFormLayout(page)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        form.setVerticalSpacing(8)
        area.setWidget(page)
        layout.addWidget(area)
        self.checks: dict[str, QComboBox] = {}
        if details is None:
            for req in requirements:
                if not req.id.startswith("text_"):
                    continue
                fact = req.condition["fact"]
                box = QComboBox()
                box.addItem("Не проверено", None)
                box.addItem("Соблюдено", True)
                box.addItem("Нарушено", False)
                if confirmations and fact in confirmations:
                    box.setCurrentIndex(1 if confirmations[fact] else 2)
                self.checks[fact] = box
                label = QLabel()
                label.setTextFormat(Qt.TextFormat.PlainText)
                label.setWordWrap(True)
                kind = "Обязательное" if req.mandatory else "Желательное"
                label.setText(f"{kind} условие «{req.description}» соблюдено?")
                label.setFixedWidth(310)
                label.setMinimumHeight(label.heightForWidth(310))
                form.addRow(label, box)
        self.fields: dict[str, QDoubleSpinBox] = {}
        for key, question in QUESTIONS.items():
            field = QDoubleSpinBox()
            field.setRange(-1, 100)
            field.setDecimals(2)
            field.setSpecialValueText("Не задано")
            field.setValue(scores[key] * 100 if key in scores else -1)
            self.fields[key] = field
            prompt = (prompts or {}).get(key)
            if prompt and key not in scores and not (key == "effectiveness" and effect):
                hint = QLabel()
                hint.setTextFormat(Qt.TextFormat.PlainText)
                hint.setText(prompt)
                hint.setWordWrap(True)
                form.addRow(hint)
            form.addRow(question, field)
        self.texts: dict[str, QLineEdit] = {}
        self.measures: list[QLineEdit] = []
        self.effect: tuple[float, float, float] | None = None
        self.use_effect = QCheckBox("Эффективность по измерениям в одинаковых единицах")
        if details is None:
            form.addRow(self.use_effect)
            for i, caption in enumerate(("До изменения", "Целевое значение", "После изменения")):
                edit = QLineEdit("" if effect is None else str(effect[i]))
                self.measures.append(edit)
                form.addRow(caption, edit)
                self.use_effect.toggled.connect(edit.setEnabled)
                edit.setEnabled(effect is not None)
            self.use_effect.toggled.connect(self.fields["effectiveness"].setDisabled)
            self.use_effect.setChecked(effect is not None)
        else:
            for key, label_text in DETAIL_FIELDS.items():
                edit = QLineEdit(details.get(key, ""))
                self.texts[key] = edit
                form.addRow(label_text, edit)
        buttons = QDialogButtonBox()
        buttons.addButton("Применить", QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton("Отмена", QDialogButtonBox.ButtonRole.RejectRole)
        buttons.addButton("Очистить", QDialogButtonBox.ButtonRole.ResetRole).clicked.connect(self.clear)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def clear(self) -> None:
        self.use_effect.setChecked(False)
        for field in self.fields.values():
            field.setValue(-1)
        for box in self.checks.values():
            box.setCurrentIndex(0)
        for edit in self.measures:
            edit.clear()
        for edit in self.texts.values():
            edit.clear()

    def accept(self) -> None:
        if self.use_effect.isChecked():
            try:
                start, target, actual = [float(e.text().strip().replace(",", ".")) for e in self.measures]
                if start == target or not all(isfinite(x) for x in (start, target, actual,
                                                                     target-start, actual-start)):
                    raise ValueError
                if not isfinite((actual-start)/(target-start)):
                    raise ValueError
            except ValueError:
                QMessageBox.warning(self, "Проверьте измерения",
                                    "Нужны три конечных числа. Цель должна отличаться от исходного значения.")
                return
            self.effect = start, target, actual
        super().accept()

    def scores(self) -> dict[str, float]:
        return {key: box.value()/100 for key, box in self.fields.items()
                if box.value() >= 0 and box.isEnabled()}
