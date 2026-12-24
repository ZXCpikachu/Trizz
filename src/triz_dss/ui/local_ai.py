"""Единый контроллер ИИ-анализа и его панели.

Модуль не запускает модель сам: по явному действию пользователя он запускает
worker через ``LocalAIWorkerProcess`` (QProcess), показывает карточку задачи,
уточнения по одному вопросу, прогресс/отмену, карточки решений и ручной рейтинг.
Панели настройки, прогресса, уточнений и результатов переиспользуются главным
окном (вкладка «База знаний → Настройки ИИ», «Результаты» и блок задачи).
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QEvent, QObject, QSignalBlocker, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLayout,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from triz_dss.application.feasibility import (
    FEASIBILITY_LABELS,
    FeasibilityAudit,
    FeasibilityStatus,
)
from triz_dss.application.local_ai import (
    CRITERIA,
    CRITERIA_LABELS,
    MODEL_IDEA_ID_RE,
    MODEL_IDEA_SOURCE,
    PROVIDER_DEFAULT_MODELS,
    PROVIDER_ENV_KEYS,
    PROVIDER_LABELS,
    STAGE_LABELS,
    AnswerGroup,
    AnswerItem,
    CancelledMessage,
    ClarificationMessage,
    ConstraintStatus,
    ErrorMessage,
    LLMProvider,
    LocalAIResult,
    MethodRating,
    MethodResult,
    ModelsMessage,
    PreliminaryEstimate,
    ProgressMessage,
    ProviderCheckMessage,
    RecommendationStatus,
    ResultMessage,
    RuntimeStatus,
    TaskCard,
    TaskCardMessage,
    TaskContextEdits,
    build_answer_summary,
    build_method_ratings,
    determine_winner,
    explain_audit_refs,
    preliminary_scores_for,
    task_digest,
)
from triz_dss.engine.ranking import DEFAULT_WEIGHTS, MINIMIZED
from triz_dss.infrastructure.credentials import CredentialStore
from triz_dss.infrastructure.hardware import (
    CLOUD_CONFIGURED_LABEL,
    CLOUD_NOT_CONFIGURED_LABEL,
    CPU_ACCELERATION_WARNING,
    HardwareReport,
    hardware_lines,
)
from triz_dss.infrastructure.local_ai import LocalAIWorkerProcess, resolve_api_key
from triz_dss.infrastructure.preferences import load_preferences, save_local_cpu_mode
from triz_dss.ui.background_task import BackgroundTask

KIND_LABELS = {
    "rule": "правило",
    "effect": "эффект",
    "principle": "приём",
    "method": "метод",
    "mechanism": "механизм",
}
VERDICT_LABELS = {
    "supported": "supported (по оценке модели условия подтверждены)",
    "conditional": "conditional (по оценке модели условно, нужны данные/проверка)",
    "not_applicable": "not_applicable (по оценке модели неприменимо)",
}
_RUNNING_PROGRESS = {
    "analysis": 0,
    "retrieval": 1,
    "selection": 2,
    "clarification": 2,
    "application": 3,
    "critique": 4,
}
_DONE_PROGRESS = {
    "analysis": 1,
    "retrieval": 2,
    "selection": 3,
    "clarification": 3,
    "application": 4,
    "critique": 5,
}
_STATUS_TITLES = {
    RecommendationStatus.recommended: "рекомендовано",
    RecommendationStatus.conditional: "условно применимо",
    RecommendationStatus.not_recommended: "не рекомендовано",
    RecommendationStatus.excluded: "исключено",
}

_FEASIBILITY_COLORS = {
    FeasibilityStatus.applicable: "#1b5e20",
    FeasibilityStatus.conditional: "#8a5a00",
    FeasibilityStatus.not_applicable: "#b00020",
}

ANSWER_YES = "Да"
ANSWER_NO = "Нет"
ANSWER_UNKNOWN = "Неизвестно"

SETTINGS_SECTIONS = (
    ("mode", "Режим работы", "Провайдер и режим модели"),
    ("hardware", "Локальные модели", "Оборудование, CPU-режим и проверка локальной модели"),
    ("cloud", "Облако", "Ключ API, модель и проверка подключения"),
    ("generation", "Генерация", "Параметры локальной и облачной генерации"),
    ("diagnostics", "Диагностика", "Проверка доступности компонентов и оборудования"),
)
CLOUD_LOCAL_HINT = (
    "Облачные действия недоступны в локальном режиме. Чтобы включить облако, нажмите "
    "кнопку «Режим работы», выберите OpenCode Go или DeepSeek API в поле «Режим модели» "
    "и укажите ключ API в этом разделе. Открытие разделов не меняет режим, ключи и "
    "модель и не запускает сеть."
)


@dataclass
class AnswerChoice:
    """Пара эксклюзивных радиокнопок «Да»/«Нет» (совместимый вспомогательный тип)."""

    question: str
    yes: QRadioButton
    no: QRadioButton
    group: QButtonGroup
    reset: QPushButton

    def value(self) -> str:
        if self.yes.isChecked():
            return ANSWER_YES
        if self.no.isChecked():
            return ANSWER_NO
        return ""

    def reset_value(self) -> None:
        self.group.setExclusive(False)
        self.yes.setChecked(False)
        self.no.setChecked(False)
        self.group.setExclusive(True)


_TEXT_MODEL_IDEA_ID_RE = re.compile(r"IDEA-\d{3}")


def _strip_model_ids(value: str) -> str:
    """Убрать технические IDEA-NNN из видимого текста, не трогая содержимое."""
    return " ".join(_TEXT_MODEL_IDEA_ID_RE.sub("", str(value)).split())


def _plain_label(text: str = "", object_name: str | None = None) -> QLabel:
    label = QLabel()
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    if object_name:
        label.setObjectName(object_name)
    label.setText(text)
    return label


class SortableNumberItem(QTableWidgetItem):
    """Ячейка числовой сортировки; неизвестное значение (None) всегда в конце."""

    def __init__(self, text: str, value: float | None) -> None:
        super().__init__(text)
        self._value = value

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, QTableWidgetItem):
            return NotImplemented
        if not isinstance(other, SortableNumberItem):
            return super().__lt__(other)
        if self._value is None:
            return False
        if other._value is None:
            return True
        return self._value < other._value


def _detail_tab() -> tuple[QWidget, QVBoxLayout]:
    tab = QWidget()
    layout = QVBoxLayout(tab)
    layout.setContentsMargins(10, 10, 10, 10)
    layout.setSpacing(8)
    return tab, layout


def _detail_card(text: str) -> QFrame:
    frame = QFrame()
    frame.setObjectName("detailCard")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(10, 8, 10, 8)
    layout.setSpacing(4)
    layout.addWidget(_plain_label(text, "detailText"))
    return frame


def _collapsible_detail(title: str, content: QWidget) -> QWidget:
    holder = QWidget()
    layout = QVBoxLayout(holder)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)
    toggle = QToolButton()
    toggle.setObjectName("detailToggle")
    toggle.setCheckable(True)
    toggle.setChecked(False)
    toggle.setText(f"Показать: {title}")
    toggle.setAccessibleName(f"Показать или скрыть: {title}")
    toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    content.setVisible(False)

    def switch(checked: bool) -> None:
        content.setVisible(checked)
        toggle.setText(("Скрыть: " if checked else "Показать: ") + title)

    toggle.toggled.connect(switch)
    layout.addWidget(toggle)
    layout.addWidget(content)
    return holder


def _stat_card(
    label_text: str, tone: str = "", object_name: str = "statCard"
) -> tuple[QFrame, QLabel, QLabel]:
    frame = QFrame()
    frame.setObjectName(object_name)
    if tone:
        frame.setProperty("tone", tone)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(12, 8, 12, 8)
    layout.setSpacing(2)
    title = QLabel(label_text)
    title.setObjectName("statLabel")
    value = QLabel("—")
    value.setObjectName("statValue")
    value.setWordWrap(True)
    note = QLabel("")
    note.setObjectName("statNote")
    note.setWordWrap(True)
    layout.addWidget(title)
    layout.addWidget(value)
    layout.addWidget(note)
    return frame, value, note


def _bullets(values: list[str]) -> str:
    if not values:
        return "—"
    return "\n".join(f"• {value}" for value in values)


def _clear_layout(layout: QLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        if item is None:
            continue
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()
        child_layout = item.layout()
        if child_layout is not None:
            _clear_layout(child_layout)


def _task_card_lines(card: TaskCard) -> str:
    lines = [
        "Текущая структурированная карточка задачи (предложения модели; поля слева — приоритетнее):",
    ]
    for label, value in (
        ("Предметная область", card.domain),
        ("Объект", card.object),
        ("Цель", card.goal),
        ("Условия", "; ".join(card.conditions)),
        ("Ограничения", "; ".join(card.constraints)),
        ("Ресурсы", "; ".join(card.resources)),
        ("Техническое противоречие", card.technical_contradiction),
        ("Физическое противоречие", card.physical_contradiction),
        ("Идеальный конечный результат", card.ideal_result),
        ("Неизвестно", "; ".join(card.unknowns)),
    ):
        if value:
            lines.append(f"• {label}: {value}")
    return "\n".join(lines)


def _is_non_catalog_method(method: Any) -> bool:
    """Внутренняя проверка происхождения без показа технических меток пользователю."""
    origin = getattr(method, "origin", None)
    if origin is not None:
        return bool(origin == "model")
    return (
        getattr(method, "kind", "") == "idea"
        or getattr(method, "source", "") == MODEL_IDEA_SOURCE
        or bool(MODEL_IDEA_ID_RE.fullmatch(str(getattr(method, "id", ""))))
    )


class LocalAITab(QWidget):
    """Единый контроллер ИИ-сценария с переиспользуемыми панелями.

    В автономном режиме (``embedded=False``) панели размещаются внутри этого
    виджета. В главном окне (``embedded=True``) панели ``settings_widget``,
    ``progress_widget``, ``questions_widget`` и ``results_widget`` извлекаются
    и встраиваются в «Базу знаний» и «Результаты». Уточнения находятся
    в прокручиваемой области результатов сразу после прогресса.
    """

    question_ready = Signal()

    def __init__(
        self,
        task_provider: Callable[[], str],
        backend: LocalAIWorkerProcess | None = None,
        parent: QWidget | None = None,
        *,
        embedded: bool = False,
        edits_provider: Callable[[], TaskContextEdits | None] | None = None,
        task_card_handler: Callable[[TaskCard], None] | None = None,
        notice_label: QLabel | None = None,
        key_store: CredentialStore | None = None,
        database_path: str | None = None,
    ) -> None:
        super().__init__(parent)
        self.task_provider = task_provider
        self.edits_provider = edits_provider
        self.task_card_handler = task_card_handler
        self.database_path = database_path
        self.backend: Any = backend if backend is not None else LocalAIWorkerProcess(parent=self)
        self._key_store = key_store if key_store is not None else CredentialStore()
        self._key_provider = LLMProvider.local
        self.embedded = embedded
        self._generation = 0
        self._request_generation = -1
        self._request_id: str | None = None
        self._task_at_start: str | None = None
        self._running = False
        self._awaiting_answers = False
        self._submitting_round = False
        self._clarification_closed = False
        self._last_clarification_round = 0
        self._checking = False
        self._check_request_id: str | None = None
        self._listing_models = False
        self._models_request_id: str | None = None
        self._models_in_progress = False
        self._pending_analysis = False
        self._model_options: dict[LLMProvider, list[dict[str, str]]] = {}
        self._status = RuntimeStatus(available=False, message="Проверка компонентов…")
        self._current_result: LocalAIResult | None = None
        self._clarification: ClarificationMessage | None = None
        self._task_card: TaskCard | None = None
        self._round_items: list[tuple[str, str, str]] = []
        self._answer_choices: list[
            tuple[str, str, str, QRadioButton, QRadioButton, QRadioButton]
        ] = []
        self._round_index = 0
        self._round_answers: dict[tuple[str, str], str] = {}
        self._answer_history: list[str] = []
        self._initial_answers: list[AnswerItem] = []
        self._confirmed_checks: dict[str, list[QCheckBox]] = {}
        self._confirmed_labels: dict[str, QLabel] = {}
        self._constraint_combos: dict[str, QComboBox] = {}
        self._criteria_spins: dict[str, dict[str, QDoubleSpinBox]] = {}
        self._rating_labels: dict[str, QLabel] = {}
        self._recommendation_labels: dict[str, QLabel] = {}
        self._preliminary_labels: dict[str, dict[str, QLabel]] = {}
        self._feasibility_headers: dict[str, QLabel] = {}
        self._feasibility_reasons: dict[str, QLabel] = {}
        self._method_cards: dict[str, QGroupBox] = {}
        self._manual_review_confirmed = False
        self._recheck_buttons: dict[str, QPushButton] = {}
        self._status_badges: dict[str, QLabel] = {}
        self._method_briefs: dict[str, QLabel] = {}
        self._comparison_rows: list[MethodRating] = []
        self._comparison_methods: dict[str, MethodResult] = {}
        self._hardware_report: HardwareReport | None = None
        self._hardware_task = BackgroundTask(self)
        self._hardware_task.succeeded.connect(self._on_hardware_report)
        self._hardware_task.failed.connect(self._on_hardware_failed)

        self._build_panels(notice_label)
        self._restore_saved_state()
        if not embedded:
            self.start_button.show()
            outer = QVBoxLayout(self)
            outer.setContentsMargins(16, 16, 16, 16)
            outer.setSpacing(12)
            outer.addWidget(self.settings_widget)
            outer.addWidget(self.progress_widget)
            outer.addWidget(self.questions_widget)
            outer.addWidget(self.results_widget)
            outer.addStretch(1)

        self._connect_backend(self.backend)
        self._update_provider_ui()
        self._update_controls()
        self._refresh_availability()
        if (
            self._provider() is not LLMProvider.local
            and self._provider_key()
            and callable(getattr(self.backend, "start_models", None))
        ):
            QTimer.singleShot(0, self.load_models)

    def _connect_backend(self, backend: Any) -> None:
        backend.progress.connect(self._on_progress)
        backend.clarification.connect(self._on_clarification)
        backend.result.connect(self._on_result)
        backend.error.connect(self._on_error)
        backend.cancelled.connect(self._on_cancelled)
        backend.finished.connect(self._on_finished)
        task_card_signal = getattr(backend, "task_card", None)
        if task_card_signal is not None and hasattr(task_card_signal, "connect"):
            task_card_signal.connect(self._on_task_card)
        provider_check_signal = getattr(backend, "provider_check", None)
        if provider_check_signal is not None and hasattr(provider_check_signal, "connect"):
            provider_check_signal.connect(self._on_provider_check)
        models_signal = getattr(backend, "models_listed", None)
        if models_signal is not None and hasattr(models_signal, "connect"):
            models_signal.connect(self._on_models_listed)

    def set_backend(self, backend: Any) -> None:
        """Подключить другой backend (используется тестами с fake worker)."""
        self.backend = backend
        self._connect_backend(backend)
        self._refresh_availability()
        self._update_controls()

    # ------------------------------------------------------------------ panels
    def _build_panels(self, notice_label: QLabel | None) -> None:
        # --- settings panel (База знаний → Настройки ИИ) ---
        self.settings_widget = QWidget()
        self.settings_widget.setObjectName("localAiSettings")
        settings_layout = QVBoxLayout(self.settings_widget)
        settings_layout.setContentsMargins(4, 4, 4, 4)
        settings_layout.setSpacing(10)
        heading = _plain_label("Настройки ИИ-анализа")
        heading.setObjectName("heading")
        settings_layout.addWidget(heading)
        self.current_mode_label = _plain_label("")
        self.current_mode_label.setObjectName("currentModeSummary")
        self.current_mode_label.setAccessibleName("Текущий режим ИИ")
        settings_layout.addWidget(self.current_mode_label)

        self.mode_group = QGroupBox("Режим работы")
        mode_group_layout = QVBoxLayout(self.mode_group)
        mode_group_layout.setContentsMargins(12, 12, 12, 12)
        mode_group_layout.setSpacing(8)
        provider_row = QHBoxLayout()
        provider_row.setSpacing(8)
        provider_row.addWidget(_plain_label("Режим модели:"))
        self.provider_combo = QComboBox()
        for provider in (LLMProvider.local, LLMProvider.opencode_go, LLMProvider.deepseek):
            self.provider_combo.addItem(PROVIDER_LABELS[provider], provider.value)
        self.provider_combo.setAccessibleName("Режим модели")
        self.provider_combo.setMinimumWidth(0)
        self.provider_combo.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.provider_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.provider_combo.setMinimumContentsLength(10)
        self.provider_combo.currentIndexChanged.connect(self._on_provider_changed)
        provider_row.addWidget(self.provider_combo, 1)
        mode_group_layout.addLayout(provider_row)
        self.mode_status_hint = _plain_label(
            "Локальный режим: llama.cpp CUDA (при отсутствии CUDA — только вручную на CPU). "
            "Облачный режим требует явного выбора провайдера и ключа."
        )
        self.mode_status_hint.setObjectName("hint")
        mode_group_layout.addWidget(self.mode_status_hint)

        self.hardware_group = QGroupBox("Локальные модели и аппаратная совместимость")
        hardware_layout = QVBoxLayout(self.hardware_group)
        hardware_layout.setContentsMargins(12, 12, 12, 12)
        hardware_layout.setSpacing(8)
        self.hardware_summary = _plain_label(
            "Проверка оборудования ещё не выполнялась."
        )
        self.hardware_summary.setObjectName("hardwareSummary")
        hardware_layout.addWidget(self.hardware_summary)
        self.hardware_details = _plain_label("")
        self.hardware_details.setObjectName("hardwareDetail")
        hardware_layout.addWidget(self.hardware_details)
        self.local_cpu_checkbox = QCheckBox(
            "Разрешить ручной запуск локальной модели\nна CPU (медленнее)"
        )
        self.local_cpu_checkbox.setAccessibleName(
            "Разрешить ручной запуск локальной модели на процессоре"
        )
        self.local_cpu_checkbox.setToolTip(
            "Разрешить ручной запуск локальной модели на CPU (медленнее)"
        )
        try:
            self.local_cpu_checkbox.setChecked(load_preferences().local_cpu_mode)
        except OSError:
            self.local_cpu_checkbox.setChecked(False)
        self.local_cpu_checkbox.toggled.connect(self._local_cpu_toggled)
        hardware_layout.addWidget(self.local_cpu_checkbox)
        self.local_cpu_warning = _plain_label("")
        self.local_cpu_warning.setObjectName("nodeAlert")
        self.local_cpu_warning.setProperty("tone", "warning")
        self.local_cpu_warning.hide()
        hardware_layout.addWidget(self.local_cpu_warning)
        self.hardware_button = QPushButton("Проверить оборудование")
        self.hardware_button.setAccessibleName("Проверить оборудование")
        self.hardware_button.setMinimumHeight(36)
        self.hardware_button.setMinimumWidth(0)
        self.hardware_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.hardware_button.clicked.connect(lambda: self.refresh_hardware(async_check=True))
        hardware_layout.addWidget(self.hardware_button)

        self.cloud_group = QGroupBox("Облачные провайдеры")
        cloud_group_layout = QVBoxLayout(self.cloud_group)
        cloud_group_layout.setContentsMargins(12, 12, 12, 12)
        cloud_group_layout.setSpacing(8)
        self.cloud_local_hint = _plain_label(CLOUD_LOCAL_HINT)
        self.cloud_local_hint.setObjectName("hint")
        self.cloud_local_hint.setAccessibleName("Недоступность облачных действий")
        cloud_group_layout.addWidget(self.cloud_local_hint)
        self.cloud_box = QWidget()
        cloud_layout = QVBoxLayout(self.cloud_box)
        cloud_layout.setContentsMargins(0, 0, 0, 0)
        cloud_layout.setSpacing(8)
        model_row = QHBoxLayout()
        model_row.setSpacing(8)
        model_row.addWidget(_plain_label("Модель:"))
        self.model_combo = QComboBox()
        self.model_combo.setAccessibleName("Модель облачного API")
        self.model_combo.setMinimumWidth(0)
        self.model_combo.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.model_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.model_combo.setMinimumContentsLength(8)
        self.model_combo.currentIndexChanged.connect(self._on_model_changed)
        model_row.addWidget(self.model_combo, 1)
        cloud_layout.addLayout(model_row)
        self.load_models_button = QPushButton("Загрузить модели")
        self.load_models_button.setAccessibleName("Загрузить доступные модели провайдера")
        self.load_models_button.setMinimumHeight(36)
        self.load_models_button.setMinimumWidth(0)
        self.load_models_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.load_models_button.clicked.connect(self.load_models)
        cloud_layout.addWidget(self.load_models_button)
        self.model_hint = _plain_label("")
        self.model_hint.setObjectName("hint")
        cloud_layout.addWidget(self.model_hint)
        key_row = QHBoxLayout()
        key_row.setSpacing(8)
        key_row.addWidget(_plain_label("Ключ API:"))
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_edit.setMaxLength(512)
        self.api_key_edit.setClearButtonEnabled(True)
        self.api_key_edit.setAccessibleName("Ключ API (сохраняется локально)")
        self.api_key_edit.setMinimumWidth(0)
        self.api_key_edit.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.api_key_edit.textChanged.connect(lambda _text: self._update_controls())
        self.api_key_edit.editingFinished.connect(self._remember_current_key)
        key_row.addWidget(self.api_key_edit, 1)
        cloud_layout.addLayout(key_row)
        self.save_key_button = QPushButton("Сохранить ключ")
        self.save_key_button.setAccessibleName("Сохранить ключ API для выбранного провайдера")
        self.save_key_button.setMinimumHeight(36)
        self.save_key_button.setMinimumWidth(0)
        self.save_key_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.save_key_button.clicked.connect(self.save_current_key)
        cloud_layout.addWidget(self.save_key_button)
        self.key_hint = _plain_label("")
        self.key_hint.setObjectName("hint")
        cloud_layout.addWidget(self.key_hint)
        self.check_connection_button = QPushButton("Проверить подключение")
        self.check_connection_button.setAccessibleName("Проверить подключение провайдера")
        self.check_connection_button.setMinimumHeight(36)
        self.check_connection_button.setMinimumWidth(0)
        self.check_connection_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.check_connection_button.clicked.connect(self.check_connection)
        cloud_layout.addWidget(self.check_connection_button)
        cloud_group_layout.addWidget(self.cloud_box)
        self.cloud_box.hide()

        self.generation_group = QGroupBox("Дополнительные параметры")
        generation_layout = QVBoxLayout(self.generation_group)
        generation_layout.setContentsMargins(12, 12, 12, 12)
        generation_layout.setSpacing(8)
        self.generation_info = _plain_label(
            "Локальная генерация: контекст 8192 токена, температура 0.2, до 4 методов, "
            "до 2 автоматических раундов уточнений (5 + 2 вопроса). Облачный ответ при "
            "обрезке повторяется с увеличенным лимитом. Текст задачи и ключи не записываются "
            "в постоянные логи."
        )
        self.generation_info.setObjectName("hint")
        generation_layout.addWidget(self.generation_info)

        self.status_group = QGroupBox("Проверка компонентов")
        status_group_layout = QVBoxLayout(self.status_group)
        status_group_layout.setContentsMargins(12, 12, 12, 12)
        status_group_layout.setSpacing(8)
        self.status_label = _plain_label("Проверка компонентов…")
        self.status_label.setAccessibleName("Статус проверки компонентов")
        status_group_layout.addWidget(self.status_label)
        self.recheck_button = QPushButton("Проверить компоненты")
        self.recheck_button.setAccessibleName("Проверить компоненты")
        self.recheck_button.setMinimumHeight(36)
        self.recheck_button.setMinimumWidth(0)
        self.recheck_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.recheck_button.clicked.connect(self._on_recheck_clicked)
        status_group_layout.addWidget(self.recheck_button)

        self.settings_buttons_widget = QWidget()
        self.settings_buttons_widget.setObjectName("settingsSections")
        self.settings_buttons_layout = QGridLayout(self.settings_buttons_widget)
        self.settings_buttons_layout.setContentsMargins(0, 0, 0, 0)
        self.settings_buttons_layout.setHorizontalSpacing(8)
        self.settings_buttons_layout.setVerticalSpacing(8)
        self.settings_buttons_layout.setColumnStretch(0, 1)
        self.settings_buttons_layout.setColumnStretch(1, 1)
        self.settings_buttons: dict[str, QPushButton] = {}
        self.settings_section_buttons: list[QPushButton] = []
        self._settings_button_columns = 2
        for index, (key, title, tooltip) in enumerate(SETTINGS_SECTIONS):
            button = QPushButton(title)
            button.setMinimumHeight(36)
            button.setMaximumHeight(36)
            button.setMinimumWidth(0)
            button.setSizePolicy(
                QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed
            )
            button.setAccessibleName(f"Открыть раздел настроек: {title}")
            button.setToolTip(tooltip)
            button.clicked.connect(
                lambda _checked=False, section=key: self._open_settings_dialog(section)
            )
            self.settings_buttons[key] = button
            self.settings_section_buttons.append(button)
            self.settings_buttons_layout.addWidget(button, index // 2, index % 2)
        self.settings_buttons_widget.installEventFilter(self)
        self.settings_widget.installEventFilter(self)
        settings_layout.addWidget(self.settings_buttons_widget)

        self._settings_dialogs: dict[str, QDialog] = {}
        self._settings_close_buttons: dict[str, QPushButton] = {}
        for key, title, content in (
            ("mode", "Режим работы", self.mode_group),
            ("hardware", "Локальные модели", self.hardware_group),
            ("cloud", "Облако", self.cloud_group),
            ("generation", "Генерация", self.generation_group),
            ("diagnostics", "Диагностика", self.status_group),
        ):
            dialog, close_button = self._create_settings_dialog(title, content)
            dialog.setObjectName(f"settingsDialog_{key}")
            self._settings_dialogs[key] = dialog
            self._settings_close_buttons[key] = close_button
        self.settings_dialogs = self._settings_dialogs
        settings_layout.addStretch(1)
        self._reflow_settings_buttons()

        # --- progress panel (Результаты) ---
        self.progress_widget = QWidget()
        self.progress_widget.setObjectName("localAiProgress")
        progress_layout = QVBoxLayout(self.progress_widget)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(6)
        controls = QHBoxLayout()
        self.stage_label = _plain_label("Ожидание запуска.")
        self.stage_label.setObjectName("hint")
        self.stage_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.start_button = QPushButton("Запустить локальный анализ")
        self.start_button.setMinimumHeight(36)
        self.start_button.clicked.connect(self.start_analysis)
        self.start_button.hide()
        self.cancel_button = QPushButton("Отменить")
        self.cancel_button.setMinimumHeight(32)
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_analysis)
        controls.addWidget(self.start_button)
        controls.addWidget(self.cancel_button)
        controls.addStretch(1)
        progress_layout.addLayout(controls)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 5)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("%v из %m этапов")
        progress_layout.addWidget(self.progress_bar)
        self.progress_steps = _plain_label("Завершено этапов: 0 из 4")
        self.progress_steps.setObjectName("hint")
        progress_layout.addWidget(self.progress_steps)
        progress_layout.addWidget(self.stage_label)
        self.notice = notice_label if notice_label is not None else _plain_label("")
        self.notice.setObjectName("status")
        if notice_label is None:
            progress_layout.addWidget(self.notice)

        # --- questions panel (в прокручиваемых «Результатах» перед решениями) ---
        self.questions_widget = QWidget()
        questions_layout = QVBoxLayout(self.questions_widget)
        questions_layout.setContentsMargins(0, 0, 0, 0)
        questions_layout.setSpacing(8)
        self.user_box = QGroupBox("Сообщено пользователем")
        user_layout = QVBoxLayout(self.user_box)
        self.user_text = _plain_label("Текст задачи ещё не передан.")
        user_layout.addWidget(self.user_text)
        questions_layout.addWidget(self.user_box)
        if self.embedded:
            self.user_box.hide()

        self.clarification_box = QGroupBox("Уточнения по задаче")
        clarification_layout = QVBoxLayout(self.clarification_box)
        clarification_note = _plain_label(
            "Вопросы показываются сразу все. Для каждого выберите «Да» (подтверждаю условие), "
            "«Нет» (отрицаю условие) или «Неизвестно» и нажмите «Продолжить». Следующий раунд "
            "модель формирует с учётом всех ответов и ваших правок. «Завершить досрочно» "
            "останавливает уточнения; ручные оценки и правки не сбрасываются."
        )
        clarification_note.setObjectName("clarificationNote")
        self.clarification_analysis = _plain_label("")
        self.question_progress = _plain_label("")
        self.question_progress.setObjectName("clarificationMeta")
        clarification_layout.addWidget(self.question_progress)
        self.question_label = _plain_label("")
        self.question_label.setObjectName("questionHeader")
        clarification_layout.addWidget(self.question_label)
        self.clarification_methods = QWidget()
        self.clarification_methods_layout = QVBoxLayout(self.clarification_methods)
        self.clarification_methods_layout.setContentsMargins(0, 0, 0, 0)
        self.clarification_methods_layout.setSpacing(10)
        self.clarification_methods.hide()
        clarification_layout.addWidget(self.clarification_methods)
        clarification_buttons = QHBoxLayout()
        clarification_buttons.setSpacing(8)
        self.continue_button = QPushButton("Продолжить")
        self.continue_button.setObjectName("primary")
        self.continue_button.setAccessibleName("Отправить ответы раунда и продолжить")
        self.continue_button.setEnabled(False)
        self.continue_button.clicked.connect(self._continue_round)
        self.finish_button = QPushButton("Завершить досрочно")
        self.finish_button.setProperty("variant", "secondary")
        self.finish_button.setAccessibleName("Завершить уточнения досрочно")
        self.finish_button.setEnabled(False)
        self.finish_button.clicked.connect(self._finish_early)
        self.skip_button = self.finish_button
        clarification_buttons.addWidget(self.continue_button)
        clarification_buttons.addWidget(self.finish_button)
        clarification_buttons.addStretch(1)
        clarification_layout.addLayout(clarification_buttons)
        clarification_layout.addWidget(clarification_note)
        self.analysis_toggle = QCheckBox("Показать разбор задачи")
        self.analysis_toggle.toggled.connect(self.clarification_analysis.setVisible)
        self.analysis_toggle.setVisible(self.embedded)
        self.clarification_analysis.setVisible(not self.embedded)
        clarification_layout.addWidget(self.analysis_toggle)
        clarification_layout.addWidget(self.clarification_analysis)
        self.clarification_box.hide()
        questions_layout.addWidget(self.clarification_box)

        # --- results panel (Результаты) ---
        self.results_widget = QScrollArea()
        self.results_widget.setObjectName("localAiResults")
        self.results_widget.setFrameShape(QFrame.Shape.NoFrame)
        self.results_widget.setWidgetResizable(True)
        self.results_widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.results_content = QWidget()
        results_layout = QVBoxLayout(self.results_content)
        results_layout.setContentsMargins(0, 0, 0, 0)
        results_layout.setSpacing(10)
        self.results_content_layout = results_layout
        self.results_widget.setWidget(self.results_content)
        self.results_viewport = self.results_widget.viewport()
        self.results_viewport.installEventFilter(self)
        if self.embedded:
            results_layout.addWidget(self.questions_widget)
        self.result_box = QGroupBox("Результаты ИИ-анализа")
        result_layout = QVBoxLayout(self.result_box)
        self.result_warning = _plain_label("")
        self.result_warning.setObjectName("status")
        self.result_warning.hide()
        result_layout.addWidget(self.result_warning)
        self.solution_count = _plain_label("", object_name="solutionCount")
        result_layout.addWidget(self.solution_count)
        self.summary_strip = QFrame()
        self.summary_strip.setObjectName("summaryStrip")
        summary_grid = QGridLayout(self.summary_strip)
        summary_grid.setContentsMargins(0, 0, 0, 0)
        summary_grid.setHorizontalSpacing(8)
        summary_grid.setVerticalSpacing(8)
        self.summary_values: dict[str, QLabel] = {}
        self.summary_notes: dict[str, QLabel] = {}
        summary_specs = (
            ("goal", "Цель задачи", "blue", 0, 0, 1, 2),
            ("status", "Статус анализа", "", 0, 2, 1, 1),
            ("total", "Найдено решений", "", 0, 3, 1, 1),
            ("applicable", "Применимо", "green", 1, 0, 1, 1),
            ("conditional", "Условно применимо", "yellow", 1, 1, 1, 1),
            ("not_applicable", "Неприменимо", "red", 1, 2, 1, 1),
            ("critical", "Критические ограничения", "red", 1, 3, 1, 1),
        )
        for key, title, tone, row, column, row_span, column_span in summary_specs:
            card, value, note = _stat_card(title, tone=tone)
            self.summary_values[key] = value
            self.summary_notes[key] = note
            summary_grid.addWidget(card, row, column, row_span, column_span)
        summary_grid.setColumnStretch(0, 1)
        summary_grid.setColumnStretch(1, 1)
        summary_grid.setColumnStretch(2, 1)
        summary_grid.setColumnStretch(3, 1)
        self.summary_strip.hide()
        result_layout.addWidget(self.summary_strip)
        self.methods_widget = QWidget()
        self.methods_layout = QVBoxLayout(self.methods_widget)
        self.methods_layout.setContentsMargins(0, 0, 0, 0)
        self.methods_layout.setSpacing(10)
        result_layout.addWidget(self.methods_widget)
        comparison_frame = QFrame()
        comparison_frame.setObjectName("technicalBox")
        comparison_layout = QVBoxLayout(comparison_frame)
        comparison_layout.setContentsMargins(10, 8, 10, 8)
        comparison_layout.setSpacing(6)
        comparison_heading = _plain_label("Сравнение решений")
        comparison_heading.setObjectName("subheading")
        comparison_layout.addWidget(comparison_heading)
        comparison_controls = QHBoxLayout()
        comparison_controls.addWidget(_plain_label("Фильтр:"))
        self.comparison_filter = QComboBox()
        self.comparison_filter.setAccessibleName("Фильтр сравнения решений")
        self.comparison_filter.addItem("Все решения", "all")
        self.comparison_filter.addItem("Применимые", "green")
        self.comparison_filter.addItem("Условно применимые", "yellow")
        self.comparison_filter.addItem("Неприменимые", "red")
        self.comparison_filter.currentIndexChanged.connect(self._apply_comparison_filter)
        comparison_controls.addWidget(self.comparison_filter)
        self.comparison_search = QLineEdit()
        self.comparison_search.setPlaceholderText("Поиск по названию метода")
        self.comparison_search.setClearButtonEnabled(True)
        self.comparison_search.setAccessibleName("Поиск в сравнении решений")
        self.comparison_search.textChanged.connect(self._apply_comparison_filter)
        comparison_controls.addWidget(self.comparison_search, 1)
        comparison_layout.addLayout(comparison_controls)
        self.comparison_table = QTableWidget(0, 10)
        self.comparison_table.setObjectName("comparisonTable")
        self.comparison_table.setHorizontalHeaderLabels(
            [
                "Метод решения",
                "Статус применимости",
                "Соответствие цели",
                "Реализуемость",
                "Эффективность",
                "Ресурсоёмкость",
                "Сложность",
                "Риски",
                "Итоговая оценка",
                "Полнота оценки",
            ]
        )
        self.comparison_table.verticalHeader().hide()
        self.comparison_table.setAlternatingRowColors(True)
        self.comparison_table.setShowGrid(False)
        self.comparison_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.comparison_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.comparison_table.setSortingEnabled(True)
        self.comparison_table.setMinimumHeight(130)
        self.comparison_table.setMaximumHeight(240)
        comparison_header = self.comparison_table.horizontalHeader()
        comparison_header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        comparison_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        comparison_header.setStretchLastSection(False)
        self.comparison_table.setColumnWidth(1, 140)
        self.comparison_table.setColumnWidth(8, 110)
        self.comparison_table.setColumnWidth(9, 110)
        comparison_layout.addWidget(self.comparison_table)
        comparison_layout.addWidget(
            _plain_label(
                "«—» означает неизвестное значение (не ноль). Условно применимое решение "
                "не становится гарантированно применимым из-за высокого балла. Итоговая "
                "рекомендация появляется только после ручной проверки ограничений.",
                object_name="hint",
            )
        )
        self.comparison_frame = comparison_frame
        self.comparison_frame.hide()
        result_layout.addWidget(self.comparison_frame)
        self.answer_summary = _plain_label("", object_name="answerSummary")
        self.answer_summary.hide()
        result_layout.addWidget(self.answer_summary)
        self.technical_toggle = QPushButton("Показать технические сведения")
        self.technical_toggle.setCheckable(True)
        self.technical_toggle.setChecked(False)
        self.technical_toggle.toggled.connect(self._toggle_technical_details)
        self.technical_toggle.hide()
        result_layout.addWidget(self.technical_toggle, 0, Qt.AlignmentFlag.AlignLeft)
        self.analysis_label = _plain_label("")
        self.analysis_label.hide()
        result_layout.addWidget(self.analysis_label)
        rating_heading = _plain_label("Сравнение и рейтинг решений")
        rating_heading.setObjectName("heading")
        result_layout.addWidget(rating_heading)
        rating_hint = _plain_label(
            "Предварительная сортировка использует единый engine.ranking.rank и "
            "DEFAULT_WEIGHTS: оценки 0…1 задаёт ИИ предварительно (их можно изменить) "
            "или пользователь; «неизвестно» не считается нулём. Для ресурсоёмкости, "
            "сложности и рисков 1 — максимум затрат/сложности/риска; инверсию выполняет "
            "только rank. Все варианты сравниваются без бонуса за источник. Итоговая "
            "рекомендация формируется только после вашей ручной проверки ограничений."
        )
        rating_hint.setObjectName("hint")
        result_layout.addWidget(rating_hint)
        self.confirm_review_button = QPushButton("Подтвердить ручную проверку ограничений")
        self.confirm_review_button.setCheckable(True)
        self.confirm_review_button.setChecked(False)
        self.confirm_review_button.toggled.connect(self._on_review_confirmed)
        result_layout.addWidget(self.confirm_review_button)
        self.rating_summary = _plain_label("")
        result_layout.addWidget(self.rating_summary)
        self.rejected_toggle = QPushButton("Отклонённые решения (0) — показать")
        self.rejected_toggle.setCheckable(True)
        self.rejected_toggle.setChecked(False)
        self.rejected_toggle.toggled.connect(self._toggle_rejected)
        self.rejected_toggle.hide()
        result_layout.addWidget(self.rejected_toggle)
        self.rejected_widget = QWidget()
        self.rejected_layout = QVBoxLayout(self.rejected_widget)
        self.rejected_layout.setContentsMargins(0, 0, 0, 0)
        self.rejected_layout.setSpacing(8)
        self.rejected_widget.hide()
        result_layout.addWidget(self.rejected_widget)
        self.result_box.hide()
        results_layout.addWidget(self.result_box)
        results_layout.addStretch()

    def embed_question_card(self, widget: QWidget) -> None:
        """Встроить структурированную карточку вопросов перед уточнениями ИИ и решениями."""
        if not self.embedded:
            return
        layout = self.results_content_layout
        index = layout.indexOf(self.questions_widget)
        if index < 0:
            index = 0
        layout.insertWidget(index, widget)

    def embed_solutions_widget(self, widget: QWidget) -> None:
        """Встроить детерминированные решения после вопросов и до карточек ИИ."""
        if not self.embedded:
            return
        layout = self.results_content_layout
        index = layout.indexOf(self.result_box)
        if index < 0:
            index = max(layout.count() - 1, 0)
        layout.insertWidget(index, widget, 1)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Resize and watched in (
            getattr(self, "settings_buttons_widget", None),
            getattr(self, "settings_widget", None),
        ):
            self._reflow_settings_buttons()
        if event.type() == QEvent.Type.Resize and watched is getattr(self, "results_viewport", None):
            self._fit_status_rows()
        return super().eventFilter(watched, event)

    def _reflow_settings_buttons(self) -> None:
        """Разложить кнопки разделов настроек: 2 колонки или 1 на узкой ширине."""
        buttons = getattr(self, "settings_section_buttons", ())
        layout = getattr(self, "settings_buttons_layout", None)
        host = getattr(self, "settings_buttons_widget", None)
        if not buttons or layout is None or host is None:
            return
        available = host.width()
        if available <= 0:
            available = max(getattr(self, "settings_widget", host).width() - 8, 0)
        max_needed = max(button.minimumSizeHint().width() for button in buttons)
        spacing = layout.horizontalSpacing()
        if spacing < 0:
            spacing = 8
        columns = 2 if available >= max_needed * 2 + spacing + 32 else 1
        remainder = 0
        usable = available - spacing * (columns - 1)
        if available > 0 and usable > 0:
            remainder = usable % columns
        layout.setContentsMargins(0, 0, remainder, 0)
        rows = (len(buttons) + columns - 1) // columns
        vertical = layout.verticalSpacing()
        if vertical < 0:
            vertical = 8
        required_height = rows * 36 + max(rows - 1, 0) * vertical
        if host.minimumHeight() != required_height or host.maximumHeight() != required_height:
            host.setFixedHeight(required_height)
        if (
            columns == getattr(self, "_settings_button_columns", 2)
            and layout.count() == len(buttons)
        ):
            return
        for button in buttons:
            layout.removeWidget(button)
        for column in range(2):
            layout.setColumnStretch(column, 1 if column < columns else 0)
        for index, button in enumerate(buttons):
            layout.addWidget(button, index // columns, index % columns)
            button.setVisible(True)
        self._settings_button_columns = columns

    def _create_settings_dialog(
        self, title: str, content: QWidget
    ) -> tuple[QDialog, QPushButton]:
        dialog = QDialog(self.settings_widget)
        dialog.setWindowTitle(title)
        dialog.setAccessibleName(f"Настройки: {title}")
        dialog.resize(620, 460)
        dialog.setMinimumSize(320, 220)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        heading = _plain_label(title)
        heading.setObjectName("heading")
        layout.addWidget(heading)
        scroll = QScrollArea(dialog)
        scroll.setObjectName("settingsDialogScroll")
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setAccessibleName(f"Содержимое раздела «{title}»")
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(4, 4, 4, 4)
        page_layout.setSpacing(8)
        page_layout.addWidget(content)
        page_layout.addStretch(1)
        scroll.setWidget(page)
        layout.addWidget(scroll, 1)
        close_button = QPushButton("Закрыть")
        close_button.setMinimumHeight(36)
        close_button.setAccessibleName(f"Закрыть раздел «{title}»")
        close_button.clicked.connect(dialog.close)
        layout.addWidget(close_button, 0, Qt.AlignmentFlag.AlignRight)
        return dialog, close_button

    def _open_settings_dialog(self, section: str) -> None:
        dialog = getattr(self, "_settings_dialogs", {}).get(section)
        if dialog is None:
            return
        dialog.show()
        if dialog.isMinimized():
            dialog.showNormal()
        dialog.raise_()
        dialog.activateWindow()

    # ------------------------------------------------------------------ provider
    def _provider(self) -> LLMProvider:
        data = self.provider_combo.currentData()
        try:
            return LLMProvider(data)
        except (TypeError, ValueError):
            return LLMProvider.local

    def _provider_key(self) -> str | None:
        provider = self._provider()
        if provider is LLMProvider.local:
            return None
        return resolve_api_key(provider, self.api_key_edit.text())

    def _current_model(self) -> str:
        provider = self._provider()
        if provider is LLMProvider.local:
            return ""
        data = self.model_combo.currentData()
        if isinstance(data, str) and data:
            return data
        return PROVIDER_DEFAULT_MODELS.get(provider, "")

    def _populate_models(self, provider: LLMProvider) -> None:
        """Заполнить список моделей: загруженные с API, сохранённая или стандартная."""
        if provider is LLMProvider.local:
            return
        default = PROVIDER_DEFAULT_MODELS.get(provider, "")
        try:
            saved = self._key_store.load_model(provider)
        except OSError:
            saved = None
        options = list(self._model_options.get(provider, []))
        if not options and default:
            options = [{"id": default, "name": default}]
        ids = [str(item.get("id", "")) for item in options]
        if saved and saved not in ids:
            options.append({"id": saved, "name": saved})
            ids.append(saved)
        if not options:
            return
        if saved and saved in ids:
            desired = saved
        elif default in ids:
            desired = default
        else:
            desired = ids[0]
        combo = self.model_combo
        with QSignalBlocker(combo):
            combo.clear()
            for option in options:
                model_id = str(option.get("id", ""))
                if not model_id:
                    continue
                name = str(option.get("name") or model_id)
                text = f"{name} ({model_id})" if name != model_id else model_id
                combo.addItem(text, model_id)
            index = combo.findData(desired)
            combo.setCurrentIndex(max(index, 0))

    def _on_model_changed(self, _index: int = 0) -> None:
        provider = self._provider()
        if provider is LLMProvider.local:
            return
        model = self.model_combo.currentData()
        if not isinstance(model, str) or not model:
            return
        try:
            self._key_store.save_model(provider, model)
        except OSError as exc:
            self.model_hint.setText(f"Не удалось сохранить выбор модели: {exc}")

    def load_models(self) -> None:
        """Запросить у провайдера доступные модели по введённому ключу."""
        provider = self._provider()
        if provider is LLMProvider.local:
            return
        if (
            self._running
            or self._checking
            or self._listing_models
            or bool(getattr(self.backend, "busy", False))
        ):
            self.model_hint.setText(
                "Запрос уже выполняется; дождитесь завершения или отмените его."
            )
            return
        self._remember_current_key(provider)
        api_key = self._provider_key()
        if not api_key:
            env_name = PROVIDER_ENV_KEYS[provider]
            self.model_hint.setText(
                f"Введите ключ API или задайте {env_name}, чтобы загрузить модели."
            )
            return
        start_models = getattr(self.backend, "start_models", None)
        if not callable(start_models):
            self.model_hint.setText("Загрузка списка моделей недоступна в текущем backend.")
            return
        status = self._refresh_availability()
        if not status.available:
            self.model_hint.setText(status.message)
            return
        request_id = uuid.uuid4().hex
        self._listing_models = True
        self._models_request_id = request_id
        self._models_in_progress = True
        self.model_hint.setText("Загрузка списка доступных моделей…")
        self._update_controls()
        try:
            start_models(request_id, provider=provider, api_key=api_key)
        except Exception as exc:  # noqa: BLE001 — ошибка показывается понятно
            self._listing_models = False
            self._models_request_id = None
            self._models_in_progress = False
            self.model_hint.setText(f"Не удалось запустить загрузку моделей: {exc}")
            self._update_controls()

    def _on_models_listed(self, message: ModelsMessage) -> None:
        if not self._listing_models or message.id != self._models_request_id:
            return
        self._listing_models = False
        self._models_request_id = None
        provider = message.provider
        if message.ok and message.models:
            options = [
                {"id": item.id, "name": item.name or item.id}
                for item in message.models
            ]
            self._model_options[provider] = options
            if provider is self._provider():
                self._populate_models(provider)
            self.model_hint.setText(
                f"Доступно моделей: {len(options)}. Выбрана: {self._current_model()}."
            )
        elif message.ok:
            self.model_hint.setText("Сервис вернул пустой список моделей.")
        else:
            self.model_hint.setText(f"Не удалось загрузить модели: {message.message}")
        self._update_controls()

    def _remember_current_key(
        self, provider: LLMProvider | None = None, *, explicit: bool = False
    ) -> bool:
        """Сохранить введённый ключ для его провайдера (пустое поле — удалить)."""
        target = provider if provider is not None else self._key_provider
        if target is LLMProvider.local:
            return False
        text = self.api_key_edit.text().strip()
        label = PROVIDER_LABELS[target]
        try:
            if text:
                self._key_store.save(target, text)
            else:
                self._key_store.delete(target)
        except OSError as exc:
            self.key_hint.setText(f"Не удалось сохранить ключ локально: {exc}")
            return False
        if explicit:
            self.key_hint.setText(
                f"Ключ сохранён локально для «{label}» и будет подставляться автоматически."
                if text
                else f"Сохранённый ключ для «{label}» удалён."
            )
        return True

    def save_current_key(self) -> None:
        """Явное сохранение ключа кнопкой «Сохранить ключ»."""
        provider = self._provider()
        if provider is LLMProvider.local:
            return
        if self._remember_current_key(provider, explicit=True) and self._provider_key():
            self.load_models()

    def _restore_saved_state(self) -> None:
        """Восстановить последний выбранный режим и сохранённый ключ при запуске."""
        try:
            saved_provider = self._key_store.load_selected_provider()
        except OSError:
            saved_provider = None
        if saved_provider is None:
            saved_provider = LLMProvider.local
        index = self.provider_combo.findData(saved_provider.value)
        if index >= 0:
            with QSignalBlocker(self.provider_combo):
                self.provider_combo.setCurrentIndex(index)
        self._key_provider = saved_provider
        if saved_provider is not LLMProvider.local:
            try:
                saved_key = self._key_store.load(saved_provider)
            except OSError:
                saved_key = None
            if saved_key:
                with QSignalBlocker(self.api_key_edit):
                    self.api_key_edit.setText(saved_key)
            self._populate_models(saved_provider)

    def _update_provider_ui(self) -> None:
        provider = self._provider()
        is_cloud = provider is not LLMProvider.local
        if hasattr(self, "local_cpu_warning"):
            if not is_cloud:
                message = ""
                report = self._hardware_report
                if report is not None:
                    if report.local_available and not report.cuda_available:
                        message = report.local_cpu_warning() or CPU_ACCELERATION_WARNING
                    elif not report.local_available:
                        message = f"{report.status_text}. Выберите «Без ИИ» или настройте облачный провайдер."
                self.local_cpu_warning.setText(message)
                self.local_cpu_warning.setVisible(bool(message))
                self.local_cpu_warning.setProperty(
                    "tone", "error" if report is not None and not report.local_available else "warning"
                )
                self.local_cpu_warning.style().unpolish(self.local_cpu_warning)
                self.local_cpu_warning.style().polish(self.local_cpu_warning)
            else:
                self.local_cpu_warning.hide()
        if hasattr(self, "current_mode_label"):
            if is_cloud:
                self.current_mode_label.setText(
                    f"Текущий режим: облачный ИИ — {PROVIDER_LABELS[provider]}."
                )
            else:
                self.current_mode_label.setText(
                    "Текущий режим: локальный офлайн-ИИ (Qwen3-8B)."
                )
        if hasattr(self, "cloud_box"):
            self.cloud_box.setVisible(is_cloud)
            self.cloud_box.setEnabled(is_cloud)
        if hasattr(self, "cloud_local_hint"):
            self.cloud_local_hint.setVisible(not is_cloud)
            self.cloud_local_hint.setText(CLOUD_LOCAL_HINT)
        if not is_cloud:
            self.key_hint.setText("")
            self.model_hint.setText("")
            self.api_key_edit.setPlaceholderText("")
            return
        env_name = PROVIDER_ENV_KEYS[provider]
        self.api_key_edit.setPlaceholderText(f"Ключ API (пусто — использовать {env_name})")
        self.key_hint.setText(
            "Ключ сохраняется для этого провайдера и подставляется при следующем запуске. "
            f"Очистите поле, чтобы удалить сохранённый ключ; без него используется {env_name}."
        )
        if not self.model_hint.text().strip():
            self.model_hint.setText(
                "Выберите модель из списка или нажмите «Загрузить модели», чтобы получить "
                f"доступные по ключу. Текущая модель: {self._current_model()}."
            )

    def _on_provider_changed(self, _index: int = 0) -> None:
        was_active = self._running or self._checking or self._listing_models
        if was_active:
            try:
                self.backend.cancel()
            except Exception:  # noqa: BLE001, S110 — отмена при смене режима
                pass
        old_provider = self._key_provider
        self._remember_current_key(old_provider)
        new_provider = self._provider()
        try:
            self._key_store.save_selected_provider(new_provider)
        except OSError:
            pass
        self._generation += 1
        self._request_id = None
        self._request_generation = -1
        self._awaiting_answers = False
        self._clarification = None
        self._checking = False
        self._check_request_id = None
        self._listing_models = False
        self._models_request_id = None
        self._pending_analysis = False
        self._clear_clarification_ui()
        self._clear_result_ui()
        self._key_provider = new_provider
        with QSignalBlocker(self.api_key_edit):
            self.api_key_edit.clear()
            if new_provider is not LLMProvider.local:
                saved_key = self._key_store.load(new_provider)
                if saved_key:
                    self.api_key_edit.setText(saved_key)
        self.model_hint.setText("")
        self._populate_models(new_provider)
        self.api_key_edit.setPlaceholderText(
            f"Ключ API (пусто — использовать {PROVIDER_ENV_KEYS[new_provider]})"
            if new_provider is not LLMProvider.local
            else ""
        )
        self.user_text.setText("Текст задачи ещё не передан.")
        self.progress_bar.setValue(0)
        self.stage_label.setText(
            "Режим модели изменён: прежний запуск отменён, результаты и подтверждения сброшены."
            if was_active
            else "Режим модели изменён: прежние результаты и подтверждения сброшены."
        )
        self.notice.setText("")
        self._update_provider_ui()
        self._refresh_availability()
        self._update_controls()

    # ------------------------------------------------------------------ status
    def _refresh_availability(self) -> RuntimeStatus:
        provider = self._provider()
        status: RuntimeStatus
        try:
            refresh = getattr(self.backend, "refresh_availability", None)
            query = refresh if callable(refresh) else self.backend.availability
            if provider is LLMProvider.local:
                status = query()
            else:
                try:
                    status = query(provider)
                except TypeError:
                    status = query()
        except Exception as exc:  # noqa: BLE001 — сбой проверки не должен ломать окно
            if provider is LLMProvider.local:
                message = (
                    f"Локальный ИИ недоступен: {exc}. Детерминированный режим "
                    "«Без ИИ» доступен."
                )
            else:
                message = (
                    f"Режим {PROVIDER_LABELS[provider]} недоступен: {exc}. "
                    "Детерминированный режим «Без ИИ» доступен."
                )
            status = RuntimeStatus(
                available=False,
                missing=[str(exc)],
                message=message,
            )
        self._status = status
        self.status_label.setText(status.message)
        if hasattr(self.status_label, "setAccessibleDescription"):
            self.status_label.setAccessibleDescription(status.message)
        self._refresh_hardware_warning(status)
        self._update_controls()
        return self._status

    def _refresh_hardware_warning(self, status: RuntimeStatus) -> None:
        if self._provider() is not LLMProvider.local:
            self.local_cpu_warning.hide()
            return
        message = ""
        if status.local_cpu_only or status.hardware_warning:
            message = status.hardware_warning or CPU_ACCELERATION_WARNING
        elif status.hardware_status:
            message = ""
        if message:
            self.local_cpu_warning.setText(message)
            self.local_cpu_warning.setProperty("tone", "warning")
            self.local_cpu_warning.show()
            self.local_cpu_warning.style().unpolish(self.local_cpu_warning)
            self.local_cpu_warning.style().polish(self.local_cpu_warning)
        elif self._hardware_report is None:
            self.local_cpu_warning.hide()

    # ------------------------------------------------------------------ hardware
    def _on_recheck_clicked(self) -> None:
        self._refresh_availability()
        self.refresh_hardware(async_check=True)

    def _local_cpu_toggled(self, checked: bool) -> None:
        try:
            save_local_cpu_mode(bool(checked))
        except OSError:
            pass
        if self._hardware_report is not None and self._provider() is LLMProvider.local:
            self._update_provider_ui()

    def refresh_hardware(self, *, async_check: bool = True) -> None:
        """Проверить оборудование без блокировки GUI (результат — сигналом)."""
        resolver = getattr(self.backend, "hardware_report", None)
        if not callable(resolver):
            self._on_hardware_report(None)
            return
        if not async_check:
            try:
                report = resolver(refresh=True)
            except Exception as exc:  # noqa: BLE001 — сбой проверки не должен ломать окно
                self._on_hardware_failed(str(exc))
            else:
                self._on_hardware_report(report)
            return
        self.hardware_button.setEnabled(False)
        self.hardware_summary.setText("Проверка оборудования…")
        self._hardware_task.start(lambda: resolver(refresh=True))

    def _cloud_status_text(self) -> str:
        configured = False
        for provider in (LLMProvider.opencode_go, LLMProvider.deepseek):
            try:
                saved_key = self._key_store.load(provider)
            except OSError:
                saved_key = None
            if resolve_api_key(provider, saved_key):
                configured = True
                break
        return CLOUD_CONFIGURED_LABEL if configured else CLOUD_NOT_CONFIGURED_LABEL

    def _on_hardware_report(self, report: HardwareReport | None) -> None:
        self.hardware_button.setEnabled(True)
        if report is None:
            self._hardware_report = None
            self.hardware_summary.setText(
                "Определение оборудования недоступно для текущего backend."
            )
            self.hardware_details.setText(
                "Локальный режим и предупреждения о CPU появятся после подключения "
                "рабочего окружения."
            )
            self._update_provider_ui()
            return
        self._hardware_report = report
        self.hardware_summary.setText(f"Статус оборудования: {report.status_text}")
        lines = hardware_lines(report)
        lines.append(self._cloud_status_text())
        if self._provider() is LLMProvider.local and not report.cuda_available:
            lines.append(f"Предупреждение: {CPU_ACCELERATION_WARNING}")
        self.hardware_details.setText("\n".join(lines))
        self._update_provider_ui()

    def _on_hardware_failed(self, error: str) -> None:
        self.hardware_button.setEnabled(True)
        self._hardware_report = None
        self.hardware_summary.setText("Не удалось проверить оборудование.")
        self.hardware_details.setText(
            f"Причина: {error}. Приложение продолжает работать в доступном режиме; "
            "проверьте драйверы и компоненты."
        )
        self._update_provider_ui()

    def _toggle_technical_details(self, checked: bool) -> None:
        self.analysis_label.setVisible(checked)
        self.technical_toggle.setText(
            "Скрыть технические сведения" if checked else "Показать технические сведения"
        )

    def _update_controls(self) -> None:
        provider = self._provider()
        is_cloud = provider is not LLMProvider.local
        key_present = bool(self._provider_key()) if is_cloud else False
        busy = self._running or self._checking or self._listing_models
        can_start = (
            self._status.available
            and not busy
            and (not is_cloud or key_present)
        )
        self.start_button.setEnabled(can_start)
        self.cancel_button.setEnabled(busy)
        self.recheck_button.setEnabled(not busy)
        self.continue_button.setEnabled(self._awaiting_answers and self._running)
        self.finish_button.setEnabled(self._awaiting_answers and self._running)
        for _mid, _name, _question, yes, no, unknown in self._answer_choices:
            for button in (yes, no, unknown):
                button.setEnabled(self._awaiting_answers and self._running)
        self.provider_combo.setEnabled(not busy)
        self.api_key_edit.setEnabled(is_cloud)
        self.check_connection_button.setEnabled(is_cloud and key_present and not busy)
        self.save_key_button.setEnabled(is_cloud and not busy)
        self.model_combo.setEnabled(is_cloud and not busy)
        self.load_models_button.setEnabled(is_cloud and key_present and not busy)
        self.confirm_review_button.setEnabled(self._current_result is not None)

    # ------------------------------------------------------------------ task changes
    def task_changed(self) -> None:
        """Задача изменена: отменить запуск и сбросить результаты/подтверждения."""
        self._generation += 1
        self._pending_analysis = False
        was_active = self._running or self._checking
        if was_active:
            try:
                self.backend.cancel()
            except Exception:  # noqa: BLE001, S110 — отмена при смене задачи
                pass
        self._request_id = None
        self._request_generation = -1
        self._awaiting_answers = False
        self._submitting_round = False
        self._clarification_closed = True
        self._clarification = None
        self._task_card = None
        self._checking = False
        self._check_request_id = None
        self._clear_clarification_ui()
        self._clear_result_ui()
        self.clarification_box.hide()
        self.user_text.setText("Текст задачи ещё не передан.")
        self.stage_label.setText(
            "Задача изменена: прежний ИИ-анализ отменён, результаты и подтверждения сброшены."
            if was_active
            else "Задача изменена: прежние результаты и подтверждения сброшены."
        )
        self.progress_bar.setValue(0)
        self.notice.setText("")
        self._update_controls()

    def suspend(self) -> None:
        """Изолировать режим: отменить активный запуск и исключить поздние события."""
        self._generation += 1
        self._pending_analysis = False
        self._request_id = None
        self._request_generation = -1
        self._awaiting_answers = False
        self._submitting_round = False
        self._clarification_closed = True
        self._clarification = None
        self._task_card = None
        self._running = False
        self._checking = False
        self._check_request_id = None
        self._listing_models = False
        self._models_request_id = None
        self._clear_clarification_ui()
        self._clear_result_ui()
        self.clarification_box.hide()
        self.user_text.setText("Текст задачи ещё не передан.")
        self.progress_bar.setValue(0)
        self.stage_label.setText("Ожидание запуска.")
        self.notice.setText("")
        try:
            self.backend.cancel()
        except Exception:  # noqa: BLE001, S110 — отмена при смене режима
            pass
        self._update_controls()

    def set_panels_visible(self, visible: bool) -> None:
        """Показать/скрыть панели ИИ при переключении режима главного окна.

        Встроенная область результатов остаётся видимой: она содержит также
        структурированную карточку вопросов и детерминированные решения.
        """
        if not visible:
            self.suspend()
        self.progress_widget.setVisible(visible)
        self.questions_widget.setVisible(visible)
        if self.embedded:
            self.results_widget.setVisible(True)
        else:
            self.results_widget.setVisible(visible)
        if visible:
            self._update_controls()

    def shutdown(self) -> None:
        self._remember_current_key(self._key_provider)
        try:
            self.backend.shutdown()
        except Exception:  # noqa: BLE001, S110 — закрытие окна не должно падать
            pass
        with QSignalBlocker(self.api_key_edit):
            self.api_key_edit.clear()
        self._key_provider = LLMProvider.local
        self._running = False
        self._awaiting_answers = False
        self._submitting_round = False
        self._clarification_closed = True
        self._checking = False
        self._check_request_id = None
        self._listing_models = False
        self._models_request_id = None
        self._pending_analysis = False
        self._request_id = None

    # ------------------------------------------------------------------ start/cancel
    def availability_problem(self) -> str | None:
        """Понятная причина недоступности без молчаливой подмены режима."""
        status = self._refresh_availability()
        if status.available:
            return None
        return status.message

    def _collect_edits(self) -> TaskContextEdits | None:
        if self.edits_provider is None:
            return None
        try:
            edits = self.edits_provider()
        except Exception:  # noqa: BLE001 — правки не должны ломать запуск
            return None
        return edits

    def start_analysis(self) -> None:
        if self._running or self._checking:
            self.notice.setText("Запрос уже выполняется; параллельный запуск запрещён.")
            return
        if (
            self._listing_models
            or self._models_in_progress
            or (
                self._models_request_id is not None
                and bool(getattr(self.backend, "busy", False))
            )
        ):
            # Автозагрузка списка моделей при старте не должна проглатывать явный
            # запуск анализа: отменяем список и запускаем анализ после остановки worker.
            self._pending_analysis = True
            self._listing_models = False
            self._models_request_id = None
            self.notice.setText(
                "Загрузка списка моделей завершается; анализ запустится автоматически."
            )
            try:
                self.backend.cancel()
            except Exception:  # noqa: BLE001, S110 — отмена списка не должна ломать запуск
                pass
            return
        if bool(getattr(self.backend, "busy", False)):
            self.notice.setText("Запрос уже выполняется; параллельный запуск запрещён.")
            return
        provider = self._provider()
        is_cloud = provider is not LLMProvider.local
        api_key: str | None = None
        if is_cloud:
            self._remember_current_key(provider)
            api_key = self._provider_key()
            if not api_key:
                env_name = PROVIDER_ENV_KEYS[provider]
                self.notice.setText(
                    f"Не задан ключ API для режима {PROVIDER_LABELS[provider]}. "
                    f"Введите ключ в поле или задайте переменную {env_name}."
                )
                return
        task = self.task_provider().strip()
        if not task:
            self.notice.setText("Сначала введите задачу в поле описания задачи.")
            return
        status = self._refresh_availability()
        if not status.available:
            self.notice.setText(status.message)
            return
        self._generation += 1
        request_id = uuid.uuid4().hex
        self._reset_all_state()
        self._request_id = request_id
        self._request_generation = self._generation
        self._task_at_start = task
        self._running = True
        self._update_controls()
        self.progress_widget.show()
        self.progress_bar.setValue(0)
        self.progress_steps.setText("Завершено этапов: 0 из 4 · выполняется подготовка")
        if is_cloud:
            self.stage_label.setText(f"Запуск ИИ-анализа через {PROVIDER_LABELS[provider]}…")
        else:
            self.stage_label.setText("Запуск локального ИИ-анализа…")
        self.notice.setText("")
        self.user_text.setText(task)
        edits = self._collect_edits()
        try:
            kwargs: dict[str, Any] = {}
            if is_cloud:
                kwargs["provider"] = provider
                kwargs["api_key"] = api_key
                kwargs["model"] = self._current_model()
            elif status.local_cpu_only or (
                self._hardware_report is not None
                and not self._hardware_report.cuda_available
            ):
                kwargs["cpu_only"] = True
            if self.database_path:
                kwargs["knowledge_db"] = self.database_path
            if edits is not None:
                kwargs["user_edits"] = edits
            try:
                self.backend.start_analysis(request_id, task, **kwargs)
            except TypeError:
                legacy_kwargs = {
                    key: value for key, value in kwargs.items()
                    if key not in {"user_edits", "cpu_only", "knowledge_db"}
                }
                self.backend.start_analysis(request_id, task, **legacy_kwargs)
        except Exception as exc:  # noqa: BLE001 — ошибка запуска показывается понятно
            self._running = False
            self._request_id = None
            self._request_generation = -1
            self.stage_label.setText("Запуск не выполнен.")
            if is_cloud:
                self.notice.setText(f"Не удалось запустить анализ: {exc}")
            else:
                self.notice.setText(f"Не удалось запустить локальный анализ: {exc}")
            self._update_controls()

    def check_connection(self) -> None:
        """Проверить подключение минимальным запросом без данных пользователя."""
        provider = self._provider()
        if provider is LLMProvider.local:
            self.notice.setText(
                "Для локального режима проверка подключения не требуется: "
                "доступность компонентов проверяется отдельно."
            )
            return
        if (
            self._running
            or self._checking
            or self._listing_models
            or bool(getattr(self.backend, "busy", False))
        ):
            self.notice.setText("Запрос уже выполняется; дождитесь завершения или отмените его.")
            return
        self._remember_current_key(provider)
        api_key = self._provider_key()
        if not api_key:
            env_name = PROVIDER_ENV_KEYS[provider]
            self.notice.setText(
                f"Не задан ключ API для режима {PROVIDER_LABELS[provider]}. "
                f"Введите ключ в поле или задайте переменную {env_name}."
            )
            return
        check = getattr(self.backend, "start_check", None)
        if not callable(check):
            self.notice.setText("Проверка подключения недоступна в текущем backend.")
            return
        status = self._refresh_availability()
        if not status.available:
            self.notice.setText(status.message)
            return
        request_id = uuid.uuid4().hex
        self._checking = True
        self._check_request_id = request_id
        self.progress_widget.show()
        self.stage_label.setText("Проверка подключения минимальным запросом без данных задачи…")
        self.notice.setText("")
        self._update_controls()
        try:
            check(
                request_id,
                provider=provider,
                api_key=api_key,
                model=self._current_model(),
            )
        except Exception as exc:  # noqa: BLE001
            self._checking = False
            self._check_request_id = None
            self.stage_label.setText("Проверка подключения не запущена.")
            self.notice.setText(f"Не удалось запустить проверку подключения: {exc}")
            self._update_controls()

    def cancel_analysis(self) -> None:
        if not self._running and not self._checking and not self._listing_models:
            return
        self.cancel_button.setEnabled(False)
        self.continue_button.setEnabled(False)
        self.finish_button.setEnabled(False)
        if self._listing_models:
            message = "Отмена загрузки моделей…"
        elif self._checking:
            message = "Отмена проверки подключения…"
        else:
            message = "Отмена ИИ-анализа…"
        self.notice.setText(message)
        try:
            self.backend.cancel()
        except Exception as exc:  # noqa: BLE001
            self.notice.setText(f"Не удалось запросить отмену: {exc}")

    # ------------------------------------------------------------------ backend events
    def _on_provider_check(self, message: ProviderCheckMessage) -> None:
        if not self._checking or message.id != self._check_request_id:
            return
        self._checking = False
        self._check_request_id = None
        if message.ok:
            self.stage_label.setText("Проверка подключения завершена.")
        else:
            self.stage_label.setText("Подключение не подтверждено.")
        self.notice.setText(f"Проверка подключения: {message.message}")
        self._update_controls()

    def _is_current(self, request_id: str) -> bool:
        return (
            self._request_id is not None
            and request_id == self._request_id
            and self._request_generation == self._generation
        )

    def _update_progress_steps(self, current: str = "", *, done: bool = False) -> None:
        value = self.progress_bar.value()
        order = ("analysis", "selection", "application", "critique")
        completed = sum(1 for name in order if _DONE_PROGRESS.get(name, 0) <= value)
        if done:
            completed = 4
        text = f"Завершено этапов: {min(completed, 4)} из 4"
        if current and not done:
            text += f" · текущая операция: {current}"
        self.progress_steps.setText(text)

    def _on_progress(self, message: ProgressMessage) -> None:
        if not self._is_current(message.id):
            return
        label = STAGE_LABELS.get(message.stage.value, message.stage.value)
        state = message.state.value
        if state == "running":
            self.progress_bar.setValue(_RUNNING_PROGRESS.get(message.stage.value, 0))
            detail = f" {message.message}" if message.message else ""
            self.stage_label.setText(f"Этап: {label}…{detail}")
            self._update_progress_steps(label)
        elif state == "done":
            self.progress_bar.setValue(
                max(self.progress_bar.value(), _DONE_PROGRESS.get(message.stage.value, 0))
            )
            extra = ""
            if message.attempts is not None:
                extra += f", попыток: {message.attempts}"
            if message.elapsed_seconds is not None:
                extra += f", {message.elapsed_seconds:.1f} с"
            self.stage_label.setText(f"Готово: {label}{extra}")
            self._update_progress_steps()
        elif state == "waiting":
            if not self._clarification_closed and not self._awaiting_answers:
                self.notice.setText("Подготовка следующего вопроса…")
                self.stage_label.setText("Получаем уточнение…")
                self._update_progress_steps("уточнение")
        elif state == "cancelled":
            self.stage_label.setText("Отменено.")
            self._update_progress_steps("отменено")
        elif state == "error":
            self.stage_label.setText(f"Предупреждение ({label}): {message.message}")

    def _on_task_card(self, message: TaskCardMessage) -> None:
        if not self._is_current(message.id):
            return
        self._task_card = message.task_card
        self.clarification_analysis.setText(_task_card_lines(message.task_card))
        if self.task_card_handler is not None:
            self.task_card_handler(message.task_card)

    def _on_clarification(self, message: ClarificationMessage) -> None:
        if (
            not self._is_current(message.id)
            or self._clarification_closed
            or self._submitting_round
            or self._awaiting_answers
        ):
            return
        if message.round <= self._last_clarification_round:
            return
        self._last_clarification_round = message.round
        self._awaiting_answers = True
        self._clarification = message
        self._task_card = message.analysis.task_card
        self.clarification_analysis.setText(
            f"Цель по разбору модели: {message.goal}\n"
            + _task_card_lines(message.analysis.task_card)
            + "\n\nРазбор модели (предположения, не факты пользователя):\n"
            f"Модель считает фактами:\n{_bullets(message.analysis.facts)}\n"
            f"Модель считает неизвестным:\n{_bullets(message.analysis.unknowns)}"
        )
        if self.task_card_handler is not None:
            self.task_card_handler(message.analysis.task_card)
        self._round_items = [
            (method.id, method.name, question)
            for method in message.methods
            for question in method.questions
        ]
        self._round_answers = {}
        self._render_questions()
        self.questions_widget.show()
        self.clarification_box.show()
        self.notice.setText("Ответьте на вопросы ниже или завершите уточнения.")
        self.stage_label.setText("Ожидание ваших ответов")
        self._update_controls()
        if self.embedded:
            self.analysis_toggle.setChecked(False)
            self.question_ready.emit()
            self.results_widget.verticalScrollBar().setValue(0)

    def _render_questions(self) -> None:
        """Показать все вопросы раунда карточками по методам с выбором Да/Нет/Неизвестно."""
        _clear_layout(self.clarification_methods_layout)
        self._answer_choices = []
        if not self._round_items:
            self.question_label.setText("")
            self.question_progress.setText("")
            self.clarification_methods.hide()
            return
        message = self._clarification
        round_no = message.round if message is not None else 1
        max_rounds = message.max_rounds if message is not None else 1
        self.question_progress.setText(
            f"Вопросов: {len(self._round_items)} · раунд {round_no} из {max_rounds}"
        )
        self.question_label.setText("Вопросы модели:")
        groups: list[tuple[str, str, list[str]]] = []
        for method_id, method_name, question in self._round_items:
            if groups and groups[-1][0] == method_id:
                groups[-1][2].append(question)
            else:
                groups.append((method_id, method_name, [question]))
        question_index = 0
        for method_id, method_name, questions in groups:
            safe_method = _strip_model_ids(method_name)
            card = QFrame()
            card.setObjectName("clarificationCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(12, 10, 12, 10)
            card_layout.setSpacing(8)
            header_row = QHBoxLayout()
            header_row.setSpacing(8)
            method_label = _plain_label(safe_method, "clarificationMethod")
            method_label.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
            )
            method_label.setAccessibleName(f"Метод: {safe_method}")
            header_row.addWidget(method_label, 1)
            count = len(questions)
            if 11 <= count % 100 <= 14:
                suffix = "вопросов"
            elif count % 10 == 1:
                suffix = "вопрос"
            elif count % 10 in (2, 3, 4):
                suffix = "вопроса"
            else:
                suffix = "вопросов"
            count_label = _plain_label(f"{count} {suffix}", "clarificationCount")
            count_label.setSizePolicy(
                QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred
            )
            header_row.addWidget(count_label, 0, Qt.AlignmentFlag.AlignTop)
            card_layout.addLayout(header_row)
            for question in questions:
                question_index += 1
                safe_question = _strip_model_ids(question)
                row = QFrame()
                row.setObjectName("clarificationQuestionRow")
                row_layout = QVBoxLayout(row)
                row_layout.setContentsMargins(10, 8, 10, 8)
                row_layout.setSpacing(6)
                label = _plain_label(
                    f"{question_index}. {safe_question}", "clarificationQuestion"
                )
                label.setAccessibleName(
                    f"Вопрос для {safe_method}: {safe_question}"
                )
                row_layout.addWidget(label)
                answer_row = QHBoxLayout()
                answer_row.setSpacing(4)
                group = QButtonGroup(row)
                group.setExclusive(True)
                yes = QRadioButton(ANSWER_YES)
                no = QRadioButton(ANSWER_NO)
                unknown = QRadioButton(ANSWER_UNKNOWN)
                for button in (yes, no, unknown):
                    button.setObjectName("answerRadio")
                    group.addButton(button)
                    answer_row.addWidget(button)
                unknown.setChecked(True)
                answer_row.addStretch(1)
                row_layout.addLayout(answer_row)
                card_layout.addWidget(row)
                self._answer_choices.append(
                    (method_id, method_name, question, yes, no, unknown)
                )
            self.clarification_methods_layout.addWidget(card)
        self.clarification_methods.show()

    def _record_round_answers(self) -> None:
        self._round_answers = {}
        for method_id, _name, question, yes, no, _unknown in self._answer_choices:
            if yes.isChecked():
                answer = ANSWER_YES
            elif no.isChecked():
                answer = ANSWER_NO
            else:
                answer = ""
            self._round_answers[(method_id, question)] = answer

    def _continue_round(self) -> None:
        if not self._awaiting_answers or self._submitting_round:
            return
        self._record_round_answers()
        self._submit_round(finish=False)

    def _finish_early(self) -> None:
        if not self._awaiting_answers or self._submitting_round:
            return
        self._record_round_answers()
        self._submit_round(finish=True)

    def _submit_round(self, *, finish: bool) -> None:
        if (
            self._clarification is None
            or self._request_id is None
            or not self._awaiting_answers
            or self._submitting_round
        ):
            return
        self._submitting_round = True
        groups: list[AnswerGroup] = []
        by_method: dict[str, list[AnswerItem]] = {}
        answer_lines: list[str] = []
        answered = 0
        for method_id, method_name, question in self._round_items:
            answer = self._round_answers.get((method_id, question), "")
            by_method.setdefault(method_id, []).append(
                AnswerItem(question=question, answer=answer)
            )
            if answer:
                answered += 1
                answer_lines.append(f"• {method_name} | {question}: {answer}")
        for method in self._clarification.methods:
            items = by_method.get(method.id, [])
            if items:
                groups.append(AnswerGroup(id=method.id, answers=items))
        edits = self._collect_edits()
        round_no = self._clarification.round
        try:
            if groups:
                try:
                    ok = self.backend.send_answers(
                        self._request_id,
                        groups,
                        round_no=round_no,
                        finish=finish,
                        user_edits=edits,
                    )
                except TypeError:
                    ok = self.backend.send_answers(self._request_id, groups)
            else:
                send_continue = getattr(self.backend, "send_continue", None)
                if callable(send_continue):
                    try:
                        ok = send_continue(
                            self._request_id,
                            round_no=round_no,
                            finish=finish,
                            user_edits=edits,
                        )
                    except TypeError:
                        ok = send_continue(self._request_id)
                else:
                    ok = True
        except Exception as exc:  # noqa: BLE001
            self._submitting_round = False
            self.notice.setText(f"Не удалось передать уточнения worker-процессу: {exc}")
            return
        if not ok:
            self._submitting_round = False
            self.notice.setText("Не удалось передать уточнения worker-процессу.")
            return
        self._submitting_round = False
        self._awaiting_answers = False
        if answer_lines:
            self._answer_history.extend(answer_lines)
            self._initial_answers.extend(
                item for group in groups for item in group.answers if item.answer
            )
        self._clear_rendered_questions()
        self.clarification_box.hide()
        self._update_controls()
        if self._answer_history:
            previous = "\n".join(
                [self._task_at_start or "", "", *self._answer_history]
            ).strip()
            self.user_text.setText(previous)
        else:
            self.user_text.setText(self._task_at_start or "")
        if answered:
            self.notice.setText("Уточнения переданы; анализ продолжается с учётом ответов и правок.")
        elif finish:
            self.notice.setText("Уточнения завершены досрочно.")
        else:
            self.notice.setText("Уточнения пропущены.")
        self.stage_label.setText("Уточнения переданы, анализ продолжается…")

    def _on_result(self, message: ResultMessage) -> None:
        if not self._is_current(message.id):
            return
        result = message.result
        current_task = self.task_provider().strip()
        if result.task_sha256 != task_digest(current_task):
            self.notice.setText(
                "Результат устарел: текст задачи изменился во время анализа. Повторите запуск."
            )
            return
        answers = self._initial_answers
        self._reset_all_state()
        self._initial_answers = answers
        self._clarification_closed = True
        self._current_result = result
        if self.task_card_handler is not None:
            self.task_card_handler(result.analysis.task_card)
        self._render_result(result)
        if self.embedded:
            # Итоговую сводку даёт блок результатов; служебная строка прогресса не нужна.
            self.progress_widget.hide()
            self.notice.setText("")
            self.notice.hide()
        self.results_widget.verticalScrollBar().setValue(0)
        partial = result.selected_total is not None and (
            result.application_dropped or result.critique_dropped
        )
        audits = [
            method.feasibility
            for method in result.methods
            if method.feasibility is not None
        ]
        has_applicable = any(self._row_group(row) == "green" for row in self._comparison_rows)
        has_conditional = any(self._row_group(row) == "yellow" for row in self._comparison_rows)
        if result.selection_fallback:
            self.stage_label.setText(
                "Анализ завершён с предупреждением: использован предыдущий выбор "
                "как предварительные кандидаты; проверьте применимость с учётом ответов."
            )
        elif audits and not has_applicable and not has_conditional:
            self.stage_label.setText(
                "Анализ завершён: применимых решений не найдено; все варианты "
                "отклонены проверкой ограничений и показаны отдельно."
            )
        elif audits and not has_applicable:
            self.stage_label.setText(
                "Анализ завершён: полностью применимых решений нет; есть условно "
                "применимые — уточните обязательные условия и проверьте вручную."
            )
        elif partial:
            self.stage_label.setText(
                f"Анализ завершён частично: решений {len(result.methods)} из "
                f"{result.selected_total}; отсеяно на применении: "
                f"{result.application_dropped}, на критике: {result.critique_dropped}."
            )
        else:
            self.stage_label.setText(
                "Анализ завершён. Проверьте предположения, ограничения и оценки."
            )
        self.progress_bar.setValue(5)
        self._update_progress_steps(done=True)

    def _on_error(self, message: ErrorMessage) -> None:
        if self._listing_models and message.id == self._models_request_id:
            self._listing_models = False
            self._models_request_id = None
            self.model_hint.setText(f"Не удалось загрузить модели: {message.message}")
            self._update_controls()
            return
        if self._checking and message.id == self._check_request_id:
            self._checking = False
            self._check_request_id = None
            self.stage_label.setText("Проверка подключения не выполнена.")
            self.notice.setText(f"Проверка подключения: {message.message}")
            self._update_controls()
            return
        if not self._is_current(message.id):
            return
        self._awaiting_answers = False
        self._submitting_round = False
        self._clarification_closed = True
        self.clarification_box.hide()
        if self._provider() is not LLMProvider.local:
            label = PROVIDER_LABELS[self._provider()]
            self.stage_label.setText(f"Анализ через {label} не завершён из-за ошибки.")
            self.notice.setText(f"Ошибка анализа: {message.message}")
        else:
            self.stage_label.setText("Локальный анализ не завершён из-за ошибки.")
            self.notice.setText(f"Ошибка локального анализа: {message.message}")
        self._update_progress_steps("ошибка")
        self._update_controls()

    def _on_cancelled(self, message: CancelledMessage) -> None:
        if self._listing_models and message.id == self._models_request_id:
            self._listing_models = False
            self._models_request_id = None
            self.model_hint.setText("Загрузка списка моделей отменена.")
            self._update_controls()
            return
        if self._checking and message.id == self._check_request_id:
            self._checking = False
            self._check_request_id = None
            self.stage_label.setText("Проверка подключения отменена.")
            self.notice.setText("Проверка подключения отменена.")
            self._update_controls()
            return
        if not self._is_current(message.id):
            return
        self._awaiting_answers = False
        self._submitting_round = False
        self._clarification_closed = True
        self.clarification_box.hide()
        if self._provider() is not LLMProvider.local:
            self.stage_label.setText("Анализ отменён.")
            self.notice.setText("Анализ отменён; временные файлы удаляются.")
        else:
            self.stage_label.setText("Локальный анализ отменён.")
            self.notice.setText("Локальный анализ отменён; временные файлы удаляются.")
        self._update_progress_steps("отменено")
        self._update_controls()

    def _start_pending_analysis(self) -> None:
        """Запустить анализ, отложенный на время загрузки списка моделей."""
        if not self._pending_analysis:
            return
        self._pending_analysis = False
        self.start_analysis()

    def _on_finished(self) -> None:
        self._running = False
        self._awaiting_answers = False
        self._submitting_round = False
        self._clarification_closed = True
        self._checking = False
        self._check_request_id = None
        self._listing_models = False
        self._models_request_id = None
        self._models_in_progress = False
        self._request_id = None
        self._request_generation = -1
        self._clarification = None
        self.clarification_box.hide()
        self._refresh_availability()
        self._update_controls()
        if self._pending_analysis:
            QTimer.singleShot(0, self._start_pending_analysis)

    # ------------------------------------------------------------------ state reset
    def _reset_all_state(self) -> None:
        self._awaiting_answers = False
        self._submitting_round = False
        self._clarification_closed = False
        self._clarification = None
        self._clear_clarification_ui()
        self._clear_result_ui()
        self.clarification_box.hide()

    def _clear_rendered_questions(self) -> None:
        """Убрать старые виджеты вопросов, сохранив счётчики раундов."""
        self._answer_choices = []
        self.question_label.setText("")
        self.question_progress.setText("")
        _clear_layout(self.clarification_methods_layout)
        self.clarification_methods.hide()

    def _clear_clarification_ui(self) -> None:
        self._round_items = []
        self._answer_choices = []
        self._round_answers = {}
        self._answer_history = []
        self._initial_answers = []
        self._round_index = 0
        self._last_clarification_round = 0
        self._submitting_round = False
        self.question_label.setText("")
        self.question_progress.setText("")
        self.clarification_analysis.setText("")
        _clear_layout(self.clarification_methods_layout)
        self.clarification_methods.hide()
        self.clarification_box.hide()

    def _clear_result_ui(self) -> None:
        self._current_result = None
        self._manual_review_confirmed = False
        with QSignalBlocker(self.confirm_review_button):
            self.confirm_review_button.setChecked(False)
        self._confirmed_checks.clear()
        self._confirmed_labels.clear()
        self._constraint_combos.clear()
        self._criteria_spins.clear()
        self._rating_labels.clear()
        self._recommendation_labels.clear()
        self._preliminary_labels.clear()
        self.solution_count.clear()
        self.answer_summary.clear()
        self.answer_summary.hide()
        self._feasibility_headers.clear()
        self._feasibility_reasons.clear()
        self._method_cards.clear()
        self._status_badges.clear()
        self._method_briefs.clear()
        self._comparison_rows = []
        self._comparison_methods = {}
        _clear_layout(self.methods_layout)
        _clear_layout(self.rejected_layout)
        self.summary_strip.hide()
        for label in self.summary_values.values():
            label.setText("—")
        for label in self.summary_notes.values():
            label.setText("")
        self.comparison_table.setRowCount(0)
        self.comparison_frame.hide()
        with QSignalBlocker(self.technical_toggle):
            self.technical_toggle.setChecked(False)
        self.technical_toggle.setText("Показать технические сведения")
        self.technical_toggle.hide()
        self.analysis_label.hide()
        with QSignalBlocker(self.rejected_toggle):
            self.rejected_toggle.setChecked(False)
        self.rejected_toggle.setText("Отклонённые решения (0) — показать")
        self.rejected_toggle.hide()
        self.rejected_widget.hide()
        self.analysis_label.setText("")
        self.result_warning.setText("")
        self.result_warning.hide()
        self.rating_summary.setText("")
        self.result_box.hide()

    # ------------------------------------------------------------------ rendering
    def _render_result(self, result: LocalAIResult) -> None:
        analysis = result.analysis
        provider_label = PROVIDER_LABELS.get(result.provider, str(result.provider))
        offline_text = "да" if result.offline else "нет (облако)"
        if result.selection_fallback:
            fallback_warning = (
                "Внимание: повторный подбор после уточнений не дал непустого списка. "
                "Использован предыдущий выбор (исходные карточки) как предварительные "
                "кандидаты; применимость перепроверяется с учётом ответов. "
                "Это не успешный повторный подбор."
            )
        else:
            fallback_warning = ""
        partial_line = ""
        if result.selected_total is not None and (
            result.application_dropped or result.critique_dropped
        ):
            partial_line = (
                f"Частичный результат: решений {len(result.methods)} из "
                f"{result.selected_total}; отсеяно на применении: "
                f"{result.application_dropped}, на критике: {result.critique_dropped}."
            )
        warning_parts = [part for part in (fallback_warning, partial_line) if part]
        if warning_parts:
            self.result_warning.setText("\n".join(warning_parts))
            self.result_warning.show()
        else:
            self.result_warning.setText("")
            self.result_warning.hide()
        clarification_line = (
            "\nУточнения: пригодных закрытых вопросов нет — ожидание ответов пропущено, "
            "методы без вопросов переданы в применение и критику."
            if result.clarification_skipped
            else ""
        )
        alternatives_line = (
            f"\nВарианты: {result.alternatives_status}"
            if result.alternatives_status
            else ""
        )
        partial_line = (
            f"\nЧастичный результат: решений {len(result.methods)} из "
            f"{result.selected_total}; отсеяно на применении: "
            f"{result.application_dropped}, на критике: {result.critique_dropped}."
            if result.selected_total is not None
            and (result.application_dropped or result.critique_dropped)
            else ""
        )
        retrieval_line = (
            f"\nПоиск: режим {result.retrieval.mode}, карточек выдано "
            f"{len(result.retrieval.issued_ids)}"
        )
        if result.retrieval_status:
            retrieval_line += f" ({result.retrieval_status})"
        self.analysis_label.setText(
            f"Режим: {provider_label}; офлайн: {offline_text}.\n"
            "Разбор модели (предположения, а не подтверждённые факты пользователя):\n"
            f"Цель по версии модели: {analysis.goal}\n"
            f"«Факты» по версии модели:\n{_bullets(analysis.facts)}\n"
            f"«Неизвестно» по версии модели:\n{_bullets(analysis.unknowns)}\n"
            f"Решений в результате: {len(result.methods)}; "
            f"уточнения пользователя {'учтены' if result.answers_used else 'не заданы'}."
            f"{retrieval_line}{clarification_line}{alternatives_line}{partial_line}"
        )
        self.summary_values["goal"].setText(analysis.goal or "не указана")
        self.summary_notes["goal"].setText("Цель по карточке задачи")
        self.summary_values["status"].setText(
            "Частичный результат" if warning_parts else "Завершён"
        )
        self.summary_notes["status"].setText(
            "Есть предупреждения — см. выше" if warning_parts else "Все этапы выполнены"
        )
        self.summary_strip.show()
        for method in result.methods:
            self.methods_layout.addWidget(self._build_method_card(method))
        self._comparison_rows = []
        self._comparison_methods = {method.id: method for method in result.methods}
        self.result_box.show()
        self.confirm_review_button.setEnabled(True)
        self.technical_toggle.show()
        self.comparison_frame.show()
        self._recompute_rating()

    def _build_method_card(self, method: MethodResult) -> QGroupBox:
        non_catalog = _is_non_catalog_method(method)
        title = method.name
        card = QGroupBox(title)
        card.setObjectName("localAiMethodCard")
        card.setAccessibleName(title)
        layout = QVBoxLayout(card)

        # Сначала показываем только описание решения и полученную оценку.
        description = method.essence.strip() if method.essence else ""
        if description:
            layout.addWidget(_plain_label(f"Суть решения: {description}"))
        elif method.reason:
            layout.addWidget(_plain_label(f"Суть решения: {method.reason}"))
        rating_label = _plain_label("")
        rating_label.setObjectName("methodScore")
        layout.addWidget(rating_label)
        self._rating_labels[method.id] = rating_label
        if method.triz_principles:
            principles_label = _plain_label(
                "Приёмы ТРИЗ: " + ", ".join(method.triz_principles),
                object_name="trizPrinciples",
            )
            layout.addWidget(principles_label)

        details_button = QPushButton("Подробнее")
        details_button.setCheckable(True)
        details_button.setChecked(False)
        details_button.setSizePolicy(
            QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed
        )
        details_widget = QWidget()
        details_layout = QVBoxLayout(details_widget)
        details_layout.setContentsMargins(0, 0, 0, 0)
        details_layout.setSpacing(8)
        details_widget.hide()
        details_button.toggled.connect(
            lambda checked, widget=details_widget, button=details_button: (
                widget.setVisible(checked),
                button.setText("Свернуть" if checked else "Подробнее"),
            )
        )
        layout.addWidget(details_button, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(details_widget)
        badge = _plain_label("Статус применимости: проверяется", "statusBadge")
        badge.setWordWrap(False)
        badge.setProperty("state", "gray")
        layout.addWidget(badge, 0, Qt.AlignmentFlag.AlignLeft)
        self._status_badges[method.id] = badge
        brief_lines: list[str] = []
        principle_text = method.essence or method.reason
        brief_lines.append(f"Принцип действия: {_strip_model_ids(principle_text)}")
        if method.essence:
            brief_lines.append(f"Обоснование выбора: {_strip_model_ids(method.reason)}")
        else:
            brief_lines.append(
                "Обоснование выбора: модель привела только общее обоснование (см. принцип действия)."
            )
        conditions = method.card_conditions or method.limitations
        if conditions:
            brief_lines.append("Ключевые условия: " + "; ".join(conditions[:3]))
        critical = method.card_contraindications or method.limitations
        if critical:
            brief_lines.append("Критические ограничения: " + "; ".join(critical[:3]))
        brief_checks = method.card_checks or method.verification
        if brief_checks:
            brief_lines.append("Способ проверки: " + "; ".join(brief_checks[:2]))
        brief = _plain_label("\n".join(brief_lines), "methodBrief")
        layout.addWidget(brief)
        self._method_briefs[method.id] = brief

        tabs = QTabWidget()
        tabs.setObjectName("methodDetailsTabs")
        solution_tab, solution_layout = _detail_tab()
        conditions_tab, conditions_layout = _detail_tab()
        check_tab, check_layout = _detail_tab()
        score_tab, score_layout = _detail_tab()

        if method.feasibility is not None:
            status_text = FEASIBILITY_LABELS.get(
                method.feasibility.status, str(method.feasibility.status)
            )
            header = _plain_label(status_text, object_name="feasibilityHeader")
            header.setStyleSheet(
                f"color: {_FEASIBILITY_COLORS.get(method.feasibility.status, '#333')}; "
                "font-weight: 700; font-size: 12pt;"
            )
            header.setAccessibleName(
                _strip_model_ids(
                    f"Применимость: {status_text}. {method.feasibility.main_reason}"
                )
            )
            details_layout.addWidget(header)
            self._feasibility_headers[method.id] = header
            reason_label = _plain_label(
                _strip_model_ids(f"Главная причина: {method.feasibility.main_reason}")
            )
            layout.insertWidget(layout.indexOf(brief), reason_label)
            self._feasibility_reasons[method.id] = reason_label

        solution_layout.addWidget(
            _detail_card(f"Почему выбрано (модель): {method.reason}")
        )
        solution_layout.addWidget(
            _detail_card(f"Шаги применения (модель):\n{_bullets(method.steps)}")
        )
        solution_layout.addWidget(
            _detail_card(
                f"Экспериментальная проверка (модель):\n{_bullets(method.verification)}"
            )
        )
        solution_layout.addStretch(1)

        condition_cards: list[QFrame] = []
        if method.resources:
            condition_cards.append(_detail_card(f"Ресурсы:\n{_bullets(method.resources)}"))
        if method.calculations:
            condition_cards.append(
                _detail_card(
                    "Расчёты (только по известным данным):\n"
                    f"{_bullets(method.calculations)}"
                )
            )
        if method.pros:
            condition_cards.append(_detail_card(f"Плюсы:\n{_bullets(method.pros)}"))
        if method.cons:
            condition_cards.append(_detail_card(f"Минусы:\n{_bullets(method.cons)}"))
        if method.limitations:
            condition_cards.append(
                _detail_card(f"Ограничения:\n{_bullets(method.limitations)}")
            )
        if method.risks:
            condition_cards.append(_detail_card(f"Риски:\n{_bullets(method.risks)}"))
        if method.card_conditions:
            condition_cards.append(
                _detail_card(
                    f"Условия карточки каталога:\n{_bullets(method.card_conditions)}"
                )
            )
        if method.card_contraindications:
            condition_cards.append(
                _detail_card(
                    "Противопоказания карточки каталога:\n"
                    f"{_bullets(method.card_contraindications)}"
                )
            )
        if method.card_steps:
            condition_cards.append(
                _detail_card(
                    f"Шаги карточки каталога:\n{_bullets(method.card_steps)}"
                )
            )
        if method.card_checks:
            condition_cards.append(
                _detail_card(
                    f"Проверки карточки каталога:\n{_bullets(method.card_checks)}"
                )
            )
        if condition_cards:
            condition_grid = QGridLayout()
            condition_grid.setHorizontalSpacing(8)
            condition_grid.setVerticalSpacing(8)
            condition_grid.setColumnStretch(0, 1)
            condition_grid.setColumnStretch(1, 1)
            for index, condition_card in enumerate(condition_cards):
                condition_grid.addWidget(
                    condition_card, index // 2, index % 2
                )
            conditions_layout.addLayout(condition_grid)
        if not non_catalog:
            kind = KIND_LABELS.get(method.kind, method.kind)
            catalog_meta = _plain_label(
                "Карточка каталога (название и источник сверены с каталогом; "
                "это не подтверждает применимость)\n"
                f"Название: {method.name}\n"
                f"Тип: {kind}; статус: {method.status}; "
                f"источник: {method.source.partition('#')[0]}",
                "hint",
            )
            conditions_layout.addWidget(catalog_meta)
        conditions_layout.addStretch(1)

        constraint_box = QGroupBox("Обязательные ограничения (ручная проверка)")
        constraint_layout = QVBoxLayout(constraint_box)
        mandatory = [*method.card_conditions, *method.card_contraindications]
        if mandatory:
            constraint_layout.addWidget(
                _plain_label(
                    "Обязательные условия и противопоказания карточки каталога:\n"
                    f"{_bullets(mandatory)}"
                )
            )
        else:
            constraint_layout.addWidget(
                _plain_label(
                    "В каталоге не заданы отдельные условия карточки: проверьте применимость "
                    "решения вручную по шагам и критике."
                )
            )
        constraint_row = QHBoxLayout()
        constraint_row.addWidget(_plain_label("Статус обязательных ограничений:"))
        combo = QComboBox()
        combo.addItem("не проверено", ConstraintStatus.unchecked.value)
        combo.addItem("соблюдены", ConstraintStatus.satisfied.value)
        combo.addItem("нарушены", ConstraintStatus.violated.value)
        combo.setCurrentIndex(0)
        combo.setAccessibleName(f"Обязательные ограничения для {method.name}")
        combo.currentIndexChanged.connect(lambda _index: self._recompute_rating())
        constraint_row.addWidget(combo)
        constraint_row.addStretch(1)
        constraint_layout.addLayout(constraint_row)
        constraint_layout.addWidget(
            _plain_label(
                "Общая ручная отметка «соблюдены» не снимает конкретные неизвестные "
                "или нарушенные условия проверки ограничений; отметка «нарушены» "
                "всегда исключает решение из рейтинга."
            )
        )
        recommendation_label = _plain_label("")
        constraint_layout.addWidget(recommendation_label)
        check_layout.addWidget(constraint_box)
        self._constraint_combos[method.id] = combo
        self._recommendation_labels[method.id] = recommendation_label

        confirmed_box = QGroupBox(
            "Предположения модели (не подтверждено пользователем до отметки)"
        )
        confirmed_layout = QVBoxLayout(confirmed_box)
        checks: list[QCheckBox] = []
        if method.confirmed:
            for item in method.confirmed:
                check = QCheckBox(f"Подтверждаю: {item}")
                check.setChecked(False)
                check.toggled.connect(lambda _checked: self._update_confirmed_label(method.id))
                confirmed_layout.addWidget(check)
                checks.append(check)
        else:
            confirmed_layout.addWidget(
                _plain_label("Модель не перечислила «подтверждённых» пунктов.")
            )
        confirmed_label = _plain_label("")
        confirmed_layout.addWidget(confirmed_label)
        check_layout.addWidget(confirmed_box)
        self._confirmed_checks[method.id] = checks
        self._confirmed_labels[method.id] = confirmed_label
        self._update_confirmed_label(method.id)

        check_layout.addWidget(
            _detail_card(
                f"Гипотезы модели (требуют проверки):\n{_bullets(method.hypotheses)}"
            )
        )
        check_layout.addWidget(
            _detail_card(
                f"Нехватка данных по мнению модели:\n{_bullets(method.data_gaps)}"
            )
        )

        if method.feasibility is not None:
            check_layout.addWidget(
                _collapsible_detail(
                    "Проверка ограничений по шагам и свидетельствам",
                    self._build_feasibility_box(method.feasibility),
                )
            )

        critique_box = QGroupBox("Критика и проверка условий (оценка модели)")
        critique_layout = QVBoxLayout(critique_box)
        verdict = VERDICT_LABELS.get(method.verdict, method.verdict)
        critique_layout.addWidget(_plain_label(f"Вердикт модели: {verdict}"))
        critique_layout.addWidget(_plain_label(f"Критика модели: {method.critique}"))
        critique_layout.addWidget(
            _plain_label(
                f"Условия выполнены по мнению модели:\n"
                f"{explain_audit_refs(method, _bullets(method.conditions_met))}"
            )
        )
        critique_layout.addWidget(
            _plain_label(
                f"Условия неясны по мнению модели:\n"
                f"{explain_audit_refs(method, _bullets(method.conditions_unclear))}"
            )
        )
        critique_layout.addWidget(
            _plain_label(
                "Противопоказания по мнению модели:\n"
                f"{explain_audit_refs(method, _bullets(method.contraindications_triggered))}"
            )
        )
        critique_layout.addWidget(
            _plain_label(f"Проверки (модель):\n{_bullets(method.verification)}")
        )
        check_layout.addWidget(
            _collapsible_detail("Критика и проверка условий (оценка модели)", critique_box)
        )
        check_layout.addStretch(1)

        criteria_box = QGroupBox(
            "Оценки критериев 0…1 (предварительные оценки ИИ можно изменить; "
            "«неизвестно» не равно нулю)"
        )
        grid = QGridLayout(criteria_box)
        grid.addWidget(_plain_label("Критерий"), 0, 0)
        grid.addWidget(_plain_label("Вес"), 0, 1)
        grid.addWidget(_plain_label("Оценка"), 0, 2)
        grid.addWidget(_plain_label("Предварительная оценка ИИ"), 0, 3)
        spins: dict[str, QDoubleSpinBox] = {}
        preliminary = preliminary_scores_for(method)
        preliminary_labels: dict[str, QLabel] = {}
        for row_index, criterion in enumerate(CRITERIA, start=1):
            label_text = CRITERIA_LABELS[criterion]
            if criterion in MINIMIZED:
                label_text += " (1 — максимум; инверсия в rank)"
            ai_value = preliminary.get(criterion)
            spin = QDoubleSpinBox()
            spin.setRange(-0.01, 1.0)
            spin.setDecimals(2)
            spin.setSingleStep(0.05)
            spin.setSpecialValueText("неизвестно")
            spin.setValue(-0.01 if ai_value is None else float(ai_value))
            spin.setAccessibleName(
                f"Оценка «{CRITERIA_LABELS[criterion]}» для {method.name}"
            )
            spin.valueChanged.connect(
                lambda _value, field=spin: field.setProperty("manualScore", True)
            )
            spin.valueChanged.connect(self._recompute_rating)
            estimate = method.preliminary_scores.get(criterion)
            rationale = estimate.rationale if isinstance(estimate, PreliminaryEstimate) else ""
            ai_text = (
                f"{ai_value:.2f}" if ai_value is not None else "неизвестно"
            ) + (f" — {rationale}" if rationale else "")
            ai_label = _plain_label(ai_text)
            grid.addWidget(_plain_label(label_text), row_index, 0)
            grid.addWidget(_plain_label(f"{DEFAULT_WEIGHTS[criterion]:g}"), row_index, 1)
            grid.addWidget(spin, row_index, 2)
            grid.addWidget(ai_label, row_index, 3)
            spins[criterion] = spin
            preliminary_labels[criterion] = ai_label
        self._criteria_spins[method.id] = spins
        self._preliminary_labels[method.id] = preliminary_labels
        score_layout.addWidget(criteria_box)
        score_layout.addStretch(1)

        tabs.addTab(solution_tab, "Решение")
        tabs.addTab(conditions_tab, "Условия и ресурсы")
        tabs.addTab(check_tab, "Проверка")
        tabs.addTab(score_tab, "Оценки")
        details_layout.addWidget(tabs)

        self._method_cards[method.id] = card
        return card

    def _build_feasibility_box(self, audit: FeasibilityAudit) -> QGroupBox:
        box = QGroupBox("Проверка ограничений по шагам и свидетельствам")
        box_layout = QVBoxLayout(box)
        evidence_by_id = {item.id: item for item in audit.evidence}
        step_by_id = {item.step_id: item for item in audit.steps}
        req_by_id = {item.requirement_id: item for item in audit.requirements}
        status_titles = {
            "met": "выполнено",
            "unknown": "неизвестно",
            "violated": "нарушено",
        }
        lines: list[str] = []
        lines.append(
            "Покрытие аудита: "
            + ("полное" if audit.coverage_complete else "неполное/отсутствуют данные")
        )
        for check in audit.requirements:
            kind = (
                "Запрет/противопоказание"
                if check.kind.value == "prohibition"
                else "Обязательное условие"
            )
            status = status_titles.get(check.status.value, check.status.value)
            part = f"[{kind}] {check.text}\n  Статус: {status}"
            if check.explanation:
                part += f"\n  Обоснование: {check.explanation}"
            evidence_texts = [
                evidence_by_id[evidence_id].text
                for evidence_id in check.evidence_ids
                if evidence_id in evidence_by_id
            ]
            if evidence_texts:
                part += "\n  Свидетельства: " + "; ".join(evidence_texts)
            step_texts = [
                step_by_id[step_id].text
                for step_id in check.step_ids
                if step_id in step_by_id
            ]
            if step_texts:
                part += "\n  Связанные шаги: " + "; ".join(step_texts)
            lines.append(part)
        if audit.steps:
            lines.append("Проверка шагов:")
            for step in audit.steps:
                status = status_titles.get(step.status.value, step.status.value)
                part = f"• {step.text}\n  Статус: {status}"
                if step.explanation:
                    part += f"\n  Обоснование: {step.explanation}"
                linked_requirements = [
                    req_by_id[requirement_id].text
                    for requirement_id in step.requirement_ids
                    if requirement_id in req_by_id
                ]
                if linked_requirements:
                    part += "\n  Проверенные ограничения: " + "; ".join(
                        linked_requirements
                    )
                step_evidence = [
                    evidence_by_id[evidence_id].text
                    for evidence_id in step.evidence_ids
                    if evidence_id in evidence_by_id
                ]
                if step_evidence:
                    part += "\n  Свидетельства: " + "; ".join(step_evidence)
                lines.append(part)
        box_layout.addWidget(_plain_label(_strip_model_ids("\n".join(lines))))
        clarifications = audit.clarifications or []
        box_layout.addWidget(
            _plain_label(
                _strip_model_ids(
                    "Что уточнить:\n"
                    + (
                        _bullets(clarifications)
                        if clarifications
                        else "— дополнительных уточнений нет"
                    )
                )
            )
        )
        rationale = audit.rationale
        rationale_lines: list[str] = []
        for label, value in (
            ("Какое противоречие разрешается", rationale.contradiction_resolved),
            ("Физический эффект или механизм", rationale.mechanism),
            ("Новое противоречие", rationale.new_contradiction),
            ("Физическая реализуемость", rationale.physical_feasibility),
            ("Близость к ИКР", rationale.ideal_result_closeness),
        ):
            if value.strip():
                rationale_lines.append(f"• {label}: {value}")
        if rationale.resources:
            rationale_lines.append("• Используемые ресурсы: " + "; ".join(rationale.resources))
        if rationale.additional_resources:
            rationale_lines.append(
                "• Дополнительные ресурсы: " + "; ".join(rationale.additional_resources)
            )
        box_layout.addWidget(
            _plain_label(
                _strip_model_ids(
                    "ТРИЗ-обоснование:\n"
                    + (
                        "\n".join(rationale_lines)
                        if rationale_lines
                        else "— модель не предоставила данные (не выдумываются)."
                    )
                )
            )
        )
        return box

    def _update_confirmed_label(self, method_id: str) -> None:
        checks = self._confirmed_checks.get(method_id, [])
        label = self._confirmed_labels.get(method_id)
        if label is None:
            return
        if not checks:
            label.setText("Модельных подтверждений нет.")
            return
        confirmed = sum(1 for check in checks if check.isChecked())
        label.setText(
            f"Подтверждено пользователем: {confirmed} из {len(checks)}; "
            "остальные — предположения модели."
        )

    def _on_review_confirmed(self, checked: bool) -> None:
        self._manual_review_confirmed = checked
        self._recompute_rating()

    def _row_group(self, row: MethodRating) -> str:
        if row.applicable_by_score:
            return "green"
        if (
            row.status is RecommendationStatus.excluded
            or row.feasibility_status is FeasibilityStatus.not_applicable
        ):
            return "red"
        if (
            row.status is RecommendationStatus.conditional
            or row.feasibility_status is FeasibilityStatus.conditional
        ):
            return "yellow"
        return "green"

    def _update_feasibility_header(
        self,
        method: MethodResult,
        row: MethodRating,
        constraint: ConstraintStatus,
    ) -> None:
        if method.feasibility is None:
            return
        header = self._feasibility_headers.get(method.id)
        if header is None:
            return
        if constraint is ConstraintStatus.violated:
            status = FeasibilityStatus.not_applicable
            reason = "Вручную отмечено нарушение обязательных ограничений."
        elif (
            method.verdict == "not_applicable"
            or method.feasibility.status is FeasibilityStatus.not_applicable
        ):
            status = FeasibilityStatus.not_applicable
            reason = method.feasibility.main_reason
        elif row.applicable_by_score:
            status = FeasibilityStatus.applicable
            reason = row.recommendation
        elif (
            method.feasibility.status is FeasibilityStatus.conditional
            or method.verdict == "conditional"
            or row.status is RecommendationStatus.conditional
        ):
            status = FeasibilityStatus.conditional
            reason = (
                method.feasibility.main_reason
                if method.feasibility.status is FeasibilityStatus.conditional
                else "Критика требует проверки условий."
            )
        else:
            status = FeasibilityStatus.applicable
            reason = method.feasibility.main_reason
        status_text = FEASIBILITY_LABELS.get(status, str(status))
        header.setText(status_text)
        header.setStyleSheet(
            f"color: {_FEASIBILITY_COLORS.get(status, '#333')}; "
            "font-weight: 700; font-size: 12pt;"
        )
        header.setAccessibleName(_strip_model_ids(f"Применимость: {status_text}. {reason}"))
        reason_label = self._feasibility_reasons.get(method.id)
        if reason_label is not None:
            reason_label.setText(_strip_model_ids(f"Главная причина: {reason}"))

    def _toggle_rejected(self, checked: bool) -> None:
        count = self.rejected_layout.count()
        self.rejected_widget.setVisible(checked and count > 0)
        self.rejected_toggle.setText(
            f"Отклонённые решения ({count}) — "
            + ("скрыть" if checked else "показать")
        )

    # ------------------------------------------------------------------ rating
    def _recompute_rating(self) -> None:
        result = self._current_result
        if result is None:
            return
        constraints: dict[str, ConstraintStatus] = {}
        scores: dict[str, dict[str, float | None]] = {}
        for method in result.methods:
            combo = self._constraint_combos.get(method.id)
            raw_status = combo.currentData() if combo is not None else None
            constraints[method.id] = ConstraintStatus(raw_status or "unchecked")
            own: dict[str, float | None] = {}
            spins = self._criteria_spins.get(method.id, {})
            for criterion in CRITERIA:
                spin = spins.get(criterion)
                if spin is None:
                    own[criterion] = None
                    continue
                value = spin.value()
                own[criterion] = None if value <= -0.005 else float(value)
            scores[method.id] = own
        rows = build_method_ratings(result.methods, constraints, scores)
        methods_by_id = {method.id: method for method in result.methods}
        for row in rows:
            recommendation = self._recommendation_labels.get(row.method_id)
            if recommendation is not None:
                recommendation.setText(f"Рекомендация: {row.recommendation}")
            rating_label = self._rating_labels.get(row.method_id)
            if rating_label is not None:
                rating_label.setText(self._format_rating(row))
            method_row = methods_by_id.get(row.method_id)
            if method_row is not None:
                self._update_feasibility_header(
                    method_row,
                    row,
                    constraints.get(method_row.id, ConstraintStatus.unchecked),
                )
        has_feasibility = any(method.feasibility is not None for method in result.methods)
        self._reorder_cards(rows)
        self._update_method_status_badges(rows)
        self._update_summary_and_table(rows, methods_by_id, constraints)
        rejected_count = sum(self._row_group(row) == "red" for row in rows)
        counts = f"Всего решений — {len(rows)}"
        if rejected_count:
            counts += f"  ·  Отклонено — {rejected_count} (см. отдельный список ниже)"
        self.solution_count.setText(counts)
        summary = build_answer_summary(methods_by_id, rows, constraints)
        visible = [row for row in rows if self._row_group(row) != "red"]
        if len(visible) > 1:
            summary += "\n\nДругие варианты для проверки:\n" + "\n".join(
                f"• {row.name}" for row in visible[1:]
            )
        self.answer_summary.setText("\n".join(_strip_model_ids(s) for s in summary.splitlines()))
        self.answer_summary.show()
        if has_feasibility:
            green = [row for row in rows if self._row_group(row) == "green"]
            yellow = [row for row in rows if self._row_group(row) == "yellow"]
            red = [row for row in rows if self._row_group(row) == "red"]
            lines = [
                (
                    "Основной рейтинг применимых решений (предварительная сортировка по баллу; "
                    "неизвестные оценки — в конце; веса — DEFAULT_WEIGHTS; без бонуса за источник)."
                )
            ]
            if green:
                for index, row in enumerate(green, start=1):
                    lines.append(f"{index}. {self._format_summary_line(row)}")
            else:
                lines.append("Применимых решений нет.")
            if yellow:
                lines.append(
                    "Условно применимые решения (отдельная группа, в рейтинге не участвуют "
                    "и победителя не дают):"
                )
                for row in yellow:
                    lines.append(f"• {self._format_summary_line(row)}")
            if red:
                lines.append(
                    f"Отклонённые решения: {len(red)} (показаны отдельно свёрнутыми, "
                    "в основном рейтинге не участвуют)."
                )
            if self._manual_review_confirmed:
                _winner_id, winner_text = determine_winner(rows)
                lines.append("Итоговая рекомендация после ручной проверки ограничений:")
                lines.append(winner_text)
            else:
                lines.append(
                    "Предварительная сортировка не является итоговой рекомендацией. "
                    "Проверьте обязательные ограничения вручную и нажмите "
                    "«Подтвердить ручную проверку ограничений»."
                )
            self.rating_summary.setText("\n".join(lines))
            return
        lines = [
            (
                "Предварительная сортировка по баллу (неизвестные оценки — в конце; "
                "веса — DEFAULT_WEIGHTS; без бонуса за источник)."
            ),
        ]
        for index, row in enumerate(rows, start=1):
            lines.append(f"{index}. {self._format_summary_line(row)}")
        if self._manual_review_confirmed:
            _winner_id, winner_text = determine_winner(rows)
            lines.append("Итоговая рекомендация после ручной проверки ограничений:")
            lines.append(winner_text)
        else:
            lines.append(
                "Предварительная сортировка не является итоговой рекомендацией. "
                "Проверьте обязательные ограничения вручную и нажмите "
                "«Подтвердить ручную проверку ограничений»."
            )
        self.rating_summary.setText("\n".join(lines))

    def _update_method_status_badges(self, rows: list[MethodRating]) -> None:
        for row in rows:
            badge = self._status_badges.get(row.method_id)
            if badge is None:
                continue
            group = self._row_group(row)
            titles = {
                "green": ("Применимо", "green"),
                "yellow": ("Условно применимо", "yellow"),
                "red": ("Неприменимо", "red"),
            }
            title, state = titles[group]
            if row.status is RecommendationStatus.not_recommended and group == "yellow":
                title = "Не рекомендуется без проверки"
            badge.setAccessibleName(f"Статус применимости: {title}")
            badge.setToolTip(badge.accessibleName())
            badge.setProperty("state", state)
            badge.style().unpolish(badge)
            badge.style().polish(badge)
        self._fit_status_rows()

    def _fit_status_rows(self) -> None:
        compact = self.results_viewport.width() < 660
        for method_id, badge in self._status_badges.items():
            text = badge.accessibleName()
            if compact:
                text = text.removeprefix("Статус применимости: ")
                if text == "Не рекомендуется без проверки":
                    text = "Только после проверки"
            badge.setText(text)
            button = self._recheck_buttons.get(method_id)
            if button is not None:
                button.setText("Уточнить" if compact else "Уточнить применимость")
                button.setToolTip(button.accessibleName())

    def _update_summary_and_table(
        self,
        rows: list[MethodRating],
        methods_by_id: dict[str, MethodResult],
        constraints: dict[str, ConstraintStatus],
    ) -> None:
        self._comparison_rows = list(rows)
        self._comparison_methods = dict(methods_by_id)
        groups = [self._row_group(row) for row in rows]
        green = groups.count("green")
        yellow = groups.count("yellow")
        red = groups.count("red")
        critical = 0
        for index, row in enumerate(rows):
            method = methods_by_id.get(row.method_id)
            audit = method.feasibility if method is not None else None
            violated = constraints.get(row.method_id) is ConstraintStatus.violated
            if audit is not None:
                violated = violated or audit.status is FeasibilityStatus.not_applicable or any(
                    check.status.value == "violated" for check in audit.requirements
                )
            if violated or groups[index] == "red":
                critical += 1
        self.summary_values["total"].setText(str(len(rows)))
        self.summary_notes["total"].setText(
            f"Отклонено/неприменимо: {red}" if red else "Все варианты в сравнении"
        )
        self.summary_values["applicable"].setText(str(green))
        by_score = sum(row.applicable_by_score for row in rows)
        self.summary_notes["applicable"].setText(
            f"Из них по баллу: {by_score}" if by_score else
            "Проверены ограничения" if green else "Нет применимых"
        )
        self.summary_values["conditional"].setText(str(yellow))
        self.summary_notes["conditional"].setText(
            "Требуют уточнения условий" if yellow else "Нет условных"
        )
        self.summary_values["not_applicable"].setText(str(red))
        self.summary_notes["not_applicable"].setText(
            "Отклонены ограничениями" if red else "Нет отклонённых"
        )
        self.summary_values["critical"].setText(str(critical))
        self.summary_notes["critical"].setText(
            "Есть критические ограничения" if critical else "Критических нет"
        )
        table = self.comparison_table
        with QSignalBlocker(table):
            table.setSortingEnabled(False)
            table.setRowCount(len(rows))
            status_titles = {
                "green": "Применимо",
                "yellow": "Условно применимо",
                "red": "Неприменимо",
            }
            for index, row in enumerate(rows):
                group = groups[index]
                normalized = row.rating.normalized
                name_item = QTableWidgetItem(row.name)
                name_item.setData(Qt.ItemDataRole.UserRole, group)
                table.setItem(index, 0, name_item)
                table.setItem(index, 1, QTableWidgetItem(status_titles[group]))
                for column, key in enumerate(
                    ("goal", "feasibility", "effectiveness", "resources", "complexity", "risks"),
                    start=2,
                ):
                    value = normalized.get(key)
                    text = "—" if value is None else f"{value:.2f}"
                    table.setItem(index, column, SortableNumberItem(text, value))
                score = row.rating.score
                table.setItem(
                    index, 8, SortableNumberItem("—" if score is None else f"{score:.1f}", score)
                )
                completeness = row.rating.completeness
                complete_text = f"{completeness * 100:.0f}%"
                if not row.complete:
                    complete_text += " (неполная)"
                table.setItem(
                    index, 9, SortableNumberItem(complete_text, completeness)
                )
            table.setSortingEnabled(True)
        self._apply_comparison_filter()

    def _apply_comparison_filter(self, *_args: object) -> None:
        table = self.comparison_table
        selected = self.comparison_filter.currentData() or "all"
        query = self.comparison_search.text().strip().casefold()
        for row_index in range(table.rowCount()):
            name_item = table.item(row_index, 0)
            group_item = table.item(row_index, 1)
            if name_item is None:
                continue
            group = name_item.data(Qt.ItemDataRole.UserRole)
            status_title = group_item.text() if group_item is not None else ""
            matches_filter = selected == "all" or group == selected
            matches_query = not query or query in name_item.text().casefold() or query in status_title.casefold()
            table.setRowHidden(row_index, not (matches_filter and matches_query))

    def _reorder_cards(self, rows: list[MethodRating]) -> None:
        all_cards = [card for card in self._method_cards.values()]
        if not all_cards:
            return
        for card in all_cards:
            self.methods_layout.removeWidget(card)
            self.rejected_layout.removeWidget(card)
        has_feasibility = any(row.feasibility_status is not None for row in rows)
        if not has_feasibility:
            ordered = [
                self._method_cards[row.method_id]
                for row in rows
                if row.method_id in self._method_cards
            ]
            for card in ordered:
                self.methods_layout.addWidget(card)
                card.show()
            with QSignalBlocker(self.rejected_toggle):
                self.rejected_toggle.setChecked(False)
            self.rejected_toggle.setText("Отклонённые решения (0) — показать")
            self.rejected_toggle.hide()
            self.rejected_widget.hide()
            return
        green = [row for row in rows if self._row_group(row) == "green"]
        yellow = [row for row in rows if self._row_group(row) == "yellow"]
        red = [row for row in rows if self._row_group(row) == "red"]
        for row in [*green, *yellow]:
            main_card = self._method_cards.get(row.method_id)
            if main_card is not None:
                self.methods_layout.addWidget(main_card)
                main_card.show()
        for row in red:
            rejected_card = self._method_cards.get(row.method_id)
            if rejected_card is not None:
                self.rejected_layout.addWidget(rejected_card)
                rejected_card.show()
        if red:
            self.rejected_toggle.setText(
                f"Отклонённые решения ({len(red)}) — "
                + ("скрыть" if self.rejected_toggle.isChecked() else "показать")
            )
            self.rejected_toggle.show()
            self.rejected_widget.setVisible(self.rejected_toggle.isChecked())
        else:
            with QSignalBlocker(self.rejected_toggle):
                self.rejected_toggle.setChecked(False)
            self.rejected_toggle.setText("Отклонённые решения (0) — показать")
            self.rejected_toggle.hide()
            self.rejected_widget.hide()

    @staticmethod
    def _format_rating(row: MethodRating) -> str:
        if row.rating.score is None:
            score_text = (
                "— (нет известных оценок; заполните «Оценки критериев» "
                "в «Подробнее» или повторите анализ)"
            )
        else:
            score_text = f"{row.rating.score:.1f} из 100"
            if not row.complete:
                score_text += " (неполный балл: не все критерии заданы)"
        return (
            f"Оценка: {score_text}; полнота: {row.rating.completeness * 100:.0f}%; "
            f"покрытие весов: {row.rating.coverage * 100:.0f}%."
        )

    @staticmethod
    def _format_summary_line(row: MethodRating) -> str:
        if row.rating.score is None:
            score_text = "—"
        else:
            score_text = f"{row.rating.score:.1f}"
            if not row.complete:
                score_text += " (неполный)"
        status = "по баллу" if row.applicable_by_score else _STATUS_TITLES[row.status]
        return (
            f"{row.name} — балл {score_text} из 100; "
            f"полнота {row.rating.completeness * 100:.0f}%; "
            f"покрытие весов {row.rating.coverage * 100:.0f}%; {status}: {row.recommendation}"
        )
