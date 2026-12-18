"""Явные оценки пользователя и эксперта без начальных догадок."""

from collections.abc import Mapping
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

from triz_dss.engine.assessment import ANSWER_OPTIONS, QUESTIONS
from triz_dss.engine.constraints import Requirement
from triz_dss.style import STYLE

DETAIL_FIELDS = {
    "benefit": "Ожидаемое преимущество", "limitations": "Недостатки и ограничения",
    "resources": "Необходимые ресурсы", "steps": "План реализации",
    "rationale": "Обоснование", "success": "Проверка результата",
}


class EvaluationDialog(QDialog):
    def __init__(self, parent: QWidget, title: str, scores: Mapping[str, float | str], *,
                 requirements: tuple[Requirement, ...] = (),
                 confirmations: dict[str, bool] | None = None,
                 prompts: dict[str, str] | None = None,
                 effect: tuple[float, float, float] | None = None,
                 details: dict[str, str] | None = None) -> None:
        super().__init__(parent)
        self.setStyleSheet(STYLE)
        self.setWindowTitle("Вопросы о решении" if details is None else "Данные эксперта")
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
            "Выберите подходящие ответы и нажмите «Применить». Программа сама пересчитает рейтинг. "
            "Если данных нет, оставьте «Не знаю». Тогда сохранится автоматическая оценка, если она есть."
            if details is None else
            "Шкала от 0 до 100. Для затрат, сложности и риска 100 означает максимум нагрузки. "
            "Для остальных критериев 100 — лучший результат."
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
        self.choices: dict[str, QComboBox] = {}
        prompts = prompts or {}
        order = ["risks", "resources", "feasibility", "complexity", "goal", "effectiveness"]
        keys = sorted(order, key=lambda k: k not in prompts) if details is None else list(QUESTIONS)
        for key in keys:
            question = QUESTIONS[key]
            field = QDoubleSpinBox()
            field.setRange(-1, 100)
            field.setDecimals(2)
            field.setSpecialValueText("Не задано")
            previous = scores.get(key)
            field.setValue(previous * 100 if isinstance(previous, (int, float)) else -1)
            self.fields[key] = field
            prompt = prompts.get(key)
            if prompt and key != "effectiveness":
                hint = QLabel()
                hint.setTextFormat(Qt.TextFormat.PlainText)
                hint.setText(prompt)
                hint.setWordWrap(True)
                form.addRow(hint)
            if details is not None:
                form.addRow(question, field)
                continue
            choice = QComboBox()
            choice.setAccessibleName(prompt if prompt and key != "effectiveness" else question)
            choice.addItem("Не знаю", None)
            for answer in ANSWER_OPTIONS[key]:
                choice.addItem(answer, answer)
            choice.addItem("Ввести балл вручную (0–100)", "manual")
            if previous is not None:
                choice.setCurrentIndex(choice.findData(previous if isinstance(previous, str) else "manual"))
            self.choices[key] = choice
            if prompt and key != "effectiveness":
                form.addRow(choice)
            else:
                form.addRow(question, choice)
            form.addRow(field)
            field.setVisible(choice.currentData() == "manual")
            choice.currentIndexChanged.connect(
                lambda _, box=choice, spin=field: spin.setVisible(box.currentData() == "manual")
            )
        self.texts: dict[str, QLineEdit] = {}
        self.measures: list[QLineEdit] = []
        self.effect: tuple[float, float, float] | None = None
        self.use_effect = QCheckBox("Эффективность по измерениям в одинаковых единицах")
        if details is None:
            form.addRow(self.use_effect)
            if "effectiveness" in prompts:
                hint = QLabel()
                hint.setTextFormat(Qt.TextFormat.PlainText)
                hint.setText(prompts["effectiveness"])
                hint.setWordWrap(True)
                form.addRow(hint)
                hint.hide()
                self.use_effect.toggled.connect(hint.setVisible)
            for i, caption in enumerate(("До изменения", "Целевое значение", "После изменения")):
                edit = QLineEdit("" if effect is None else str(effect[i]))
                self.measures.append(edit)
                form.addRow(caption, edit)
                form.setRowVisible(edit, False)
                self.use_effect.toggled.connect(
                    lambda checked, widget=edit: form.setRowVisible(widget, checked)
                )
            self.use_effect.toggled.connect(self.fields["effectiveness"].setDisabled)
            self.use_effect.toggled.connect(self.choices["effectiveness"].setDisabled)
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
        for box in (*self.checks.values(), *self.choices.values()):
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

    def answers(self) -> dict[str, float | str]:
        result: dict[str, float | str] = {}
        for key, box in self.choices.items():
            answer = box.currentData()
            if not box.isEnabled() or answer is None:
                continue
            if answer == "manual":
                if self.fields[key].value() >= 0:
                    result[key] = self.fields[key].value() / 100
            else:
                result[key] = answer
        return result

    def scores(self) -> dict[str, float]:
        return {key: box.value()/100 for key, box in self.fields.items()
                if box.value() >= 0 and box.isEnabled()}
