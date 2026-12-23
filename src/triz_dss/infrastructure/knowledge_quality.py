"""Уровни зрелости знаний и сводка по качеству без выдуманной экспертизы."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from enum import Enum
from typing import Any


class Maturity(str, Enum):
    REFERENCE_ONLY = "reference_only"
    STRUCTURED = "structured"
    RULE_READY = "rule_ready"
    EXPERT_VERIFIED = "expert_verified"


MATURITY_LABELS: dict[str, str] = {
    "reference_only": "Справочная информация",
    "structured": "Структурированное инженерное знание",
    "rule_ready": "Допускает программную проверку условий",
    "expert_verified": "Прошло подтверждённую экспертную проверку",
}
MATURITY_ORDER: tuple[str, ...] = tuple(item.value for item in Maturity)


def _record(card: Mapping[str, Any]) -> Mapping[str, Any]:
    raw = card.get("record")
    return raw if isinstance(raw, Mapping) else {}


def _clean_list(value: Any) -> list[str]:
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item or "").strip()]
    text = str(value or "").strip()
    return [text] if text else []


def card_maturity(card: Mapping[str, Any]) -> str:
    """Определить уровень зрелости по фактическим полям и явным меткам.

    Уровень ``expert_verified`` выставляется только при явной отметке
    экспертной проверки (её нет у автоматически импортированных карточек).
    ``rule_ready`` требует программно проверяемых условий, а не просто
    заполненного текста. ``structured`` означает структурированные сведения
    (функции/условия/источники), но не готовое экспертное решение.
    """
    record = _record(card)
    explicit = str(record.get("maturity") or "").strip()
    if explicit == Maturity.EXPERT_VERIFIED.value:
        return Maturity.EXPERT_VERIFIED.value
    if (
        record.get("expert_verified") is True
        or str(record.get("expert_review_status") or "") == "expert_verified"
    ):
        return Maturity.EXPERT_VERIFIED.value
    kind = str(card.get("kind") or "")
    if kind == "rule":
        return Maturity.RULE_READY.value
    if record.get("rule_ready") is True and _clean_list(record.get("rule_conditions")):
        return Maturity.RULE_READY.value
    if explicit in MATURITY_ORDER and explicit != Maturity.EXPERT_VERIFIED.value:
        return explicit
    if card.get("reference_only") is True:
        return Maturity.REFERENCE_ONLY.value
    summary = str(
        card.get("summary")
        or record.get("summary")
        or record.get("purpose")
        or record.get("goal")
        or ""
    ).strip()
    sources = _clean_list(record.get("sources"))
    if kind == "principle":
        return Maturity.STRUCTURED.value if summary and (sources or card.get("source")) else Maturity.REFERENCE_ONLY.value
    if kind == "effect":
        functions = _clean_list(record.get("functions") or card.get("functions"))
        raw_original = record.get("original")
        original: Mapping[str, Any] = raw_original if isinstance(raw_original, Mapping) else {}
        has_original = bool(str(original.get("description") or "").strip())
        if summary and sources and (functions or has_original):
            return Maturity.STRUCTURED.value
        return Maturity.REFERENCE_ONLY.value
    if kind in {"method", "mechanism"}:
        conditions = _clean_list(record.get("conditions"))
        contraindications = _clean_list(record.get("contraindications"))
        steps = _clean_list(record.get("steps"))
        check = _clean_list(record.get("check"))
        if summary and sources and conditions and contraindications and steps and check:
            return Maturity.STRUCTURED.value
        return Maturity.REFERENCE_ONLY.value
    return Maturity.STRUCTURED.value if summary and card.get("source") else Maturity.REFERENCE_ONLY.value


def missing_for_maturity(card: Mapping[str, Any], target: str = "rule_ready") -> list[str]:
    """Какие сведения отсутствуют для следующего уровня (без догадок)."""
    record = _record(card)
    missing: list[str] = []
    if target not in MATURITY_ORDER:
        raise ValueError(f"Неизвестный уровень зрелости: {target}")
    target_index = MATURITY_ORDER.index(target)
    if target_index >= MATURITY_ORDER.index(Maturity.STRUCTURED.value):
        for key, label in (("summary", "описание"), ("sources", "источники")):
            value = card.get("summary") if key == "summary" else record.get("sources")
            if not value:
                missing.append(label)
        if (
            str(card.get("kind")) in {"effect", "method", "mechanism"}
            and not _clean_list(record.get("functions") or card.get("functions"))
        ):
            missing.append("инженерные функции")
    if (
        target_index >= MATURITY_ORDER.index(Maturity.RULE_READY.value)
        and str(card.get("kind")) != "rule"
        and not (
            record.get("rule_ready") is True
            and _clean_list(record.get("rule_conditions"))
        )
    ):
        missing.append("программно проверяемые условия (rule_conditions)")
    if (
        target_index >= MATURITY_ORDER.index(Maturity.EXPERT_VERIFIED.value)
        and card_maturity(card) != Maturity.EXPERT_VERIFIED.value
    ):
        missing.append("подтверждённая экспертная проверка")
    return missing


def maturity_summary(cards: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    counts: Counter[str] = Counter()
    by_kind: dict[str, Counter[str]] = {}
    for card in cards:
        level = card_maturity(card)
        counts[level] += 1
        kind = str(card.get("kind") or "unknown")
        by_kind.setdefault(kind, Counter())[level] += 1
    return {
        "levels": {level: counts.get(level, 0) for level in MATURITY_ORDER},
        "labels": dict(MATURITY_LABELS),
        "by_kind": {
            kind: {level: counter.get(level, 0) for level in MATURITY_ORDER}
            for kind, counter in sorted(by_kind.items())
        },
        "total": sum(counts.values()),
    }


def catalog_statistics(cards: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Сводка состава каталога для панели управления знаниями."""
    card_list = list(cards)
    maturity = maturity_summary(card_list)
    kinds: Counter[str] = Counter()
    reference_effects = 0
    structured_effects = 0
    for card in card_list:
        kind = str(card.get("kind") or "unknown")
        kinds[kind] += 1
        if kind == "effect":
            level = card_maturity(card)
            if level == Maturity.REFERENCE_ONLY.value:
                reference_effects += 1
            else:
                structured_effects += 1
    return {
        "total": len(card_list),
        "kinds": dict(sorted(kinds.items())),
        "maturity": maturity["levels"],
        "reference_effects": reference_effects,
        "structured_effects": structured_effects,
        "methods_and_mechanisms": kinds.get("method", 0) + kinds.get("mechanism", 0),
    }
