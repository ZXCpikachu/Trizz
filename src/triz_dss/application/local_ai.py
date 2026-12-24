"""Контракт опционального локального офлайн-ИИ, рекомендации и рейтинг.

Модуль не запускает модель и не обращается к сети: он описывает сообщения
между GUI и локальным worker-процессом, проверяет структуру ответа и считает
рекомендации/рейтинг только по ручным статусам ограничений и оценкам
пользователя через ``engine.ranking.rank``.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    TypeAdapter,
    field_validator,
    model_validator,
)

from triz_dss.application.feasibility import FeasibilityAudit, FeasibilityStatus
from triz_dss.application.question_equivalence import canonical_question_key
from triz_dss.engine.ranking import DEFAULT_WEIGHTS, Rating, rank

MAX_TASK_CHARS = 8000
MAX_ANSWER_CHARS = 2000
MAX_WORKER_LINE = 2_000_000
MODEL_IDEA_SOURCE = "Идея модели"
MODEL_IDEA_ID_RE = re.compile(r"^IDEA-\d{3}$")
MODEL_IDEA_KIND = "idea"
MAX_AI_ROUNDS = 2


class LLMProvider(str, Enum):
    """Режим вызова модели: локальный офлайн или явно выбранный облачный сервис."""

    local = "local"
    opencode_go = "opencode_go"
    deepseek = "deepseek"


PROVIDER_LABELS: dict[LLMProvider, str] = {
    LLMProvider.local: "Локально (офлайн Qwen3-8B)",
    LLMProvider.opencode_go: "OpenCode Go (deepseek-v4.1-flash)",
    LLMProvider.deepseek: "DeepSeek API (deepseek-flash)",
}
PROVIDER_ENV_KEYS: dict[LLMProvider, str] = {
    LLMProvider.opencode_go: "OPENCODE_GO_API_KEY",
    LLMProvider.deepseek: "DEEPSEEK_API_KEY",
}
PROVIDER_DEFAULT_MODELS: dict[LLMProvider, str] = {
    LLMProvider.opencode_go: "deepseek-v4.1-flash",
    LLMProvider.deepseek: "deepseek-flash",
}
MODEL_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,199}$")

APPLICABILITY_THRESHOLD = 75.0
CRITERIA: tuple[str, ...] = tuple(DEFAULT_WEIGHTS)
CRITERIA_LABELS: dict[str, str] = {
    "goal": "Соответствие цели",
    "constraints": "Ограничения",
    "principle": "Применимость приёма",
    "feasibility": "Реализуемость",
    "effectiveness": "Эффективность",
    "resources": "Ресурсоёмкость",
    "complexity": "Сложность",
    "risks": "Риски",
}


class LocalAIStartError(RuntimeError):
    """Не удалось запустить локальный анализ (занято, нет компонентов, ошибка ввода)."""


class LocalAIStage(str, Enum):
    analysis = "analysis"
    retrieval = "retrieval"
    selection = "selection"
    clarification = "clarification"
    application = "application"
    critique = "critique"
    result = "result"


class StageState(str, Enum):
    running = "running"
    done = "done"
    waiting = "waiting"
    error = "error"
    cancelled = "cancelled"


class ConstraintStatus(str, Enum):
    unchecked = "unchecked"
    satisfied = "satisfied"
    violated = "violated"


class RecommendationStatus(str, Enum):
    recommended = "recommended"
    conditional = "conditional"
    not_recommended = "not_recommended"
    excluded = "excluded"


Verdict = Literal["supported", "conditional", "not_applicable"]
ErrorCode = Literal[
    "availability", "busy", "validation", "pipeline", "llm", "cancelled", "internal"
]

STAGE_LABELS: dict[str, str] = {
    "analysis": "разбор задачи",
    "retrieval": "поиск по каталогу",
    "selection": "выбор методов",
    "clarification": "уточнения",
    "application": "применение методов",
    "critique": "критика и проверка условий",
}


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def _clean_str(value: str) -> str:
    cleaned = " ".join(value.split())
    if not cleaned:
        raise ValueError("строка не должна быть пустой")
    return cleaned


def _clean_str_list(values: list[str]) -> list[str]:
    return [_clean_str(value) for value in values]


class RuntimeStatus(ContractModel):
    """Результат проверки локальных компонентов без запуска модели."""

    available: bool
    missing: list[str] = Field(default_factory=list)
    message: str = Field(min_length=1, max_length=4000)
    rag_python: str | None = None
    worker: str | None = None
    llama_cli: str | None = None
    model: str | None = None
    hardware_status: str = ""
    hardware_warning: str = ""
    acceleration: str = ""
    local_cpu_only: bool = False

    @field_validator("message", "hardware_status", "hardware_warning", "acceleration")
    @classmethod
    def _check_message(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        return cleaned


class TaskCard(ContractModel):
    """Структурированная карточка задачи для показа и правок пользователем."""

    domain: str = Field(default="", max_length=500)
    object: str = Field(default="", max_length=500)
    goal: str = Field(default="", max_length=2000)
    conditions: list[str] = Field(default_factory=list, max_length=30)
    constraints: list[str] = Field(default_factory=list, max_length=30)
    resources: list[str] = Field(default_factory=list, max_length=30)
    technical_contradiction: str = Field(default="", max_length=2000)
    physical_contradiction: str = Field(default="", max_length=2000)
    ideal_result: str = Field(default="", max_length=2000)
    unknowns: list[str] = Field(default_factory=list, max_length=30)

    @field_validator(
        "domain",
        "object",
        "goal",
        "technical_contradiction",
        "physical_contradiction",
        "ideal_result",
        mode="before",
    )
    @classmethod
    def _none_to_empty(cls, value: Any) -> Any:
        return "" if value is None else value

    @field_validator("conditions", "constraints", "resources", "unknowns", mode="before")
    @classmethod
    def _none_to_list(cls, value: Any) -> Any:
        return [] if value is None else value

    @field_validator("domain", "object", "goal", "technical_contradiction",
                     "physical_contradiction", "ideal_result")
    @classmethod
    def _check_text(cls, value: str) -> str:
        return " ".join(value.split())

    @field_validator("conditions", "constraints", "resources", "unknowns")
    @classmethod
    def _check_lists(cls, value: list[str]) -> list[str]:
        return _clean_str_list(value)


TASK_CARD_FIELD_KEYS = frozenset(
    {
        "domain",
        "object",
        "goal",
        "conditions",
        "constraints",
        "resources",
        "technical_contradiction",
        "physical_contradiction",
        "ideal_result",
    }
)


class TaskContextEdits(ContractModel):
    """Пользовательские правки и снятые факты; приоритетнее предложений ИИ."""

    values: dict[str, str] = Field(default_factory=dict)
    suppressed: list[str] = Field(default_factory=list, max_length=30)

    @field_validator("values")
    @classmethod
    def _check_values(cls, value: dict[str, str]) -> dict[str, str]:
        cleaned: dict[str, str] = {}
        for key, raw in value.items():
            if key not in TASK_CARD_FIELD_KEYS:
                raise ValueError(f"неизвестное поле карточки задачи: {key}")
            text = raw.strip()
            if len(text) > 4000:
                raise ValueError(f"значение поля {key} слишком длинное")
            if text:
                cleaned[key] = text
        return cleaned

    @field_validator("suppressed")
    @classmethod
    def _check_suppressed(cls, value: list[str]) -> list[str]:
        return _clean_str_list(value)


def _split_edit_list(value: str) -> list[str]:
    """Разбить правку спискового поля на пункты по переносу строки или «;»."""
    parts = re.split(r"[\n;]+", value)
    return [" ".join(part.split()) for part in parts if part.strip()]


def apply_task_edits(card: TaskCard, edits: TaskContextEdits | None) -> TaskCard:
    """Наложить правки пользователя на предложенную моделью карточку задачи.

    Пользовательские значения приоритетнее; снятые поля и факты удаляются.
    """
    if edits is None:
        return card.model_copy(deep=True)
    data = card.model_dump()
    suppressed = set(edits.suppressed)
    for key, raw in edits.values.items():
        if key in {"conditions", "constraints", "resources", "unknowns"}:
            data[key] = _split_edit_list(raw)
        else:
            data[key] = " ".join(raw.split())
    for key in suppressed:
        if key in data:
            if isinstance(data[key], list):
                data[key] = []
            else:
                data[key] = ""
    for key in ("conditions", "constraints", "resources", "unknowns"):
        data[key] = [item for item in data[key] if item not in suppressed]
    return TaskCard.model_validate(data)


def edits_prompt_text(edits: TaskContextEdits | None) -> str:
    """Текст для промпта с правками и снятыми фактами пользователя."""
    if edits is None or (not edits.values and not edits.suppressed):
        return ""
    lines = ["Правки пользователя (приоритетнее предложений модели):"]
    labels = {
        "domain": "предметная область",
        "object": "объект",
        "goal": "цель",
        "conditions": "условия",
        "constraints": "ограничения",
        "resources": "ресурсы",
        "technical_contradiction": "техническое противоречие",
        "physical_contradiction": "физическое противоречие",
        "ideal_result": "ИКР",
    }
    for key, value in edits.values.items():
        lines.append(f"- {labels.get(key, key)}: {value}")
    if edits.suppressed:
        lines.append("- снято/исключено пользователем: " + "; ".join(edits.suppressed))
    return "\n".join(lines)


def question_key(question: str, *, task: str = "") -> str:
    """Консервативный ключ эквивалентности русских вопросов для дедупликации."""
    return canonical_question_key(question, task=task)


def preliminary_scores_for(method: MethodResult) -> dict[str, float | None]:
    """Предварительные оценки модели (0..1) как словарь; неизвестное — None."""
    return {
        criterion: (
            method.preliminary_scores[criterion].value
            if criterion in method.preliminary_scores
            else None
        )
        for criterion in CRITERIA
    }


class PreliminaryEstimate(ContractModel):
    value: float | None = Field(default=None, ge=0, le=1)
    rationale: str = Field(default="", max_length=2000)

    @field_validator("rationale")
    @classmethod
    def _check_rationale(cls, value: str) -> str:
        return " ".join(value.split())


class AnalysisPayload(ContractModel):
    facts: list[str] = Field(min_length=1, max_length=40)
    unknowns: list[str] = Field(default_factory=list, max_length=40)
    goal: str = Field(min_length=1, max_length=2000)
    search_queries: list[str] = Field(min_length=1, max_length=8)
    task_card: TaskCard = Field(default_factory=TaskCard)

    @field_validator("facts", "unknowns", "search_queries")
    @classmethod
    def _check_lists(cls, value: list[str]) -> list[str]:
        return _clean_str_list(value)

    @field_validator("goal")
    @classmethod
    def _check_goal(cls, value: str) -> str:
        return _clean_str(value)


class RetrievalItem(ContractModel):
    rank: int = Field(ge=1)
    id: str = Field(min_length=1, max_length=80)
    kind: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=500)

    @field_validator("kind", "name")
    @classmethod
    def _check_text(cls, value: str) -> str:
        return _clean_str(value)


class RetrievalPayload(ContractModel):
    mode: Literal["hybrid", "lexical", "semantic"]
    queries: list[str] = Field(min_length=1, max_length=40)
    issued_ids: list[str] = Field(default_factory=list, max_length=20)
    top: list[RetrievalItem] = Field(default_factory=list, max_length=20)

    @field_validator("queries")
    @classmethod
    def _check_queries(cls, value: list[str]) -> list[str]:
        return _clean_str_list(value)


class ClarificationMethod(ContractModel):
    id: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=500)
    kind: str = Field(min_length=1, max_length=40)
    source: str = Field(min_length=1, max_length=500)
    status: str = Field(min_length=1, max_length=40)
    reason: str = Field(min_length=1, max_length=4000)
    questions: list[str] = Field(min_length=1, max_length=5)

    @field_validator("name", "kind", "source", "status", "reason")
    @classmethod
    def _check_text(cls, value: str) -> str:
        return _clean_str(value)

    @field_validator("questions")
    @classmethod
    def _check_questions(cls, value: list[str]) -> list[str]:
        return _clean_str_list(value)


class ClarificationMessage(ContractModel):
    type: Literal["clarification"] = "clarification"
    id: str = Field(min_length=1, max_length=80)
    stage: LocalAIStage = LocalAIStage.clarification
    goal: str = Field(min_length=1, max_length=2000)
    analysis: AnalysisPayload
    methods: list[ClarificationMethod] = Field(min_length=1, max_length=6)
    round: int = Field(default=1, ge=1, le=MAX_AI_ROUNDS)
    max_rounds: int = Field(default=MAX_AI_ROUNDS, ge=1, le=MAX_AI_ROUNDS)
    sufficient: bool = False

    @field_validator("goal")
    @classmethod
    def _check_goal(cls, value: str) -> str:
        return _clean_str(value)

    @model_validator(mode="after")
    def _check_stage(self) -> ClarificationMessage:
        if self.stage is not LocalAIStage.clarification:
            raise ValueError("стадия сообщения уточнений должна быть clarification")
        return self


class TaskCardMessage(ContractModel):
    """Актуальная структурированная карточка задачи для полей GUI."""

    type: Literal["task_card"] = "task_card"
    id: str = Field(min_length=1, max_length=80)
    task_card: TaskCard
    analysis: AnalysisPayload


class StageMeta(ContractModel):
    """Метаданные стадии: attempts/retries — максимум на один вариант/группу.

    Агрегированные счётчики (`total_attempts`, `batches`, `items_total`,
    `items_passed`) сохраняют стоимость пакетной стадии, не ослабляя
    ограничений на число попыток для одного варианта.
    """

    attempts: int = Field(ge=1, le=3)
    retries: int = Field(ge=0, le=2)
    elapsed_seconds: float = Field(ge=0, le=86_400)
    recovery_attempts: int = Field(default=0, ge=0, le=1)
    total_attempts: int = Field(default=0, ge=0, le=72)
    batches: int = Field(default=0, ge=0, le=24)
    items_total: int = Field(default=0, ge=0, le=24)
    items_passed: int = Field(default=0, ge=0, le=24)

    @model_validator(mode="after")
    def _check_attempts(self) -> StageMeta:
        if self.attempts != self.retries + 1:
            raise ValueError("attempts должно равняться retries + 1")
        if self.items_total and self.items_passed > self.items_total:
            raise ValueError("items_passed не может быть больше items_total")
        if self.batches and self.items_total and self.batches > self.items_total:
            raise ValueError("batches не может быть больше items_total")
        if self.total_attempts and self.batches and self.total_attempts < self.batches:
            raise ValueError("total_attempts не может быть меньше batches")
        return self


class MethodResult(ContractModel):
    """Карточка выбранного метода или собственной идеи модели."""

    id: str = Field(min_length=1, max_length=80)
    origin: Literal["catalog", "model"] = "catalog"
    name: str = Field(min_length=1, max_length=500)
    kind: str = Field(min_length=1, max_length=40)
    source: str = Field(min_length=1, max_length=500)
    status: str = Field(min_length=1, max_length=40)
    reason: str = Field(min_length=1, max_length=4000)
    questions: list[str] = Field(default_factory=list, max_length=5)
    triz_principles: list[str] = Field(default_factory=list, max_length=3)
    essence: str = Field(default="", max_length=4000)
    steps: list[str] = Field(min_length=1, max_length=30)
    confirmed: list[str] = Field(default_factory=list, max_length=30)
    hypotheses: list[str] = Field(min_length=1, max_length=30)
    data_gaps: list[str] = Field(default_factory=list, max_length=30)
    resources: list[str] = Field(default_factory=list, max_length=30)
    calculations: list[str] = Field(default_factory=list, max_length=30)
    pros: list[str] = Field(default_factory=list, max_length=30)
    cons: list[str] = Field(default_factory=list, max_length=30)
    risks: list[str] = Field(default_factory=list, max_length=30)
    limitations: list[str] = Field(default_factory=list, max_length=30)
    verdict: Verdict
    conditions_met: list[str] = Field(default_factory=list, max_length=30)
    conditions_unclear: list[str] = Field(default_factory=list, max_length=30)
    contraindications_triggered: list[str] = Field(default_factory=list, max_length=30)
    critique: str = Field(min_length=1, max_length=4000)
    verification: list[str] = Field(min_length=1, max_length=30)
    card_conditions: list[str] = Field(default_factory=list, max_length=30)
    card_contraindications: list[str] = Field(default_factory=list, max_length=30)
    card_steps: list[str] = Field(default_factory=list, max_length=30)
    card_checks: list[str] = Field(default_factory=list, max_length=30)
    preliminary_scores: dict[str, PreliminaryEstimate] = Field(default_factory=dict)
    feasibility: FeasibilityAudit | None = None

    @field_validator("name", "kind", "source", "status", "reason", "critique")
    @classmethod
    def _check_text(cls, value: str) -> str:
        return _clean_str(value)

    @field_validator("essence")
    @classmethod
    def _check_essence(cls, value: str) -> str:
        return " ".join(value.split())

    @field_validator("questions", "triz_principles")
    @classmethod
    def _check_principle_lists(cls, value: list[str]) -> list[str]:
        cleaned = [_clean_str(item)[:200] for item in value]
        return list(dict.fromkeys(cleaned))

    @field_validator(
        "steps",
        "confirmed",
        "hypotheses",
        "data_gaps",
        "resources",
        "calculations",
        "pros",
        "cons",
        "risks",
        "limitations",
        "conditions_met",
        "conditions_unclear",
        "contraindications_triggered",
        "verification",
        "card_conditions",
        "card_contraindications",
        "card_steps",
        "card_checks",
    )
    @classmethod
    def _check_lists(cls, value: list[str]) -> list[str]:
        return _clean_str_list(value)

    @field_validator("preliminary_scores")
    @classmethod
    def _check_preliminary_scores(
        cls, value: dict[str, PreliminaryEstimate]
    ) -> dict[str, PreliminaryEstimate]:
        unknown = [key for key in value if key not in CRITERIA]
        if unknown:
            raise ValueError("неизвестные критерии предварительной оценки: " + ", ".join(unknown))
        return value


class LocalAIResult(ContractModel):
    task_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    provider: LLMProvider = LLMProvider.local
    offline: bool
    answers_used: bool
    analysis: AnalysisPayload
    retrieval: RetrievalPayload
    methods: list[MethodResult] = Field(min_length=1, max_length=12)
    stage_meta: dict[Literal["analysis", "selection", "application", "critique"], StageMeta]
    elapsed_seconds: float = Field(ge=0, le=86_400)
    selection_fallback: bool = False
    clarification_skipped: bool = False
    retrieval_status: str = Field(default="", max_length=1000)
    alternatives_status: str = Field(default="", max_length=1000)
    selected_total: int | None = Field(default=None, ge=1, le=24)
    application_dropped: int = Field(default=0, ge=0, le=24)
    critique_dropped: int = Field(default=0, ge=0, le=24)

    @model_validator(mode="after")
    def _check_result(self) -> LocalAIResult:
        if self.provider is LLMProvider.local and not self.offline:
            raise ValueError("результат локального ИИ допустим только в офлайн-режиме")
        if self.provider is not LLMProvider.local and self.offline:
            raise ValueError("результат облачного режима не может быть помечен офлайн")
        if set(self.stage_meta) != {"analysis", "selection", "application", "critique"}:
            raise ValueError("нужны метаданные всех четырёх стадий модели")
        ids = [method.id for method in self.methods]
        if len(set(ids)) != len(ids):
            raise ValueError("повторяющиеся ID методов в результате")
        if self.selected_total is None:
            if self.application_dropped or self.critique_dropped:
                raise ValueError("без selected_total нельзя указывать отсеянные этапы")
        elif (
            len(self.methods) + self.application_dropped + self.critique_dropped
            != self.selected_total
        ):
            raise ValueError("число методов и отсеянных не совпадает с selected_total")
        return self


class ProgressMessage(ContractModel):
    type: Literal["progress"] = "progress"
    id: str = Field(min_length=1, max_length=80)
    stage: LocalAIStage
    state: StageState
    message: str = Field(min_length=1, max_length=4000)
    attempts: int | None = Field(default=None, ge=1, le=3)
    elapsed_seconds: float | None = Field(default=None, ge=0, le=86_400)

    @field_validator("message")
    @classmethod
    def _check_message(cls, value: str) -> str:
        return _clean_str(value)

    @model_validator(mode="after")
    def _check_stage(self) -> ProgressMessage:
        if self.stage is LocalAIStage.result:
            raise ValueError("стадия result не является стадией прогресса")
        if self.state is StageState.waiting and self.stage is not LocalAIStage.clarification:
            raise ValueError("ожидание допустимо только на стадии уточнений")
        return self


class ResultMessage(ContractModel):
    type: Literal["result"] = "result"
    id: str = Field(min_length=1, max_length=80)
    result: LocalAIResult


class ErrorMessage(ContractModel):
    type: Literal["error"] = "error"
    id: str = Field(min_length=1, max_length=80)
    stage: str | None = Field(default=None, max_length=40)
    code: ErrorCode
    message: str = Field(min_length=1, max_length=4000)

    @field_validator("message")
    @classmethod
    def _check_message(cls, value: str) -> str:
        return _clean_str(value)

    @field_validator("stage")
    @classmethod
    def _check_stage(cls, value: str | None) -> str | None:
        if value is not None and value not in STAGE_LABELS:
            raise ValueError(f"неизвестная стадия: {value}")
        return value


class CancelledMessage(ContractModel):
    type: Literal["cancelled"] = "cancelled"
    id: str = Field(min_length=1, max_length=80)


class ProviderCheckMessage(ContractModel):
    """Результат минимальной проверки подключения к облачному провайдеру."""

    type: Literal["provider_check"] = "provider_check"
    id: str = Field(min_length=1, max_length=80)
    provider: LLMProvider
    ok: bool
    message: str = Field(min_length=1, max_length=1000)

    @field_validator("message")
    @classmethod
    def _check_message(cls, value: str) -> str:
        return _clean_str(value)


class ModelInfo(ContractModel):
    """Одна доступная модель облачного провайдера (ID и отображаемое имя)."""

    id: str = Field(min_length=1, max_length=200)
    name: str = Field(default="", max_length=300)

    @field_validator("id")
    @classmethod
    def _check_model_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not MODEL_ID_RE.fullmatch(cleaned):
            raise ValueError("некорректный идентификатор модели")
        return cleaned

    @field_validator("name")
    @classmethod
    def _check_model_name(cls, value: str) -> str:
        return " ".join(value.split())[:300]


class ModelsMessage(ContractModel):
    """Результат загрузки списка доступных моделей облачного провайдера."""

    type: Literal["models"] = "models"
    id: str = Field(min_length=1, max_length=80)
    provider: LLMProvider
    ok: bool
    message: str = Field(min_length=1, max_length=1000)
    models: list[ModelInfo] = Field(default_factory=list, max_length=200)

    @field_validator("message")
    @classmethod
    def _check_message(cls, value: str) -> str:
        return _clean_str(value)


WorkerMessage = Annotated[
    ProgressMessage
    | TaskCardMessage
    | ClarificationMessage
    | ResultMessage
    | ErrorMessage
    | CancelledMessage
    | ProviderCheckMessage
    | ModelsMessage,
    Field(discriminator="type"),
]
_WORKER_MESSAGE_ADAPTER: TypeAdapter[WorkerMessage] = TypeAdapter(WorkerMessage)


def parse_worker_message(line: str | bytes) -> WorkerMessage:
    """Строго разобрать одну JSON-строку сообщения worker-процесса."""
    if len(line) > MAX_WORKER_LINE:
        raise ValueError("сообщение worker превышает допустимый размер")
    return _WORKER_MESSAGE_ADAPTER.validate_json(line)


class AnalyzeRequest(ContractModel):
    type: Literal["analyze"] = "analyze"
    id: str = Field(min_length=1, max_length=80)
    task: str = Field(min_length=1, max_length=MAX_TASK_CHARS)
    retrieval_mode: Literal["hybrid", "lexical", "semantic"] = "hybrid"
    max_cards: int = Field(default=10, ge=1, le=20)
    max_methods: int = Field(default=4, ge=1, le=6)
    tmp_dir: str = Field(min_length=1, max_length=1000)
    provider: LLMProvider = LLMProvider.local
    api_key: SecretStr | None = Field(default=None, exclude=True, repr=False)
    model: str | None = Field(default=None, max_length=200)
    user_edits: TaskContextEdits | None = None
    cpu_only: bool = False
    knowledge_db: str | None = Field(default=None, max_length=1000)

    @field_validator("model")
    @classmethod
    def _check_model(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if not MODEL_ID_RE.fullmatch(cleaned):
            raise ValueError("некорректный идентификатор модели")
        return cleaned

    @field_validator("task")
    @classmethod
    def _check_task(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("текст задачи пуст")
        return cleaned

    @model_validator(mode="after")
    def _check_provider_key(self) -> AnalyzeRequest:
        if self.provider is not LLMProvider.local:
            key = self.api_key.get_secret_value().strip() if self.api_key is not None else ""
            if not key:
                env_name = PROVIDER_ENV_KEYS[self.provider]
                raise ValueError(
                    f"для режима {self.provider.value} нужен ключ API (поле или {env_name})"
                )
        return self


class AnswerItem(ContractModel):
    question: str = Field(min_length=1, max_length=2000)
    answer: str = Field(default="", max_length=MAX_ANSWER_CHARS)


class AnswerGroup(ContractModel):
    id: str = Field(min_length=1, max_length=80)
    answers: list[AnswerItem] = Field(min_length=1, max_length=10)


class AnswersRequest(ContractModel):
    type: Literal["answers"] = "answers"
    id: str = Field(min_length=1, max_length=80)
    answers: list[AnswerGroup] = Field(min_length=1, max_length=6)
    round: int | None = Field(default=None, ge=1, le=MAX_AI_ROUNDS)
    finish: bool = False
    user_edits: TaskContextEdits | None = None


class ContinueRequest(ContractModel):
    type: Literal["continue"] = "continue"
    id: str = Field(min_length=1, max_length=80)
    round: int | None = Field(default=None, ge=1, le=MAX_AI_ROUNDS)
    finish: bool = False
    user_edits: TaskContextEdits | None = None


class CancelRequest(ContractModel):
    type: Literal["cancel"] = "cancel"
    id: str = Field(min_length=1, max_length=80)


class ProviderCheckRequest(ContractModel):
    """Минимальная проверка подключения без пользовательских данных."""

    type: Literal["check"] = "check"
    id: str = Field(min_length=1, max_length=80)
    provider: LLMProvider
    api_key: SecretStr | None = Field(default=None, exclude=True, repr=False)
    model: str | None = Field(default=None, max_length=200)

    @field_validator("model")
    @classmethod
    def _check_model(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if not MODEL_ID_RE.fullmatch(cleaned):
            raise ValueError("некорректный идентификатор модели")
        return cleaned

    @model_validator(mode="after")
    def _check_provider_key(self) -> ProviderCheckRequest:
        if self.provider is LLMProvider.local:
            raise ValueError("проверка подключения доступна только для облачных режимов")
        key = self.api_key.get_secret_value().strip() if self.api_key is not None else ""
        if not key:
            env_name = PROVIDER_ENV_KEYS[self.provider]
            raise ValueError(
                f"для режима {self.provider.value} нужен ключ API (поле или {env_name})"
            )
        return self


class ModelsRequest(ContractModel):
    """Запрос списка доступных моделей облачного провайдера по ключу."""

    type: Literal["models"] = "models"
    id: str = Field(min_length=1, max_length=80)
    provider: LLMProvider
    api_key: SecretStr | None = Field(default=None, exclude=True, repr=False)

    @model_validator(mode="after")
    def _check_provider_key(self) -> ModelsRequest:
        if self.provider is LLMProvider.local:
            raise ValueError("список моделей доступен только для облачных режимов")
        key = self.api_key.get_secret_value().strip() if self.api_key is not None else ""
        if not key:
            env_name = PROVIDER_ENV_KEYS[self.provider]
            raise ValueError(
                f"для режима {self.provider.value} нужен ключ API (поле или {env_name})"
            )
        return self


def task_digest(task: str) -> str:
    """SHA-256 нормализованного исходного текста задачи."""
    return hashlib.sha256(task.strip().encode("utf-8")).hexdigest()


def validate_catalog_references(
    result: LocalAIResult, catalog: Mapping[str, Mapping[str, Any]]
) -> None:
    """Проверить каталожные ссылки и локальные ID собственных идей модели."""
    issued = set(result.retrieval.issued_ids)
    for method in result.methods:
        if method.origin == "model":
            if not MODEL_IDEA_ID_RE.fullmatch(method.id):
                raise ValueError(
                    f"ID идеи модели должен иметь локальный формат IDEA-NNN: {method.id!r}"
                )
            if method.id in catalog or method.id in issued:
                raise ValueError(
                    f"ID идеи модели {method.id} совпадает с ID каталога/выдачи"
                )
            if method.source != MODEL_IDEA_SOURCE:
                raise ValueError(
                    f"источник идеи модели {method.id} должен быть «{MODEL_IDEA_SOURCE}»"
                )
            if method.kind != MODEL_IDEA_KIND:
                raise ValueError(
                    f"тип идеи модели {method.id} должен быть «{MODEL_IDEA_KIND}»"
                )
            continue
        if method.id not in issued:
            raise ValueError(f"метод {method.id} не входил в выданные карточки")
        card = catalog.get(method.id)
        if card is None:
            raise ValueError(f"метод {method.id} отсутствует в каталоге")
        for field in ("name", "kind", "source"):
            if getattr(method, field) != card.get(field):
                raise ValueError(
                    f"поле {field} метода {method.id} не совпадает с каталогом"
                )
        if not str(card.get("status") or "").strip():
            raise ValueError(f"у карточки {method.id} нет статуса")


def evaluate_recommendation(
    verdict: str,
    constraint: ConstraintStatus,
    feasibility: FeasibilityAudit | FeasibilityStatus | None = None,
) -> tuple[RecommendationStatus, str]:
    """Рекомендация по ручному статусу, критике и консервативному аудиту.

    Без данных аудита (``None``) сохранено прежнее поведение для старых
    результатов. Если аудит передан, красные варианты исключаются, жёлтые
    получают отдельный статус ``conditional`` без права на победу, а зелёные
    требуют существующей ручной проверки ограничений. Ручная отметка
    «соблюдены» не снимает конкретные unknown/violated аудита.
    """
    if feasibility is None:
        if constraint is ConstraintStatus.violated:
            return (
                RecommendationStatus.excluded,
                "Исключено: нарушены обязательные ограничения.",
            )
        if verdict == "not_applicable":
            return (
                RecommendationStatus.not_recommended,
                "Не рекомендуется: отклонено критикой (not_applicable).",
            )
        if constraint is ConstraintStatus.unchecked:
            return (
                RecommendationStatus.not_recommended,
                "Не рекомендуется: обязательные ограничения не проверены.",
            )
        if verdict == "conditional":
            return (
                RecommendationStatus.recommended,
                "Рекомендуется условно: ограничения соблюдены, критика требует проверки условий.",
            )
        return (
            RecommendationStatus.recommended,
            "Рекомендуется: ограничения соблюдены, критика не выявила нарушений.",
        )

    if constraint is ConstraintStatus.violated:
        return (
            RecommendationStatus.excluded,
            "Неприменимо: вручную отмечено нарушение обязательных ограничений.",
        )
    if verdict == "not_applicable":
        return (
            RecommendationStatus.excluded,
            "Неприменимо: отрицательный вердикт критики (not_applicable).",
        )
    audit = feasibility if isinstance(feasibility, FeasibilityAudit) else None
    status = audit.status if audit is not None else feasibility
    reason = (
        audit.main_reason
        if audit is not None
        else "Обязательные условия не подтверждены аудитом."
    )
    if status is FeasibilityStatus.not_applicable:
        return RecommendationStatus.excluded, f"Неприменимо: {reason}"
    if status is FeasibilityStatus.conditional:
        return RecommendationStatus.conditional, f"Условно применимо: {reason}"
    if verdict == "conditional":
        return (
            RecommendationStatus.conditional,
            "Условно применимо: критика требует проверки условий (conditional).",
        )
    if verdict != "supported":
        return (
            RecommendationStatus.conditional,
            "Условно применимо: вердикт критики не подтверждает применимость.",
        )
    if constraint is ConstraintStatus.unchecked:
        return (
            RecommendationStatus.not_recommended,
            "Не рекомендуется: обязательные ограничения не проверены вручную.",
        )
    return (
        RecommendationStatus.recommended,
        f"Применимо: {reason}",
    )


@dataclass(frozen=True)
class MethodRating:
    method_id: str
    name: str
    rating: Rating
    status: RecommendationStatus
    recommendation: str
    complete: bool
    origin: str = "catalog"
    feasibility_status: FeasibilityStatus | None = None


def explain_audit_refs(method: MethodResult, text: str) -> str:
    """Раскрыть только ссылки из проверки этой карточки."""
    audit = method.feasibility
    if audit is None:
        return text
    refs = {req.requirement_id: req.text for req in audit.requirements}
    refs.update({step.step_id: step.text for step in audit.steps})
    return re.sub(
        r"\b(?:REQ|STEP)-\d{3}\b",
        lambda match: refs.get(match[0], match[0]),
        text,
    )


def build_answer_summary(
    methods: Mapping[str, MethodResult],
    rows: Sequence[MethodRating],
    constraints: Mapping[str, ConstraintStatus],
) -> str:
    """Краткий вывод из текущего рейтинга без нового запроса к модели."""
    rejected: list[str] = []
    pending = False
    for row in rows:
        method = methods[row.method_id]
        audit = method.feasibility
        if row.status is RecommendationStatus.excluded:
            reason = row.recommendation
            if (
                method.verdict == "not_applicable"
                and constraints.get(method.id) is not ConstraintStatus.violated
            ):
                reason = (
                    audit.main_reason
                    if audit and audit.status is FeasibilityStatus.not_applicable
                    else method.critique
                )
            rejected.append(f"{method.name} — {explain_audit_refs(method, reason)}")
            continue
        if audit is None:
            pending = True
            continue
        if row.applicable_by_score:
            return f"{method.name} — {explain_audit_refs(method, row.recommendation)}"
        if row.status is RecommendationStatus.conditional:
            reason = (
                audit.main_reason
                if audit.status is FeasibilityStatus.conditional
                else method.critique
            )
            # Не просим подтвердить условие, которое уже задал пользователь.
            details = [method.essence or method.reason]
            if reason.startswith("Не подтверждён запрет:"):
                details.append("Проверьте, соблюдает ли способ ограничение — "
                               + reason.partition(":")[2].strip())
            else:
                details.append(reason)
            source = next(
                (r.text.casefold() for r in audit.requirements if r.source_ref == "task_text:full"),
                "",
            )
            if source and source in reason.casefold():
                details[-1] = "Соответствие всем требованиям задачи пока не подтверждено."
            known = {
                r.text.casefold() for r in audit.requirements
                if r.origin.value in {"source_task", "task_card", "user_edit"}
            }
            gaps = []
            for g in [*audit.clarifications, *method.data_gaps, *method.conditions_unclear]:
                subject = explain_audit_refs(method, g).removeprefix("Уточнить: ").casefold()
                if subject not in known and subject not in source:
                    gaps.append(g)
            for gap in gaps:
                detail = explain_audit_refs(method, gap)
                if detail.removeprefix("Уточнить: ").casefold() not in reason.casefold():
                    details.append(detail)
                    break
            if len(gaps) > 1:
                details.append("Остальные условия указаны в карточке решения.")
            details.append("Проверка гипотезы:\n• " + "\n• ".join(method.verification))
            summary = f"{method.name} — сначала уточните условия.\n"
            return summary + explain_audit_refs(method, "\n".join(dict.fromkeys(details)))
        lines = [f"Вариант для проверки — {method.name}", method.essence or method.reason]
        if row.status is not RecommendationStatus.recommended:
            lines.append("Сначала подтвердите соблюдение обязательных ограничений.")
        warnings = list(dict.fromkeys([*method.limitations, *method.risks]))
        if warnings:
            lines.append("Ограничения и риски — " + " ".join(warnings))
        lines.append("Первый шаг — " + method.steps[0])
        lines.append("Проверка — " + " ".join(method.verification))
        return explain_audit_refs(method, "\n".join(lines))
    if pending:
        return "Проверка применимости не завершена. Изучите условия в карточках."
    if rejected:
        return "Все представленные варианты отклонены.\n" + "\n".join(rejected)
    return "Проверенных вариантов пока нет."

    @property
    def applicable_by_score(self) -> bool:
        return (
            self.status is RecommendationStatus.conditional
            and self.feasibility_status is FeasibilityStatus.applicable
        )


def build_method_ratings(
    methods: Sequence[MethodResult],
    constraints: Mapping[str, ConstraintStatus],
    scores: Mapping[str, Mapping[str, float | None]],
) -> list[MethodRating]:
    """Посчитать рейтинг карточек через rank(DEFAULT_WEIGHTS); None не равен нулю."""
    rows: list[MethodRating] = []
    for method in methods:
        constraint = constraints.get(method.id, ConstraintStatus.unchecked)
        status, recommendation = evaluate_recommendation(
            method.verdict, constraint, method.feasibility
        )
        own_scores = scores.get(method.id, {})
        criteria_scores: dict[str, float | None] = {}
        for criterion in CRITERIA:
            value = own_scores.get(criterion)
            criteria_scores[criterion] = None if value is None else float(value)
        rating = rank(criteria_scores, DEFAULT_WEIGHTS)
        complete = all(criteria_scores[name] is not None for name in CRITERIA)
        feasibility = method.feasibility.status if method.feasibility else None
        # Балл определяет группу в интерфейсе, но не подменяет аудит и допуск к победе.
        if status is RecommendationStatus.conditional:
            feasibility = FeasibilityStatus.conditional
            if rating.score is not None and round(rating.score, 6) >= APPLICABILITY_THRESHOLD:
                feasibility = FeasibilityStatus.applicable
                reason = (
                    method.feasibility.main_reason
                    if method.feasibility and method.feasibility.status is FeasibilityStatus.conditional
                    else method.critique
                )
                recommendation = (
                    f"Применимо по баллу ({rating.score:.1f} из 100). "
                    f"Требуется проверка условий. {reason}"
                )
        rows.append(
            MethodRating(
                method_id=method.id,
                name=method.name,
                rating=rating,
                status=status,
                recommendation=recommendation,
                complete=complete,
                origin=method.origin,
                feasibility_status=feasibility,
            )
        )
    return sort_method_ratings(rows)


_STATUS_ORDER = {
    RecommendationStatus.recommended: 0,
    RecommendationStatus.conditional: 1,
    RecommendationStatus.not_recommended: 2,
    RecommendationStatus.excluded: 3,
}


def _rating_group(row: MethodRating) -> int:
    if row.applicable_by_score:
        return 0
    if row.feasibility_status is None:
        if row.status is RecommendationStatus.recommended:
            return 0
        if row.status is RecommendationStatus.excluded:
            return 2
        return 1
    if (
        row.status is RecommendationStatus.excluded
        or row.feasibility_status is FeasibilityStatus.not_applicable
    ):
        return 2
    if (
        row.status is RecommendationStatus.conditional
        or row.feasibility_status is FeasibilityStatus.conditional
    ):
        return 1
    return 0


def sort_method_ratings(rows: Sequence[MethodRating]) -> list[MethodRating]:
    """Сортировка: зелёные выше, жёлтые отдельно, красные в конце.

    Внутри группы сохранены прежние правила статуса/балла; неизвестный балл —
    в конце. При равных ключах сохраняется исходный порядок карточек.
    """
    return sorted(
        rows,
        key=lambda row: (
            _rating_group(row),
            _STATUS_ORDER[row.status],
            row.rating.score is None,
            -(row.rating.score if row.rating.score is not None else 0.0),
        ),
    )


def determine_winner(rows: Sequence[MethodRating]) -> tuple[str | None, str]:
    """Победитель только среди применимых (зелёных) рекомендованных вариантов."""
    eligible = [
        row
        for row in rows
        if row.status is RecommendationStatus.recommended
        and row.feasibility_status is not FeasibilityStatus.not_applicable
    ]
    if not eligible:
        return None, "Победитель не определён: нет рекомендованных вариантов."
    incomplete = [row for row in eligible if not row.complete]
    if incomplete:
        return None, (
            "Победитель не определён: оценки неполные "
            f"(заданы не все критерии у {len(incomplete)} из {len(eligible)} вариантов)."
        )
    values = [row.rating.score for row in eligible]
    if any(value is None for value in values):
        return None, "Победитель не определён: нет итоговых баллов."
    numeric = [float(value) for value in values if value is not None]
    if any(abs(row.rating.coverage - 1.0) > 1e-9 for row in eligible):
        return None, "Победитель не определён: оценки несопоставимы по покрытию весов."
    top = round(max(numeric), 6)
    leaders = [
        row
        for row in eligible
        if row.rating.score is not None and round(row.rating.score, 6) == top
    ]
    if len(leaders) != 1:
        names = ", ".join(row.name for row in leaders)
        return None, f"Победитель не определён: равные баллы у вариантов ({names})."
    winner = leaders[0]
    return winner.method_id, (
        f"Победитель: {winner.name} — {top:.1f} из 100 "
        "(полная оценка по всем критериям, все ограничения проверены)."
    )
