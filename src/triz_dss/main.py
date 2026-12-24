"""Начальный настольный интерфейс; реализация продукта пока не завершена."""

import re
import sys
from copy import deepcopy
from decimal import Decimal, InvalidOperation
from functools import partial
from html import escape
from pathlib import Path
from typing import Any

from PySide6.QtCore import QEvent, QObject, QSignalBlocker, QSize, Qt, QThreadPool, QUrl
from PySide6.QtGui import QCloseEvent, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QCompleter,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLayout,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextBrowser,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from triz_dss.answer_widget import BooleanAnswer, Skip, TypedAnswer
from triz_dss.application import deterministic_solver
from triz_dss.application.knowledge_search import search_knowledge
from triz_dss.application.local_ai import LLMProvider, TaskCard, TaskContextEdits
from triz_dss.application.mode_policy import (
    MODE_AI,
    MODE_NO_AI,
    choose_default_mode,
    cloud_provider_configured,
)
from triz_dss.construction_dialog import ConstructionDialog
from triz_dss.dictionary_dialog import DictionaryButton
from triz_dss.domain.models import AnalysisSession, ConstraintStatus
from triz_dss.engine.assessment import DRAFT_SOURCE
from triz_dss.engine.constraints import Requirement
from triz_dss.engine.domains import DOMAIN_TERMS
from triz_dss.engine.facts import EDITABLE_FACTS, apply_overrides
from triz_dss.engine.matching import DEFAULT_FUZZY_THRESHOLD
from triz_dss.engine.measurements import MEASURES, task_requirements
from triz_dss.engine.normalization import normalized_fact
from triz_dss.engine.questions import missing_questions
from triz_dss.engine.ranking import DEFAULT_WEIGHTS, MINIMIZED
from triz_dss.engine.selection import DEFAULT_THRESHOLD
from triz_dss.engine.task_model import (
    TaskModel,
    build_task_model,
    summarize_task_model,
)
from triz_dss.engine.text import analyze
from triz_dss.engine.workflow import WorkflowResult, reassess, reweight, solve
from triz_dss.evaluation_dialog import DETAIL_FIELDS, EvaluationDialog
from triz_dss.infrastructure import knowledge_catalog, knowledge_quality
from triz_dss.infrastructure.construction_repository import load_constructions
from triz_dss.infrastructure.domain_repository import load_domain_terms
from triz_dss.infrastructure.expert_knowledge import load_expert_knowledge
from triz_dss.infrastructure.hardware import HardwareReport
from triz_dss.infrastructure.knowledge_import import knowledge_statistics
from triz_dss.infrastructure.local_ai import resolve_api_key
from triz_dss.infrastructure.matrix import lookup_matrix
from triz_dss.infrastructure.models import Principle
from triz_dss.infrastructure.preferences import load_preferences, save_analysis_mode
from triz_dss.infrastructure.rule_editor import (
    applicable_questions,
    enabled_fact_questions,
    workbook_scenario_questions,
)
from triz_dss.infrastructure.seed import PARAMETERS, PRINCIPLES
from triz_dss.infrastructure.settings import (
    load_fuzzy_threshold,
    load_threshold,
    load_weights,
    save_fuzzy_threshold,
    save_threshold,
    save_weights,
)
from triz_dss.infrastructure.workbook_data import load_workbook_lexicon
from triz_dss.infrastructure.xlsx_dictionary import load_aliases
from triz_dss.infrastructure.xlsx_scenarios import scenario_prompts
from triz_dss.style import COLORS, STYLE, apply_theme
from triz_dss.ui.background import Background, Steps
from triz_dss.ui.background_task import BackgroundTask
from triz_dss.ui.local_ai import LocalAITab
from triz_dss.ui.widgets.fact_card import FactCard


class NoticeLabel(QLabel):
    """Строка состояния, которая показывается только при непустом тексте."""

    def setText(self, text: str) -> None:
        super().setText(text)
        self.setVisible(bool(text.strip()))


def _calculate(
    engine: Engine | None, improving: int | None, worsening: int | None,
    facts: dict[str, object], **options: Any,
) -> tuple[WorkflowResult, Any, dict[int, str]]:
    matrix = rules = templates = None
    names = {}
    if engine is not None:
        with Session(engine) as db:
            if improving is not None and worsening is not None:
                matrix = lookup_matrix(db, improving, worsening)
            rules, templates = load_expert_knowledge(db)
            names = {p.id: p.name for p in db.query(Principle)}
    result = solve(facts, matrix, mandatory_constraints_present=False,
                   rules=rules, templates=templates, **options)
    return result, matrix, names


def _load_questions(
    engine: Engine, facts: dict[str, object], previous: dict[str, Any],
    available: set[str], keys: set[str],
) -> tuple[set[str], list[tuple[str, str]], dict[str, dict[str, Any]]]:
    specs: dict[str, dict[str, Any]] = {}
    questions: list[tuple[str, str]] = []
    with Session(engine) as db:
        if facts.get("object") and facts.get("domain"):
            keys = enabled_fact_questions(db, facts).intersection(available)
        scenario_questions = workbook_scenario_questions(db, facts, matched_only=True)
        active_scenarios = {key for key, _ in scenario_questions}
        current = {key: value for key, value in previous.items()
                   if value is not Skip.NA and (not key.startswith("workbook_") or key in active_scenarios)}
        questions += scenario_prompts(db, {**facts, **current})
        questions += scenario_questions + applicable_questions(db, {**facts, **current}, specs)
    return keys, questions, specs


ROUND_HINT = "Ответьте на вопросы и нажмите «Продолжить»."


class QuestionLabel(QLabel):
    def __init__(self, text: str) -> None:
        super().__init__()
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setText(text)
        self.setWordWrap(True)
        self.setObjectName("clarificationQuestion")

    def sizeHint(self) -> QSize:
        # QFormLayout ограничивает ширину подписи её sizeHint даже над полем.
        size = super().sizeHint()
        size.setWidth(self.fontMetrics().horizontalAdvance(self.text()) + 4)
        return size


class MainWindow(QMainWindow):
    def __init__(self, engine: Engine | None = None) -> None:
        super().__init__()
        self.engine = engine
        self.background = Background(self)
        self.background.failed.connect(self._analysis_failed)
        self._legacy_deterministic_view = False
        self._applying_default_mode = False
        self.hardware_report: HardwareReport | None = None
        self._hardware_task = BackgroundTask(self)
        self._hardware_task.succeeded.connect(self._apply_hardware_report)
        self._hardware_task.failed.connect(self._hardware_failed)
        self.last_result: WorkflowResult | None = None
        self.last_task_model: TaskModel | None = None
        self.last_deterministic_analysis: deterministic_solver.DeterministicAnalysis | None = None
        self.clarification_round = 0
        self.asked_clarification_parameters: list[str] = []
        self.scores: dict[str, dict[str, float | str]] = {}
        self.effects: dict[str, tuple[float, float, float]] = {}
        self.confirmations: dict[str, dict[str, bool]] = {}
        self.requirements: tuple[Requirement, ...] = ()
        self.conflicts = ""
        self.skipped_labels: list[str] = []
        self.unknown_context: list[str] = []
        self.principle_names = dict(enumerate(PRINCIPLES, 1))
        self.last_matrix_message = ""
        self.solution_measurements: dict[str, dict[str, Decimal]] = {}
        self.solution_choices: dict[str, str] = {}
        self.numeric_requirements: tuple[Requirement, ...] = ()
        self.excluded_solution_messages: list[str] = []
        self.setWindowTitle("TRIZ DSS — Анализ задачи")
        available = self.screen().availableGeometry()
        self.resize(min(1360, available.width() - 24), min(880, available.height() - 56))
        self.input = QTextEdit()
        self.input.setMinimumHeight(88)
        self.input.setMaximumHeight(150)
        self.input.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        self.input.setAcceptRichText(False)
        self.input.setPlaceholderText("Опишите задачу на русском языке")
        self.input.setAccessibleName("Текст задачи")
        self.output = QTextBrowser()
        self.output.setOpenLinks(False)
        self.output.setOpenExternalLinks(False)
        self.output.anchorClicked.connect(self._result_link)
        self.answers: dict[str, BooleanAnswer] = {}
        self.server_form = QFormLayout()
        contradiction_form = QFormLayout()
        weights_form = QFormLayout()
        thresholds_form = QFormLayout()
        for form in (contradiction_form, weights_form, thresholds_form):
            form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.overrides: dict[str, QLineEdit] = {}
        self.custom_answers: dict[str, BooleanAnswer | TypedAnswer] = {}
        self.same_questions: dict[str, str] = {}
        self.custom_form = QFormLayout()
        self.fact_cards: dict[str, FactCard] = {}
        self.suppressed_facts: set[str] = set()
        self.last_analysis_facts: dict[str, object] = {}
        self.ai_edited_fields: set[str] = set()
        self.ai_suggested_fields: dict[str, str] = {}
        fact_fields: tuple[tuple[str, str], ...] = (
            ("domain", "Предметная область"),
            ("object", "Объект"),
            ("component", "Компонент"),
            ("goal", "Цель"),
            ("resources", "Доступные ресурсы"),
            ("limits", "Недопустимые изменения"),
        )
        extra_fact_fields = (
            ("conditions", "Условия задачи"),
            ("technical_contradiction", "Техническое противоречие"),
            ("physical_contradiction", "Физическое противоречие"),
            ("ideal_result", "Идеальный конечный результат"),
        )
        fact_fields = (*fact_fields, *extra_fact_fields)
        for key, label in fact_fields:
            field = QLineEdit()
            field.setPlaceholderText("Уточните при необходимости")
            field.setMinimumWidth(0)
            field.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self.overrides[key] = field
            if key == "domain":
                self.domain_choice = QComboBox()
                self.domain_choice.setEditable(True)
                self.domain_choice.setSizeAdjustPolicy(
                    QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
                )
                self.domain_choice.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
                self.domain_choice.setMinimumWidth(0)
                self.domain_choice.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                self.domain_choice.setLineEdit(field)
                completer = QCompleter(self.domain_choice.model(), self.domain_choice)
                completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
                self.domain_choice.setCompleter(completer)
        facts_layout = QVBoxLayout()
        facts_layout.setContentsMargins(0, 0, 0, 0)
        facts_layout.setSpacing(8)
        extra_fact_keys = {
            "component", "resources", "limits", "conditions",
            "technical_contradiction", "physical_contradiction", "ideal_result",
        }
        for key, label in fact_fields:
            editor = self.domain_choice if key == "domain" else self.overrides[key]
            card = FactCard(label, editor)
            card.cleared.connect(lambda key=key: self._clear_fact(key))
            self.fact_cards[key] = card
            if key in extra_fact_keys:
                card.hide()
            facts_layout.addWidget(card)
        self.extra_facts_button = QToolButton()
        self.extra_facts_button.setObjectName("extraFacts")
        self.extra_facts_button.setText("Дополнительные сведения")
        self.extra_facts_button.setCheckable(True)
        self.extra_facts_button.toggled.connect(self._toggle_extra_facts)
        facts_layout.addWidget(self.extra_facts_button)
        for key, label in (("repeated_operations", "Есть повторяющиеся вычисления?"),
                           ("variable_load", "Нагрузка меняется во времени?"),
                           ("independent_operations", "Есть независимые операции?"),
                           ("redundant_operations", "Выявлены избыточные операции?"),
                           ("precomputation_possible", "Допустим предварительный расчёт стабильных данных?")):
            answer = BooleanAnswer()
            self.answers[key] = answer
            self.server_form.addRow(QuestionLabel(label), answer)
        self.improving = QComboBox()
        self.worsening = QComboBox()
        for combo in (self.improving, self.worsening):
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            combo.addItem("Не выбрано", None)
            for index, name in enumerate(PARAMETERS, 1):
                combo.addItem(f"{index}. {name}", index)
        self.improving.setToolTip(
            "Улучшаемый параметр из 39 параметров ТРИЗ; влияет только на выбор ячейки матрицы."
        )
        self.worsening.setToolTip(
            "Параметр, который ухудшается при попытке улучшить первый; выбор необязателен."
        )
        contradiction_form.addRow("Улучшаемый параметр ТРИЗ", self.improving)
        contradiction_form.addRow("Ухудшаемый параметр ТРИЗ", self.worsening)
        initial_weights = dict(DEFAULT_WEIGHTS)
        initial_threshold = DEFAULT_THRESHOLD
        initial_fuzzy = DEFAULT_FUZZY_THRESHOLD
        settings_notice = "Стандартные веса"
        if self.engine is not None:
            try:
                with Session(self.engine) as db:
                    initial_weights = load_weights(db)
                    initial_threshold = load_threshold(db)
                    initial_fuzzy = load_fuzzy_threshold(db)
                settings_notice = "Загружены локальные настройки расчёта"
            except (ValueError, TypeError, SQLAlchemyError):
                settings_notice = "Не удалось загрузить настройки; используются стандартные"
        self.mode = QComboBox()
        self.mode.addItems(["Автоматический · стандартные веса", "Пользовательский"])
        self.mode.setCurrentIndex(int(initial_weights != DEFAULT_WEIGHTS))
        self.mode.setToolTip(
            "Автоматический режим использует стандартные веса; пользовательский — ваши значения."
        )
        weights_form.addRow("Режим оценки", self.mode)
        self.weight_fields: dict[str, QDoubleSpinBox] = {}
        self.weight_names = {"goal": "Соответствие цели", "constraints": "Ограничения",
                             "principle": "Применимость приёма", "feasibility": "Реализуемость",
                             "effectiveness": "Эффективность", "resources": "Ресурсоёмкость",
                             "complexity": "Сложность", "risks": "Риски"}
        self.weight_tooltips = {
            "goal": "Насколько решение соответствует цели задачи.",
            "constraints": "Соблюдение обязательных ограничений и запретов.",
            "principle": "Применимость выбранного приёма/метода к условиям задачи.",
            "feasibility": "Физическая и техническая реализуемость.",
            "effectiveness": "Ожидаемый эффект относительно цели.",
            "resources": "Ресурсоёмкость: 1 — максимум затрат (инверсия в rank).",
            "complexity": "Сложность реализации: 1 — максимальная сложность (инверсия в rank).",
            "risks": "Риски: 1 — максимальный риск (инверсия в rank).",
        }
        for key, label in self.weight_names.items():
            weight_field = QDoubleSpinBox()
            weight_field.setRange(0, 100)
            weight_field.setDecimals(2)
            weight_field.setValue(initial_weights[key])
            weight_field.setToolTip(self.weight_tooltips[key])
            weight_field.setAccessibleName(f"Вес критерия: {label}")
            self.weight_fields[key] = weight_field
            weights_form.addRow(f"Вес: {label}", weight_field)
        self.custom_weights = dict(initial_weights)
        self.threshold_field = QDoubleSpinBox()
        self.threshold_field.setRange(0, 1)
        self.threshold_field.setDecimals(2)
        self.threshold_field.setSingleStep(0.05)
        self.threshold_field.setValue(initial_threshold)
        self.threshold_field.setToolTip("Минимальный балл применимости приёма от 0 до 1")
        self.threshold_field.setAccessibleName("Порог применимости приёма")
        thresholds_form.addRow("Порог применимости приёма", self.threshold_field)
        self.threshold_field.valueChanged.connect(self._threshold_changed)
        self.fuzzy_threshold_field = QDoubleSpinBox()
        self.fuzzy_threshold_field.setRange(0.5, 1)
        self.fuzzy_threshold_field.setDecimals(2)
        self.fuzzy_threshold_field.setSingleStep(0.01)
        self.fuzzy_threshold_field.setValue(initial_fuzzy)
        self.fuzzy_threshold_field.setToolTip(
            "Минимальное сходство для нечёткого сопоставления слов и фраз (0,5–1)"
        )
        self.fuzzy_threshold_field.setAccessibleName("Порог нечёткого сопоставления")
        thresholds_form.addRow("Порог нечёткого сопоставления", self.fuzzy_threshold_field)
        self.fuzzy_threshold_field.valueChanged.connect(self._fuzzy_changed)
        self.mode.activated.connect(self._select_mode)
        reset_weights = QPushButton("Восстановить стандартные веса")
        reset_weights.clicked.connect(self.reset_weights)
        reset_weights.setToolTip("Вернуть стандартные веса всех восьми критериев.")
        self.reset_weights_button = reset_weights
        self.reset_all_button = QPushButton("Восстановить стандартные значения")
        self.reset_all_button.clicked.connect(self.reset_all_settings)
        self.reset_all_button.setToolTip(
            "Вернуть стандартные веса, порог применимости и порог сопоставления."
        )
        save_weights_button = QPushButton("Сохранить веса")
        save_weights_button.setEnabled(self.engine is not None)
        save_weights_button.clicked.connect(self.save_weights)
        save_threshold_button = QPushButton("Сохранить порог")
        save_threshold_button.setEnabled(self.engine is not None)
        save_threshold_button.clicked.connect(self.save_threshold)
        save_fuzzy_button = QPushButton("Сохранить порог сопоставления")
        save_fuzzy_button.setEnabled(self.engine is not None)
        save_fuzzy_button.clicked.connect(self.save_fuzzy_threshold)
        self.save_all_button = QPushButton("Сохранить настройки расчёта")
        self.save_all_button.setObjectName("primary")
        self.save_all_button.setEnabled(self.engine is not None)
        self.save_all_button.clicked.connect(self.save_all_settings)
        self.save_weights_button = save_weights_button
        self.save_threshold_button = save_threshold_button
        self.save_fuzzy_button = save_fuzzy_button
        self.weights_sum_label = QLabel("")
        self.weights_sum_label.setObjectName("hint")
        self.weights_sum_label.setWordWrap(True)
        self.weights_status = QLabel(settings_notice)
        self.weights_status.setWordWrap(True)
        button = QPushButton("Проанализировать задачу")
        button.setAccessibleName("Проанализировать задачу")
        button.setObjectName("primary")
        button.clicked.connect(self.analyze_task)
        self.analyze_button = button
        solve_button = QPushButton("Сформировать решения")
        solve_button.setAccessibleName("Сформировать решения")
        solve_button.clicked.connect(self.solve_action)
        self.solve_button = solve_button
        measurement_button = QPushButton("Внести измерение для решения")
        measurement_button.clicked.connect(lambda: self.enter_solution_measurement())
        self.measurement_button = measurement_button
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
        task_group = QGroupBox("Описание задачи")
        task_layout = QVBoxLayout(task_group)
        task_layout.addWidget(self.input)
        actions = QHBoxLayout()
        actions.setSpacing(8)
        actions.addWidget(button)
        actions.addStretch(1)
        task_layout.addLayout(actions)
        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel("Режим:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("ИИ · Qwen", "ai")
        self.mode_combo.addItem("Без ИИ", "no_ai")
        self.mode_combo.setCurrentIndex(0)
        try:
            saved_mode = load_preferences().analysis_mode
        except OSError:
            saved_mode = None
        if saved_mode == MODE_NO_AI:
            self.mode_combo.setCurrentIndex(1)
        self.mode_combo.setAccessibleName("Режим анализа задачи")
        self.mode_combo.currentIndexChanged.connect(self._mode_changed)
        mode_row.addWidget(self.mode_combo, 1)
        task_layout.addLayout(mode_row)

        questions_group = QGroupBox("Сведения о задаче")
        questions_layout = QVBoxLayout(questions_group)
        hint = QLabel("Проверьте распознанные сведения. «×» убирает факт из текущего анализа.")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        questions_layout.addWidget(hint)
        questions_layout.addLayout(facts_layout)
        self.history: list[list[str]] = []
        self.round_keys: list[str] = []
        self.question_meta: dict[str, tuple[str, str]] = {}
        self.server_keys: set[str] = set()
        self.question_card = QFrame()
        self.question_card.setObjectName("questionCard")
        question_layout = QVBoxLayout(self.question_card)
        question_layout.setContentsMargins(14, 12, 14, 12)
        question_layout.setSpacing(8)
        question_top = QHBoxLayout()
        self.question_header = QLabel()
        self.question_header.setObjectName("questionHeader")
        question_top.addWidget(self.question_header)
        question_top.addStretch(1)
        self.question_category = QLabel()
        self.question_category.setObjectName("questionCategory")
        question_top.addWidget(self.question_category)
        question_layout.addLayout(question_top)
        self.question_reason = QLabel()
        self.question_reason.setObjectName("hint")
        self.question_reason.setWordWrap(True)
        question_layout.addWidget(self.question_reason)
        for rows in (self.custom_form, self.server_form):
            rows.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
            question_layout.addLayout(rows)
        self.finished = QLabel("Можно вернуться и изменить ответ.")
        self.finished.setWordWrap(True)
        question_layout.addWidget(self.finished)
        navigation = QHBoxLayout()
        self.back_button = QPushButton("Назад")
        self.back_button.setAccessibleName("Предыдущий раунд")
        self.back_button.clicked.connect(self._previous_question)
        self.next_button = QPushButton("Продолжить")
        self.next_button.setAccessibleName("Отправить ответы раунда и продолжить")
        self.next_button.setObjectName("primary")
        self.next_button.clicked.connect(self._next_question)
        self.finish_questions = QPushButton("Завершить досрочно")
        self.finish_questions.clicked.connect(self.solve_action)
        navigation.addWidget(self.back_button)
        navigation.addWidget(self.next_button)
        question_layout.addLayout(navigation)
        question_layout.addWidget(self.finish_questions)
        self.question_card.hide()

        root = QWidget()
        root.setObjectName("root")
        self.setStyleSheet(STYLE)
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setObjectName("workspace")
        self.splitter.setAccessibleName("Рабочая область")
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(8)
        layout.addWidget(self.splitter, 1)
        left_panel = QWidget()
        left_panel.setObjectName("leftPanel")
        left_panel.setMinimumWidth(340)
        self.left_panel = left_panel
        self._sidebar_collapsed = False
        self._sidebar_sizes = [470, 770]
        left = QVBoxLayout(left_panel)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(12)
        self.splitter.addWidget(left_panel)
        facts_page = QWidget()
        stack = QVBoxLayout(facts_page)
        stack.setSizeConstraint(QLayout.SizeConstraint.SetDefaultConstraint)
        stack.setContentsMargins(0, 0, 0, 0)
        stack.setSpacing(12)
        stack.addWidget(questions_group)
        stack.addStretch()
        scroll = QScrollArea()
        scroll.setObjectName("taskScroll")
        scroll.setMinimumWidth(300)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        scroll.setWidgetResizable(True)
        scroll.setWidget(facts_page)
        left.addWidget(task_group, 3)
        left.addWidget(scroll, 4)
        action_bar = QFrame()
        action_bar.setObjectName("actionBar")
        action_layout = QVBoxLayout(action_bar)
        action_layout.setContentsMargins(0, 0, 0, 0)
        action_layout.setSpacing(6)
        action_hint = QLabel("Можно ответить на вопросы или сразу сформировать решения.")
        action_hint.setObjectName("hint")
        action_hint.setWordWrap(True)
        self.action_hint = action_hint
        action_layout.addWidget(action_hint)
        solve_button.setObjectName("primary")
        solve_button.setMinimumHeight(44)
        action_layout.addWidget(solve_button)
        left.addWidget(action_bar)

        results = QWidget()
        results_layout = QVBoxLayout(results)
        results_layout.setContentsMargins(20, 20, 20, 18)
        results_layout.setSpacing(12)
        self.notice = NoticeLabel("Опишите задачу и нажмите «Проанализировать задачу».")
        self.notice.setObjectName("status")
        self.notice.setWordWrap(True)
        results_layout.addWidget(self.notice)
        self.ai_progress_holder = QVBoxLayout()
        self.ai_progress_holder.setContentsMargins(0, 0, 0, 0)
        results_layout.addLayout(self.ai_progress_holder)
        self.output.setPlaceholderText(
            "Здесь появятся характеристики задачи, противоречия и рекомендации."
        )
        self.output.document().setDocumentMargin(12)
        self.ai_results_holder = QVBoxLayout()
        self.ai_results_holder.setContentsMargins(0, 0, 0, 0)
        results_layout.addLayout(self.ai_results_holder, 1)
        self.details_button = QPushButton("Показать обоснование и расчёт")
        self.details_button.setCheckable(True)
        self.details_button.toggled.connect(self._toggle_details)
        self.details_button.hide()
        results_layout.addWidget(self.details_button)
        rating_actions = QHBoxLayout()
        self.evaluate_button = QPushButton("Оценить решение")
        self.evaluate_button.setEnabled(False)
        self.evaluate_button.setMinimumHeight(36)
        self.evaluate_button.clicked.connect(lambda: self.evaluate_solution())
        measurement_button.setText("Внести измерение")
        measurement_button.setMinimumHeight(36)
        rating_actions.addWidget(self.evaluate_button)
        rating_actions.addWidget(measurement_button)
        results_layout.addLayout(rating_actions)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["Приём", "Оценка", "Отбор", "Матрица", "Правила", "Область", "Факты"]
        )
        self.table.verticalHeader().hide()
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.cellDoubleClicked.connect(self.show_reason)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setToolTip("Прочерк означает отсутствие данных. Двойной щелчок открывает причины отбора.")
        self.table.setAccessibleName("Оценки сорока приёмов")
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0, 220)

        settings_page = QWidget()
        settings_layout = QVBoxLayout(settings_page)
        settings_layout.setContentsMargins(20, 20, 20, 20)
        settings_layout.setSpacing(12)
        settings_heading = QLabel("Параметры расчёта")
        settings_heading.setObjectName("heading")
        settings_layout.addWidget(settings_heading)
        settings_hint = QLabel(
            "Настройки сгруппированы по смыслу. Выбор ячейки матрицы необязателен; "
            "неизвестные значения не считаются нулём."
        )
        settings_hint.setObjectName("hint")
        settings_hint.setWordWrap(True)
        settings_layout.addWidget(settings_hint)

        contradiction_group = QGroupBox("Параметры противоречия ТРИЗ")
        contradiction_layout = QVBoxLayout(contradiction_group)
        contradiction_layout.setContentsMargins(12, 12, 12, 12)
        contradiction_layout.addLayout(contradiction_form)
        settings_layout.addWidget(contradiction_group)

        weights_group = QGroupBox("Режим оценки и веса критериев")
        weights_group_layout = QVBoxLayout(weights_group)
        weights_group_layout.setContentsMargins(12, 12, 12, 12)
        weights_group_layout.addLayout(weights_form)
        weights_group_layout.addWidget(self.weights_sum_label)
        weights_note = QLabel(
            "Сумма весов влияет на масштаб балла; при всех нулевых весах расчёт "
            "решений невозможен. Для ресурсоёмкости, сложности и рисков 1 — максимум "
            "затрат/сложности/риска; инверсию выполняет rank."
        )
        weights_note.setObjectName("hint")
        weights_note.setWordWrap(True)
        weights_group_layout.addWidget(weights_note)
        settings_layout.addWidget(weights_group)

        thresholds_group = QGroupBox("Пороги применимости и сопоставления")
        thresholds_group_layout = QVBoxLayout(thresholds_group)
        thresholds_group_layout.setContentsMargins(12, 12, 12, 12)
        thresholds_group_layout.addLayout(thresholds_form)
        thresholds_hint = QLabel(
            "Порог применимости отсекает приёмы с баллом ниже значения; порог "
            "нечёткого сопоставления (0,5–1) управляет сходством слов и фраз."
        )
        thresholds_hint.setObjectName("hint")
        thresholds_hint.setWordWrap(True)
        thresholds_group_layout.addWidget(thresholds_hint)
        settings_layout.addWidget(thresholds_group)

        actions_group = QGroupBox("Сохранение настроек")
        actions_layout = QVBoxLayout(actions_group)
        actions_layout.setContentsMargins(12, 12, 12, 12)
        actions_layout.setSpacing(8)
        primary_actions = QHBoxLayout()
        primary_actions.addWidget(self.save_all_button)
        primary_actions.addWidget(self.reset_all_button)
        primary_actions.addStretch(1)
        actions_layout.addLayout(primary_actions)
        secondary_actions = QHBoxLayout()
        secondary_actions.addWidget(save_weights_button)
        secondary_actions.addWidget(save_threshold_button)
        secondary_actions.addWidget(save_fuzzy_button)
        secondary_actions.addWidget(reset_weights)
        secondary_actions.addStretch(1)
        actions_layout.addLayout(secondary_actions)
        actions_layout.addWidget(self.weights_status)
        settings_layout.addWidget(actions_group)
        settings_layout.addStretch()

        self.local_ai = LocalAITab(
            lambda: self.input.toPlainText(),
            embedded=True,
            edits_provider=self._ai_edits,
            task_card_handler=self._apply_ai_task_card,
            notice_label=self.notice,
            database_path=(
                str(self.engine.url.database)
                if self.engine is not None and self.engine.url.database
                else None
            ),
        )
        self.local_ai.provider_combo.currentIndexChanged.connect(self._update_ai_label)
        self._update_ai_label()
        self.ai_progress_holder.addWidget(self.local_ai.progress_widget)
        self.ai_results_holder.addWidget(self.local_ai.results_widget)
        # Вопросы и решения находятся в одной прокручиваемой области «Результатов»:
        # структурированная карточка вопросов и уточнения ИИ идут перед решениями.
        self.local_ai.embed_question_card(self.question_card)
        self.local_ai.embed_solutions_widget(self.output)

        knowledge_page = QWidget()
        knowledge_layout = QVBoxLayout(knowledge_page)
        knowledge_layout.setContentsMargins(12, 12, 12, 12)
        knowledge_layout.setSpacing(8)
        knowledge_heading = QLabel("База знаний")
        knowledge_heading.setObjectName("heading")
        knowledge_layout.addWidget(knowledge_heading)
        self.knowledge_tabs = QTabWidget()
        self.knowledge_tabs.setObjectName("knowledgeTabs")
        self.knowledge_tabs.setAccessibleName("Разделы базы знаний")
        self.catalog_page = QWidget()
        catalog_page = self.catalog_page
        catalog_layout = QVBoxLayout(catalog_page)
        catalog_layout.setContentsMargins(8, 8, 8, 8)
        catalog_layout.setSpacing(10)
        knowledge_hint = QLabel("Правила, шаблоны, приёмы, конструкции и словари "
                                "хранятся локально.")
        knowledge_hint.setObjectName("hint")
        knowledge_hint.setWordWrap(True)
        catalog_layout.addWidget(knowledge_hint)
        self.knowledge_stats_label = QLabel("")
        self.knowledge_stats_label.setObjectName("hint")
        self.knowledge_stats_label.setWordWrap(True)
        catalog_layout.addWidget(self.knowledge_stats_label)
        self.knowledge_manage_button = QPushButton("Управление знаниями")
        self.knowledge_manage_button.setToolTip(
            "Статистика, поиск, импорт пакетов, дубликаты, резервные копии и история знаний"
        )
        self.knowledge_manage_button.clicked.connect(self.open_knowledge_manager)
        constructions_button = QPushButton("Языковые конструкции")
        constructions_button.setEnabled(self.engine is not None)
        constructions_button.clicked.connect(self.edit_constructions)
        effects_button = QPushButton("Физические эффекты")
        effects_button.clicked.connect(self.open_effects)
        self.import_button = DictionaryButton(engine)
        self.import_button.imported.connect(self._dictionary_changed)
        catalog_actions = QGridLayout()
        catalog_actions.setHorizontalSpacing(8)
        catalog_actions.setVerticalSpacing(8)
        catalog_actions.setColumnStretch(0, 1)
        catalog_actions.setColumnStretch(1, 1)
        self.catalog_buttons = (
            self.knowledge_manage_button,
            self.import_button,
            edit_button,
            rules_button,
            principles_button,
            domains_button,
            constructions_button,
            effects_button,
        )
        for index, action in enumerate(self.catalog_buttons):
            action.setMinimumHeight(36)
            action.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
            )
            action.setMinimumWidth(0)
            catalog_actions.addWidget(action, index // 2, index % 2)
        self.catalog_actions = catalog_actions
        self._catalog_columns = 2
        catalog_layout.addLayout(catalog_actions)
        catalog_layout.addStretch(1)
        catalog_page.installEventFilter(self)
        catalog_scroll = QScrollArea()
        catalog_scroll.setFrameShape(QFrame.Shape.NoFrame)
        catalog_scroll.setWidgetResizable(True)
        catalog_scroll.setWidget(catalog_page)
        self.knowledge_tabs.addTab(catalog_scroll, "Каталог и знания")
        settings_scroll = QScrollArea()
        settings_scroll.setFrameShape(QFrame.Shape.NoFrame)
        settings_scroll.setWidgetResizable(True)
        settings_scroll.setWidget(self.local_ai.settings_widget)
        self.knowledge_tabs.addTab(settings_scroll, "Настройки ИИ")
        self.knowledge_tabs.currentChanged.connect(self._knowledge_tab_changed)
        knowledge_layout.addWidget(self.knowledge_tabs, 1)

        settings_scroll_old = QScrollArea()
        settings_scroll_old.setObjectName("pageScroll")
        settings_scroll_old.setFrameShape(QFrame.Shape.NoFrame)
        settings_scroll_old.setWidgetResizable(True)
        settings_scroll_old.setWidget(settings_page)
        self.sidebar_toggle = QPushButton("Скрыть панель")
        self.sidebar_toggle.setObjectName("sidebarToggle")
        self.sidebar_toggle.setAccessibleName("Свернуть или развернуть левую панель")
        self.sidebar_toggle.setToolTip("Свернуть/развернуть левую панель (Ctrl+B)")
        self.sidebar_toggle.clicked.connect(self._toggle_sidebar)
        self.tabs = QTabWidget()
        self.tabs.setObjectName("workspaceTabs")
        self.tabs.tabBar().setObjectName("workspaceBar")
        self.tabs.setAccessibleName("Разделы рабочей области")
        self.tabs.setDocumentMode(True)
        self.tabs.setMinimumWidth(400)
        self.results_page = results
        self.tabs.addTab(results, "Результаты")
        self.local_ai.question_ready.connect(self._show_ai_questions)
        self.tabs.addTab(self.table, "40 приёмов")
        self.tabs.setTabEnabled(1, False)
        self.tabs.addTab(settings_scroll_old, "Матрица и оценка")
        self.tabs.addTab(knowledge_page, "База знаний")
        self.tabs.setCornerWidget(
            self.sidebar_toggle, Qt.Corner.TopRightCorner
        )
        self.splitter.addWidget(self.tabs)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([min(470, max(340, self.width() - 600)), 770])
        self._refresh_domains()
        self._hide_server_questions()
        self.domain_choice.activated.connect(self._domain_selected)
        self.input.textChanged.connect(self._on_task_text_changed)
        for weight_field in self.weight_fields.values():
            weight_field.valueChanged.connect(self._weights_changed)
        for key, override_field in self.overrides.items():
            override_field.textChanged.connect(self._invalidate_results)
            override_field.textChanged.connect(
                lambda _text, key=key: self.ai_edited_fields.add(key)
            )
        for key in ("domain", "object", "goal"):
            self.overrides[key].textChanged.connect(self._clear_custom_questions)
        for key in ("domain", "object"):
            self.overrides[key].textChanged.connect(self._hide_server_questions)
        for key, answer in self.answers.items():
            answer.currentIndexChanged.connect(lambda _index, key=key: self._question_changed(key))
        for answer_field in (self.improving, self.worsening):
            answer_field.currentIndexChanged.connect(self._invalidate_display)
        self.overrides["limits"].setToolTip(
            "Разделяйте условия точкой с запятой. Для пожелания начните с «Желательно»."
        )
        self.db_badge = QLabel("Локальная база" if engine is not None else "Демо-режим")
        self.db_badge.setObjectName("hint")
        self.db_badge.setToolTip(
            "Работает локальная SQLite-база знаний" if engine is not None
            else "Окно запущено без базы знаний, доступны встроенные сценарии"
        )
        self.statusBar().addPermanentWidget(self.db_badge)
        self.statusBar().setSizeGripEnabled(False)
        self.statusBar().hide()
        self.shortcuts: list[QShortcut] = []
        self._install_shortcuts()
        self._apply_mode_ui(self._is_ai_mode())
        self._update_weights_sum()
        self._refresh_knowledge_stats()

    def _set_status(self, message: str) -> None:
        bar = self.statusBar()
        if message:
            bar.show()
            bar.showMessage(message)
        else:
            bar.hide()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if (
            watched is getattr(self, "catalog_page", None)
            and event.type() == QEvent.Type.Resize
        ):
            self._reflow_catalog_buttons()
        return super().eventFilter(watched, event)

    def _reflow_catalog_buttons(self) -> None:
        """Разложить кнопки «Базы знаний» по сетке так, чтобы они не обрезались."""
        buttons = getattr(self, "catalog_buttons", ())
        layout = getattr(self, "catalog_actions", None)
        page = getattr(self, "catalog_page", None)
        if not buttons or layout is None or page is None:
            return
        margins = layout.contentsMargins()
        available = (
            page.width()
            - margins.left()
            - margins.right()
            - 2 * 8  # внешние поля catalog_layout
        )
        max_needed = max(button.minimumSizeHint().width() for button in buttons)
        spacing = layout.horizontalSpacing()
        columns = 2 if available >= max_needed * 2 + spacing else 1
        if columns == self._catalog_columns and layout.count() == len(buttons):
            return
        for button in buttons:
            layout.removeWidget(button)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 1 if columns > 1 else 0)
        for index, button in enumerate(buttons):
            layout.addWidget(button, index // columns, index % columns)
        self._catalog_columns = columns

    def _toggle_sidebar(self) -> None:
        if not self._sidebar_collapsed:
            self._sidebar_sizes = self.splitter.sizes()
            self._sidebar_collapsed = True
            self.left_panel.hide()
            self.sidebar_toggle.setText("Показать панель")
            total = sum(self._sidebar_sizes) or 1200
            self.splitter.setSizes([0, total])
        else:
            self._sidebar_collapsed = False
            self.left_panel.show()
            self.sidebar_toggle.setText("Скрыть панель")
            self.splitter.setSizes(self._sidebar_sizes or [470, 770])

    def _update_ai_label(self) -> None:
        local = self.local_ai.provider_combo.currentData() == LLMProvider.local.value
        self.mode_combo.setItemText(0, "ИИ · Qwen" if local else "ИИ · облако")

    def _is_ai_mode(self) -> bool:
        return bool(self.mode_combo.currentData() != "no_ai")

    def _ai_ui_active(self) -> bool:
        """Активен ли реальный ИИ-режим (legacy-вызовы run_analysis его не включают)."""
        return self._is_ai_mode() and not self._legacy_deterministic_view

    def _apply_mode_ui(self, ai: bool) -> None:
        self.output.setVisible(not ai)
        self.solve_button.setVisible(not ai)
        self.action_hint.setVisible(not ai)
        self.evaluate_button.setVisible(not ai)
        self.measurement_button.setVisible(not ai)
        if ai:
            self.details_button.hide()
            self.question_card.hide()
            self.local_ai.set_panels_visible(True)
        else:
            self.question_card.hide()
            self.local_ai.set_panels_visible(False)

    def _activate_results_questions(self, widget: QWidget) -> None:
        """Показать «Результаты» и прокрутить к видимым вопросам."""
        self.tabs.setCurrentIndex(0)
        scroll = self.local_ai.results_widget
        scroll.show()
        if widget.isHidden():
            widget.show()
        scroll.ensureWidgetVisible(widget, 0, 0)
        scroll.verticalScrollBar().setValue(0)

    def _show_ai_questions(self) -> None:
        """Активировать «Результаты» при появлении вопросов ИИ (в т.ч. при скрытой левой панели)."""
        if not self._ai_ui_active():
            return
        self.question_card.hide()
        self.local_ai.questions_widget.show()
        self._activate_results_questions(self.local_ai.questions_widget)

    def _clear_deterministic_view_state(self) -> None:
        """Сбросить старый детерминированный опросник/результат при смене режима."""
        self.background.cancel()
        self._clear_custom_questions()
        self._hide_server_questions()
        self.history.clear()
        self.round_keys = []
        self.question_card.hide()
        self.last_result = None
        self.last_deterministic_analysis = None
        self.last_task_model = None
        self.last_analysis_facts.clear()
        self.requirements = ()
        self.conflicts = ""
        self.skipped_labels = []
        self.unknown_context = []
        self.last_matrix_message = ""
        self.scores.clear()
        self.effects.clear()
        self.confirmations.clear()
        self.solution_measurements.clear()
        self.ai_edited_fields.clear()
        self.ai_suggested_fields.clear()
        self.suppressed_facts.clear()
        self.improving.setCurrentIndex(0)
        self.worsening.setCurrentIndex(0)
        self._clear_stale_view()
        self.output.clear()
        self.numeric_requirements = ()
        self.excluded_solution_messages.clear()
        self.evaluate_button.setEnabled(False)

    def _clear_ai_autofill_for_no_ai(self) -> None:
        """Убрать незаффиксированные ИИ-подсказки из полей при переходе в «Без ИИ»."""
        for key, suggested in list(self.ai_suggested_fields.items()):
            if key in self.ai_edited_fields:
                continue
            field = self.overrides.get(key)
            if field is None:
                continue
            if field.text().strip() == suggested.strip():
                with QSignalBlocker(field):
                    field.clear()
                if key == "domain":
                    with QSignalBlocker(self.domain_choice):
                        self.domain_choice.setCurrentIndex(-1)
        self.ai_suggested_fields.clear()
        self.ai_edited_fields.clear()
        self.last_analysis_facts.clear()
        self._update_fact_statuses()

    def _enter_legacy_deterministic(self) -> None:
        """Прямой вызов run_analysis/run_solutions из тестов работает как legacy."""
        self._legacy_deterministic_view = True
        self._apply_mode_ui(False)

    def _activate_ai_ui(self) -> None:
        self._legacy_deterministic_view = False
        self._clear_deterministic_view_state()
        self._apply_mode_ui(True)

    def _mode_changed(self, _index: int = 0) -> None:
        self._legacy_deterministic_view = False
        if not self._applying_default_mode:
            try:
                save_analysis_mode(
                    MODE_NO_AI if self.mode_combo.currentData() == "no_ai" else MODE_AI
                )
            except OSError:
                pass
        if self._is_ai_mode():
            self._clear_deterministic_view_state()
            self._apply_mode_ui(True)
            self.notice.setText(
                "ИИ-анализ (локальный Qwen по умолчанию): введите задачу и нажмите "
                "«Проанализировать задачу»."
            )
            self._set_status("")
        else:
            self._apply_mode_ui(False)
            self._clear_ai_autofill_for_no_ai()
            self._clear_deterministic_view_state()
            self.notice.setText(
                "Режим «Без ИИ»: детерминированный расчёт по правилам, шаблонам и матрице."
            )
            self._set_status("")

    def _ask_unavailable_choice(self, problem: str) -> str:
        """Явный выбор при недоступном ИИ; автоматическая подмена режима запрещена."""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("ИИ-анализ недоступен")
        box.setText("Локальный ИИ недоступен")
        box.setInformativeText(
            f"{problem}\n\nАвтоматическая подмена режима не выполняется. "
            "Выберите действие явно."
        )
        no_ai_button = box.addButton(
            "Переключиться на «Без ИИ»", QMessageBox.ButtonRole.AcceptRole
        )
        retry_button = box.addButton("Повторить проверку", QMessageBox.ButtonRole.ActionRole)
        box.addButton("Отмена", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        clicked = box.clickedButton()
        if clicked is no_ai_button:
            return "no_ai"
        if clicked is retry_button:
            return "retry"
        return "cancel"

    def _knowledge_tab_changed(self, index: int) -> None:
        """При первом открытии «Настройки ИИ» проверить оборудование (не блокируя GUI)."""
        if index != 1 or getattr(self.local_ai, "_hardware_report", None) is not None:
            return
        self.local_ai.refresh_hardware(async_check=True)

    def start_hardware_probe(self) -> None:
        """Запустить неблокирующую проверку оборудования при старте приложения."""
        resolver = getattr(self.local_ai.backend, "hardware_report", None)
        if not callable(resolver) or self._hardware_task.busy:
            return
        self._hardware_task.start(lambda: resolver(refresh=True))

    def _hardware_failed(self, error: str) -> None:
        self._set_status("Проверка оборудования не выполнена")
        handler = getattr(self.local_ai, "_on_hardware_failed", None)
        if callable(handler):
            handler(error)

    def _apply_hardware_report(self, report: HardwareReport) -> None:
        """Обновить статус оборудования и применить режим по умолчанию без подмены."""
        if not isinstance(report, HardwareReport):
            return
        self.hardware_report = report
        handler = getattr(self.local_ai, "_on_hardware_report", None)
        if callable(handler):
            handler(report)
        try:
            saved_mode = load_preferences().analysis_mode
        except OSError:
            saved_mode = None
        try:
            saved_provider = self.local_ai._key_store.load_selected_provider()
        except OSError:
            saved_provider = None
        if saved_mode is None and saved_provider is not None:
            saved_mode = MODE_AI
        cloud_allowed = False
        key_available = False
        if saved_provider in {LLMProvider.opencode_go, LLMProvider.deepseek}:
            try:
                stored_key = self.local_ai._key_store.load(saved_provider)
            except OSError:
                stored_key = None
            key_available = bool(resolve_api_key(saved_provider, stored_key))
        cloud_configured = cloud_provider_configured(
            saved_provider, key_available=key_available
        )
        cloud_allowed = bool(
            saved_provider in {LLMProvider.opencode_go, LLMProvider.deepseek}
            and key_available
        )
        decision = choose_default_mode(
            report,
            saved_mode=saved_mode,
            saved_provider=saved_provider,
            cloud_provider=saved_provider if cloud_allowed else None,
            cloud_configured=cloud_configured,
            cloud_allowed=cloud_allowed,
        )
        if saved_mode is not None:
            if decision.warning:
                self.notice.setText(decision.warning)
            else:
                self.notice.setText(decision.reason)
            return
        if not decision.applied_default:
            return
        self._applying_default_mode = True
        try:
            if decision.mode == MODE_AI and decision.provider is not None:
                index = self.local_ai.provider_combo.findData(decision.provider.value)
                if index >= 0:
                    self.local_ai.provider_combo.setCurrentIndex(index)
                mode_index = self.mode_combo.findData("ai")
                if mode_index >= 0 and self.mode_combo.currentIndex() != mode_index:
                    self.mode_combo.setCurrentIndex(mode_index)
                self.notice.setText(decision.reason)
            else:
                mode_index = self.mode_combo.findData("no_ai")
                if mode_index >= 0:
                    self.mode_combo.setCurrentIndex(mode_index)
                self.notice.setText(
                    f"{decision.reason} {self.notice.text()}".strip()
                )
        finally:
            self._applying_default_mode = False

    def analyze_task(self) -> None:
        """Главное действие «Проанализировать задачу»: ИИ по умолчанию, «Без ИИ» явно."""
        if self.mode_combo.currentData() == "no_ai":
            self.output.show()
            self.run_analysis()
            return
        if self._legacy_deterministic_view:
            self._activate_ai_ui()
        self.tabs.setCurrentIndex(0)
        self.background.cancel()
        self.question_card.hide()
        self.round_keys = []
        self.output.hide()
        self.details_button.hide()
        problem = self.local_ai.availability_problem()
        if problem:
            choice = self._ask_unavailable_choice(problem)
            if choice == "no_ai":
                self.mode_combo.setCurrentIndex(self.mode_combo.findData("no_ai"))
                self.output.show()
                self.run_analysis()
            elif choice == "retry":
                self.analyze_task()
            return
        self.local_ai.start_analysis()

    def _ai_edits(self) -> TaskContextEdits | None:
        """Пользовательские правки и снятые факты для приоритета над моделью."""
        mapping = (
            ("domain", "domain"),
            ("object", "object"),
            ("goal", "goal"),
            ("resources", "resources"),
            ("limits", "constraints"),
            ("conditions", "conditions"),
            ("technical_contradiction", "technical_contradiction"),
            ("physical_contradiction", "physical_contradiction"),
            ("ideal_result", "ideal_result"),
        )
        values: dict[str, str] = {}
        for field_key, card_key in mapping:
            text = self.overrides[field_key].text().strip()
            if not text:
                continue
            suggested = self.ai_suggested_fields.get(field_key)
            if (
                suggested == text
                and field_key not in self.ai_edited_fields
            ):
                continue
            values[card_key] = text[:4000]
        suppressed: list[str] = []
        for key in self.suppressed_facts:
            mapped = "constraints" if key == "limits" else key
            if mapped in {"domain", "object", "goal", "conditions", "constraints",
                          "resources", "technical_contradiction",
                          "physical_contradiction", "ideal_result"}:
                suppressed.append(mapped)
        if not values and not suppressed:
            return None
        return TaskContextEdits(values=values, suppressed=suppressed)

    def _apply_ai_task_card(self, card: TaskCard) -> None:
        """Автозаполнить «Сведения о задаче», не перезаписывая ручные правки."""
        if not self._ai_ui_active():
            return
        mapping = (
            ("domain", card.domain),
            ("object", card.object),
            ("goal", card.goal),
            ("resources", "; ".join(card.resources)),
            ("limits", "; ".join(card.constraints)),
            ("conditions", "; ".join(card.conditions)),
            ("technical_contradiction", card.technical_contradiction),
            ("physical_contradiction", card.physical_contradiction),
            ("ideal_result", card.ideal_result),
        )
        for key, value in mapping:
            value = value.strip()
            if not value:
                continue
            if key in self.suppressed_facts or key in self.ai_edited_fields:
                continue
            field = self.overrides[key]
            if field.text().strip() and key not in self.ai_suggested_fields:
                continue
            if key == "domain":
                with QSignalBlocker(self.domain_choice), QSignalBlocker(field):
                    index = self.domain_choice.findText(value)
                    if index >= 0:
                        self.domain_choice.setCurrentIndex(index)
                    else:
                        self.domain_choice.setCurrentIndex(-1)
                    field.setText(value[:4000])
            else:
                with QSignalBlocker(field):
                    field.setText(value[:4000])
            self.ai_suggested_fields[key] = value[:4000]
            self.last_analysis_facts[key] = value
        self._update_fact_statuses()

    def _install_shortcuts(self) -> None:
        for sequence, slot in (
            ("Ctrl+Return", self.analyze_task),
            ("Ctrl+Shift+Return", self.solve_action),
            ("Ctrl+B", self._toggle_sidebar),
        ):
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.activated.connect(slot)
            self.shortcuts.append(shortcut)
        for index in range(4):
            shortcut = QShortcut(QKeySequence(f"Ctrl+{index + 1}"), self)
            shortcut.activated.connect(lambda index=index: self.tabs.setCurrentIndex(index))
            self.shortcuts.append(shortcut)

    def _invalidate_results(self) -> None:
        self.scores.clear()
        self.effects.clear()
        self.confirmations.clear()
        self.solution_measurements.clear()
        for key, field in self.overrides.items():
            if field.text().strip():
                self.suppressed_facts.discard(key)
        self._update_fact_statuses()
        self._invalidate_display()

    def _clear_stale_view(self) -> None:
        """Убрать старые результаты с экрана, сохранив расчёт для пересчёта весов."""
        self.details_button.hide()
        with QSignalBlocker(self.details_button):
            self.details_button.setChecked(False)
        self.table.setRowCount(0)
        self.tabs.setTabEnabled(1, False)
        self.evaluate_button.setEnabled(False)
        self.solution_choices.clear()

    def _analysis_failed(self, message: str) -> None:
        if self._ai_ui_active():
            return
        self._set_status("Ошибка анализа")
        self.output.setPlainText(f"Ошибка анализа: {message}")

    def _invalidate_display(self) -> None:
        self.background.cancel()
        self._clear_stale_view()
        ai_active = self._ai_ui_active()
        if ai_active:
            self.question_card.hide()
        if not ai_active:
            self.notice.setText("Запустите анализ или сформируйте решения.")
            self._set_status("Ожидание анализа")
        self.numeric_requirements = ()
        self.excluded_solution_messages.clear()
        if self.last_result is not None:
            self.last_result = None
            if not ai_active:
                self.output.setPlainText("Данные изменились. Сформируйте рекомендации заново.")

    def _weights(self) -> dict[str, float]:
        return {key: field.value() for key, field in self.weight_fields.items()}

    def _session_weights(self) -> dict[str, float]:
        weights = self._weights()
        box = self.custom_answers.get("session_priorities")
        choices = box.currentData() if box else None
        if isinstance(choices, list):
            for key, label in self.weight_names.items():
                if label in choices:
                    weights[key] *= 2
        return weights

    def _select_mode(self, index: int) -> None:
        if index == 0:
            self.reset_weights()
        else:
            for key, field in self.weight_fields.items():
                with QSignalBlocker(field):
                    field.setValue(self.custom_weights[key])
            self._weights_changed()
            self.mode.setCurrentIndex(1)
            self.weights_status.setText("Укажите собственные веса критериев.")

    def reset_weights(self) -> None:
        for key, field in self.weight_fields.items():
            previous = field.blockSignals(True)
            field.setValue(DEFAULT_WEIGHTS[key])
            field.blockSignals(previous)
        self._weights_changed()
        self.mode.setCurrentIndex(0)
        self._update_weights_sum()

    def reset_all_settings(self) -> None:
        """Вернуть стандартные веса и пороги, сохранив текущие данные задачи."""
        self.reset_weights()
        with QSignalBlocker(self.threshold_field):
            self.threshold_field.setValue(DEFAULT_THRESHOLD)
        with QSignalBlocker(self.fuzzy_threshold_field):
            self.fuzzy_threshold_field.setValue(DEFAULT_FUZZY_THRESHOLD)
        self._threshold_changed()
        self._update_weights_sum()
        self.weights_status.setText("Восстановлены стандартные значения настроек расчёта")

    def save_all_settings(self) -> None:
        """Сохранить веса и пороги одной транзакцией."""
        if self.engine is None:
            return
        try:
            with Session(self.engine) as db:
                save_weights(db, self._weights())
                save_threshold(db, self.threshold_field.value())
                save_fuzzy_threshold(db, self.fuzzy_threshold_field.value())
                db.commit()
        except (ValueError, TypeError, SQLAlchemyError) as exc:
            self.weights_status.setText(f"Не удалось сохранить настройки: {exc}")
            return
        self.weights_status.setText("Настройки расчёта сохранены")

    def _update_weights_sum(self) -> None:
        weights = self._weights()
        total = sum(weights.values())
        positive = sum(1 for value in weights.values() if value > 0)
        text = f"Сумма весов критериев: {total:g} · положительных весов: {positive} из 8"
        if total <= 0:
            text += " · Некорректно: укажите хотя бы один положительный вес."
        self.weights_sum_label.setText(text)
        self.weights_sum_label.setProperty("tone", "error" if total <= 0 else "")
        self.weights_sum_label.style().unpolish(self.weights_sum_label)
        self.weights_sum_label.style().polish(self.weights_sum_label)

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

    def save_threshold(self) -> None:
        if self.engine is None:
            return
        try:
            with Session(self.engine) as db:
                save_threshold(db, self.threshold_field.value())
                db.commit()
        except (ValueError, TypeError, SQLAlchemyError) as exc:
            self.weights_status.setText(f"Не удалось сохранить порог: {exc}")
            return
        self.weights_status.setText("Порог сохранён")

    def save_fuzzy_threshold(self) -> None:
        if self.engine is None:
            return
        try:
            with Session(self.engine) as db:
                save_fuzzy_threshold(db, self.fuzzy_threshold_field.value())
                db.commit()
        except (ValueError, TypeError, SQLAlchemyError) as exc:
            self.weights_status.setText(
                f"Не удалось сохранить порог сопоставления: {exc}"
            )
            return
        self.weights_status.setText("Порог сопоставления сохранён")

    def _fuzzy_changed(self) -> None:
        if self._ai_ui_active():
            return
        self._invalidate_display()
        self.last_analysis_facts.clear()
        self.output.clear()
        self._update_fact_statuses()
        self.weights_status.setText(
            "Порог сопоставления изменён. Повторите анализ задачи."
        )

    def _threshold_changed(self) -> None:
        if self._ai_ui_active():
            return
        if self.background.busy:
            self._invalidate_display()
        if self.last_result is None:
            return
        try:
            self.last_result = reassess(self.last_result, self.threshold_field.value())
        except ValueError as exc:
            self.weights_status.setText(f"Проверьте порог: {exc}")
            return
        self._render_results(self.last_result)

    def _weights_changed(self) -> None:
        self._update_weights_sum()
        if self._ai_ui_active():
            return
        if self.background.busy:
            self._invalidate_display()
        if self._weights() != DEFAULT_WEIGHTS and any(self._weights().values()):
            self.custom_weights = self._weights()
        self.mode.setCurrentIndex(int(self._weights() != DEFAULT_WEIGHTS))
        self._update_weights_sum()
        self.weights_status.setText("Веса изменены. Для сохранения нажмите «Сохранить веса»."
                                    if any(self._weights().values()) else "Все веса равны нулю.")
        if self.last_result is None:
            return
        try:
            self.last_result = reweight(self.last_result, self._session_weights())
        except ValueError:
            self._clear_stale_view()
            self.output.setPlainText("Все веса равны нулю. Укажите хотя бы один положительный вес.")
            return
        self._render_results(self.last_result)

    def _dictionary_changed(self) -> None:
        self._refresh_domains()
        self._refresh_knowledge_stats()
        self._invalidate_results()
        self._clear_custom_questions()
        self._hide_server_questions()
        self.output.clear()
        if self._ai_ui_active():
            self.notice.setText("")

    def _known_clarification_facts(self) -> dict[str, object]:
        """Факты, полученные из компактных инженерных уточнений GUI."""
        result: dict[str, object] = {}
        if not hasattr(self, "custom_answers"):
            return result
        access = self.custom_answers.get("eng_external_access")
        if access is not None:
            value = access.currentData()
            if isinstance(value, bool):
                result["external_access"] = value
        material = self.custom_answers.get("eng_pipe_material")
        if material is not None:
            value = material.currentData()
            if isinstance(value, str) and value.strip() and value not in {"Не применимо"}:
                result["pipe_material"] = value.strip()
        heat = self.custom_answers.get("eng_heat_allowed")
        if heat is not None:
            value = heat.currentData()
            if isinstance(value, bool):
                result["heat_allowed"] = value
        return result

    def _engineering_questions(self) -> list[tuple[str, str, dict[str, Any] | None]]:
        """Сформировать единый пакет инженерных уточнений для текущей модели."""
        model = self.last_task_model
        previous = {
            key: widget.currentData()
            for key, widget in self.custom_answers.items()
        }
        if model is None:
            return []
        result: list[tuple[str, str, dict[str, Any] | None]] = []
        if model.object in {"труба", "трубопровод"}:
            facts = {
                item.key
                for item in model.facts
                if item.status.value in {"confirmed", "assumption"}
            }
            if "external_access" not in facts or "eng_external_access" in previous:
                result.append(("eng_external_access", "Есть ли доступ к наружной поверхности трубы?", None))
            if "pipe_material" not in facts or "eng_pipe_material" in previous:
                result.append(("eng_pipe_material", "Из какого материала изготовлена труба?", {"kind": "text"}))
            if "heat_allowed" not in facts or "eng_heat_allowed" in previous:
                result.append(("eng_heat_allowed", "Допустимо ли локальное тепловое воздействие?", None))
        return result

    def _catalog_cards(self) -> list[dict[str, Any]]:
        try:
            db_path = (
                Path(self.engine.url.database)
                if self.engine is not None
                and self.engine.url.database
                and Path(self.engine.url.database).is_file()
                else None
            )
            return knowledge_catalog.build_cards(db_path=db_path)
        except Exception:  # noqa: BLE001 — подсказки каталога не должны ломать расчёт
            return []

    def _refresh_knowledge_stats(self) -> None:
        if self.engine is None:
            self.knowledge_stats_label.setText(
                "Демо-режим: база данных не подключена; доступны встроенные знания."
            )
            return
        try:
            with Session(self.engine) as session:
                stats = knowledge_statistics(session)
        except SQLAlchemyError:
            self.knowledge_stats_label.setText("Статистика базы знаний недоступна.")
            return
        maturity_text = ""
        try:
            snapshot = knowledge_catalog.load_catalog_snapshot(
                db_path=Path(self.engine.url.database)
                if self.engine is not None and self.engine.url.database
                else None
            )
            levels = knowledge_quality.maturity_summary(snapshot.cards)["levels"]
            maturity_text = (
                f" · справочные {levels['reference_only']} · структурированные {levels['structured']}"
                f" · пригодные к проверке {levels['rule_ready']} · экспертно подтверждённые {levels['expert_verified']}"
            )
        except Exception:  # noqa: BLE001 — статистика зрелости не должна скрывать основные числа
            maturity_text = ""
        self.knowledge_stats_label.setText(
            f"Актуальные знания: карточек {stats['base_cards'] + stats['knowledge_entries_enabled']} · "
            f"пакетов {stats['packages']} · правил {stats['production_rules_enabled']} · "
            f"шаблонов {stats['solution_templates_enabled']} · приёмов {stats['principles']} · "
            f"параметров {stats['parameters']} · ячеек матрицы {stats['matrix_cells']} · "
            f"лексика {stats['domain_keywords'] + stats['lexical_aliases'] + stats['knowledge_aliases']}"
            f"{maturity_text}"
        )

    def open_knowledge_manager(self) -> None:
        if self.engine is None:
            QMessageBox.information(
                self, "База знаний",
                "Управление знаниями доступно при запуске с локальной базой данных.",
            )
            return
        from triz_dss.ui.knowledge_dialog import KnowledgeManagerDialog

        dialog = KnowledgeManagerDialog(self.engine, self)
        dialog.exec()
        self._refresh_domains()
        self._refresh_knowledge_stats()

    def closeEvent(self, event: QCloseEvent) -> None:
        if not self.import_button.isEnabled() and self.engine is not None:
            event.ignore()
            return
        self.background.cancel()
        self.local_ai.shutdown()
        super().closeEvent(event)

    def _report_database_error(self, exc: SQLAlchemyError, *, modal: bool = True) -> None:
        message = f"Ошибка базы знаний: {exc}"
        self._set_status("Ошибка базы знаний")
        if modal:
            QMessageBox.warning(self, "Ошибка базы знаний", message)
        else:
            self.notice.setText(message)

    def _refresh_domains(self) -> None:
        names = sorted(DOMAIN_TERMS)
        if self.engine is not None:
            try:
                with Session(self.engine) as db:
                    names = sorted(load_domain_terms(db))
            except SQLAlchemyError as exc:
                self._report_database_error(exc, modal=False)
        field = self.overrides["domain"]
        current = field.text()
        with QSignalBlocker(self.domain_choice), QSignalBlocker(field):
            self.domain_choice.clear()
            self.domain_choice.addItems(names)
            self.domain_choice.setCurrentIndex(self.domain_choice.findText(current))
            field.setText(current)
        field.setPlaceholderText("Выберите область или введите свою")

    def _domain_selected(self) -> None:
        if self._ai_ui_active():
            return
        if len(self.input.toPlainText().strip()) >= 10:
            self.run_analysis()

    def _on_task_text_changed(self) -> None:
        self._input_changed()
        self.local_ai.task_changed()
        if self._ai_ui_active():
            self.question_card.hide()
            self.round_keys = []
            self.history.clear()
            self.notice.setText("")
        elif not self._is_ai_mode():
            self.notice.setText("Запустите анализ или сформируйте решения.")
            self._set_status("Ожидание анализа")

    def _hide_server_questions(self) -> None:
        self.server_keys.clear()
        for widget in self.answers.values():
            self.server_form.setRowVisible(widget, False)
            widget.setCurrentIndex(0)

    def _input_changed(self) -> None:
        """Не переносить уточнения и выбор матрицы между изменёнными задачами."""
        self._invalidate_results()
        self.suppressed_facts.clear()
        self.last_analysis_facts.clear()
        self.last_task_model = None
        self.last_deterministic_analysis = None
        self.requirements = ()
        self.conflicts = ""
        self.skipped_labels = []
        self.unknown_context = []
        self.last_matrix_message = ""
        self.clarification_round = 0
        self.asked_clarification_parameters = []
        self.ai_edited_fields.clear()
        self.ai_suggested_fields.clear()
        for field in self.overrides.values():
            with QSignalBlocker(field):
                field.clear()
        self._clear_custom_questions()
        self._hide_server_questions()
        with QSignalBlocker(self.domain_choice):
            self.domain_choice.setCurrentIndex(-1)
        self.overrides["domain"].setPlaceholderText("Выберите область или введите свою")
        self.ai_edited_fields.clear()
        self.ai_suggested_fields.clear()
        self.improving.setCurrentIndex(0)
        self.worsening.setCurrentIndex(0)
        self.output.clear()
        self._update_fact_statuses()
        if self._ai_ui_active():
            self.question_card.hide()
            self.round_keys = []
            self.history.clear()

    def _update_fact_statuses(self) -> None:
        for key, card in self.fact_cards.items():
            manual = self.overrides[key].text().strip()
            basic = self.custom_answers.get("basic_" + key)
            answer = basic.currentData() if basic is not None else None
            ai_only = (
                key in self.ai_suggested_fields
                and key not in self.ai_edited_fields
                and manual == self.ai_suggested_fields[key]
            )
            confirmed = (bool(manual) and not ai_only) or (
                isinstance(answer, str) and bool(answer.strip())
            )
            detected = self.last_analysis_facts.get(key)
            if confirmed:
                self.suppressed_facts.discard(key)
                card.set_status("confirmed")
            elif key in self.suppressed_facts:
                card.set_status("unknown")
            elif ai_only or (isinstance(detected, str) and detected.strip()):
                card.set_status("assumption")
            else:
                card.set_status("unknown")

    def _toggle_extra_facts(self, checked: bool) -> None:
        for key in (
            "component",
            "resources",
            "limits",
            "conditions",
            "technical_contradiction",
            "physical_contradiction",
            "ideal_result",
        ):
            self.fact_cards[key].setVisible(checked)
        self.extra_facts_button.setText(
            "Скрыть дополнительные сведения" if checked else "Дополнительные сведения"
        )

    def _clear_fact(self, key: str) -> None:
        self.suppressed_facts.add(key)
        self.ai_edited_fields.discard(key)
        self.ai_suggested_fields.pop(key, None)
        field = self.overrides[key]
        with QSignalBlocker(field):
            field.clear()
        if key == "domain":
            with QSignalBlocker(self.domain_choice):
                self.domain_choice.setCurrentIndex(-1)
        basic = self.custom_answers.get("basic_" + key)
        if isinstance(basic, TypedAnswer):
            with QSignalBlocker(basic):
                basic.mode.setCurrentIndex(0)
        self._invalidate_results()
        self._update_fact_statuses()

    def _facts_for(self, facts: dict[str, object]) -> dict[str, object]:
        result = apply_overrides(
            facts,
            {
                key: field.text()
                for key, field in self.overrides.items()
                if key in EDITABLE_FACTS
            },
        )
        for key in self.suppressed_facts:
            result.pop(key, None)
        return result

    def edit_domains(self) -> None:
        self._invalidate_results()
        if self.engine is not None:
            try:
                from triz_dss.domain_dialog import DomainDialog

                dialog = DomainDialog(self.engine)
                dialog.exec()
            except SQLAlchemyError as exc:
                self._report_database_error(exc)
                return
            self._refresh_domains()
            self._clear_custom_questions()
            self._hide_server_questions()

    def edit_constructions(self) -> None:
        self._invalidate_results()
        if self.engine is None:
            return
        try:
            dialog = ConstructionDialog(self.engine)
            dialog.exec()
        except SQLAlchemyError as exc:
            self._report_database_error(exc)
            return
        self._clear_custom_questions()
        self._hide_server_questions()

    def _clear_custom_questions(self) -> None:
        self.history.clear()
        self.round_keys = []
        self.question_card.hide()
        self._remove_custom_rows()

    def _remove_custom_rows(self) -> None:
        while self.custom_form.rowCount():
            self.custom_form.removeRow(0)
        self.custom_answers.clear()
        self.same_questions.clear()

    def _sync_custom_questions(self, facts: dict[str, object]) -> Steps:
        previous = {key: widget.currentData() for key, widget in self.custom_answers.items()}
        previous.update({key: previous[primary] for key, primary in self.same_questions.items()})
        specs: dict[str, dict[str, Any]] = {}
        questions: list[tuple[str, str]] = []
        # Keep the original gaps while replaying answers. Back must reopen
        # the same question even after its answer unlocked a rule.
        gaps = [q for q in missing_questions(facts, set()) if q.required]
        for gap in gaps:
            answer = previous.get("basic_" + gap.fact)
            if isinstance(answer, str) and answer.strip():
                facts[gap.fact] = answer.strip().lower()
        is_server = (normalized_fact(facts.get("object")) == "сервер" and
                     normalized_fact(facts.get("domain")) == "информационные технологии")
        keys = set(self.answers) if is_server else set()
        text = self.input.toPlainText() + " " + self.overrides["limits"].text()
        if re.search(r"\bприоритет\w*|\bважнее\b", text, re.IGNORECASE):
            questions.append(("session_priorities", "Какие критерии важнее? Их вес удвоится только в этой задаче."))
            specs["session_priorities"] = {"kind": "multiple", "options": list(self.weight_names.values())}
        known = {req.condition["fact"] for req in self.requirements if req.id.startswith("numeric_")}
        for key, pattern, prompt_text in (
            ("cost_rub", (r"\bбюджет(?:а|у|ом|е|ы|ов)?\b"
             r"(?!\s*(?:[—–:-]\s*)?(?:не\s*ограничен\w*|без\s+ограничений|любой)\b)"),
             "Какой максимальный бюджет допустим, в рублях?"),
            ("duration_s", (r"\b(?:срок(?:а|и|ов|ам|ами|у|ом|ах|е)?\b"
             r"(?!\s+(?:службы|годности|хранения|эксплуатации)\b)"
             r"|ограничен\w* по времени|лимит времени)"),
             "Какое максимальное время допустимо, в секундах?"),
        ):
            if key not in known and re.search(pattern, text, re.IGNORECASE):
                questions.append(("limit_" + key, prompt_text))
                specs["limit_" + key] = {"kind": "number"}
        if self.engine is not None:
            keys, extra, formats = yield partial(
                _load_questions, self.engine, facts, previous, set(self.answers), keys
            )
            questions.extend(extra)
            specs.update(formats)
        model = self.last_task_model
        if model is not None and model.object and model.goal and model.classifications:
            raw_domain_candidates = facts.get("domain_candidates")
            ambiguous_domains = (
                isinstance(raw_domain_candidates, tuple)
                and len(raw_domain_candidates) > 1
            )
            gaps = [
                gap for gap in gaps
                if gap.fact != "resources"
                and not (gap.fact == "domain" and (facts.get("domain") or not ambiguous_domains))
            ]
            if not any(k.startswith("basic_") for k in previous):
                basic = []
                for gap in gaps:
                    key = "basic_" + gap.fact
                    specs.setdefault(key, {"kind": "text"})
                    basic.append((key, gap.text))
                questions = basic + [item for item in questions if not item[0].startswith("basic_")]
        for key, question, spec in self._engineering_questions():
            questions.append((key, question))
            if spec is not None:
                specs[key] = spec
        self.server_keys = keys
        for name, box in self.answers.items():
            if name not in self.server_keys:
                box.setCurrentIndex(0)
        if any(key.startswith("basic_") for key in previous) or (
            (not self.server_keys or (is_server and self.engine is not None)) and not any(k.startswith(("custom_rule_", "xlsx_", "workbook_"))
                                               for k, _ in questions)
        ):
            basic = []
            for gap in gaps:
                key = "basic_" + gap.fact
                if gap.fact == "domain":
                    options = [self.domain_choice.itemText(i) for i in range(self.domain_choice.count())]
                    if not options:
                        continue
                    specs[key] = {"kind": "single", "options": options}
                else:
                    specs[key] = {"kind": "text"}
                basic.append((key, gap.text))
            questions = basic + questions
        self._remove_custom_rows()
        shared: dict[tuple[str, str, tuple[str, ...]], str] = {}
        for key, question in dict(questions).items():
            if key.startswith("custom_rule_"):
                spec = specs.get(key, {})
                signature = (" ".join(question.split()), spec.get("kind", "boolean"), tuple(spec.get("options", [])))
                if signature in shared:
                    self.same_questions[key] = shared[signature]
                    continue
                shared[signature] = key
            combo: BooleanAnswer | TypedAnswer
            if key in specs:
                combo = TypedAnswer(specs[key], previous.get(key))
                combo.changed.connect(lambda key=key: self._question_changed(key))
            else:
                combo = BooleanAnswer(previous.get(key))
                combo.currentIndexChanged.connect(
                    lambda _index, key=key: self._question_changed(key)
                )
            self.custom_answers[key] = combo
            self.custom_form.addRow(QuestionLabel(question), combo)
        self.question_meta = {key: self._question_meta(key) for key in dict(questions)}
        for key in self.server_keys:
            self.question_meta.setdefault(key, self._question_meta(key))

    def _question_meta(self, key: str) -> tuple[str, str]:
        if key == "eng_pipe_material":
            return ("Материал трубы", "Влияет на допустимость акустического, теплового и электромагнитного методов.")
        if key == "eng_external_access":
            return ("Доступ к поверхности", "Нужен для установки накладных датчиков без вскрытия.")
        if key == "eng_heat_allowed":
            return ("Тепловое воздействие", "Определяет допустимость методов с локальным нагревом.")
        if key.startswith("basic_"):
            fact = key.removeprefix("basic_")
            return {
                "domain": ("Область", "Нужно сузить правила и шаблоны до подходящей области."),
                "object": ("Объект", "От объекта зависят применимые правила и шаблоны."),
                "goal": ("Цель", "Цель определяет, какие изменения считать полезными."),
            }.get(fact, ("Уточнение", "Влияет на подбор решения."))
        if key == "session_priorities":
            return ("Приоритеты", "Выбранные критерии получат удвоенный вес в этой задаче.")
        if key.startswith("limit_"):
            return ("Ограничение", "Нужно для проверки стоимости или срока конкретного решения.")
        if key.startswith("custom_rule_"):
            return ("Правило", f"Проверяется пользовательское правило {key.removeprefix('custom_rule_')}.")
        if key.startswith("xlsx_scenario_"):
            return ("Сценарий", "Подтверждение сценария из импортированной книги.")
        if key.startswith("xlsx_"):
            return ("Сценарий", "Проверяется условие или ограничение импортированного сценария.")
        if key.startswith("workbook_"):
            return ("Сценарий книги", "Проверяется гипотеза из пользовательской книги.")
        if key in self.answers:
            return ("Сервер", "Влияет на подбор решений для сервера.")
        return ("Уточнение", "Влияет на следующие вопросы и рекомендации.")

    def _question_changed(self, key: str) -> None:
        """Базовое уточнение меняет контекст задачи, а не только ветку вопросов."""
        if self._ai_ui_active():
            return
        if key.startswith("basic_"):
            self._invalidate_results()
        else:
            self._invalidate_display()
        if key in self.round_keys:
            self.notice.setText(ROUND_HINT)

    @property
    def current_question(self) -> str | None:
        return self.round_keys[0] if self.round_keys else None

    def _show_question(self, previous: list[str] | None = None, *, finish: bool = False) -> None:
        if self._ai_ui_active():
            self.round_keys = []
            self.question_card.hide()
            return
        active = [*self.custom_answers, *(key for key in self.answers if key in self.server_keys)]
        # При изменении ветки исключаем недоступные вопросы из прошлых раундов.
        self.history = [[key for key in batch if key in active] for batch in self.history]
        self.history = [batch for batch in self.history if batch]
        submitted = {key for batch in self.history for key in batch}
        pending = [key for key in active if key not in submitted]
        self.round_keys = previous or pending[:5]
        if finish and self.round_keys:
            self.history.append(self.round_keys)
            self.round_keys = []
        for form, boxes in ((self.server_form, self.answers), (self.custom_form, self.custom_answers)):
            for key, box in boxes.items():
                visible = key in self.round_keys
                form.setRowVisible(box, visible)
                if visible:
                    prompt = form.labelForField(box)
                    if isinstance(prompt, QLabel):
                        box.setAccessibleName(prompt.text())
                        prompt.setToolTip(self.question_meta[key][1])
        done = not self.round_keys
        categories = {self.question_meta[key][0] for key in self.round_keys}
        if len(categories) == 1:
            category, reason = self.question_meta[self.round_keys[0]]
        else:
            category = "Уточнения"
            reason = "Если данных нет, оставьте «Неизвестно»."
        header = f"Раунд {len(self.history) + 1} · Вопросов: {len(self.round_keys)}"
        if done:
            widgets = {**self.answers, **self.custom_answers}
            missing = sum(widgets[key].currentData() is None for key in active)
            header = f"Опрос завершён. Без ответа: {missing}" if missing else "Опрос завершён"
        self.question_header.setText(header)
        self.question_category.setText(category)
        self.question_reason.setText(reason)
        self.question_reason.setVisible(not done)
        self.question_category.setVisible(not done)
        self.finished.setVisible(done)
        self.back_button.setVisible(bool(self.history))
        self.next_button.setVisible(not done)
        self.finish_questions.setVisible(not done)
        self.question_card.setVisible(bool(active))
        if active:
            # В детерминированном режиме не должно быть одновременно видимых
            # ИИ-вопросов и старой карточки; вопросы живут только в «Результатах».
            self.local_ai.questions_widget.hide()
            self._activate_results_questions(self.question_card)

    def _valid_answers(self) -> bool:
        try:
            for key, widget in self.custom_answers.items():
                answer = widget.currentData()
                if key.startswith("limit_") and isinstance(answer, float) and answer < 0:
                    raise ValueError("Бюджет и время не могут быть отрицательными.")
        except ValueError as exc:
            self.notice.setText(str(exc))
            self.tabs.setCurrentIndex(0)
            return False
        return True

    def _next_question(self) -> None:
        if self._ai_ui_active():
            return
        if self.current_question is None or not self._valid_answers():
            return
        if self.background.busy:
            return
        engineering = [
            key for key in self.round_keys
            if key.startswith("eng_") and key not in self.asked_clarification_parameters
        ]
        if engineering:
            self.asked_clarification_parameters.extend(engineering)
            self.clarification_round = min(2, self.clarification_round + 1)
        self._start_analysis(advance=True)

    def _previous_question(self) -> None:
        if self._ai_ui_active():
            return
        if self.background.busy:
            self._invalidate_display()
        if self.history:
            if not self._valid_answers():
                return
            self._show_question(self.history.pop())
            self.notice.setText(ROUND_HINT)

    def _toggle_details(self, checked: bool) -> None:
        if self._ai_ui_active():
            return
        if self.last_result is not None:
            self._render_results(self.last_result)

    def open_effects(self) -> None:
        from triz_dss.infrastructure.effects import load_catalog
        from triz_dss.ui.effects_dialog import EffectsDialog

        try:
            catalog = load_catalog()
        except (OSError, ValueError):
            QMessageBox.warning(self, "Физические эффекты",
                                "Не удалось прочитать справочник. Проверьте файлы приложения.")
            return
        dialog = EffectsDialog(self, catalog)
        dialog.exec()
        dialog.deleteLater()

    def edit_principles(self) -> None:
        self._invalidate_results()
        if self.engine is not None:
            try:
                from triz_dss.principle_dialog import PrincipleDialog

                dialog = PrincipleDialog(self.engine)
                dialog.exec()
            except SQLAlchemyError as exc:
                self._report_database_error(exc)

    def edit_rules(self) -> None:
        self._invalidate_results()
        if self.engine is not None:
            try:
                from triz_dss.rule_dialog import RuleDialog

                dialog = RuleDialog(self.engine)
                dialog.exec()
            except SQLAlchemyError as exc:
                self._report_database_error(exc)

    def edit_templates(self) -> None:
        self._invalidate_results()
        if self.engine is not None:
            try:
                from triz_dss.template_dialog import TemplateDialog

                dialog = TemplateDialog(self.engine)
                dialog.exec()
            except SQLAlchemyError as exc:
                self._report_database_error(exc)

    def reset_task(self) -> None:
        """Внутренний сброс текущей сессии без изменения базы знаний."""
        if self.background.busy:
            self._invalidate_display()
        if self._ai_ui_active():
            self.local_ai.task_changed()
        self.question_card.hide()
        self.round_keys = []
        self.history.clear()
        self.tabs.setCurrentIndex(0)
        self.input.clear()
        self.input.setFocus()
        self.output.clear()
        self._clear_custom_questions()
        self._hide_server_questions()
        for field in self.overrides.values():
            with QSignalBlocker(field):
                field.clear()
        with QSignalBlocker(self.domain_choice):
            self.domain_choice.setCurrentIndex(-1)
        self.ai_edited_fields.clear()
        self.ai_suggested_fields.clear()
        self.suppressed_facts.clear()
        self.last_analysis_facts.clear()
        self.last_task_model = None
        self.last_deterministic_analysis = None
        self.last_result = None
        self.requirements = ()
        self.conflicts = ""
        self.skipped_labels = []
        self.unknown_context = []
        self.last_matrix_message = ""
        self.clarification_round = 0
        self.asked_clarification_parameters = []
        self.scores.clear()
        self.effects.clear()
        self.confirmations.clear()
        self.solution_measurements.clear()
        self._clear_stale_view()
        self.numeric_requirements = ()
        self.excluded_solution_messages.clear()
        self.evaluate_button.setEnabled(False)
        self._update_fact_statuses()

    @staticmethod
    def _analyze(engine: Engine | None, text: str, threshold: float) -> AnalysisSession:
        if engine is None:
            return analyze(text, fuzzy_threshold=threshold)
        with Session(engine) as db:
            terms = load_domain_terms(db)
            aliases = load_aliases(db)
            constructions = load_constructions(db)
        return analyze(text, terms,
                       [*load_workbook_lexicon(), *aliases], fuzzy_threshold=threshold,
                       constructions=constructions)

    def run_analysis(self) -> None:
        if self._is_ai_mode() and not self._legacy_deterministic_view:
            self._enter_legacy_deterministic()
        self._start_analysis()

    def _start_analysis(self, *, advance: bool = False) -> None:
        self.output.show()
        self._invalidate_display()
        self._set_status("Анализ задачи…")
        self.background.start(self._process(advance=advance))

    def _process(
        self, *, advance: bool = False, solutions: bool = False, finish: bool = False
    ) -> Steps:
        if self._ai_ui_active():
            return
        try:
            session: AnalysisSession = yield partial(
                self._analyze, self.engine, self.input.toPlainText(), self.fuzzy_threshold_field.value()
            )
        except (ValueError, SQLAlchemyError) as exc:
            self._set_status("Ошибка анализа")
            QMessageBox.warning(self, "Ошибка анализа", str(exc))
            return
        if self._ai_ui_active():
            return
        if not self._valid_answers():
            self._set_status("Проверьте ответы")
            return
        self.last_analysis_facts = dict(session.facts)
        facts = self._facts_for(session.facts)
        known_clarifications = self._known_clarification_facts()
        model = build_task_model(
            self.input.toPlainText(),
            session,
            fact_overrides=facts,
            known_facts=known_clarifications,
            asked_parameters=self.asked_clarification_parameters,
            clarification_round=self.clarification_round,
        )
        self.last_task_model = model
        if model.object and not facts.get("object"):
            facts["object"] = model.object
        if model.goal and not facts.get("goal"):
            facts["goal"] = model.goal
        if model.constraints and not facts.get("limits"):
            facts["limits"] = "; ".join(model.constraints)
            self.last_analysis_facts.setdefault("limits", "; ".join(model.constraints))
        self.requirements = task_requirements(session, self.overrides["limits"].text())
        answered = self.round_keys if advance else None
        try:
            yield from self._sync_custom_questions(facts)
        except SQLAlchemyError as exc:
            self._report_database_error(exc)
            return
        if answered is not None:
            self.history.append(answered)
        self._show_question(finish=finish)
        if self._ai_ui_active():
            return
        if solutions or (advance and self.current_question is None):
            self._set_status("Расчёт решений…")
            yield from self._solutions(session, facts)
            return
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
            self.last_analysis_facts["limits"] = facts["limits"]
        names = {
            "domain": "Область", "object": "Объект", "goal": "Цель",
            "component": "Компонент", "components": "Компоненты", "problem": "Проблема",
            "change": "Требуемое изменение", "resources": "Ресурсы",
            "limits": "Ограничения",
            "improving_characteristics": "Улучшаемые характеристики",
            "worsening_characteristics": "Ухудшаемые характеристики",
            "simultaneous_requirements": "Одновременные требования",
        }
        lines = ["Распознанные и уточнённые сведения (проверьте предположения):"]
        for key, label in names.items():
            value = facts.get(key)
            if not value:
                continue
            if isinstance(value, (tuple, list)):
                value = ", ".join(str(item) for item in value)
            lines.append(f"{label}: {value}")
        origins = []
        for key, label in names.items():
            meta = session.fact_meta.get(key)
            if meta is not None:
                origins.append(f"{label} — {meta.method}, {meta.confidence:.0%}, "
                               f"«{meta.source}»")
        if origins:
            lines.append("Происхождение: " + "; ".join(origins))
        matches = facts.get("workbook_matches", {})
        if isinstance(matches, dict):
            for kind, label in (("object", "Возможные объекты"), ("goal", "Возможные цели")):
                options = matches.get(kind, ())
                if len(options) > 1 and not facts.get(kind):
                    lines.append(label + ": " + ", ".join(options))
        candidates = facts.get("domain_candidates", ())
        if isinstance(candidates, tuple) and candidates and not facts.get("domain"):
            lines.append("Возможные области: " + ", ".join(
                f"{item.name} (балл {item.score:g})" for item in candidates
            ))
        if isinstance(candidates, tuple):
            for candidate in candidates:
                lines.append(f"Совпадения ({candidate.name}): " + ", ".join(candidate.matched_terms))
        lines.extend(f"Числовая величина: {item.original} (граница: {item.bound.value})"
                     for item in session.facts["quantities"])
        if not inferred_limits:
            model_constraints = self.last_task_model.constraints if self.last_task_model else ()
            lines.extend(
                f"Ограничение: {item.description}"
                for item in session.constraints
                if not any(item.description.casefold() in text.casefold() for text in model_constraints)
            )
        for item in session.contradictions:
            separation = (f"; разделение: {', '.join(item.separation)}"
                          if item.separation else "")
            lines.append(f"Противоречие: {item.kind} — {item.improving} / "
                         f"{item.worsening}{separation}")
        questions = missing_questions(facts, {k.removeprefix("basic_") for k in self.custom_answers
                                             if k.startswith("basic_")})
        if self.last_task_model is not None and self.last_task_model.object in {"труба", "трубопровод"}:
            questions = [q for q in questions if q.fact not in {"domain", "resources"}]
        if questions:
            lines.append("\nМожно дополнить поля «" + "», «".join(names[q.fact] for q in questions) + "».")
        if self.last_task_model is not None:
            lines.extend(["", *summarize_task_model(self.last_task_model)])
        self.tabs.setCurrentIndex(0)
        if self.current_question:
            self.notice.setText(ROUND_HINT)
        else:
            self.notice.setText("Проверьте распознанные сведения и нажмите «Сформировать решения».")
        self.output.setPlainText("\n".join(lines))
        self._update_fact_statuses()
        self._set_status("Анализ завершён")

    def evaluate_solution(self, template_id: str | None = None) -> None:
        if not self.solution_choices:
            return
        if template_id is not None:
            if template_id not in self.solution_choices:
                return
            key = template_id
        else:
            labels = [f"{k} — {v}" for k, v in self.solution_choices.items()]
            selected, ok = QInputDialog.getItem(self, "Оценка", "Выберите вариант", labels, 0, False)
            if not ok:
                return
            key = list(self.solution_choices)[labels.index(selected)]
        requirements = self.requirements
        prompts = {}
        if self.last_result:
            for item in self.last_result.recommendations:
                if item.template.id == key:
                    requirements = tuple(c.requirement for c in item.constraint_checks)
                    prompts = {k: q for k, q in item.template.draft.get("unknown", {}).items()
                               if item.rating.normalized[k] is None or k in self.scores.get(key, {})}
                    break
        dialog = EvaluationDialog(self, self.solution_choices[key], self.scores.get(key, {}),
                                  requirements=requirements, confirmations=self.confirmations.get(key),
                                  prompts=prompts,
                                  effect=self.effects.get(key))
        if not dialog.exec():
            return
        self.scores[key] = dialog.answers()
        self.confirmations[key] = {k: box.currentData() for k, box in dialog.checks.items()
                                   if box.currentData() is not None}
        if dialog.effect is None:
            self.effects.pop(key, None)
        else:
            self.effects[key] = dialog.effect
        self.run_solutions()

    def enter_solution_measurement(self, template_id: str | None = None) -> None:
        """Пользователь указывает измерение именно для выбранного варианта."""
        if not self.solution_choices or not self.numeric_requirements:
            QMessageBox.information(self, "Измерение", "Сначала сформируйте рекомендации для задачи "
                                    "с распознанным числовым ограничением.")
            return
        if template_id is None:
            labels = [f"{key} — {title}" for key, title in self.solution_choices.items()]
            selected, accepted = QInputDialog.getItem(self, "Решение", "Выберите решение",
                                                      labels, 0, False)
            if not accepted:
                return
            template_id = selected.split(" — ", 1)[0]
        if template_id is None or template_id not in self.solution_choices:
            return
        keys = sorted({item.condition["fact"] for item in self.numeric_requirements
                       if item.condition.get("fact") in MEASURES})
        if not keys:
            QMessageBox.information(self, "Измерение", "В задаче нет числового показателя, "
                                    "для которого поддерживается измерение.")
            return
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
                if not value.is_finite() or (value < 0 and key not in ('temperature_c', 'noise_db')):
                    raise ValueError
            except (InvalidOperation, ValueError):
                QMessageBox.warning(self, "Ошибка", "Укажите допустимое конечное значение показателя.")
                return
            self.solution_measurements.setdefault(template_id, {})[key] = value
        self.run_solutions()

    def solve_action(self) -> None:
        if self._ai_ui_active():
            self.notice.setText("В режиме ИИ используйте «Проанализировать задачу».")
            return
        self.run_solutions(finish=True)

    def run_solutions(self, *, finish: bool = False) -> None:
        if self._is_ai_mode() and not self._legacy_deterministic_view:
            self._enter_legacy_deterministic()
        self.tabs.setCurrentIndex(0)
        self.output.show()
        self._invalidate_display()
        self._set_status("Расчёт решений…")
        self.background.start(self._process(solutions=True, finish=finish))

    def _solutions(self, session: AnalysisSession, facts: dict[str, object]) -> Steps:
        if self._ai_ui_active():
            return
        try:
            facts.update({key: widget.currentData() for key, widget in self.answers.items()
                          if key in self.server_keys})
            facts.update({key: widget.currentData() for key, widget in self.custom_answers.items()})
            skipped = {key for key, value in facts.items() if value is Skip.NA}
            for key in skipped:
                facts.pop(key)
            facts.update({key: facts[primary] for key, primary in self.same_questions.items()
                          if primary in facts})
            improving = self.improving.currentData()
            worsening = self.worsening.currentData()
            for name, selected in (("improving_parameter", improving),
                                   ("worsening_parameter", worsening)):
                if selected is not None:
                    facts[name] = PARAMETERS[selected - 1]
            if len(session.contradictions) == 1:
                conflict = session.contradictions[0]
                facts.setdefault("improving_parameter", conflict.improving)
                facts.setdefault("worsening_parameter", conflict.worsening)
        except SQLAlchemyError as exc:
            self._report_database_error(exc)
            return
        if not any(self._weights().values()):
            self.output.setPlainText("Все веса равны нулю. Укажите хотя бы один положительный вес.")
            self._set_status("Все веса равны нулю")
            return
        requirements = self.requirements
        for key in ("cost_rub", "duration_s"):
            amount = facts.get("limit_" + key)
            if isinstance(amount, float):
                measure = MEASURES[key]
                requirements += (Requirement(f"numeric_limit_{key}",
                                             f"{measure.label} не более {amount:g} {measure.unit}",
                                             {"fact": key, "operator": "lte", "value": Decimal(str(amount))}),)
        numeric = tuple(req for req in requirements if req.id.startswith("numeric_"))
        self.requirements = requirements
        self.conflicts = " · ".join(f"{c.kind}: {c.improving or '?'} / {c.worsening or '?'}"
                                    for c in session.contradictions)
        labels = {"domain": "Область", "object": "Объект", "goal": "Цель"}
        for form, boxes in ((self.server_form, self.answers), (self.custom_form, self.custom_answers)):
            for key, box in boxes.items():
                prompt = form.labelForField(box)
                if isinstance(prompt, QLabel):
                    labels[key] = prompt.text()
        labels.update({key: labels[primary] for key, primary in self.same_questions.items()})
        local = {key: {**self.confirmations.get(key, {}), **self.solution_measurements.get(key, {})}
                 for key in self.confirmations.keys() | self.solution_measurements.keys()}
        try:
            result, matrix, names = yield partial(
                _calculate, self.engine, improving, worsening, facts,
                requirements=requirements, solution_facts=deepcopy(local),
                weights=self._session_weights(), threshold=self.threshold_field.value(),
                answers=deepcopy(self.scores), effects=deepcopy(self.effects), fact_labels=labels,
            )
            self.principle_names.update(names)
        except SQLAlchemyError as exc:
            self._report_database_error(exc)
            return
        except (ValueError, TypeError) as exc:
            self.output.setPlainText(f"Ошибка расчёта: {exc}")
            self._set_status("Ошибка расчёта")
            return
        self.numeric_requirements = numeric
        known_clarifications = self._known_clarification_facts()
        cards = self._catalog_cards()
        try:
            analysis = deterministic_solver.build_deterministic_analysis(
                self.input.toPlainText(),
                session=session,
                cards=cards,
                fact_overrides=facts,
                known_facts=known_clarifications,
                workflow_result=result,
                asked_parameters=self.asked_clarification_parameters,
                clarification_round=self.clarification_round,
            )
            self.last_deterministic_analysis = analysis
            self.last_task_model = analysis.task_model
        except Exception:  # noqa: BLE001 — банк кандидатов не должен ломать основной расчёт
            self.last_deterministic_analysis = None
        titles = result.titles
        self.excluded_solution_messages = [
            f"Исключено: {titles[key]} — {reason}" for key, reason in result.exclusions.items()
        ]
        self.last_result = result
        if improving is None or worsening is None:
            self.last_matrix_message = "Ячейка матрицы не выбрана."
        elif matrix is None:
            self.last_matrix_message = "Для выбранной ячейки матрицы нет подтверждённых данных."
        elif not matrix:
            self.last_matrix_message = "Выбранная ячейка матрицы пуста. Приёмы подбираются по другим данным."
        else:
            self.last_matrix_message = "Использована выбранная ячейка матрицы."
        if matrix:
            self.last_matrix_message += " " + ", ".join(f"№ {i} {self.principle_names[i]}" for i in matrix)
        self.skipped_labels = [labels.get(key, key) for key in sorted(skipped)]
        if (
            self.last_task_model is not None
            and self.last_task_model.object
            and self.last_task_model.goal
            and self.last_task_model.classifications
        ):
            self.unknown_context = list(self.last_task_model.unknowns)
        else:
            self.unknown_context = [
                labels[q.fact] for q in missing_questions(facts, set()) if q.required
            ]
        self._update_fact_statuses()
        if self._ai_ui_active():
            return
        self._render_results(result)

    def _result_link(self, url: QUrl) -> None:
        if self._ai_ui_active():
            return
        action, _, key = url.toString().partition(":")
        if action == "evaluate":
            self.evaluate_solution(key)
        elif action == "measure":
            self.enter_solution_measurement(key)

    def show_reason(self, row: int, column: int) -> None:
        cell = self.table.item(row, column)
        if cell:
            dialog = QMessageBox(self)
            dialog.setWindowTitle(self.principle_names[row + 1])
            dialog.setTextFormat(Qt.TextFormat.PlainText)
            dialog.setText("Причины отбора. Разверните подробности для просмотра правил.")
            dialog.setDetailedText(cell.toolTip())
            dialog.setInformativeText(cell.toolTip().splitlines()[0])
            dialog.exec()

    def _render_results(self, result: WorkflowResult) -> None:
        if self._ai_ui_active():
            # Прямой legacy-вызов рендера (тесты/совместимость) изолирует детерминированный вид.
            self._enter_legacy_deterministic()
        self.solution_choices = {item.template.id: item.template.title
                                 for item in result.recommendations}
        for key in result.exclusions:
            if key in self.solution_measurements or key in self.confirmations:
                self.solution_choices[key] = result.titles.get(key, key)
        self.evaluate_button.setEnabled(bool(self.solution_choices))
        candidates = (
            self.last_deterministic_analysis.candidates
            if self.last_deterministic_analysis is not None
            else ()
        )
        fallback_candidates = () if result.recommendations else candidates
        notice = f"Решений: {len(result.recommendations)}"
        status = f"Решений: {len(result.recommendations)}"
        if fallback_candidates:
            notice += f"   •   Кандидатов: {len(fallback_candidates)}"
            status += f" · Кандидатов: {len(fallback_candidates)}"
        notice += f"   •   Оценено приёмов: {len(result.assessments)}"
        status += f" · Оценено приёмов: {len(result.assessments)}"
        self.notice.setText(notice)
        self._set_status(status)
        self.table.setRowCount(len(result.assessments))
        for row, item_score in enumerate(result.assessments):
            primary = (item_score.evidence.get("matrix") == 1.0
                       or item_score.evidence.get("rules") == 1.0)
            if item_score.accepted:
                decision = "Прошёл"
            elif item_score.score is None:
                decision = "Нет данных"
            elif not primary:
                decision = "Нет источника"
            else:
                decision = "Ниже порога"
            values = [item_score.score if primary else None,
                      *(item_score.evidence.get(key)
                        for key in ("matrix", "rules", "domain", "facts"))]
            scores = ["—" if value is None else f"{value:.1%}" for value in values]
            number = item_score.number
            reasons = result.rejected.get(number, [])
            if any(r.template.principle == number for r in result.recommendations):
                reason = "Есть решение по сработавшему правилу"
            elif reasons:
                reason = "Нет подходящих вариантов"
            else:
                reason = "Нет активного шаблона"
            cells = [f"{number}. {self.principle_names[number]}", scores[0], decision, *scores[1:]]
            reason = (f"{item_score.reason}. {reason}. "
                      f"Порог применимости: {self.threshold_field.value():.0%}.")
            for column, cell_text in enumerate(cells):
                cell = QTableWidgetItem(cell_text)
                cell.setToolTip(reason + "\n" + "\n".join(reasons))
                self.table.setItem(row, column, cell)
        self.table.resizeColumnsToContents()
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0, 220)
        self.tabs.setTabEnabled(1, True)
        detailed = self.details_button.isChecked()
        self.details_button.setVisible(bool(result.recommendations))
        self.details_button.setText("Вернуться к краткому ответу" if detailed else "Показать обоснование и расчёт")
        parts: list[str] = []
        c = COLORS
        conditional_count = sum(1 for item in result.recommendations if item.conditional)
        applicable_count = len(result.recommendations) - conditional_count
        excluded_count = len(result.exclusions)
        analysis_status = (
            "Расчёт завершён с замечаниями" if self.unknown_context else "Расчёт завершён"
        )
        goal_text = result.context.get("goal") or "не указана"
        if fallback_candidates:
            conditional_candidates = sum(
                1 for item in fallback_candidates if item.status == "conditional"
            )
            reference_candidates = len(fallback_candidates) - conditional_candidates
            parts.append(
                f'<table width="100%" cellspacing="0" cellpadding="10" '
                f'style="background-color:{c["surface_alt"]}; '
                f'border:1px solid {c["border"]}; margin-bottom:12px;"><tr>'
                f'<td><b>Цель задачи</b><br>{escape(str(goal_text))}</td>'
                f'<td><b>Статус расчёта</b><br>{analysis_status}</td>'
                f'<td><b>Решений по правилам</b><br>{len(result.recommendations)}</td></tr><tr>'
                f'<td><b>Кандидатов в каталоге</b><br>{len(fallback_candidates)}</td>'
                f'<td><b>Условно применимо</b><br>{conditional_candidates}</td>'
                f'<td><b>Гипотез / справочных</b><br>{reference_candidates}</td></tr></table>'
            )
        else:
            parts.append(
                f'<table width="100%" cellspacing="0" cellpadding="10" '
                f'style="background-color:{c["surface_alt"]}; '
                f'border:1px solid {c["border"]}; margin-bottom:12px;"><tr>'
                f'<td><b>Цель задачи</b><br>{escape(str(goal_text))}</td>'
                f'<td><b>Статус расчёта</b><br>{analysis_status}</td>'
                f'<td><b>Найдено решений</b><br>{len(result.recommendations)}</td></tr><tr>'
                f'<td><b>Применимо</b><br>{applicable_count}</td>'
                f'<td><b>Условно применимо</b><br>{conditional_count}</td>'
                f'<td><b>Неприменимо / исключено</b><br>{excluded_count}</td></tr></table>'
            )
        if self.unknown_context:
            parts.append(
                f'<p style="background-color:{c["yellow_soft"]}; color:{c["yellow"]}; '
                f'padding:8px;"><b>Критические ограничения:</b> не уточнены сведения — '
                + ", ".join(escape(item) for item in self.unknown_context)
                + ".</p>"
            )
        if result.recommendations:
            info = [f"{label} — {escape(result.context[key])}" for key, label in (
                ("object", "Объект"), ("component", "Компонент"), ("goal", "Цель"),
                ("resource", "Доступно"), ("constraint", "Условия")) if result.context.get(key)]
            if info:
                parts.append("<p>" + "<br>".join(info) + "</p>")
            if len({r.pending_mandatory for r in result.recommendations}) > 1:
                parts.append("<p>Сначала показаны варианты с проверенными обязательными условиями.</p>")
            if any(r.conflicts for r in result.recommendations):
                parts.append("<p>При равных баллах в одной группе ниже показаны варианты "
                             "с возможным конфликтом. Числовой штраф за риск не добавляется.</p>")
            for first, second in result.combinations:
                parts.append("<p><b>Совместное испытание</b><br>1. " + escape(result.titles[first])
                             + "<br>2. " + escape(result.titles[second])
                             + "<br>Проверьте оба варианта отдельно, затем вместе при тех же условиях. "
                             "Повторно измерьте эффект и проверьте общие затраты и ограничения.</p>")
        if result.recommendations and self.unknown_context:
            parts.append("<p>Не уточнены следующие сведения — " + ", ".join(self.unknown_context)
                         + ". Проверьте, подходит ли вариант для вашей задачи.</p>")
        if self._session_weights() != self._weights():
            chosen = [self.weight_names[k] for k, v in self._session_weights().items() if v != self._weights()[k]]
            parts.append("<p>Удвоен вес выбранных критериев — " + ", ".join(chosen) + ".</p>")
        if not result.recommendations:
            parts.append('<table width="100%" cellspacing="0" cellpadding="18" '
                         'style="background-color:#ffffff; border:1px solid #dce5ef;">'
                         '<tr><td>')
            if self.excluded_solution_messages:
                parts.append("<h3>Для выдачи решений нужны уточнения или другие условия</h3>")
            elif self.last_deterministic_analysis is not None and self.last_deterministic_analysis.candidates:
                parts.append(
                    "<h3>Недостаточно данных для однозначного выбора по правилам</h3>"
                    "<p>Ниже показаны концептуальные кандидаты из каталога и стандартов; "
                    "проверьте условия и ограничения. Можно уточнить сведения слева или "
                    "сформировать решения сразу.</p>"
                )
            elif self.current_question:
                parts.append("<h3>Недостаточно данных для выбора решения</h3>"
                             f"<p>{ROUND_HINT}</p>")
            else:
                parts.append("<h3>Подходящих решений пока нет</h3>"
                             "<p>Проверьте объект, цель и область задачи. Возможно, в базе ещё нет "
                             "подходящего правила.</p>")
            parts.append("</td></tr></table>")
        for position, item in enumerate(result.recommendations, 1):
            score = "не определён" if item.rating.score is None else f"{item.rating.score:.1f}"
            known = sum(v is not None for v in item.rating.normalized.values())
            status_text = "условно применимо" if item.conditional else "применимо"
            number = item.template.principle
            title = item.template.title.strip()
            text = item.template.recommendation.strip()
            if text == title or text.startswith((title + " ", title + "\n", title + ". ")):
                text = text[len(title):].lstrip(" .\n")
            parts.append('<table width="100%" cellspacing="0" cellpadding="14" '
                         'style="margin:0 0 12px 0; background-color:#ffffff; '
                         'border:1px solid #dce5ef;"><tr><td>')
            badge_bg = "#fef3c7" if item.conditional else "#e7f6f3"
            badge_fg = "#92400e" if item.conditional else "#0b5e57"
            parts.append(
                f'<p style="margin:0;"><span style="background-color:{badge_bg}; '
                f'color:{badge_fg}; padding:3px 8px;">{status_text}</span> '
                f'<span style="color:#5b6b7c;">Приём № {number} · '
                f'{escape(self.principle_names[number])}</span></p>'
            )
            parts.append(f'<h3 style="color:#12263a; margin:6px 0 4px 0;">'
                         f'{position}. {escape(title)}</h3>')
            parts.append(
                f'<p style="margin:0 0 8px 0;">'
                f'<a href="evaluate:{item.template.id}" style="color:#0f766e;">Ответить на вопросы</a>'
                f' · <a href="measure:{item.template.id}" style="color:#0f766e;">'
                f'Внести измерение</a></p>'
            )
            if item.evidence_text:
                parts.append("<p><b>Учтённые ответы</b><br>" + escape(item.evidence_text).replace("\n", "<br>") + "</p>")
            details = dict(item.template.details)
            if details.get("steps"):
                steps = re.sub(r" (?=\d+\. )", "<br>", escape(details["steps"]))
                parts.append(f"<p><b>План реализации</b><br>{steps}</p>")
            if not detailed and text.startswith("Снять исходный"):
                method, _, risk = text.partition(" и риск: ")
                if risk and risk.rstrip(".").casefold() == item.template.risks.rstrip(".").casefold():
                    text = method + "."
            if text:
                heading = "Как проверить" if text.startswith("Снять исходный") else "Что сделать"
                parts.append(f"<p><b>{heading}</b><br>{escape(text).replace(chr(10), '<br>')}</p>")
            if item.template.risks:
                parts.append(f"<p><b>Риски</b> · {escape(item.template.risks)}</p>")
            parts.append(f"<p><b>Рейтинг: {score}</b> · оценено {known} из 8 критериев "
                         f"({item.rating.completeness:.1%})</p>")
            draft = item.template.draft
            if any(source.startswith(DRAFT_SOURCE) for source in item.sources.values()):
                parts.append("<p>В рейтинге учтены предварительные оценки. Их обоснования доступны в подробностях.</p>")
            if known < 8:
                parts.append("<p>Учтены только известные данные. Дополнить их можно через «Оценить решение».</p>")
            if detailed:
                parts.append(f"<p>Охват весов: {item.rating.coverage:.1%} · Приём № {number} · "
                             f"{escape(self.principle_names[number])}</p>")
            if item.template.flow and not details.get("resources"):
                prompt = item.template.flow["prompts"][item.template.flow["resource"]]
                details["resources"] = prompt.partition(":")[2].strip().rstrip("?")
            if detailed and not details.get("steps"):
                details["steps"] = ("1. Зафиксировать исходные показатели и ограничения. "
                                    f"2. На пробном варианте проверить предложение «{item.template.title}». "
                                    "3. Сравнить показатели и проверить ограничения при тех же условиях.")
            for key, title in DETAIL_FIELDS.items():
                detail = details.get(key)
                if key == "steps" and item.template.details.get("steps"):
                    continue
                if detail and (detailed or key == "resources"):
                    parts.append(f"<p><b>{title}:</b> {escape(detail)}</p>")
            if detailed:
                parts.append(f"<p><b>Противоречия:</b> {escape(self.conflicts or 'не выявлены')}</p>")
                parts.append(f'<p style="color:#465f77">{escape(item.explanation)}</p>')
                if item.conditional:
                    assessment = result.assessments[number - 1]
                    absent = [title for key, title in (("domain", "оценка области"), ("facts", "оценка фактов"),
                              ("matrix", "данные матрицы"), ("rules", "оценка правил"))
                              if key in assessment.missing]
                    if absent:
                        parts.append("<p>В расчёте применимости отсутствуют: " + ", ".join(absent) + ".</p>")
                    parts.append("<p><b>Допущение:</b> вариант требует проверки. "
                                 "Неизвестные данные не подтверждают соблюдение ограничений.</p>")
            conflicts = item.conflicts
            if item.constraint_checks:
                parts.append("<h4>Проверка ограничений</h4>")
            for check in item.constraint_checks:
                req = check.requirement
                status = {"unknown": "не проверено", "satisfied": "соблюдено",
                          "violated": "нарушено"}[check.status.value]
                if req.id.startswith("numeric_") and check.status is not ConstraintStatus.UNKNOWN:
                    key = req.condition["fact"]
                    measured = self.solution_measurements[item.template.id][key]
                    status += f" по введённому значению {measured} {MEASURES[key].unit}"
                level = "Обязательно" if req.mandatory else "Желательно"
                parts.append(f"{level} · {escape(req.description)} — <b>{status}</b><br>")
                if req in conflicts:
                    parts.append('<p style="color:#92400e"><b>Возможный конфликт с условием.</b> '
                                 'В рисках указан рост этого показателя. Нарушение не подтверждено.</p>')
                if check.status is ConstraintStatus.UNKNOWN:
                    if req.id.startswith("text_"):
                        parts.append(f'<a href="evaluate:{item.template.id}">'
                                     'Соблюдается ли условие для этого варианта?</a><br>')
                    elif req.id.startswith("numeric_"):
                        parts.append(f'<a href="measure:{item.template.id}">'
                                     'Какое значение получено при измерении?</a><br>')
            if not detailed:
                for key in ("risks", "resources", "feasibility"):
                    prompt = draft.get("unknown", {}).get(key)
                    if prompt and item.rating.normalized[key] is None:
                        parts.append(f'<p><b>Уточнение.</b> {escape(prompt)} '
                                     f'<a href="evaluate:{item.template.id}">Ответить</a></p>')
                        break
                parts.append("</td></tr></table>")
                continue
            weights = self._session_weights()
            denominator = sum(weights[k] for k, v in item.rating.normalized.items() if v is not None)
            parts.append("<h4>Расчёт рейтинга</h4>"
                         "<table width='100%' cellpadding='4'><tr bgcolor='#e4eef6'>"
                         "<th>Критерий</th><th>Вес</th><th>Оценка</th><th>Баллы</th></tr>")
            for key, value in item.rating.normalized.items():
                label = "нет данных" if value is None else f"{value:.2f}"
                points = "—" if value is None or not denominator else f"{100*weights[key]*value/denominator:.2f}"
                source = item.sources.get(key, "")
                if value is not None and key in MINIMIZED:
                    source += f" · 1 − {1-value:.2f}"
                parts.append(f"<tr><td>{self.weight_names[key]}<br><small>{escape(source)}</small></td>"
                             f"<td>{weights[key]:g}</td><td>{label}</td><td>{points}</td></tr>")
            parts.append("</table>")
            missing = [self.weight_names[k] for k, v in item.rating.normalized.items() if v is None]
            if missing:
                parts.append("<p>Не хватает данных: " + ", ".join(missing) + ".</p>")
            if draft:
                parts.append("<p><b>Ожидаемый эффект и проверка</b><br>"
                             + escape(draft["expected_effect"]) + "</p>")
                parts.append("<p><b>Допущения предварительной оценки</b><br>"
                             + "<br>".join(map(escape, draft["assumptions"])) + "</p>")
                for key, question in draft["unknown"].items():
                    if item.rating.normalized[key] is None:
                        parts.append(f"<p><b>{self.weight_names[key]}</b> · {escape(question)}</p>")
            if not denominator:
                parts.append("<p>Нет оценённых критериев с положительным весом.</p>")
            parts.append("</td></tr></table>")
        if self.skipped_labels:
            parts.append("<p>Отмечено «Не применимо». Эти ответы не подтверждают условия правил.</p>")
            parts.extend(f"<p>• {escape(label)}</p>" for label in self.skipped_labels)
        if self.excluded_solution_messages:
            parts.append('<table width="100%" cellspacing="0" cellpadding="12" '
                         'style="margin:12px 0; background-color:#fff7ed; '
                         'border:1px solid #fed7aa;"><tr><td><b>Исключённые варианты</b><br>')
            parts.extend(f"{escape(line)}<br>" for line in self.excluded_solution_messages)
            parts.append("</td></tr></table>")
        if detailed or self.last_matrix_message != "Ячейка матрицы не выбрана.":
            parts.append(f"<p>{escape(self.last_matrix_message)}</p>")
        if result.recommendations:
            parts.append("<p>Рекомендации требуют проверки специалистом. Рейтинг не показывает вероятность успеха.</p>")
        candidates_html = self._candidate_bank_html()
        if not candidates_html:
            candidates_html = self._knowledge_candidates_html()
        if candidates_html:
            parts.append(candidates_html)
        self.output.setHtml("".join(parts))

    def _candidate_bank_html(self) -> str:
        """Компактные карточки детерминированного банка кандидатов и маршрута."""
        analysis = self.last_deterministic_analysis
        if analysis is None or not analysis.candidates:
            return ""
        c = COLORS
        rows: list[str] = []
        for position, candidate in enumerate(analysis.candidates, 1):
            status_color = {
                "applicable": "#e7f6f3",
                "conditional": "#fef3c7",
                "hypothesis": "#eef2ff",
                "reference_only": "#f1f5f9",
            }.get(candidate.status, "#f1f5f9")
            details: list[str] = []
            if candidate.summary:
                details.append(escape(candidate.summary[:500]))
            if candidate.conditions:
                details.append("<b>Условия:</b> " + escape("; ".join(candidate.conditions)[:500]))
            if candidate.limitations:
                details.append("<b>Ограничения:</b> " + escape("; ".join(candidate.limitations)[:500]))
            if candidate.verification:
                details.append("<b>Проверка:</b> " + escape("; ".join(candidate.verification)[:400]))
            if candidate.source:
                details.append("<b>Источник:</b> " + escape(candidate.source[:300]))
            if candidate.maturity:
                details.append("<b>Зрелость:</b> " + escape(str(candidate.maturity)))
            rows.append(
                "<tr><td style=\"padding:8px; border-top:1px solid #dce5ef; vertical-align:top;\">"
                f"<b>{position}. {escape(candidate.name)}</b> "
                f"<span style=\"background:{status_color}; padding:2px 6px; color:#12263a;\">"
                f"{escape(candidate.status_label)}</span><br>"
                + "<br>".join(details)
                + "</td></tr>"
            )
        model = analysis.task_model
        model_lines: list[str] = []
        if model.classifications:
            from triz_dss.engine.task_model import classification_labels
            model_lines.append(
                "<b>Классификация:</b> "
                + escape("; ".join(classification_labels(model.classifications)))
            )
        if model.tools:
            model_lines.append(
                "<b>Маршрут инструментов ТРИЗ:</b> "
                + escape("; ".join(f"{item.title} — {item.reason}" for item in model.tools))
            )
        if model.ideal_result:
            model_lines.append("<b>" + escape(model.ideal_result) + "</b>")
        if model.unknowns:
            model_lines.append("<b>Неизвестные условия:</b> " + escape("; ".join(model.unknowns)))
        return (
            f'<table width="100%" cellspacing="0" cellpadding="10" '
            f'style="margin:14px 0 8px 0; background-color:{c["surface_alt"]}; '
            f'border:1px solid {c["border"]};">'
            "<tr><td><b>Краткие инженерные решения (детерминированный режим)</b><br>"
            f'<span style="color:{c["text_secondary"]}"><b>Кандидаты из единого каталога '
            "знаний</b> и изобретательских стандартов; не заменяют проверку применимости "
            "специалистом.</span><br>"
            + "<br>".join(model_lines)
            + "</td></tr></table>"
            + '<table width="100%" cellspacing="0" cellpadding="8" '
            + f'style="margin:0 0 12px 0; background-color:#ffffff; border:1px solid {c["border"]};">'
            + "".join(rows)
            + "</table>"
        )

    def _knowledge_candidates_html(self) -> str:
        """Кандидаты единого каталога для режима «Без ИИ» (без влияния на рейтинг)."""
        query = " ".join(
            [self.input.toPlainText(), self.conflicts, self.overrides["limits"].text()]
        ).strip()
        if not query:
            return ""
        try:
            db_path = (
                Path(self.engine.url.database)
                if self.engine is not None
                and self.engine.url.database
                and Path(self.engine.url.database).is_file()
                else None
            )
            cards = knowledge_catalog.build_cards(db_path=db_path)
            result = search_knowledge(
                query, cards, limit=3, kinds=("effect", "method", "mechanism")
            )
        except Exception:  # noqa: BLE001 — подсказки каталога не должны ломать расчёт
            return ""
        if not result["results"]:
            return ""
        kind_labels = {
            "effect": "физический эффект",
            "method": "инженерный метод",
            "mechanism": "физический механизм",
        }
        rows: list[str] = []
        for item in result["results"]:
            matched_functions = ", ".join(item.get("matched_functions") or []) or "—"
            matched_terms = ", ".join(item.get("matched_terms") or []) or "—"
            rows.append(
                "<tr><td>"
                f"<b>{escape(item['name'])}</b> "
                f"<span style=\"color:{COLORS['text_muted']}\">"
                f"({escape(kind_labels.get(item['kind'], item['kind']))}; "
                f"статус: {escape(item.get('status') or 'не указан')})</span><br>"
                f"<span style=\"color:{COLORS['text_secondary']}\">Функции: "
                f"{escape(matched_functions)}; совпавшие термины: {escape(matched_terms)}. "
                f"Источник: {escape(item.get('source') or '—')}</span>"
                "</td></tr>"
            )
        return (
            f'<table width="100%" cellspacing="0" cellpadding="10" '
            f'style="margin:14px 0 8px 0; background-color:{COLORS["surface_alt"]}; '
            f'border:1px solid {COLORS["border"]};">'
            "<tr><td><b>Кандидаты из единого каталога знаний</b> "
            f'<span style="color:{COLORS["text_secondary"]}">— эвристический '
            "лексико-функциональный поиск; не входят в рейтинг и требуют ручной проверки "
            "условий и ограничений.</span></td></tr>"
            + "".join(rows)
            + "</table>"
        )



def initialize_knowledge(engine: Engine) -> None:
    """Подготовить стандартную базу при запуске или в изолированном тесте."""
    from triz_dss.infrastructure.database import migrate
    from triz_dss.infrastructure.domain_repository import seed_domains
    from triz_dss.infrastructure.expert_knowledge import seed_expert_knowledge
    from triz_dss.infrastructure.knowledge_import import seed_bundled_knowledge
    from triz_dss.infrastructure.matrix_review import seed_classical_matrix
    from triz_dss.infrastructure.principle_reference import seed_principle_references
    from triz_dss.infrastructure.seed import seed_parameters, seed_principles

    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_principle_references(session)
        seed_parameters(session)
        seed_domains(session)
        seed_classical_matrix(session)
        seed_expert_knowledge(session)
        seed_bundled_knowledge(session)
        session.commit()


def main() -> int:
    from alembic.util.exc import CommandError

    from triz_dss.infrastructure.database import create_database_engine, data_directory

    try:
        QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
    except AttributeError:
        pass
    app = QApplication(sys.argv)
    apply_theme(app)
    try:
        engine = create_database_engine(data_directory() / "knowledge.sqlite3")
        initialize_knowledge(engine)
    except (OSError, SQLAlchemyError, CommandError, ValueError) as exc:
        QMessageBox.critical(None, "Ошибка базы знаний", str(exc))
        return 1
    window = MainWindow(engine)
    window.start_hardware_probe()
    window.show()
    code = app.exec()
    # Завершить активный шаг до уничтожения Qt и объектов сигналов.
    QThreadPool.globalInstance().waitForDone()
    engine.dispose()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
