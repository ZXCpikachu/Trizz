"""Начальный настольный интерфейс; реализация продукта пока не завершена."""

import sys

from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from triz_dss.domain.models import AnalysisSession
from triz_dss.engine.facts import apply_overrides
from triz_dss.engine.questions import missing_questions
from triz_dss.engine.text import analyze
from triz_dss.engine.workflow import solve
from triz_dss.infrastructure.domain_repository import load_domain_terms
from triz_dss.infrastructure.expert_knowledge import load_expert_knowledge
from triz_dss.infrastructure.matrix import lookup_matrix
from triz_dss.infrastructure.rule_editor import applicable_questions
from triz_dss.infrastructure.seed import PARAMETERS


class MainWindow(QMainWindow):
    def __init__(self, engine: Engine | None = None) -> None:
        super().__init__()
        self.engine = engine
        self.setWindowTitle("TRIZ DSS — начальная версия")
        self.resize(800, 600)
        self.input = QTextEdit()
        self.input.setPlaceholderText("Опишите задачу на русском языке")
        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.answers: dict[str, QComboBox] = {}
        form = QFormLayout()
        self.overrides: dict[str, QLineEdit] = {}
        self.custom_answers: dict[str, QComboBox] = {}
        self.custom_form = QFormLayout()
        for key, label in (("domain", "Предметная область"), ("object", "Объект"),
                           ("goal", "Цель"), ("resources", "Доступные ресурсы"),
                           ("limits", "Недопустимые изменения")):
            field = QLineEdit()
            field.setPlaceholderText("Необязательно: уточните или исправьте предположение")
            self.overrides[key] = field
            form.addRow(label, field)
        for key, label in (("repeated_operations", "Есть повторяющиеся вычисления?"),
                           ("variable_load", "Нагрузка меняется во времени?"),
                           ("independent_operations", "Есть независимые операции?"),
                           ("redundant_operations", "Выявлены избыточные операции?"),
                           ("precomputation_possible", "Допустим предварительный расчёт стабильных данных?")):
            combo = QComboBox()
            combo.addItem("Неизвестно", None)
            combo.addItem("Да", True)
            combo.addItem("Нет", False)
            self.answers[key] = combo
            form.addRow(label, combo)
        self.improving = QComboBox()
        self.worsening = QComboBox()
        for combo in (self.improving, self.worsening):
            combo.addItem("Не выбрано", None)
            for index, name in enumerate(PARAMETERS, 1):
                combo.addItem(f"{index}. {name}", index)
        form.addRow("Улучшаемый параметр ТРИЗ", self.improving)
        form.addRow("Ухудшаемый параметр ТРИЗ", self.worsening)
        button = QPushButton("Проанализировать задачу")
        button.clicked.connect(self.run_analysis)
        solve_button = QPushButton("Сформировать условные рекомендации")
        solve_button.clicked.connect(self.run_solutions)
        reset_button = QPushButton("Новая задача")
        reset_button.clicked.connect(self.reset_task)
        edit_button = QPushButton("Редактировать шаблоны решений")
        edit_button.setEnabled(self.engine is not None)
        edit_button.clicked.connect(self.edit_templates)
        rules_button = QPushButton("Редактировать правила")
        rules_button.setEnabled(self.engine is not None)
        rules_button.clicked.connect(self.edit_rules)
        principles_button = QPushButton("Приёмы ТРИЗ")
        principles_button.setEnabled(self.engine is not None)
        principles_button.clicked.connect(self.edit_principles)
        domains_button = QPushButton("Предметные области")
        domains_button.setEnabled(self.engine is not None)
        domains_button.clicked.connect(self.edit_domains)
        layout = QVBoxLayout()
        notice = QLabel("Прототип: поддерживается ограниченный круг задач. При изменении текста ответы сбрасываются.")
        notice.setWordWrap(True)
        layout.addWidget(notice)
        layout.addWidget(self.input)
        layout.addWidget(button)
        layout.addLayout(form)
        layout.addLayout(self.custom_form)
        layout.addWidget(solve_button)
        layout.addWidget(reset_button)
        layout.addWidget(edit_button)
        layout.addWidget(rules_button)
        layout.addWidget(principles_button)
        layout.addWidget(domains_button)
        layout.addWidget(self.output)
        widget = QWidget()
        widget.setLayout(layout)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(widget)
        self.setCentralWidget(scroll)
        self.input.textChanged.connect(self._input_changed)

    def _input_changed(self) -> None:
        """Не переносить уточнения и выбор матрицы между изменёнными задачами."""
        for field in self.overrides.values():
            field.clear()
        self._clear_custom_questions()
        for widget in self.answers.values():
            widget.setCurrentIndex(0)
        self.improving.setCurrentIndex(0)
        self.worsening.setCurrentIndex(0)
        self.output.clear()

    def _facts_for(self, facts: dict[str, object]) -> dict[str, object]:
        return apply_overrides(facts, {key: field.text() for key, field in self.overrides.items()})

    def edit_domains(self) -> None:
        if self.engine is not None:
            from triz_dss.domain_dialog import DomainDialog

            dialog = DomainDialog(self.engine)
            dialog.exec()

    def _clear_custom_questions(self) -> None:
        while self.custom_form.rowCount():
            self.custom_form.removeRow(0)
        self.custom_answers.clear()

    def _sync_custom_questions(self, facts: dict[str, object]) -> None:
        if self.engine is None:
            return
        with Session(self.engine) as db:
            questions = applicable_questions(db, facts)
        previous = {key: widget.currentData() for key, widget in self.custom_answers.items()}
        self._clear_custom_questions()
        for key, question in questions:
            combo = QComboBox()
            combo.addItem("Неизвестно", None)
            combo.addItem("Да", True)
            combo.addItem("Нет", False)
            if previous.get(key) is True:
                combo.setCurrentIndex(1)
            elif previous.get(key) is False:
                combo.setCurrentIndex(2)
            self.custom_answers[key] = combo
            self.custom_form.addRow(question, combo)

    def edit_principles(self) -> None:
        if self.engine is not None:
            from triz_dss.principle_dialog import PrincipleDialog

            dialog = PrincipleDialog(self.engine)
            dialog.exec()

    def edit_rules(self) -> None:
        if self.engine is not None:
            from triz_dss.rule_dialog import RuleDialog

            dialog = RuleDialog(self.engine)
            dialog.exec()

    def edit_templates(self) -> None:
        if self.engine is not None:
            from triz_dss.template_dialog import TemplateDialog

            dialog = TemplateDialog(self.engine)
            dialog.exec()

    def reset_task(self) -> None:
        """Очистить только текущую сессию, не изменяя базу знаний."""
        self.input.clear()
        self.output.clear()
        self._clear_custom_questions()
        for field in self.overrides.values():
            field.clear()
        for widget in self.answers.values():
            widget.setCurrentIndex(0)
        self.improving.setCurrentIndex(0)
        self.worsening.setCurrentIndex(0)

    def _analyze(self) -> AnalysisSession:
        if self.engine is None:
            return analyze(self.input.toPlainText())
        with Session(self.engine) as db:
            terms = load_domain_terms(db)
        return analyze(self.input.toPlainText(), terms)

    def run_analysis(self) -> None:
        try:
            session = self._analyze()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка анализа", str(exc))
            return
        facts = self._facts_for(session.facts)
        self._sync_custom_questions(facts)
        if session.constraints and not facts.get("limits"):
            facts["limits"] = "; ".join(item.description for item in session.constraints)
        names = {"domain": "Область", "object": "Объект", "goal": "Цель",
                 "resources": "Ресурсы", "limits": "Ограничения"}
        lines = ["Распознанные и уточнённые сведения (проверьте предположения):"]
        lines.extend(f"{names[key]}: {facts[key]}" for key in names if facts.get(key))
        candidates = facts.get("domain_candidates", ())
        if isinstance(candidates, tuple) and candidates and not facts.get("domain"):
            lines.append("Возможные области: " + ", ".join(item.name for item in candidates))
        lines.extend(f"Числовая величина: {item.original} (граница: {item.bound.value})"
                     for item in session.facts["quantities"])
        lines.extend(f"Ограничение: {item.description}" for item in session.constraints)
        lines.extend(f"Противоречие: {item.kind} — {item.improving} / {item.worsening}"
                     for item in session.contradictions)
        questions = missing_questions(facts, set())
        if questions:
            lines.append("\nЧто ещё можно уточнить:")
            lines.extend(f"• {question.text}" for question in questions)
        self.output.setPlainText("\n".join(lines))

    def run_solutions(self) -> None:
        try:
            session = self._analyze()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка анализа", str(exc))
            return
        facts = self._facts_for(session.facts)
        self._sync_custom_questions(facts)
        facts.update({key: widget.currentData() for key, widget in self.answers.items()})
        facts.update({key: widget.currentData() for key, widget in self.custom_answers.items()})
        matrix = None
        improving = self.improving.currentData()
        worsening = self.worsening.currentData()
        if self.engine is not None and improving is not None and worsening is not None:
            with Session(self.engine) as db:
                matrix = lookup_matrix(db, improving, worsening)
        rules = templates = None
        if self.engine is not None:
            with Session(self.engine) as db:
                rules, templates = load_expert_knowledge(db)
        result = solve(facts, matrix, mandatory_constraints_present=bool(session.constraints or facts.get("limits")),
                       rules=rules, templates=templates)
        matrix_message = ("Использована выбранная ячейка матрицы." if result.matrix_available
                          else "Ячейка матрицы не выбрана или отсутствует в базе.")
        lines = ["Экспериментальный сценарий: рекомендации требуют проверки специалистом.",
                 matrix_message]
        if not result.recommendations:
            lines.append("Недостаточно подтверждённых фактов или подходящих правил в базе.")
        for item in result.recommendations:
            lines.extend([f"\n{item.template.title} — условно применимо",
                          item.template.recommendation, item.explanation,
                          f"Риски: {item.template.risks}",
                          f"Рейтинг: {item.rating.score:.1f}; полнота оценки: {item.rating.completeness:.0%}"])
        self.output.setPlainText("\n".join(lines))


def main() -> int:
    app = QApplication(sys.argv)
    # Инициализация запускается только в реальном сценарии приложения, не при
    # создании окна в тестах. База хранит знания, но не введённые пользователем задачи.
    from alembic.util.exc import CommandError
    from sqlalchemy.orm import Session

    from triz_dss.infrastructure.database import create_database_engine, data_directory, migrate
    from triz_dss.infrastructure.domain_repository import seed_domains
    from triz_dss.infrastructure.expert_knowledge import seed_expert_knowledge
    from triz_dss.infrastructure.principle_reference import seed_principle_references
    from triz_dss.infrastructure.seed import (
        seed_agreed_matrix_cells,
        seed_parameters,
        seed_principles,
        seed_verified_matrix_cells,
    )

    try:
        engine = create_database_engine(data_directory() / "knowledge.sqlite3")
        migrate(engine)
        with Session(engine) as session:
            seed_principles(session)
            seed_principle_references(session)
            seed_parameters(session)
            seed_domains(session)
            seed_verified_matrix_cells(session)
            seed_agreed_matrix_cells(session)
            seed_expert_knowledge(session)
            session.commit()
    except (OSError, SQLAlchemyError, CommandError, ValueError) as exc:
        QMessageBox.critical(None, "Ошибка базы знаний", str(exc))
        return 1
    window = MainWindow(engine)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
