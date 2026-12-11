"""Начальный настольный интерфейс; реализация продукта пока не завершена."""

import sys
from decimal import Decimal, InvalidOperation
from html import escape

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QCompleter,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from triz_dss.dictionary_dialog import DictionaryButton
from triz_dss.domain.models import AnalysisSession, ConstraintStatus
from triz_dss.engine.constraints import Requirement, check_constraints, textual_requirements
from triz_dss.engine.domains import DOMAIN_TERMS
from triz_dss.engine.facts import apply_overrides
from triz_dss.engine.measurements import MEASURES, quantitative_requirements
from triz_dss.engine.questions import missing_questions
from triz_dss.engine.ranking import DEFAULT_WEIGHTS
from triz_dss.engine.text import analyze
from triz_dss.engine.workflow import WorkflowResult, reweight, solve
from triz_dss.infrastructure.domain_repository import load_domain_terms
from triz_dss.infrastructure.expert_knowledge import load_expert_knowledge
from triz_dss.infrastructure.matrix import lookup_matrix
from triz_dss.infrastructure.rule_editor import applicable_questions, workbook_scenario_questions
from triz_dss.infrastructure.seed import PARAMETERS, PRINCIPLES
from triz_dss.infrastructure.settings import load_weights, save_weights
from triz_dss.infrastructure.workbook_data import load_workbook_lexicon
from triz_dss.infrastructure.xlsx_dictionary import load_aliases
from triz_dss.infrastructure.xlsx_scenarios import scenario_prompts
from triz_dss.style import STYLE


class MainWindow(QMainWindow):
    def __init__(self, engine: Engine | None = None) -> None:
        super().__init__()
        self.engine = engine
        self.last_result: WorkflowResult | None = None
        self.last_matrix_message = ""
        self.solution_measurements: dict[str, dict[str, Decimal]] = {}
        self.solution_choices: dict[str, str] = {}
        self.numeric_requirements: tuple[Requirement, ...] = ()
        self.excluded_solution_messages: list[str] = []
        self.setWindowTitle("TRIZ DSS — Анализ задачи")
        self.resize(1240, 820)
        self.input = QTextEdit()
        self.input.setFixedHeight(108)
        self.input.setAcceptRichText(False)
        self.input.setPlaceholderText("Опишите задачу на русском языке")
        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.answers: dict[str, QComboBox] = {}
        form = QFormLayout()
        self.server_form = QFormLayout()
        settings_form = QFormLayout()
        self.overrides: dict[str, QLineEdit] = {}
        self.custom_answers: dict[str, QComboBox] = {}
        self.custom_form = QFormLayout()
        for key, label in (("domain", "Предметная область"), ("object", "Объект"),
                           ("goal", "Цель"), ("resources", "Доступные ресурсы"),
                           ("limits", "Недопустимые изменения")):
            field = QLineEdit()
            field.setPlaceholderText("Уточните при необходимости")
            self.overrides[key] = field
            if key == "domain":
                self.domain_choice = QComboBox()
                self.domain_choice.setEditable(True)
                self.domain_choice.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
                self.domain_choice.setLineEdit(field)
                completer = QCompleter(self.domain_choice.model(), self.domain_choice)
                completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
                self.domain_choice.setCompleter(completer)
                form.addRow(label, self.domain_choice)
            else:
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
            self.server_form.addRow(label, combo)
        self.improving = QComboBox()
        self.worsening = QComboBox()
        for combo in (self.improving, self.worsening):
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            combo.addItem("Не выбрано", None)
            for index, name in enumerate(PARAMETERS, 1):
                combo.addItem(f"{index}. {name}", index)
        settings_form.addRow("Улучшаемый параметр ТРИЗ", self.improving)
        settings_form.addRow("Ухудшаемый параметр ТРИЗ", self.worsening)
        initial_weights = dict(DEFAULT_WEIGHTS)
        settings_notice = "Стандартные веса"
        if self.engine is not None:
            try:
                with Session(self.engine) as db:
                    initial_weights = load_weights(db)
                settings_notice = "Загружены локальные настройки весов"
            except (ValueError, TypeError, SQLAlchemyError):
                settings_notice = "Не удалось загрузить веса; используются стандартные"
        self.weight_fields: dict[str, QDoubleSpinBox] = {}
        self.weight_names = {"goal": "Соответствие цели", "constraints": "Ограничения",
                             "principle": "Применимость приёма", "feasibility": "Реализуемость",
                             "effectiveness": "Эффективность", "resources": "Ресурсоёмкость",
                             "complexity": "Сложность", "risks": "Риски"}
        for key, label in self.weight_names.items():
            weight_field = QDoubleSpinBox()
            weight_field.setRange(0, 100)
            weight_field.setDecimals(2)
            weight_field.setValue(initial_weights[key])
            self.weight_fields[key] = weight_field
            settings_form.addRow(f"Вес: {label}", weight_field)
        reset_weights = QPushButton("Восстановить стандартные веса")
        reset_weights.clicked.connect(self.reset_weights)
        save_weights_button = QPushButton("Сохранить веса")
        save_weights_button.setEnabled(self.engine is not None)
        save_weights_button.clicked.connect(self.save_weights)
        self.weights_status = QLabel(settings_notice)
        self.weights_status.setWordWrap(True)
        button = QPushButton("Проанализировать задачу")
        button.clicked.connect(self.run_analysis)
        solve_button = QPushButton("Сформировать решения")
        solve_button.clicked.connect(self.run_solutions)
        measurement_button = QPushButton("Внести измерение для решения")
        measurement_button.clicked.connect(self.enter_solution_measurement)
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
        example = QPushButton("Подставить пример")
        example.clicked.connect(lambda: self.input.setPlainText(
            "Необходимо увеличить производительность сервера без увеличения энергопотребления."
        ))
        example.setToolTip("Заменяет текст задачи примером. Для него подтвердите повторяющиеся вычисления.")
        task_group = QGroupBox("01    Описание задачи")
        task_layout = QVBoxLayout(task_group)
        task_layout.addWidget(self.input)
        actions = QHBoxLayout()
        for action in (button, example):
            actions.addWidget(action)
        task_layout.addLayout(actions)

        questions_group = QGroupBox("02    Уточнения")
        questions_layout = QVBoxLayout(questions_group)
        hint = QLabel("Исправьте распознанные сведения при необходимости. Если ответа нет, оставьте «Неизвестно».")
        hint.setWordWrap(True)
        questions_layout.addWidget(hint)
        for rows in (self.server_form, self.custom_form):
            rows.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        questions_layout.addLayout(form)
        questions_layout.addLayout(self.server_form)
        questions_layout.addLayout(self.custom_form)

        root = QWidget()
        root.setObjectName("root")
        root.setStyleSheet(STYLE)
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(14)
        banner = QWidget()
        banner.setObjectName("banner")
        top = QHBoxLayout(banner)
        top.setContentsMargins(20, 12, 16, 12)
        top.setSpacing(20)
        brand = QLabel("ТРИЗ  /  DSS")
        brand.setObjectName("brand")
        top.addWidget(brand)
        subtitle = QLabel("Система поддержки принятия решений")
        subtitle.setObjectName("subtitle")
        top.addWidget(subtitle, 1)
        top.addWidget(reset_button)
        layout.addWidget(banner)
        body = QHBoxLayout()
        body.setSpacing(16)
        layout.addLayout(body, 1)
        left = QVBoxLayout()
        left.setSpacing(10)
        body.addLayout(left, 9)
        task_page = QWidget()
        stack = QVBoxLayout(task_page)
        stack.setContentsMargins(0, 0, 0, 0)
        stack.setSpacing(12)
        stack.addWidget(task_group)
        stack.addWidget(questions_group)
        stack.addStretch()
        scroll = QScrollArea()
        scroll.setMinimumWidth(440)
        scroll.setWidgetResizable(True)
        scroll.setWidget(task_page)
        left.addWidget(scroll)
        solve_button.setObjectName("primary")
        left.addWidget(solve_button)

        results = QWidget()
        results_layout = QVBoxLayout(results)
        results_layout.setContentsMargins(16, 16, 16, 16)
        results_layout.setSpacing(12)
        self.notice = QLabel("Опишите задачу или подставьте пример для анализа.")
        self.notice.setObjectName("status")
        self.notice.setWordWrap(True)
        results_layout.addWidget(self.notice)
        self.output.setPlaceholderText(
            "Здесь появятся характеристики задачи, противоречия и рекомендации."
        )
        self.output.document().setDocumentMargin(12)
        results_layout.addWidget(self.output)
        results_layout.addWidget(measurement_button)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["Приём", "Оценка", "Отбор", "Матрица", "Правила", "Область", "Факты"]
        )
        self.table.verticalHeader().hide()
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setToolTip("Прочерк означает отсутствие данных для оценки.")

        settings_page = QWidget()
        settings_layout = QVBoxLayout(settings_page)
        settings_layout.addWidget(QLabel("Выбор ячейки матрицы необязателен."))
        settings_layout.addLayout(settings_form)
        settings_layout.addWidget(reset_weights)
        settings_layout.addWidget(save_weights_button)
        settings_layout.addWidget(self.weights_status)
        settings_layout.addStretch()

        knowledge_page = QWidget()
        knowledge_layout = QVBoxLayout(knowledge_page)
        for action in (edit_button, rules_button, principles_button, domains_button):
            knowledge_layout.addWidget(action)
        self.import_button = DictionaryButton(engine)
        self.import_button.imported.connect(self._dictionary_changed)
        knowledge_layout.addWidget(self.import_button)
        knowledge_layout.addStretch()

        settings_scroll = QScrollArea()
        settings_scroll.setWidgetResizable(True)
        settings_scroll.setWidget(settings_page)
        self.tabs = QTabWidget()
        self.tabs.addTab(results, "Результаты")
        self.tabs.addTab(self.table, "40 приёмов")
        self.tabs.setTabEnabled(1, False)
        self.tabs.addTab(settings_scroll, "Матрица и оценка")
        self.tabs.addTab(knowledge_page, "База знаний")
        body.addWidget(self.tabs, 12)
        self._refresh_domains()
        self._hide_server_questions()
        self.domain_choice.activated.connect(self._domain_selected)
        self.input.textChanged.connect(self._input_changed)
        for weight_field in self.weight_fields.values():
            weight_field.valueChanged.connect(self._weights_changed)
        for override_field in self.overrides.values():
            override_field.textChanged.connect(self._invalidate_results)
        for key in ("domain", "object", "goal"):
            self.overrides[key].textChanged.connect(self._clear_custom_questions)
        for key in ("domain", "object"):
            self.overrides[key].textChanged.connect(self._hide_server_questions)
        for answer_field in (*self.answers.values(), self.improving, self.worsening):
            answer_field.currentIndexChanged.connect(self._invalidate_results)

    def _invalidate_results(self) -> None:
        self.table.setRowCount(0)
        self.tabs.setTabEnabled(1, False)
        self.notice.setText("Запустите анализ или сформируйте решения.")
        self.solution_measurements.clear()
        self.solution_choices.clear()
        self.numeric_requirements = ()
        self.excluded_solution_messages.clear()
        if self.last_result is not None:
            self.last_result = None
            self.output.setPlainText("Данные изменились. Сформируйте рекомендации заново.")

    def _weights(self) -> dict[str, float]:
        return {key: field.value() for key, field in self.weight_fields.items()}

    def reset_weights(self) -> None:
        for key, field in self.weight_fields.items():
            previous = field.blockSignals(True)
            field.setValue(DEFAULT_WEIGHTS[key])
            field.blockSignals(previous)
        self._weights_changed()

    def save_weights(self) -> None:
        if self.engine is None:
            return
        try:
            with Session(self.engine) as db:
                save_weights(db, self._weights())
                db.commit()
        except (ValueError, TypeError, SQLAlchemyError) as exc:
            self.weights_status.setText(f"Не удалось сохранить веса: {exc}")
            return
        self.weights_status.setText("Веса сохранены")

    def _weights_changed(self) -> None:
        self.weights_status.setText("Веса изменены; для сохранения нажмите «Сохранить веса»")
        if self.last_result is None:
            return
        try:
            self.last_result = reweight(self.last_result, self._weights())
        except ValueError:
            self.output.setPlainText("Все веса равны нулю. Укажите хотя бы один положительный вес.")
            return
        self._render_results(self.last_result)

    def _dictionary_changed(self) -> None:
        self._refresh_domains()
        self._invalidate_results()
        self._clear_custom_questions()
        self._hide_server_questions()
        self.output.clear()

    def closeEvent(self, event: QCloseEvent) -> None:
        if not self.import_button.isEnabled() and self.engine is not None:
            event.ignore()
            return
        super().closeEvent(event)

    def _refresh_domains(self) -> None:
        names = sorted(DOMAIN_TERMS)
        if self.engine is not None:
            with Session(self.engine) as db:
                names = sorted(load_domain_terms(db))
        field = self.overrides["domain"]
        current = field.text()
        with QSignalBlocker(self.domain_choice), QSignalBlocker(field):
            self.domain_choice.clear()
            self.domain_choice.addItems(names)
            self.domain_choice.setCurrentIndex(self.domain_choice.findText(current))
            field.setText(current)
        field.setPlaceholderText("Выберите область или введите свою")

    def _domain_selected(self) -> None:
        if len(self.input.toPlainText().strip()) >= 10:
            self.run_analysis()

    def _hide_server_questions(self) -> None:
        for widget in self.answers.values():
            self.server_form.setRowVisible(widget, False)
            widget.setCurrentIndex(0)

    def _input_changed(self) -> None:
        """Не переносить уточнения и выбор матрицы между изменёнными задачами."""
        self._invalidate_results()
        for field in self.overrides.values():
            field.clear()
        self._clear_custom_questions()
        self._hide_server_questions()
        self.domain_choice.setCurrentIndex(-1)
        self.overrides["domain"].setPlaceholderText("Выберите область или введите свою")
        self.improving.setCurrentIndex(0)
        self.worsening.setCurrentIndex(0)
        self.output.clear()

    def _facts_for(self, facts: dict[str, object]) -> dict[str, object]:
        return apply_overrides(facts, {key: field.text() for key, field in self.overrides.items()})

    def edit_domains(self) -> None:
        self._invalidate_results()
        if self.engine is not None:
            from triz_dss.domain_dialog import DomainDialog

            dialog = DomainDialog(self.engine)
            dialog.exec()
            self._refresh_domains()
            self._clear_custom_questions()
            self._hide_server_questions()

    def _clear_custom_questions(self) -> None:
        while self.custom_form.rowCount():
            self.custom_form.removeRow(0)
        self.custom_answers.clear()

    def _sync_custom_questions(self, facts: dict[str, object]) -> None:
        is_server = facts.get("object") == "сервер" and facts.get("domain") == "информационные технологии"
        if is_server:
            for widget in self.answers.values():
                self.server_form.setRowVisible(widget, True)
        else:
            self._hide_server_questions()
        if self.engine is None:
            return
        previous = {key: widget.currentData() for key, widget in self.custom_answers.items()}
        with Session(self.engine) as db:
            scenario_questions = workbook_scenario_questions(db, facts)
            active_scenarios = {key for key, _ in scenario_questions}
            current = {key: value for key, value in previous.items()
                       if not key.startswith("workbook_") or key in active_scenarios}
            questions = scenario_prompts(db, {**facts, **current})
            questions += applicable_questions(db, {**facts, **current}) + scenario_questions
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
            combo.currentIndexChanged.connect(self._invalidate_results)
            prompt = QLabel()
            prompt.setTextFormat(Qt.TextFormat.PlainText)
            prompt.setText(question)
            prompt.setWordWrap(True)
            self.custom_form.addRow(prompt, combo)

    def edit_principles(self) -> None:
        self._invalidate_results()
        if self.engine is not None:
            from triz_dss.principle_dialog import PrincipleDialog

            dialog = PrincipleDialog(self.engine)
            dialog.exec()

    def edit_rules(self) -> None:
        self._invalidate_results()
        if self.engine is not None:
            from triz_dss.rule_dialog import RuleDialog

            dialog = RuleDialog(self.engine)
            dialog.exec()

    def edit_templates(self) -> None:
        self._invalidate_results()
        if self.engine is not None:
            from triz_dss.template_dialog import TemplateDialog

            dialog = TemplateDialog(self.engine)
            dialog.exec()

    def reset_task(self) -> None:
        """Очистить только текущую сессию, не изменяя базу знаний."""
        self.tabs.setCurrentIndex(0)
        self.input.clear()
        self.input.setFocus()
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
            aliases = load_aliases(db)
        return analyze(self.input.toPlainText(), terms, [*load_workbook_lexicon(), *aliases])

    def run_analysis(self) -> None:
        self._invalidate_results()
        try:
            session = self._analyze()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка анализа", str(exc))
            return
        facts = self._facts_for(session.facts)
        self._sync_custom_questions(facts)
        detected = session.facts.get("domain")
        self.overrides["domain"].setPlaceholderText(
            f"Предположение: {detected}" if detected else "Выберите область или введите свою"
        )
        inferred_limits = session.constraints and not facts.get("limits")
        if inferred_limits:
            facts["limits"] = "; ".join(
                "без " + item.description if "без " + item.description in session.text.casefold()
                else item.description for item in session.constraints
            )
        names = {"domain": "Область", "object": "Объект", "goal": "Цель",
                 "resources": "Ресурсы", "limits": "Ограничения"}
        lines = ["Распознанные и уточнённые сведения (проверьте предположения):"]
        lines.extend(f"{names[key]}: {facts[key]}" for key in names if facts.get(key))
        matches = facts.get("workbook_matches", {})
        if isinstance(matches, dict):
            for kind, label in (("object", "Возможные объекты"), ("goal", "Возможные цели")):
                options = matches.get(kind, ())
                if len(options) > 1 and not facts.get(kind):
                    lines.append(label + ": " + ", ".join(options))
        candidates = facts.get("domain_candidates", ())
        if isinstance(candidates, tuple) and candidates and not facts.get("domain"):
            lines.append("Возможные области: " + ", ".join(item.name for item in candidates))
        if isinstance(candidates, tuple):
            for candidate in candidates:
                lines.append(f"Совпадения ({candidate.name}): " + ", ".join(candidate.matched_terms))
        lines.extend(f"Числовая величина: {item.original} (граница: {item.bound.value})"
                     for item in session.facts["quantities"])
        if not inferred_limits:
            lines.extend(f"Ограничение: {item.description}" for item in session.constraints)
        lines.extend(f"Противоречие: {item.kind} — {item.improving} / {item.worsening}"
                     for item in session.contradictions)
        questions = missing_questions(facts, set())
        if questions:
            lines.append("\nЧто ещё можно уточнить:")
            lines.extend(f"• {question.text}" for question in questions)
        self.tabs.setCurrentIndex(0)
        if self.custom_answers:
            self.notice.setText(
                f"Дополнительные вопросы слева: {len(self.custom_answers)}. "
                "После ответа нажмите «Сформировать решения», чтобы увидеть следующие вопросы."
            )
        else:
            self.notice.setText("Проверьте характеристики и ответьте на вопросы слева.")
        self.output.setPlainText("\n".join(lines))

    def enter_solution_measurement(self) -> None:
        """Пользователь указывает измерение именно для выбранного варианта."""
        if not self.solution_choices or not self.numeric_requirements:
            QMessageBox.information(self, "Измерение", "Сначала сформируйте рекомендации для задачи "
                                    "с распознанным числовым ограничением.")
            return
        labels = [f"{key} — {title}" for key, title in self.solution_choices.items()]
        selected, accepted = QInputDialog.getItem(self, "Решение", "Выберите решение", labels, 0, False)
        if not accepted:
            return
        template_id = selected.split(" — ", 1)[0]
        keys = sorted({item.condition["fact"] for item in self.numeric_requirements
                       if item.condition.get("fact") in MEASURES})
        metric_labels = [f"{MEASURES[key].label} ({MEASURES[key].unit})" for key in keys]
        metric, accepted = QInputDialog.getItem(self, "Показатель", "Выберите показатель",
                                                metric_labels, 0, False)
        if not accepted:
            return
        key = keys[metric_labels.index(metric)]
        existing = self.solution_measurements.get(template_id, {}).get(key)
        raw, accepted = QInputDialog.getText(
            self, "Измеренное значение",
            f"Укажите значение для выбранного решения в {MEASURES[key].unit}. "
            "Пустое поле удаляет значение.",
            text="" if existing is None else str(existing),
        )
        if not accepted:
            return
        if not raw.strip():
            self.solution_measurements.get(template_id, {}).pop(key, None)
        else:
            try:
                value = Decimal(raw.strip().replace(",", "."))
                if not value.is_finite() or value < 0:
                    raise ValueError
            except (InvalidOperation, ValueError):
                QMessageBox.warning(self, "Ошибка", "Укажите конечное неотрицательное число.")
                return
            self.solution_measurements.setdefault(template_id, {})[key] = value
        self.run_solutions()

    def run_solutions(self) -> None:
        self.tabs.setCurrentIndex(0)
        try:
            session = self._analyze()
        except (ValueError, SQLAlchemyError) as exc:
            QMessageBox.warning(self, "Ошибка анализа", str(exc))
            return
        facts = self._facts_for(session.facts)
        self._sync_custom_questions(facts)
        facts.update({key: widget.currentData() for key, widget in self.answers.items()
                      if self.server_form.isRowVisible(widget)})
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
        if not any(self._weights().values()):
            self.output.setPlainText("Все веса равны нулю. Укажите хотя бы один положительный вес.")
            return
        descriptions = [item.description for item in session.constraints]
        manual_limits = facts.get("limits")
        if isinstance(manual_limits, str) and manual_limits.strip():
            descriptions.append(manual_limits.strip())
        numeric = quantitative_requirements(session.text, session.facts["quantities"])
        represented = {f"{session.facts['quantities'][int(item.id.split('_')[1]) - 1].bound.value} "
                       f"{session.facts['quantities'][int(item.id.split('_')[1]) - 1].original}"
                       for item in numeric}
        descriptions = [description for description in descriptions if description not in represented]
        requirements = textual_requirements(tuple(dict.fromkeys(descriptions))) + numeric
        result = solve(facts, matrix, mandatory_constraints_present=False,
                       requirements=requirements, solution_facts=self.solution_measurements,
                       rules=rules, templates=templates, weights=self._weights())
        self.numeric_requirements = numeric
        self.excluded_solution_messages = []
        for template_id, measurements in self.solution_measurements.items():
            for check in check_constraints(numeric, measurements):
                if check.requirement.mandatory and check.status is ConstraintStatus.VIOLATED:
                    title = self.solution_choices.get(template_id, template_id)
                    self.excluded_solution_messages.append(
                        f"Исключено: {title} — ограничение «{check.requirement.description}» "
                        "нарушено по указанному вами значению."
                    )
        self.solution_choices.update({item.template.id: item.template.title for item in result.recommendations})
        self.last_result = result
        if improving is None or worsening is None:
            self.last_matrix_message = "Ячейка матрицы не выбрана."
        elif matrix is None:
            self.last_matrix_message = "Для выбранной ячейки матрицы нет подтверждённых данных."
        elif not matrix:
            self.last_matrix_message = "Выбранная ячейка матрицы пуста. Приёмы подбираются по другим данным."
        else:
            self.last_matrix_message = "Использована выбранная ячейка матрицы."
        self._render_results(result)

    def _render_results(self, result: WorkflowResult) -> None:
        self.notice.setText(
            f"Условных решений: {len(result.recommendations)}   •   Оценено приёмов: {len(result.assessments)}"
        )
        self.table.setRowCount(len(result.assessments))
        for row, item_score in enumerate(result.assessments):
            decision = "Прошёл" if item_score.accepted else (
                "Нет оценки" if item_score.score is None else "Ниже порога"
            )
            values = [item_score.score, *(item_score.evidence.get(key)
                      for key in ("matrix", "rules", "domain", "facts"))]
            scores = ["—" if value is None else f"{value:.1%}" for value in values]
            number = item_score.number
            cells = [f"{number}. {PRINCIPLES[number - 1]}", scores[0], decision, *scores[1:]]
            for column, cell_text in enumerate(cells):
                self.table.setItem(row, column, QTableWidgetItem(cell_text))
        self.table.resizeColumnsToContents()
        self.tabs.setTabEnabled(1, True)
        lines = ["Экспериментальный сценарий: рекомендации требуют проверки специалистом.",
                 "Рейтинг не является вероятностью успеха.", self.last_matrix_message]
        lines.extend(self.excluded_solution_messages)
        if not result.recommendations and not self.excluded_solution_messages:
            lines.append("Недостаточно подтверждённых фактов или подходящих правил в базе.")
        parts = ["<br>".join(escape(line) for line in lines)]
        if not result.recommendations and self.custom_answers:
            pending = [self.custom_form.labelForField(box) for box in self.custom_answers.values()
                       if box.currentData() is None]
            if pending:
                parts.append("<h3>Уточните условия в левой панели</h3>")
                parts.extend(f"<p>{escape(prompt.text())}</p>" for prompt in pending
                             if isinstance(prompt, QLabel))
        for item in result.recommendations:
            score = "не определён" if item.rating.score is None else f"{item.rating.score:.1f}"
            parts.extend([
                f'<h3 style="color:#00796e">{escape(item.template.title)} — условно применимо</h3>',
                f"<b>Рейтинг: {score}</b>; полнота оценки: {item.rating.completeness:.0%}",
                f"<p>{escape(item.template.recommendation)}</p>",
                f"<p><b>Риски:</b> {escape(item.template.risks)}</p>",
                f'<p style="color:#465f77">{escape(item.explanation)}</p>',
            ])
            details: list[str] = []
            for check in item.constraint_checks:
                status = {"unknown": "не проверено", "satisfied": "соблюдено",
                          "violated": "нарушено"}[check.status.value]
                if check.requirement.id.startswith("numeric_") and check.status is not ConstraintStatus.UNKNOWN:
                    status += " по введённому значению"
                details.append(f"  Ограничение «{check.requirement.description}»: {status}")
            for key, value in item.rating.normalized.items():
                label = "нет данных" if value is None else f"{value:.2f}"
                details.append(f"  {self.weight_names.get(key, key)}: {label}")
            parts.append("<br>".join(escape(line) for line in details))
        self.output.setHtml("".join(parts))



def main() -> int:
    app = QApplication(sys.argv)
    # Инициализация запускается только в реальном сценарии приложения, не при
    # создании окна в тестах. База хранит знания, но не введённые пользователем задачи.
    from alembic.util.exc import CommandError
    from sqlalchemy.orm import Session

    from triz_dss.infrastructure.database import create_database_engine, data_directory, migrate
    from triz_dss.infrastructure.domain_repository import seed_domains
    from triz_dss.infrastructure.expert_knowledge import seed_expert_knowledge
    from triz_dss.infrastructure.matrix_review import seed_classical_matrix
    from triz_dss.infrastructure.principle_reference import seed_principle_references
    from triz_dss.infrastructure.seed import seed_parameters, seed_principles

    try:
        engine = create_database_engine(data_directory() / "knowledge.sqlite3")
        migrate(engine)
        with Session(engine) as session:
            seed_principles(session)
            seed_principle_references(session)
            seed_parameters(session)
            seed_domains(session)
            seed_classical_matrix(session)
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
