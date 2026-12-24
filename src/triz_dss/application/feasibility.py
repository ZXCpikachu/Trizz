"""Чистая консервативная проверка жёстких ограничений решений.

Модуль не обращается к сети и не запускает модель. Он строит реестр жёстких
ограничений из исходного текста задачи, карточки задачи с приоритетом правок
пользователя, доступных ресурсов, ответов и полной карточки каталога (или
предпосылок самостоятельной идеи), проверяет ссылки аудита на реальные
свидетельства/шаги и свёртывает результат по консервативным правилам.

Автоматическая проверка не гарантирует истинность физики или соблюдение
ограничений в реальности: она лишь не позволяет выдать неподтверждённые или
противоречивые данные за применимое решение.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from difflib import SequenceMatcher
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class FeasibilityModel(BaseModel):
    """Строгая база моделей проверки ограничений."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class RequirementKind(str, Enum):
    condition = "condition"
    prohibition = "prohibition"


class RequirementOrigin(str, Enum):
    source_task = "source_task"
    task_card = "task_card"
    user_edit = "user_edit"
    user_answer = "user_answer"
    resource = "resource"
    catalog_condition = "catalog_condition"
    catalog_contraindication = "catalog_contraindication"
    model_prerequisite = "model_prerequisite"


class RequirementStatus(str, Enum):
    met = "met"
    unknown = "unknown"
    violated = "violated"


class FeasibilityStatus(str, Enum):
    applicable = "applicable"
    conditional = "conditional"
    not_applicable = "not_applicable"


FEASIBILITY_LABELS: dict[FeasibilityStatus, str] = {
    FeasibilityStatus.applicable: "Применимо",
    FeasibilityStatus.conditional: "Условно применимо",
    FeasibilityStatus.not_applicable: "Неприменимо",
}


class EvidenceSource(str, Enum):
    source_task = "source_task"
    user_edit = "user_edit"
    user_answer = "user_answer"
    resource = "resource"
    catalog_rule = "catalog_rule"
    catalog_step = "catalog_step"
    application_step = "application_step"
    application_assumption = "application_assumption"
    application_data_gap = "application_data_gap"


class AnswerPolarity(str, Enum):
    supports = "supports"
    denies = "denies"
    neutral = "neutral"


class EvidenceRecord(FeasibilityModel):
    id: str = Field(pattern=r"^EV-\d{3}$")
    source: EvidenceSource
    text: str = Field(min_length=1, max_length=4000)
    authoritative: bool = False
    polarity: AnswerPolarity = AnswerPolarity.neutral
    ref: str = Field(default="", max_length=300)


class HardRequirement(FeasibilityModel):
    id: str = Field(pattern=r"^REQ-\d{3}$")
    text: str = Field(min_length=1, max_length=2000)
    kind: RequirementKind
    origin: RequirementOrigin
    source_ref: str = Field(default="", max_length=300)


class SolutionStep(FeasibilityModel):
    id: str = Field(pattern=r"^STEP-\d{3}$")
    text: str = Field(min_length=1, max_length=2000)


class FeasibilityContext(FeasibilityModel):
    """Реестр требований/свидетельств и проверяемые шаги одного решения."""

    method_id: str = Field(min_length=1, max_length=80)
    requirements: list[HardRequirement] = Field(default_factory=list, max_length=64)
    evidence: list[EvidenceRecord] = Field(default_factory=list, max_length=128)
    steps: list[SolutionStep] = Field(default_factory=list, max_length=40)
    resources: list[str] = Field(default_factory=list, max_length=30)


class RequirementCheck(FeasibilityModel):
    requirement_id: str = Field(pattern=r"^REQ-\d{3}$")
    text: str = Field(min_length=1, max_length=2000)
    kind: RequirementKind
    origin: RequirementOrigin
    source_ref: str = Field(default="", max_length=300)
    status: RequirementStatus = RequirementStatus.unknown
    explanation: str = Field(default="", max_length=2000)
    evidence_ids: list[str] = Field(default_factory=list, max_length=20)
    step_ids: list[str] = Field(default_factory=list, max_length=20)


class StepCheck(FeasibilityModel):
    step_id: str = Field(pattern=r"^STEP-\d{3}$")
    text: str = Field(min_length=1, max_length=2000)
    status: RequirementStatus = RequirementStatus.unknown
    explanation: str = Field(default="", max_length=2000)
    requirement_ids: list[str] = Field(default_factory=list, max_length=20)
    evidence_ids: list[str] = Field(default_factory=list, max_length=20)


class FeasibilityRationale(FeasibilityModel):
    contradiction_resolved: str = Field(default="", max_length=2000)
    mechanism: str = Field(default="", max_length=2000)
    resources: list[str] = Field(default_factory=list, max_length=20)
    additional_resources: list[str] = Field(default_factory=list, max_length=20)
    new_contradiction: str = Field(default="", max_length=2000)
    physical_feasibility: str = Field(default="", max_length=2000)
    ideal_result_closeness: str = Field(default="", max_length=2000)


class FeasibilityAudit(FeasibilityModel):
    """Свёрнутый аудит одного решения, сохраняемый в результате."""

    method_id: str = Field(min_length=1, max_length=80)
    status: FeasibilityStatus = FeasibilityStatus.conditional
    main_reason: str = Field(min_length=1, max_length=2000)
    requirements: list[RequirementCheck] = Field(default_factory=list, max_length=64)
    steps: list[StepCheck] = Field(default_factory=list, max_length=40)
    rationale: FeasibilityRationale = Field(default_factory=FeasibilityRationale)
    evidence: list[EvidenceRecord] = Field(default_factory=list, max_length=128)
    resources: list[str] = Field(default_factory=list, max_length=30)
    clarifications: list[str] = Field(default_factory=list, max_length=30)
    coverage_complete: bool = False


class RequirementAuditInput(FeasibilityModel):
    requirement_id: str = Field(min_length=1, max_length=80)
    status: RequirementStatus
    explanation: str = Field(default="", max_length=2000)
    evidence_ids: list[str] = Field(default_factory=list, max_length=20)
    step_ids: list[str] = Field(default_factory=list, max_length=20)


class StepAuditInput(FeasibilityModel):
    step_id: str = Field(min_length=1, max_length=80)
    status: RequirementStatus
    explanation: str = Field(default="", max_length=2000)
    requirement_ids: list[str] = Field(default_factory=list, max_length=20)
    evidence_ids: list[str] = Field(default_factory=list, max_length=20)


class FeasibilityAuditInput(FeasibilityModel):
    requirement_checks: list[RequirementAuditInput] = Field(default_factory=list, max_length=64)
    step_checks: list[StepAuditInput] = Field(default_factory=list, max_length=40)
    rationale: FeasibilityRationale = Field(default_factory=FeasibilityRationale)


_PROHIBITION_RE = re.compile(
    r"(?<![0-9A-Za-zА-Яа-яЁё])(?:"
    r"не|ни|нельзя|без|запрещ\w*|недопустим\w*|исключ\w*|воспрещ\w*|"
    r"запрет\w*|невозможн\w*"
    r")(?![0-9A-Za-zА-Яа-яЁё])",
    re.IGNORECASE,
)
_REQUIREMENT_RE = re.compile(
    r"(?<![0-9A-Za-zА-Яа-яЁё])(?:"
    r"должн\w*|необходим\w*|нужн\w*|требу\w*|обязательн\w*|следует|"
    r"только|обеспеч\w*|разреш\w*|допустим\w*|разрешён\w*"
    r")(?![0-9A-Za-zА-Яа-яЁё])",
    re.IGNORECASE,
)
_CLAUSE_SPLIT_RE = re.compile(r"[.!?;:\n]+|,\s*")
_WORD_RE = re.compile(r"[0-9A-Za-zА-Яа-яЁё]+")

_STOPWORDS = frozenset(
    {
        "без", "быть", "все", "для", "его", "если", "есть", "или", "как", "когда",
        "который", "которая", "которое", "которые", "которых", "между", "можно",
        "над", "нужно", "она", "они", "оно", "он", "перед", "по", "под", "после",
        "при", "про", "так", "также", "только", "через", "что", "чтобы", "это",
        "этот", "эта", "эти", "этих", "мы", "вы", "я", "да", "нет", "не", "ни",
        "должен", "должна", "должно", "должны", "является", "имеет", "нужен",
    }
)
_ENDINGS = (
    "иями", "ями", "ами", "ого", "его", "ому", "ему", "ыми", "ими",
    "ать", "ять", "ить", "еть", "уть", "ыть", "ая", "яя",
    "ое", "ее", "ые", "ие", "ой", "ей", "ую", "юю", "ах", "ях", "ов", "ев",
    "ам", "ям", "ом", "ем", "ти", "ы", "и", "а", "я", "о", "е", "у", "ю", "ь",
)


def _clean(value: Any) -> str:
    return " ".join(str(value).split()) if isinstance(value, str) else ""


def _clean_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        raw: Sequence[Any] = [part.strip() for part in re.split(r"[\n;]+", value)]
    elif isinstance(value, (list, tuple)):
        raw = value
    else:
        return []
    result: list[str] = []
    for item in raw:
        text = _clean(item)
        if text and text not in result:
            result.append(text)
    return result


def _stem(token: str) -> str:
    value = token.casefold().replace("ё", "е")
    for ending in _ENDINGS:
        if len(value) - len(ending) >= 4 and value.endswith(ending):
            return value[: -len(ending)]
    return value


def _tokens(text: str) -> list[str]:
    result: list[str] = []
    for raw in _WORD_RE.findall(str(text or "")):
        token = _stem(raw)
        if len(token) >= 3 and token not in _STOPWORDS and token not in result:
            result.append(token)
    return result


def _token_matches(left: str, right: str) -> bool:
    if left == right:
        return True
    if min(len(left), len(right)) < 4:
        return False
    if left.startswith(right) or right.startswith(left):
        return True
    ratio = SequenceMatcher(None, left, right).ratio()
    if ratio >= 0.78:
        return True
    common = 0
    for left_char, right_char in zip(left, right, strict=False):
        if left_char != right_char:
            break
        common += 1
    return common >= 2 and ratio >= 0.5


def _matched_tokens(requirement_text: str, evidence_text: str) -> int:
    req_tokens = _tokens(requirement_text)
    if not req_tokens:
        return 0
    ev_tokens = _tokens(evidence_text)
    if not ev_tokens:
        return 0
    matched = sum(
        1
        for token in req_tokens
        if any(_token_matches(token, other) for other in ev_tokens)
    )
    return matched


def evidence_relevant(requirement_text: str, evidence_text: str) -> bool:
    """Общая лексическая проверка соответствия свидетельства требованию.

    Не заменяет экспертную/семантическую проверку, но не позволяет засчитать
    свидетельство о другом свойстве (например, только наружный доступ) как
    подтверждение иного необходимого условия.
    """
    req_tokens = _tokens(requirement_text)
    if not req_tokens:
        return False
    matched = _matched_tokens(requirement_text, evidence_text)
    if len(req_tokens) <= 2:
        return matched >= 1
    return matched >= max(2, (len(req_tokens) + 2) // 3)


def detect_requirement_kind(text: str, *, default: RequirementKind = RequirementKind.condition) -> RequirementKind:
    if _PROHIBITION_RE.search(text or ""):
        return RequirementKind.prohibition
    return default


def _task_clauses(task_text: str) -> list[str]:
    clauses: list[str] = []
    for part in _CLAUSE_SPLIT_RE.split(task_text or ""):
        cleaned = _clean(part)
        if len(cleaned) < 3:
            continue
        normalized = cleaned.casefold()
        if normalized in {item.casefold() for item in clauses}:
            continue
        if _PROHIBITION_RE.search(cleaned) or _REQUIREMENT_RE.search(cleaned):
            clauses.append(cleaned)
    return clauses


def _answer_polarity(answer: str) -> tuple[AnswerPolarity, bool]:
    cleaned = _clean(answer).casefold().rstrip(".!")
    if cleaned == "да":
        return AnswerPolarity.supports, True
    if cleaned == "нет":
        return AnswerPolarity.denies, True
    if not cleaned or cleaned in {"неизвестно", "пропуск", "пропуск — неизвестно"}:
        return AnswerPolarity.neutral, False
    return AnswerPolarity.supports, True


def _make_requirement(
    requirements: list[HardRequirement],
    text: str,
    *,
    kind: RequirementKind,
    origin: RequirementOrigin,
    source_ref: str,
) -> None:
    cleaned = _clean(text)
    if not cleaned:
        return
    normalized = cleaned.casefold()
    for existing in requirements:
        if existing.text.casefold() == normalized and existing.kind == kind:
            return
    if len(requirements) >= 64:
        return
    requirements.append(
        HardRequirement(
            id=f"REQ-{len(requirements) + 1:03d}",
            text=cleaned[:2000],
            kind=kind,
            origin=origin,
            source_ref=source_ref,
        )
    )


def _make_evidence(
    evidence: list[EvidenceRecord],
    text: str,
    *,
    source: EvidenceSource,
    authoritative: bool,
    polarity: AnswerPolarity = AnswerPolarity.neutral,
    ref: str = "",
) -> str:
    cleaned = _clean(text)
    if not cleaned or len(evidence) >= 128:
        return ""
    evidence.append(
        EvidenceRecord(
            id=f"EV-{len(evidence) + 1:03d}",
            source=source,
            text=cleaned[:4000],
            authoritative=authoritative,
            polarity=polarity,
            ref=ref[:300],
        )
    )
    return evidence[-1].id


def build_feasibility_context(
    *,
    method_id: str,
    selection_item: Mapping[str, Any],
    application: Mapping[str, Any],
    catalog_card: Mapping[str, Any] | None,
    task_text: str,
    task_card: Mapping[str, Any] | None = None,
    edits: Mapping[str, Any] | None = None,
    answer_pairs: Sequence[tuple[str, str]] = (),
    answers_text: str = "",
) -> FeasibilityContext:
    """Собрать реестр жёстких ограничений и свидетельств для одного решения."""
    requirements: list[HardRequirement] = []
    evidence: list[EvidenceRecord] = []
    resources: list[str] = []
    card = dict(task_card) if isinstance(task_card, Mapping) else {}
    edits_map = edits if isinstance(edits, Mapping) else {}
    edited_fields_raw = edits_map.get("values")
    edited_fields = (
        {str(key) for key in edited_fields_raw}
        if isinstance(edited_fields_raw, Mapping)
        else set()
    )
    if edited_fields_raw or edits_map.get("suppressed"):
        for field in ("conditions", "constraints", "resources", "unknowns"):
            values = _clean_list(card.get(field))
            if isinstance(edited_fields_raw, Mapping) and field in edited_fields_raw:
                raw_value = edited_fields_raw.get(field)
                if isinstance(raw_value, str):
                    values = _clean_list(raw_value)
            card[field] = values
        for key in edits_map.get("suppressed") or []:
            key_text = str(key)
            if key_text in card:
                if isinstance(card[key_text], list):
                    card[key_text] = []
                else:
                    card[key_text] = ""
            for field in ("conditions", "constraints", "resources", "unknowns"):
                card[field] = [
                    item for item in card.get(field, []) if item != key_text
                ]

    clean_task = _clean(task_text)
    if clean_task:
        _make_evidence(
            evidence,
            clean_task,
            source=EvidenceSource.source_task,
            authoritative=True,
            ref="task_text",
        )
        _make_requirement(
            requirements,
            clean_task,
            kind=RequirementKind.condition,
            origin=RequirementOrigin.source_task,
            source_ref="task_text:full",
        )
        for index, clause in enumerate(_task_clauses(clean_task), start=1):
            kind = detect_requirement_kind(clause, default=RequirementKind.condition)
            if kind is RequirementKind.prohibition or _REQUIREMENT_RE.search(clause):
                _make_requirement(
                    requirements,
                    clause,
                    kind=kind,
                    origin=RequirementOrigin.source_task,
                    source_ref=f"task_text:clause_{index}",
                )

    def add_card_list(
        field: str,
        *,
        kind_default: RequirementKind | None,
        origin_model: RequirementOrigin,
        origin_user: RequirementOrigin,
        authoritative: bool,
    ) -> None:
        values = _clean_list(card.get(field))
        is_edited = field in edited_fields
        origin = origin_user if is_edited else origin_model
        for index, value in enumerate(values, start=1):
            if kind_default is None:
                kind = detect_requirement_kind(value, default=RequirementKind.condition)
            else:
                kind = kind_default
            if field == "resources":
                resources.append(value)
                _make_evidence(
                    evidence,
                    value,
                    source=(
                        EvidenceSource.user_edit if is_edited else EvidenceSource.resource
                    ),
                    authoritative=authoritative and is_edited,
                    ref=f"task_card:{field}_{index}",
                )
            else:
                _make_requirement(
                    requirements,
                    value,
                    kind=kind,
                    origin=origin,
                    source_ref=f"task_card:{field}_{index}",
                )

    add_card_list(
        "conditions",
        kind_default=RequirementKind.condition,
        origin_model=RequirementOrigin.task_card,
        origin_user=RequirementOrigin.user_edit,
        authoritative=True,
    )
    add_card_list(
        "constraints",
        kind_default=None,
        origin_model=RequirementOrigin.task_card,
        origin_user=RequirementOrigin.user_edit,
        authoritative=True,
    )
    add_card_list(
        "resources",
        kind_default=None,
        origin_model=RequirementOrigin.resource,
        origin_user=RequirementOrigin.user_edit,
        authoritative=True,
    )

    edit_values = edited_fields_raw if isinstance(edited_fields_raw, Mapping) else {}
    for field, values in edit_values.items():
        if field in {"conditions", "constraints", "resources", "unknowns"}:
            continue
        text = _clean(values)
        if text:
            _make_evidence(
                evidence,
                f"{field}: {text}",
                source=EvidenceSource.user_edit,
                authoritative=True,
                ref=f"user_edit:{field}",
            )

    answer_pairs_list = list(answer_pairs)
    if answer_pairs_list:
        for index, (question, answer) in enumerate(answer_pairs_list, start=1):
            polarity, authoritative = _answer_polarity(answer)
            text = f"Вопрос: {_clean(question)}; ответ: {_clean(answer) or 'пропуск'}"
            _make_evidence(
                evidence,
                text,
                source=EvidenceSource.user_answer,
                authoritative=authoritative,
                polarity=polarity,
                ref=f"answer_{index}",
            )
    elif _clean(answers_text):
        _make_evidence(
            evidence,
            _clean(answers_text),
            source=EvidenceSource.user_answer,
            authoritative=True,
            ref="answers_text",
        )

    origin_value = str(selection_item.get("origin") or "")
    kind_value = str(selection_item.get("kind") or "")
    source_value = str(selection_item.get("source") or "")
    is_model_idea = (
        origin_value == "model"
        or kind_value == "idea"
        or source_value == "Идея модели"
    )
    if is_model_idea:
        for field in ("hypotheses", "limitations"):
            for index, value in enumerate(_clean_list(selection_item.get(field)), start=1):
                kind = detect_requirement_kind(
                    value, default=RequirementKind.condition
                )
                _make_requirement(
                    requirements,
                    value,
                    kind=kind,
                    origin=RequirementOrigin.model_prerequisite,
                    source_ref=f"idea:{field}_{index}",
                )
        for index, value in enumerate(_clean_list(application.get("hypotheses")), start=1):
            _make_requirement(
                requirements,
                value,
                kind=RequirementKind.condition,
                origin=RequirementOrigin.model_prerequisite,
                source_ref=f"application:hypotheses_{index}",
            )
    else:
        record = (
            catalog_card.get("record")
            if isinstance(catalog_card, Mapping) and isinstance(catalog_card.get("record"), Mapping)
            else {}
        )
        card_record = record if isinstance(record, Mapping) else {}

        def card_values(field: str) -> list[str]:
            values = _clean_list(card_record.get(field))
            if values:
                return values
            if isinstance(catalog_card, Mapping):
                return _clean_list(catalog_card.get(field))
            return []

        permission = _clean(card_record.get("permission_question"))
        if permission:
            _make_requirement(
                requirements, permission, kind=RequirementKind.condition,
                origin=RequirementOrigin.catalog_condition, source_ref="catalog:permission",
            )
        for index, value in enumerate(card_values("conditions"), start=1):
            _make_requirement(
                requirements,
                value,
                kind=RequirementKind.condition,
                origin=RequirementOrigin.catalog_condition,
                source_ref=f"catalog:conditions_{index}",
            )
        for index, value in enumerate(card_values("contraindications"), start=1):
            _make_requirement(
                requirements,
                value,
                kind=RequirementKind.prohibition,
                origin=RequirementOrigin.catalog_contraindication,
                source_ref=f"catalog:contraindications_{index}",
            )
        for field in ("conditions", "contraindications", "steps", "check"):
            for index, value in enumerate(card_values(field), start=1):
                _make_evidence(
                    evidence,
                    value,
                    source=EvidenceSource.catalog_step
                    if field in {"steps", "check"}
                    else EvidenceSource.catalog_rule,
                    authoritative=False,
                    ref=f"catalog:{field}_{index}",
                )

    for index, value in enumerate(_clean_list(application.get("confirmed")), start=1):
        _make_evidence(
            evidence,
            value,
            source=EvidenceSource.application_assumption,
            authoritative=False,
            ref=f"application:confirmed_{index}",
        )
    for index, value in enumerate(_clean_list(application.get("hypotheses")), start=1):
        _make_evidence(
            evidence,
            value,
            source=EvidenceSource.application_assumption,
            authoritative=False,
            ref=f"application:hypotheses_{index}",
        )
    for index, value in enumerate(_clean_list(application.get("data_gaps")), start=1):
        _make_evidence(
            evidence,
            value,
            source=EvidenceSource.application_data_gap,
            authoritative=False,
            ref=f"application:data_gaps_{index}",
        )

    steps: list[SolutionStep] = []
    for index, value in enumerate(_clean_list(application.get("steps")), start=1):
        if len(steps) >= 40:
            break
        steps.append(
            SolutionStep(id=f"STEP-{index:03d}", text=value[:2000])
        )
        _make_evidence(
            evidence,
            value,
            source=EvidenceSource.application_step,
            authoritative=False,
            ref=f"step:{index}",
        )
    return FeasibilityContext(
        method_id=method_id,
        requirements=requirements,
        evidence=evidence,
        steps=steps,
        resources=resources,
    )


def _extract_checks(raw: Mapping[str, Any]) -> tuple[list[Any], list[Any], Any]:
    req_raw = raw.get("requirement_checks")
    if req_raw is None:
        req_raw = raw.get("requirements")
    step_raw = raw.get("step_checks")
    if step_raw is None:
        step_raw = raw.get("steps")
    return (
        list(req_raw) if isinstance(req_raw, list) else [],
        list(step_raw) if isinstance(step_raw, list) else [],
        raw.get("rationale"),
    )


def _normalize_alias(item: Mapping[str, Any], aliases: tuple[tuple[str, tuple[str, ...]], ...]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for target, names in aliases:
        for name in names:
            if name in item:
                result[target] = item[name]
                break
    return result


def _parse_requirement_input(raw: Any) -> RequirementAuditInput | None:
    if not isinstance(raw, Mapping):
        return None
    data = _normalize_alias(
        raw,
        (
            ("requirement_id", ("requirement_id", "id")),
            ("status", ("status",)),
            ("explanation", ("explanation", "reason", "rationale")),
            ("evidence_ids", ("evidence_ids", "evidence", "evidence_refs")),
            ("step_ids", ("step_ids", "steps", "step_refs")),
        ),
    )
    try:
        return RequirementAuditInput.model_validate(data)
    except (TypeError, ValueError):
        return None


def _parse_step_input(raw: Any) -> StepAuditInput | None:
    if not isinstance(raw, Mapping):
        return None
    data = _normalize_alias(
        raw,
        (
            ("step_id", ("step_id", "id")),
            ("status", ("status",)),
            ("explanation", ("explanation", "reason", "rationale")),
            ("requirement_ids", ("requirement_ids", "requirements", "requirement_refs")),
            ("evidence_ids", ("evidence_ids", "evidence", "evidence_refs")),
        ),
    )
    try:
        return StepAuditInput.model_validate(data)
    except (TypeError, ValueError):
        return None


def _parse_rationale(raw: Any) -> FeasibilityRationale:
    if not isinstance(raw, Mapping):
        return FeasibilityRationale()
    data = _normalize_alias(
        raw,
        (
            ("contradiction_resolved", ("contradiction_resolved", "contradiction")),
            ("mechanism", ("mechanism", "physical_effect", "effect")),
            ("resources", ("resources",)),
            ("additional_resources", ("additional_resources", "extra_resources")),
            ("new_contradiction", ("new_contradiction", "new_contradictions")),
            ("physical_feasibility", ("physical_feasibility", "feasibility")),
            ("ideal_result_closeness", ("ideal_result_closeness", "ideal_result")),
        ),
    )
    for field in ("new_contradiction",):
        value = data.get(field)
        if isinstance(value, list):
            data[field] = "; ".join(_clean(item) for item in value if _clean(item))
    try:
        return FeasibilityRationale.model_validate(data)
    except (TypeError, ValueError):
        return FeasibilityRationale()


_UNCERTAIN = re.compile(
    r"\b(?:неизвест\w*|возможн\w*|может|могут|предполож\w*|если|вероят\w*|"
    r"уточни\w*|проверить|ли|отсутств\w*|нет|не|без)\b", re.IGNORECASE
)


def heat_permission(text: str) -> bool | None:
    """Только явное разрешение/запрет в сообщении пользователя, без вывода из цели."""
    allowed = False
    for clause in re.split(r"(?<=[.!?;])\s+|\n+|,\s*", text.casefold()):
        if "?" in clause or re.search(r"\b(?:если|неизвест\w*|ли|возможно|вероятно)\b", clause):
            continue
        if not re.search(r"\b(?:нагрев\w*|нагреть|подогрев\w*|греть)\b", clause):
            continue
        if re.search(r"\b(?:нельзя|запрещ\w*|недопустим\w*|без|не разреш\w*|не допуска\w*|не нагрев\w*|не греть)\b", clause):
            return False
        if re.search(r"\b(?:можно|разреш\w*|допустим\w*|допускается)\b", clause):
            allowed = True
    return True if allowed else None


def _same_condition(requirement: str, question: str) -> bool:
    """Для отрицательного ответа недостаточно одного общего существительного."""
    def terms(value: str) -> set[str]:
        return set(_tokens(value)) - {"вопрос", "ответ", "можн", "можно", "есть"}
    left, right = terms(requirement), terms(question)
    return bool(left and right) and left == right


def _confirmed_risk(text: str, evidence: EvidenceRecord) -> bool:
    """Проверяем конкретное условие только по утвердительным данным пользователя."""
    if not evidence.authoritative or evidence.polarity is AnswerPolarity.denies:
        return False
    if evidence.source is EvidenceSource.user_answer:
        if evidence.polarity is not AnswerPolarity.supports:
            return False
        question = evidence.text.partition("; ответ:")[0].removeprefix("Вопрос: ")
        return _same_condition(text, question)
    if evidence.source not in {EvidenceSource.source_task, EvidenceSource.user_edit}:
        return False
    for clause in re.split(r"(?<=[.!?;])\s+|\n+", evidence.text):
        if "?" in clause or _UNCERTAIN.search(clause):
            continue
        if _same_condition(text, clause):
            return True
    return False


def _user_prohibition(req: HardRequirement | RequirementCheck) -> bool:
    return (
        req.kind is RequirementKind.prohibition
        and req.origin in {RequirementOrigin.source_task, RequirementOrigin.user_edit}
        and not re.search(r"\b(?:неизвест\w*|если|возможн\w*|ли)\b", req.text, re.IGNORECASE)
        and _PROHIBITION_RE.search(req.text) is not None
    )


def _step_conflicts_with_prohibition(requirement_text: str, step_text: str) -> bool:
    req_tokens = _tokens(requirement_text)
    if not req_tokens:
        return False
    if _PROHIBITION_RE.search(step_text or ""):
        return False
    matched = _matched_tokens(requirement_text, step_text)
    need = max(2, (len(req_tokens) + 1) // 2) if len(req_tokens) >= 2 else 1
    return matched >= need


def _status_reason_from_checks(
    requirements: list[RequirementCheck],
    steps: list[StepCheck],
    *,
    verdict: str,
    conditions_unclear: Sequence[str],
    contraindications: Sequence[str],
    critique_text: str,
    coverage_complete: bool,
    audit_missing: bool,
) -> tuple[FeasibilityStatus, str]:
    violated_req = next(
        (check for check in requirements if check.status is RequirementStatus.violated),
        None,
    )
    violated_step = next(
        (check for check in steps if check.status is RequirementStatus.violated),
        None,
    )
    if violated_req is not None:
        if violated_req.origin is RequirementOrigin.catalog_contraindication:
            prefix = "Сработало противопоказание"
        elif violated_req.kind is RequirementKind.prohibition:
            prefix = "Нарушен запрет"
        else:
            prefix = "Нарушено обязательное условие"
        detail = violated_req.explanation or violated_req.text
        return (
            FeasibilityStatus.not_applicable,
            f"{prefix}: {violated_req.text}" + (f" — {detail}" if detail else ""),
        )
    if violated_step is not None:
        detail = violated_step.explanation or violated_step.text
        return (
            FeasibilityStatus.not_applicable,
            f"Шаг нарушает ограничение: {violated_step.text}"
            + (f" — {detail}" if detail else ""),
        )
    if verdict == "not_applicable" or contraindications:
        reason = "Критика отклонила решение как неприменимое."
        if contraindications:
            reason = f"Критика отклонила решение как неприменимое: {contraindications[0]}"
        return FeasibilityStatus.not_applicable, reason
    permission = next((r for r in requirements if r.source_ref == "catalog:permission"
                       and r.status is RequirementStatus.unknown), None)
    if permission:
        return FeasibilityStatus.conditional, f"Нужно уточнить: {permission.text}"

    if audit_missing:
        return (
            FeasibilityStatus.conditional,
            "Аудит ограничений отсутствует или невалиден: обязательные условия не подтверждены.",
        )

    unknown_req = next(
        (check for check in requirements if check.status is RequirementStatus.unknown),
        None,
    )
    unknown_step = next(
        (check for check in steps if check.status is RequirementStatus.unknown),
        None,
    )
    if unknown_req is not None:
        prefix = (
            "Не подтверждён запрет"
            if unknown_req.kind is RequirementKind.prohibition
            else "Не подтверждено обязательное условие"
        )
        return FeasibilityStatus.conditional, f"{prefix}: {unknown_req.text}"
    if unknown_step is not None:
        return FeasibilityStatus.conditional, f"Не проверен шаг: {unknown_step.text}"
    if not coverage_complete:
        return (
            FeasibilityStatus.conditional,
            "Аудит ограничений покрывает не все требования и шаги.",
        )
    if conditions_unclear:
        return (
            FeasibilityStatus.conditional,
            f"Критика требует уточнения условий: {conditions_unclear[0]}",
        )
    if verdict == "conditional":
        return (
            FeasibilityStatus.conditional,
            "Критика оценила применимость как условную (conditional).",
        )
    if verdict != "supported":
        return (
            FeasibilityStatus.conditional,
            "Вердикт критики не подтверждает применимость.",
        )
    return (
        FeasibilityStatus.applicable,
        "Все обязательные условия и запреты подтверждены, противоречий не выявлено.",
    )


def resolve_feasibility_audit(
    context: FeasibilityContext,
    raw_audit: Any,
    *,
    verdict: str,
    conditions_unclear: Sequence[str] = (),
    contraindications: Sequence[str] = (),
    critique_text: str = "",
) -> FeasibilityAudit:
    """Проверить аудит модели и консервативно свернуть итог для одного решения."""
    req_map = {item.id: item for item in context.requirements}
    ev_map = {item.id: item for item in context.evidence}
    step_map = {item.id: item for item in context.steps}
    audit_missing = not isinstance(raw_audit, Mapping)
    req_entries: list[RequirementAuditInput] = []
    step_entries: list[StepAuditInput] = []
    rationale = FeasibilityRationale()
    if isinstance(raw_audit, Mapping):
        raw_req, raw_steps, raw_rationale = _extract_checks(raw_audit)
        req_entries = [
            parsed_req
            for raw in raw_req
            if (parsed_req := _parse_requirement_input(raw)) is not None
        ]
        step_entries = [
            parsed_step
            for raw in raw_steps
            if (parsed_step := _parse_step_input(raw)) is not None
        ]
        rationale = _parse_rationale(raw_rationale)

    checks: list[RequirementCheck] = []
    provided_req_ids: set[str] = set()
    for req in context.requirements:
        base_req = RequirementCheck(
            requirement_id=req.id,
            text=req.text,
            kind=req.kind,
            origin=req.origin,
            source_ref=req.source_ref,
        )
        if req.source_ref == "catalog:permission":
            matches = []
            for ev in context.evidence:
                if not ev.authoritative:
                    continue
                if ev.source is EvidenceSource.user_answer:
                    question = ev.text.partition("; ответ:")[0].removeprefix("Вопрос: ")
                    if _same_condition(req.text, question):
                        matches.append((ev, ev.polarity is AnswerPolarity.supports))
                elif ev.source in {EvidenceSource.source_task, EvidenceSource.user_edit}:
                    permission = heat_permission(ev.text) if "нагрев" in req.text.casefold() else None
                    if permission is not None:
                        matches.append((ev, permission))
            permitted = all(value for _, value in matches)
            if matches:
                provided_req_ids.add(req.id)
            checks.append(base_req.model_copy(update={
                "status": (RequirementStatus.unknown if not matches else
                           RequirementStatus.met if permitted else RequirementStatus.violated),
                "explanation": ("Требуется ответ пользователя." if not matches else
                                "Разрешено пользователем." if permitted else "Пользователь запретил действие."),
                "evidence_ids": [ev.id for ev, _ in matches],
            }))
            continue
        denied_evidence = [
            ev
            for ev in context.evidence
            if ev.authoritative
            and ev.polarity is AnswerPolarity.denies
            and _same_condition(req.text, ev.text.partition("; ответ:")[0].removeprefix("Вопрос: "))
            and req.source_ref != "task_text:full"
        ]
        if req.kind is RequirementKind.condition and denied_evidence:
            checks.append(
                base_req.model_copy(
                    update={
                        "status": RequirementStatus.violated,
                        "explanation": "Ответ пользователя «Нет» опровергает условие.",
                        "evidence_ids": [ev.id for ev in denied_evidence],
                        "step_ids": [],
                    }
                )
            )
            continue
        matching_req = [item for item in req_entries if item.requirement_id == req.id]
        if len(matching_req) != 1 or req.id not in req_map:
            if len(matching_req) > 1:
                base_req = base_req.model_copy(
                    update={
                        "explanation": "Повторяющийся ID требования в аудите не засчитан.",
                        "status": RequirementStatus.unknown,
                    }
                )
            checks.append(base_req)
            continue
        req_entry = matching_req[0]
        provided_req_ids.add(req.id)
        valid_ev = [
            ev_map[evidence_id]
            for evidence_id in req_entry.evidence_ids
            if evidence_id in ev_map
        ]
        valid_step_ids = [
            step_id for step_id in req_entry.step_ids if step_id in step_map
        ]
        explanation = _clean(req_entry.explanation)
        req_status = req_entry.status
        if req_status is RequirementStatus.met:
            if not explanation:
                req_status = RequirementStatus.unknown
            elif req.origin is RequirementOrigin.catalog_contraindication:
                # Отрицание снимает только тот риск, о котором прямо спрашивали.
                denied = any(
                    ev.authoritative
                    and ev.source is EvidenceSource.user_answer
                    and ev.polarity is AnswerPolarity.denies
                    and ev.text.partition("; ответ:")[0].removeprefix("Вопрос: ").casefold().strip(" .?!")
                    == req.text.casefold().strip(" .?!")
                    for ev in valid_ev
                )
                if not denied or any(_confirmed_risk(req.text, ev) for ev in context.evidence):
                    req_status = RequirementStatus.unknown
                    explanation = "Нет однозначного подтверждения отсутствия этого фактора."
            else:
                authoritative_support = any(
                    ev.authoritative
                    and ev.polarity is not AnswerPolarity.denies
                    and evidence_relevant(req.text, ev.text)
                    for ev in valid_ev
                )
                denied_support = any(
                    ev.authoritative
                    and ev.polarity is AnswerPolarity.denies
                    and evidence_relevant(req.text, ev.text)
                    for ev in valid_ev
                )
                if req.kind is RequirementKind.prohibition:
                    supported = authoritative_support or bool(valid_step_ids)
                else:
                    supported = authoritative_support
                if denied_support or not supported:
                    req_status = RequirementStatus.unknown
                    if not explanation:
                        explanation = "Свидетельство не подтверждает требование."
        elif req_status is RequirementStatus.violated:
            # Каталог описывает риск, а не наблюдение. Отдельно проверим
            # фактические конфликты с действиями после разбора всех шагов.
            confirmed = (
                req.origin is RequirementOrigin.catalog_contraindication
                and any(_confirmed_risk(req.text, ev) for ev in valid_ev)
            )
            confirmed_prohibition = (
                req.kind is RequirementKind.prohibition
                and req.origin is not RequirementOrigin.catalog_contraindication
                and bool(explanation)
                and bool(valid_step_ids)
            )
            if not (confirmed or confirmed_prohibition):
                req_status = RequirementStatus.unknown
                explanation = "Нарушение не подтверждено исходными данными или ответами."
        checks.append(
            base_req.model_copy(
                update={
                    "status": req_status,
                    "explanation": explanation,
                    "evidence_ids": [ev.id for ev in valid_ev],
                    "step_ids": valid_step_ids,
                }
            )
        )

    step_checks: list[StepCheck] = []
    provided_step_ids: set[str] = set()
    for step in context.steps:
        base_step = StepCheck(step_id=step.id, text=step.text)
        matching_steps = [item for item in step_entries if item.step_id == step.id]
        if len(matching_steps) != 1:
            if len(matching_steps) > 1:
                base_step = base_step.model_copy(
                    update={
                        "explanation": "Повторяющийся ID шага в аудите не засчитан.",
                        "status": RequirementStatus.unknown,
                    }
                )
            step_checks.append(base_step)
            continue
        step_entry = matching_steps[0]
        provided_step_ids.add(step.id)
        step_ev = [
            ev_map[evidence_id]
            for evidence_id in step_entry.evidence_ids
            if evidence_id in ev_map
        ]
        valid_req_ids = [
            req_id for req_id in step_entry.requirement_ids if req_id in req_map
        ]
        step_explanation = _clean(step_entry.explanation)
        step_status = step_entry.status
        if step_status in {
            RequirementStatus.met,
            RequirementStatus.violated,
        } and (not step_explanation or (not step_ev and not valid_req_ids)):
            step_status = RequirementStatus.unknown
        step_checks.append(
            base_step.model_copy(
                update={
                    "status": step_status,
                    "explanation": step_explanation,
                    "requirement_ids": valid_req_ids,
                    "evidence_ids": [ev.id for ev in step_ev],
                }
            )
        )

    # Универсальная проверка: запрет, совпадающий с действием шага, имеет приоритет.
    for index, check in enumerate(checks):
        if not _user_prohibition(check):
            continue
        if check.source_ref == "task_text:full" and any(
            r.source_ref.startswith("task_text:clause_") for r in checks
        ):
            continue
        for step_index, step_check in enumerate(step_checks):
            if not _step_conflicts_with_prohibition(check.text, step_check.text):
                continue
            if check.status is not RequirementStatus.violated:
                checks[index] = check.model_copy(
                    update={
                        "status": RequirementStatus.violated,
                        "explanation": (
                            f"Шаг «{step_check.text}» противоречит запрету; "
                            "требуется исключить или изменить действие."
                        ),
                    }
                )
            if step_check.status is not RequirementStatus.violated:
                linked = list(step_check.requirement_ids)
                if check.requirement_id not in linked:
                    linked.append(check.requirement_id)
                step_checks[step_index] = step_check.model_copy(
                    update={
                        "status": RequirementStatus.violated,
                        "explanation": (
                            f"Действие шага противоречит запрету: {check.text}"
                        ),
                        "requirement_ids": linked[:20],
                    }
                )

    expected_req_ids = {req.id for req in context.requirements}
    expected_step_ids = {step.id for step in context.steps}
    coverage_complete = (
        not audit_missing
        and expected_req_ids <= provided_req_ids
        and expected_step_ids <= provided_step_ids
    )
    audit_status, main_reason = _status_reason_from_checks(
        checks,
        step_checks,
        verdict=verdict,
        conditions_unclear=[_clean(item) for item in conditions_unclear if _clean(item)],
        contraindications=[_clean(item) for item in contraindications if _clean(item)],
        critique_text=_clean(critique_text),
        coverage_complete=coverage_complete,
        audit_missing=audit_missing,
    )
    clarifications: list[str] = []
    for check in checks:
        if check.status is RequirementStatus.unknown:
            clarifications.append(f"Уточнить: {check.text}")
        elif check.status is RequirementStatus.violated:
            clarifications.append(f"Устранить нарушение: {check.text}")
    for step_check in step_checks:
        if step_check.status is RequirementStatus.unknown:
            clarifications.append(f"Проверить шаг: {step_check.text}")
    return FeasibilityAudit(
        method_id=context.method_id,
        status=audit_status,
        main_reason=main_reason[:2000],
        requirements=checks,
        steps=step_checks,
        rationale=rationale,
        evidence=list(context.evidence),
        resources=list(context.resources),
        clarifications=clarifications[:30],
        coverage_complete=coverage_complete,
    )


def conservative_aggregate(
    audit: FeasibilityAudit | None,
    *,
    verdict: str,
    manual_constraint: str = "unchecked",
) -> tuple[FeasibilityStatus, str]:
    """Консервативная свёртка с учётом ручного нарушения.

    Ручная отметка «соблюдены» не снимает конкретные unknown/violated; ручное
    нарушение всегда делает решение неприменимым.
    """
    if manual_constraint == "violated":
        return (
            FeasibilityStatus.not_applicable,
            "Вручную отмечено нарушение обязательных ограничений.",
        )
    if verdict == "not_applicable":
        return (
            FeasibilityStatus.not_applicable,
            (audit.main_reason if audit is not None else "Отрицательный вердикт критики."),
        )
    if audit is None:
        return (
            FeasibilityStatus.conditional,
            "Аудит ограничений отсутствует: обязательные условия не подтверждены.",
        )
    if audit.status is FeasibilityStatus.not_applicable:
        return audit.status, audit.main_reason
    if audit.status is FeasibilityStatus.conditional:
        return audit.status, audit.main_reason
    if verdict == "conditional":
        return (
            FeasibilityStatus.conditional,
            "Критика оценила применимость как условную (conditional).",
        )
    if verdict != "supported":
        return (
            FeasibilityStatus.conditional,
            "Вердикт критики не подтверждает применимость.",
        )
    return FeasibilityStatus.applicable, audit.main_reason
