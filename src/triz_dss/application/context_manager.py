"""Централизованный менеджер контекста для операций TRIZ DSS.

Формирует компактное структурированное состояние вместо накопления полной
истории диалога, отбирает и сокращает карточки знаний по бюджету токенов,
резервирует токены ответа и сохраняет критические ограничения. Тяжёлые
токенизаторы не обязательны: можно передать собственный счётчик токенов,
иначе используется консервативная оценка.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any

from triz_dss.engine.task_model import TaskModel

FALLBACK_CHARS_PER_TOKEN = 2.0


class ContextOperation(str, Enum):
    FACT_EXTRACTION = "fact_extraction"
    FORMALIZATION = "formalization"
    CLASSIFICATION = "classification"
    CLARIFICATION = "clarification"
    CONTRADICTION = "contradiction"
    IKR = "ikr"
    METHOD_MATCHING = "method_matching"
    FEASIBILITY = "feasibility"
    HYPOTHESIS = "hypothesis"
    SYNTHESIS = "synthesis"


@dataclass(frozen=True)
class BudgetConfig:
    """Ориентировочные бюджеты токенов (адаптируются под модель)."""

    context_size: int = 8192
    system_tokens: int = 450
    state_tokens: int = 450
    instructions_tokens: int = 200
    rag_tokens: int = 1800
    response_tokens: int = 600
    service_reserve: int = 128

    def available_input(self) -> int:
        return max(
            0,
            self.context_size
            - self.system_tokens
            - self.service_reserve
            - self.response_tokens,
        )


@dataclass(frozen=True)
class ContextDiagnostics:
    operation: str
    estimated_input_tokens: int
    state_tokens: int
    rag_tokens: int
    dropped_cards: int
    included_cards: int
    trimmed: bool
    context_size: int
    response_reserve: int
    fits: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "operation": self.operation,
            "estimated_input_tokens": self.estimated_input_tokens,
            "state_tokens": self.state_tokens,
            "rag_tokens": self.rag_tokens,
            "dropped_cards": self.dropped_cards,
            "included_cards": self.included_cards,
            "trimmed": self.trimmed,
            "context_size": self.context_size,
            "response_reserve": self.response_reserve,
            "fits": self.fits,
        }


@dataclass(frozen=True)
class ContextPackage:
    operation: str
    system: str
    state: dict[str, Any]
    instructions: str
    knowledge: tuple[dict[str, Any], ...]
    compact_text: str
    diagnostics: ContextDiagnostics


class ContextBudgetError(RuntimeError):
    """Даже критические сведения не помещаются в бюджет контекста."""


def _default_counter(text: str) -> int:
    return max(1, math.ceil(len(str(text or "")) / FALLBACK_CHARS_PER_TOKEN))


def _sentence(value: Any, limit: int) -> str:
    text = " ".join(str(value or "").split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def compact_knowledge_card(
    card: Mapping[str, Any], *, limit: int = 240
) -> dict[str, Any]:
    """Компактное представление карточки для RAG без полного текста."""
    raw_record = card.get("record")
    record: Mapping[str, Any] = raw_record if isinstance(raw_record, Mapping) else {}
    raw_original = record.get("original")
    original: Mapping[str, Any] = (
        raw_original if isinstance(raw_original, Mapping) else {}
    )
    conditions = record.get("conditions") or original.get("conditions") or []
    contraindications = (
        record.get("contraindications")
        or original.get("limits")
        or []
    )
    if isinstance(conditions, str):
        conditions = [conditions]
    if isinstance(contraindications, str):
        contraindications = [contraindications]
    maturity = record.get("maturity")
    return {
        "id": str(card.get("id") or ""),
        "identity": "card",
        "name": _sentence(card.get("name"), 160),
        "kind": str(card.get("kind") or ""),
        "status": str(card.get("status") or ""),
        "maturity": str(maturity or ""),
        "principle": _sentence(card.get("summary") or record.get("purpose") or record.get("goal"), limit),
        "conditions": [_sentence(x, 110) for x in list(conditions)[:2]],
        "limitations": [_sentence(x, 110) for x in list(contraindications)[:2]],
        "source": _sentence(card.get("source"), 180),
        "reference_only": bool(card.get("reference_only")),
    }


def format_compact_card(card: Mapping[str, Any], *, limit: int = 240) -> str:
    """Компактный текст карточки для промпта выбора/сопоставления методов."""
    compact = compact_knowledge_card(card, limit=limit)
    kind_label = compact.get("kind") or "не указан"
    header = f"### ID: {compact['id']} | тип: {kind_label} | название: {compact['name']}"
    lines = [header]
    if compact.get("status"):
        lines.append(f"Статус: {compact['status']}")
    if compact.get("maturity"):
        lines.append(f"Зрелость: {compact['maturity']}")
    if compact.get("principle"):
        lines.append(f"Принцип/суть: {compact['principle']}")
    if compact.get("conditions"):
        lines.append("Условия: " + "; ".join(str(x) for x in compact["conditions"]))
    if compact.get("limitations"):
        lines.append("Ограничения: " + "; ".join(str(x) for x in compact["limitations"]))
    if compact.get("reference_only"):
        lines.append(
            "Внимание: reference_only — справочная запись, не готовый проверенный метод."
        )
    return "\n".join(lines)


def select_compact_cards(
    cards: Sequence[Mapping[str, Any]],
    *,
    operation: ContextOperation | str = ContextOperation.METHOD_MATCHING,
    manager: ContextManager | None = None,
    rag_budget: int | None = None,
    limit: int | None = None,
    card_limit: int = 240,
) -> tuple[list[str], ContextDiagnostics]:
    """Уложить компактные карточки в бюджет RAG (адаптивный top-k).

    Карточки рассматриваются в порядке релевантности; не поместившиеся в
    бюджет пропускаются с диагностикой числа исключённых, критические поля
    состояния не затрагиваются. Полные тексты восстанавливаются по ID.
    """
    ctx = manager or ContextManager()
    budget = ctx.budget.rag_tokens if rag_budget is None else max(0, int(rag_budget))
    op = operation.value if isinstance(operation, ContextOperation) else str(operation)
    prompts: list[str] = []
    used = 0
    dropped = 0
    for card in cards:
        if limit is not None and len(prompts) >= limit:
            dropped += 1
            continue
        text = format_compact_card(card, limit=card_limit)
        cost = ctx.estimate(text + "\n\n")
        if used + cost > budget:
            dropped += 1
            continue
        prompts.append(text)
        used += cost
    diagnostics = ContextDiagnostics(
        operation=op,
        estimated_input_tokens=used,
        state_tokens=0,
        rag_tokens=used,
        dropped_cards=dropped,
        included_cards=len(prompts),
        trimmed=dropped > 0,
        context_size=ctx.budget.context_size,
        response_reserve=ctx.budget.response_tokens + ctx.budget.service_reserve,
        fits=used <= ctx.budget.available_input(),
    )
    return prompts, diagnostics


def compact_task_state(
    *,
    task_text: str,
    model: TaskModel | None = None,
    task_card: Mapping[str, Any] | None = None,
    answers: Sequence[tuple[str, str]] = (),
    edits: Mapping[str, Any] | None = None,
    clarification_round: int = 0,
    max_task_chars: int = 1200,
) -> dict[str, Any]:
    """Собрать актуальное состояние без полной истории диалога."""
    card = task_card if isinstance(task_card, Mapping) else {}
    if model is not None:
        state = model.to_compact_dict()
        state["task_text"] = _sentence(task_text, max_task_chars)
        if answers:
            known = {
                str(key): _sentence(value, 240)
                for key, value in list(answers)[-8:]
            }
            state["answers"] = known
        if edits:
            state["user_edits"] = {
                str(key): _sentence(value, 240)
                for key, value in list(edits.items())[-8:]
            }
        return state
    goal = _sentence(card.get("goal"), 400)
    object_name = _sentence(card.get("object"), 200)
    facts: list[dict[str, Any]] = []
    if object_name:
        facts.append({"key": "object", "value": object_name, "status": "confirmed"})
    if goal:
        facts.append({"key": "goal", "value": goal, "status": "confirmed"})
    def _items(value: Any) -> list[Any]:
        return list(value) if isinstance(value, (list, tuple)) else []

    conditions = _items(card.get("conditions"))
    constraints = _items(card.get("constraints"))
    resources = _items(card.get("resources"))
    unknown_items = _items(card.get("unknowns"))
    return {
        "task_text": _sentence(task_text, max_task_chars),
        "goal": goal,
        "object": object_name,
        "facts": facts,
        "conditions": [_sentence(x, 160) for x in conditions[:12]],
        "constraints": [_sentence(x, 160) for x in constraints[:12]],
        "resources": [_sentence(x, 160) for x in resources[:12]],
        "unknowns": [_sentence(x, 160) for x in unknown_items[:12]],
        "answers": {str(key): _sentence(value, 200) for key, value in answers[-8:]},
        "user_edits": {
            str(key): _sentence(value, 200)
            for key, value in list((edits or {}).items())[-8:]
        },
        "clarification_round": int(clarification_round),
    }


def _dump(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


class ContextManager:
    """Единый планировщик контекста для детерминированного и LLM-анализа."""

    def __init__(
        self,
        budget: BudgetConfig | None = None,
        *,
        token_counter: Callable[[str], int] | None = None,
    ) -> None:
        self.budget = budget or BudgetConfig()
        self.token_counter = token_counter or _default_counter

    def estimate(self, text: str) -> int:
        return max(0, int(self.token_counter(str(text or ""))))

    def build(
        self,
        operation: ContextOperation | str,
        *,
        system: str,
        state: Mapping[str, Any],
        instructions: str = "",
        knowledge: Sequence[Mapping[str, Any]] = (),
        critical_keys: Sequence[str] = (
            "constraints", "prohibitions", "goal", "object", "medium",
            "unknowns", "clarification_round",
        ),
        rag_limit: int | None = None,
    ) -> ContextPackage:
        """Собрать пакет, обрезая сначала менее значимые карточки знаний.

        Критическое состояние (ограничения/цель/объект) не обрезается.
        Если даже критические сведения не помещаются — явная ошибка бюджета.
        """
        op = operation.value if isinstance(operation, ContextOperation) else str(operation)
        budget = self.budget
        available_input = budget.available_input()
        ignored_keys = {"history", "messages", "conversation", "full_history"}
        critical_state = {
            key: state[key]
            for key in critical_keys
            if key in state and state[key] not in (None, "", [], {})
        }
        optional_state = {
            key: value
            for key, value in state.items()
            if key not in critical_state
            and key not in ignored_keys
            and value not in (None, "", [], {})
        }
        system_tokens = self.estimate(system)
        instructions_tokens = self.estimate(instructions)
        critical_text = _dump(critical_state)
        critical_tokens = self.estimate(critical_text)
        fixed = system_tokens + instructions_tokens + critical_tokens
        if fixed > available_input:
            raise ContextBudgetError(
                "Критические сведения и инструкции не помещаются в бюджет: "
                f"нужно {fixed} токенов, доступно {available_input}. "
                "Сократите системные инструкции или увеличьте контекст модели."
            )
        rag_budget = min(budget.rag_tokens, max(0, available_input - fixed))
        if rag_limit is not None:
            rag_budget = min(rag_budget, max(0, int(rag_limit)))
        selected_cards: list[dict[str, Any]] = []
        dropped = 0
        used_rag = 0
        for raw in knowledge:
            compact = dict(raw)
            compact["identity"] = compact.get("identity") or "card"
            card_text = _dump(compact)
            card_tokens = self.estimate(card_text)
            if used_rag + card_tokens > rag_budget:
                dropped += 1
                continue
            selected_cards.append(compact)
            used_rag += card_tokens
        state_limit = available_input - system_tokens - instructions_tokens - used_rag
        state = dict(critical_state)
        for key, value in optional_state.items():
            candidate = {**state, key: value}
            if self.estimate(_dump(candidate)) <= state_limit:
                state = candidate
            else:
                # Для списков/строк пробуем сократить, не теряя критические поля.
                if isinstance(value, str):
                    if self.estimate(_dump({**state, key: _sentence(value, 180)})) <= state_limit:
                        state[key] = _sentence(value, 180)
                elif isinstance(value, list):
                    trimmed_list = [_sentence(item, 140) for item in value[:6]]
                    if self.estimate(_dump({**state, key: trimmed_list})) <= state_limit:
                        state[key] = trimmed_list
        state_text = _dump(state)
        rag_text = _dump(selected_cards)
        total_tokens = (
            system_tokens + instructions_tokens + self.estimate(state_text) + self.estimate(rag_text)
        )
        fits = total_tokens <= available_input
        diagnostics = ContextDiagnostics(
            operation=op,
            estimated_input_tokens=total_tokens,
            state_tokens=self.estimate(state_text),
            rag_tokens=self.estimate(rag_text),
            dropped_cards=dropped,
            included_cards=len(selected_cards),
            trimmed=dropped > 0 or bool(optional_state.keys() - state.keys()),
            context_size=budget.context_size,
            response_reserve=budget.response_tokens + budget.service_reserve,
            fits=fits,
        )
        compact_text = "\n\n".join(
            part for part in (
                "### Системные инструкции\n" + system.strip() if system.strip() else "",
                "### Актуальное состояние задачи (JSON)\n" + state_text,
                "### Инструкции операции\n" + instructions.strip() if instructions.strip() else "",
                "### Знания (компактно)\n" + rag_text if selected_cards else "",
            ) if part
        )
        return ContextPackage(
            operation=op,
            system=system,
            state=state,
            instructions=instructions,
            knowledge=tuple(selected_cards),
            compact_text=compact_text,
            diagnostics=diagnostics,
        )

    def build_task_text(
        self,
        *,
        original_task: str,
        task_card: Mapping[str, Any] | None = None,
        answers: Sequence[tuple[str, str]] = (),
        edits: Mapping[str, Any] | None = None,
        clarification_round: int = 0,
        max_chars: int = 6000,
    ) -> tuple[str, ContextDiagnostics]:
        """Компактный текст задачи для worker при переполнении истории."""
        state = compact_task_state(
            task_text=original_task,
            task_card=task_card,
            answers=answers,
            edits=edits,
            clarification_round=clarification_round,
        )
        state_text = _dump(state)
        full_text = original_task
        if answers:
            full_text += "\n\nУточнения пользователя:\n" + "\n".join(
                f"- {question}: {answer or 'пропущено'}" for question, answer in answers
            )
        if edits:
            full_text += "\n\nПравки пользователя:\n" + _dump(edits)
        diagnostics = ContextDiagnostics(
            operation=ContextOperation.FORMALIZATION.value,
            estimated_input_tokens=self.estimate(full_text),
            state_tokens=self.estimate(state_text),
            rag_tokens=0,
            dropped_cards=0,
            included_cards=0,
            trimmed=False,
            context_size=self.budget.context_size,
            response_reserve=self.budget.response_tokens + self.budget.service_reserve,
            fits=True,
        )
        if len(full_text) <= max_chars and len(answers) <= 8 and len(edits or {}) <= 8:
            return full_text, diagnostics
        compact = (
            "Актуальное состояние задачи (JSON; полная история не передаётся):\n"
            + state_text
            + "\nИспользуй только эти сведения; неизвестные параметры не выдумывай."
        )
        trimmed = ContextDiagnostics(
            **{**diagnostics.to_dict(), "estimated_input_tokens": self.estimate(compact),
               "state_tokens": self.estimate(state_text), "trimmed": True,
               "fits": self.estimate(compact) <= self.budget.available_input()}
        )
        return compact, trimmed
