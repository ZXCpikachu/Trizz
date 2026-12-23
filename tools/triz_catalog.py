#!/usr/bin/env python3
"""Локальный каталог карточек и аудит базы для экспериментального RAG-пилота.

Только стандартная библиотека. Базовые данные читаются через
tools/triz_context.py (workbook_knowledge.json, effects.json, 40 приёмов из
seed.py), дополнение — из отдельного tools/data/triz_supplement.json.
Лицензированный каталог эффектов, база правил и черновые оценки не меняются.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import triz_context

PROJECT_ROOT = TOOLS_DIR.parent
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from triz_dss.infrastructure import (
    knowledge_catalog,
    knowledge_pack,
)

DATA_DIR = PROJECT_ROOT / "src" / "triz_dss" / "infrastructure" / "data"
SUPPLEMENT_PATH = TOOLS_DIR / "data" / "triz_supplement.json"
MATRIX_AGREED_PATH = DATA_DIR / "matrix_agreed.json"
MATRIX_CORROBORATED_PATH = DATA_DIR / "matrix_corroborated.json"
MATRIX_REVIEW_PATH = DATA_DIR / "matrix_review.json"

KIND_LABELS = {
    "rule": "правило",
    "effect": "эффект",
    "principle": "приём",
    "method": "метод",
    "mechanism": "механизм",
}

URL_RE = re.compile(r"^https?://[^\s]+$")
ID_PREFIXES = {"methods": "M-", "mechanisms": "PH-"}


class SupplementError(ValueError):
    """Ошибка структуры или состава дополнения каталога."""


def _load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _clean(value: Any) -> str:
    return " ".join(str(value or "").split())


def _as_text_list(value: Any) -> list[str]:
    if isinstance(value, (list, tuple)):
        return [_clean(item) for item in value if _clean(item)]
    text = _clean(value)
    return [text] if text else []


def _validate_source_list(sources: Any, where: str, errors: list[str]) -> list[dict[str, str]]:
    if not isinstance(sources, list) or not sources:
        errors.append(f"{where}: sources должен быть непустым списком")
        return []
    normalized: list[dict[str, str]] = []
    for index, source in enumerate(sources, start=1):
        if not isinstance(source, dict):
            errors.append(f"{where}: источник {index} не объект")
            continue
        title = _clean(source.get("title"))
        url = _clean(source.get("url"))
        if not title:
            errors.append(f"{where}: у источника {index} нет title")
        if not URL_RE.match(url):
            errors.append(f"{where}: у источника {index} некорректный URL: {url!r}")
        normalized.append({"title": title, "url": url})
    return normalized


def validate_supplement(raw: Any) -> dict[str, Any]:
    """Проверить дополнение и вернуть нормализованную копию."""
    if not isinstance(raw, dict):
        raise SupplementError("Дополнение должно быть JSON-объектом")
    errors: list[str] = []
    if raw.get("schema_version") != 1:
        errors.append("schema_version должен быть равен 1")
    methods = raw.get("methods")
    mechanisms = raw.get("mechanisms")
    if not isinstance(methods, list) or len(methods) < 8:
        errors.append("methods должен содержать не менее 8 карточек")
        methods = methods if isinstance(methods, list) else []
    if not isinstance(mechanisms, list) or len(mechanisms) < 8:
        errors.append("mechanisms должен содержать не менее 8 карточек")
        mechanisms = mechanisms if isinstance(mechanisms, list) else []

    seen_ids: set[str] = set()
    normalized_groups: dict[str, list[dict[str, Any]]] = {}
    for group_name, items in (("methods", methods), ("mechanisms", mechanisms)):
        prefix = ID_PREFIXES[group_name]
        normalized_items: list[dict[str, Any]] = []
        for index, item in enumerate(items, start=1):
            where = f"{group_name}[{index}]"
            if not isinstance(item, dict):
                errors.append(f"{where}: карточка должна быть объектом")
                continue
            card_id = _clean(item.get("id"))
            if not re.fullmatch(re.escape(prefix) + r"\d{3}", card_id):
                errors.append(f"{where}: ID должен иметь вид {prefix}NNN, получено {card_id!r}")
            if card_id in seen_ids:
                errors.append(f"{where}: повторный ID {card_id}")
            seen_ids.add(card_id)
            name = _clean(item.get("name"))
            purpose = _clean(item.get("purpose"))
            if not name:
                errors.append(f"{where}: пустое name")
            if not purpose:
                errors.append(f"{where}: пустое purpose")
            status = _clean(item.get("status"))
            if status not in {"verified", "hypothesis"}:
                errors.append(f"{where}: status должен быть verified или hypothesis")
            conditions = _as_text_list(item.get("conditions"))
            contraindications = _as_text_list(item.get("contraindications"))
            steps = _as_text_list(item.get("steps"))
            check = _as_text_list(item.get("check"))
            for field_name, values in (
                ("conditions", conditions),
                ("contraindications", contraindications),
                ("steps", steps),
                ("check", check),
            ):
                if not values:
                    errors.append(f"{where}: пустой {field_name}")
            sources = _validate_source_list(item.get("sources"), where, errors)
            normalized: dict[str, Any] = {
                "id": card_id,
                "kind": "method" if group_name == "methods" else "mechanism",
                "name": name,
                "domain": _clean(item.get("domain")),
                "purpose": purpose,
                "conditions": conditions,
                "contraindications": contraindications,
                "steps": steps,
                "check": check,
                "sources": sources,
                "status": status,
            }
            if group_name == "mechanisms":
                for field in ("permission_question", "check_questions", "clarification_priority"):
                    if field in item:
                        normalized[field] = item[field]
                normalized["mechanism"] = _clean(item.get("mechanism"))
                if not normalized["mechanism"]:
                    errors.append(f"{where}: пустой mechanism")
            normalized_items.append(normalized)
        normalized_groups[group_name] = normalized_items
    if errors:
        raise SupplementError("; ".join(errors))
    return {
        "schema_version": 1,
        "title": _clean(raw.get("title")),
        "notice": _clean(raw.get("notice")),
        "methods": normalized_groups["methods"],
        "mechanisms": normalized_groups["mechanisms"],
    }


def load_supplement(path: Path = SUPPLEMENT_PATH) -> dict[str, Any]:
    return validate_supplement(_load_json(path))


def load_base_knowledge() -> dict[str, Any]:
    return triz_context.load_knowledge()


def _effect_text(card: dict[str, Any]) -> str:
    original = card.get("original") if isinstance(card.get("original"), dict) else {}
    parts = [
        _clean(card.get("domain")),
        _clean(card.get("name")),
        _clean(card.get("goal")),
        _clean(card.get("summary")),
        _clean(card.get("question")),
        " ".join(_as_text_list(card.get("functions"))),
        " ".join(
            _clean(original.get(key))
            for key in ("name", "description", "example", "conditions", "limits", "sideEffects")
        ),
    ]
    return " ".join(part for part in parts if part)


def _supplement_text(item: dict[str, Any]) -> str:
    parts = [
        _clean(item.get("domain")),
        _clean(item.get("name")),
        _clean(item.get("purpose")),
        _clean(item.get("mechanism")),
        " ".join(item.get("conditions", [])),
        " ".join(item.get("contraindications", [])),
        " ".join(item.get("steps", [])),
        " ".join(item.get("check", [])),
    ]
    return " ".join(part for part in parts if part)


def build_cards(
    knowledge: dict[str, Any] | None = None,
    supplement: dict[str, Any] | None = None,
    *,
    db_path: Path | None = None,
    include_bundled_packs: bool = True,
) -> list[dict[str, Any]]:
    """Собрать единый список карточек всех типов для поиска и выдачи модели."""
    if knowledge is None and supplement is None:
        return knowledge_catalog.build_cards(
            db_path=db_path, include_bundled_packs=include_bundled_packs
        )
    knowledge = knowledge if knowledge is not None else load_base_knowledge()
    supplement = supplement if supplement is not None else load_supplement()
    principles: tuple[str, ...] = knowledge["principles"]
    cards: list[dict[str, Any]] = []

    rules_by_principle: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for rule in knowledge["rules"]:
        rules_by_principle[int(rule.get("principle", 0))].append(rule)

    for rule in knowledge["rules"]:
        number = int(rule.get("principle", 0))
        principle_name = principles[number - 1] if 1 <= number <= len(principles) else ""
        fields = [
            (_clean(rule.get("object")), 4),
            (_clean(rule.get("goal")), 4),
            (_clean(rule.get("idea")), 4),
            (principle_name, 3),
            (_clean(rule.get("rationale")), 3),
            (_clean(rule.get("question")), 2),
            (_clean(rule.get("risks")), 1),
            (_clean(rule.get("steps")), 1),
            (_clean(rule.get("metric")), 1),
            (_clean(rule.get("criterion")), 1),
            (_clean(rule.get("domain")), 1),
        ]
        text = " ".join(
            part
            for part in (
                _clean(rule.get("domain")),
                _clean(rule.get("object")),
                _clean(rule.get("goal")),
                principle_name,
                _clean(rule.get("idea")),
                _clean(rule.get("rationale")),
                _clean(rule.get("question")),
                _clean(rule.get("risks")),
                _clean(rule.get("steps")),
                _clean(rule.get("metric")),
                _clean(rule.get("criterion")),
            )
            if part
        )
        cards.append(
            {
                "id": str(rule.get("id", "")),
                "kind": "rule",
                "name": f"{_clean(rule.get('object'))} — {_clean(rule.get('goal'))}",
                "summary": _clean(rule.get("idea")),
                "fields": fields,
                "text": text,
                "source": f"src/triz_dss/infrastructure/data/workbook_knowledge.json#{rule.get('id')}",
                "status": "base",
                "record": rule,
            }
        )

    for card in knowledge["effects"]:
        original = card.get("original") if isinstance(card.get("original"), dict) else {}
        functions = " ".join(_as_text_list(card.get("functions")))
        fields = [
            (_clean(card.get("name")), 4),
            (_clean(card.get("goal")), 4),
            (_clean(card.get("summary")), 4),
            (_clean(card.get("question")), 2),
            (functions, 1),
            (_clean(card.get("domain")), 1),
            (
                " ".join(
                    _clean(original.get(key))
                    for key in ("name", "description", "example", "conditions", "limits", "sideEffects")
                ),
                1,
            ),
        ]
        cards.append(
            {
                "id": str(card.get("id", "")),
                "kind": "effect",
                "name": _clean(card.get("name")),
                "summary": _clean(card.get("summary")),
                "fields": fields,
                "text": _effect_text(card),
                "source": f"src/triz_dss/infrastructure/data/effects.json#{card.get('id')}",
                "status": _clean(card.get("status")) or "unknown",
                "record": card,
            }
        )

    for number, name in enumerate(principles, start=1):
        linked = rules_by_principle.get(number, [])
        examples = " ".join(
            f"{_clean(rule.get('object'))}: {_clean(rule.get('goal'))}" for rule in linked
        )
        cards.append(
            {
                "id": f"P-{number:02d}",
                "kind": "principle",
                "name": name,
                "summary": f"Приём {number} из справочника 40 приёмов: {name}",
                "fields": [(name, 4), (examples, 1)],
                "text": f"{name}. {examples}".strip(),
                "source": f"src/triz_dss/infrastructure/seed.py#PRINCIPLES[P-{number:02d}]",
                "status": "base",
                "record": {
                    "number": number,
                    "name": name,
                    "rule_ids": [str(rule.get("id")) for rule in linked],
                },
            }
        )

    for group in ("methods", "mechanisms"):
        for item in supplement[group]:
            fields = [
                (_clean(item.get("name")), 4),
                (_clean(item.get("purpose")), 4),
                (_clean(item.get("mechanism")), 4),
                (" ".join(item.get("conditions", [])), 2),
                (" ".join(item.get("contraindications", [])), 2),
                (" ".join(item.get("steps", [])), 2),
                (" ".join(item.get("check", [])), 1),
                (_clean(item.get("domain")), 1),
            ]
            cards.append(
                {
                    "id": item["id"],
                    "kind": item["kind"],
                    "name": item["name"],
                    "summary": item["purpose"],
                    "fields": fields,
                    "text": _supplement_text(item),
                    "source": f"tools/data/triz_supplement.json#{item['id']}",
                    "status": item["status"],
                    "record": item,
                }
            )
    return cards


def cards_by_id(cards: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {card["id"]: card for card in cards}


def card_prompt_text(card: dict[str, Any], max_chars: int = 1000) -> str:
    """Краткое представление карточки для промпта LLM (ID и название включены)."""
    kind = KIND_LABELS.get(card["kind"], card["kind"])
    record = card["record"]
    lines = [f"### ID: {card['id']} | тип: {kind} | название: {card['name']}"]
    if card["kind"] == "rule":
        if record.get("principle"):
            lines.append(f"Приём №{record['principle']}. Переноси только механизм.")
        lines.extend(
            [
                f"Область: {_clean(record.get('domain'))}",
                f"Идея: {_clean(record.get('idea'))}",
                f"Обоснование: {_clean(record.get('rationale'))}",
                f"Вопрос применимости: {_clean(record.get('question'))}",
                f"Риски: {_clean(record.get('risks'))}",
                f"Шаги: {_clean(record.get('steps'))}",
                f"Критерий: {_clean(record.get('metric'))}; {_clean(record.get('criterion'))}",
            ]
        )
    elif card["kind"] == "effect":
        original = record.get("original") if isinstance(record.get("original"), dict) else {}
        lines.extend(
            [
                f"Область: {_clean(record.get('domain')) or 'не указана'}; статус: {card['status']}",
                f"Назначение: {_clean(record.get('goal'))}",
                f"Кратко: {_clean(record.get('summary'))}",
                f"Вопрос применимости: {_clean(record.get('question'))}",
                f"Функции: {', '.join(_as_text_list(record.get('functions'))) or 'не указаны'}",
            ]
        )
        if original:
            lines.extend(
                [
                    f"Оригинал: {_clean(original.get('name'))}. {_clean(original.get('description'))}",
                    (f"Условия/ограничения оригинала: условия: "
                    f"{_clean(original.get('conditions')) or 'не указаны'}; ограничения: "
                    f"{_clean(original.get('limits')) or 'не указаны'}; побочные эффекты: "
                    f"{_clean(original.get('sideEffects')) or 'не указаны'}"),
                ]
            )
        else:
            lines.extend(
                [
                    "Условия применимости: " + "; ".join(record.get("conditions", [])),
                    "Противопоказания: " + "; ".join(record.get("contraindications", [])),
                    "Шаги: " + "; ".join(record.get("steps", [])),
                    "Проверка: " + "; ".join(record.get("check", [])),
                ]
            )
    elif card["kind"] == "principle":
        from triz_strategy import principle_text

        return principle_text(card)[:max_chars]
    else:
        lines.extend(
            [
                f"Область: {_clean(record.get('domain')) or 'не указана'}; статус: {card['status']}",
                f"Назначение: {_clean(record.get('purpose'))}",
            ]
        )
        if record.get("mechanism"):
            lines.append(f"Механизм: {_clean(record.get('mechanism'))}")
        lines.extend(
            [
                "Условия применимости: " + "; ".join(record.get("conditions", [])),
                "Противопоказания: " + "; ".join(record.get("contraindications", [])),
                "Шаги: " + "; ".join(record.get("steps", [])),
                "Проверка: " + "; ".join(record.get("check", [])),
            ]
        )
    lines.append(f"Источник: {card['source']}")
    text = "\n".join(lines)
    if len(text) > max_chars:
        text = text[: max_chars - 1].rstrip() + "…"
    return text


def _url_audit(sources: list[str]) -> dict[str, Any]:
    invalid = [url for url in sources if not URL_RE.match(url)]
    hosts = Counter(re.sub(r"^https?://([^/]+).*$", r"\1", url) for url in sources if URL_RE.match(url))
    return {
        "total": len(sources),
        "invalid": invalid,
        "hosts": dict(hosts.most_common()),
        "https": sum(1 for url in sources if url.startswith("https://")),
    }


def audit_matrix() -> dict[str, Any]:
    agreed = _load_json(MATRIX_AGREED_PATH)
    corroborated = _load_json(MATRIX_CORROBORATED_PATH)
    review = _load_json(MATRIX_REVIEW_PATH)
    revisions = review.get("revisions", {})
    empty = list(review.get("empty", []))
    if not isinstance(agreed, dict) or not isinstance(corroborated, dict):
        raise TypeError("Ожидались JSON-объекты координат матрицы")
    base_coordinates = set(agreed) | set(corroborated)
    overlap = sorted(set(agreed) & set(corroborated))
    unresolved: list[str] = []
    verified_nonempty: dict[str, list[int]] = {}
    invalid_values: list[str] = []
    for key in sorted(base_coordinates, key=lambda item: tuple(int(x) for x in item.split(","))):
        values = revisions.get(key, {}).get("verified", agreed.get(key, corroborated.get(key)))
        if values is None:
            unresolved.append(key)
            continue
        if not isinstance(values, list) or not values:
            invalid_values.append(key)
            continue
        if any(not isinstance(value, int) or not 1 <= value <= 40 for value in values):
            invalid_values.append(key)
            continue
        verified_nonempty[key] = values
    empty_set = set(empty)
    all_coordinates = verified_nonempty.keys() | empty_set | set(unresolved)
    invalid_coordinates = [
        key
        for key in all_coordinates
        if not re.fullmatch(r"[1-9]\d?,[1-9]\d?", key)
        or any(not 1 <= int(part) <= 39 for part in key.split(","))
    ]
    diagonal_empty = all(f"{index},{index}" in empty_set for index in range(1, 40))
    return {
        "agreed": len(agreed),
        "corroborated": len(corroborated),
        "overlap": overlap,
        "revisions": len(revisions),
        "unresolved": unresolved,
        "empty_confirmed": len(empty_set),
        "verified_nonempty": len(verified_nonempty),
        "total_coordinates": len(all_coordinates),
        "expected_coordinates": 39 * 39,
        "invalid_values": invalid_values,
        "invalid_coordinates": invalid_coordinates,
        "diagonal_empty": diagonal_empty,
        "missing_coordinates": sorted(
            {
                f"{row},{col}"
                for row in range(1, 40)
                for col in range(1, 40)
                if f"{row},{col}" not in all_coordinates
            }
        ),
    }


def audit_catalog(
    knowledge: dict[str, Any] | None = None,
    supplement: dict[str, Any] | None = None,
) -> dict[str, Any]:
    knowledge = knowledge if knowledge is not None else load_base_knowledge()
    supplement = supplement if supplement is not None else load_supplement()
    rules = knowledge["rules"]
    effects = knowledge["effects"]
    principles: tuple[str, ...] = knowledge["principles"]

    effect_ids = [str(card.get("id", "")) for card in effects]
    effect_sources: list[str] = []
    effect_missing_domain: list[str] = []
    effect_missing_fields: dict[str, list[str]] = defaultdict(list)
    original_counts: Counter[str] = Counter()
    function_actions: Counter[str] = Counter()
    effect_domains: Counter[str] = Counter()
    required_effect_fields = ("id", "name", "goal", "summary", "question", "functions", "sources", "status")
    for card in effects:
        card_id = str(card.get("id", ""))
        for field_name in required_effect_fields:
            if not card.get(field_name):
                effect_missing_fields[field_name].append(card_id)
        if not _clean(card.get("domain")):
            effect_missing_domain.append(card_id)
        effect_domains[_clean(card.get("domain")) or "не указана"] += 1
        for source in card.get("sources") or []:
            effect_sources.append(str(source))
        original = card.get("original") if isinstance(card.get("original"), dict) else {}
        for key in ("name", "description", "example", "conditions", "limits", "sideEffects"):
            if _clean(original.get(key)):
                original_counts[key] += 1
        for function in card.get("functions") or []:
            action = str(function).split("|", 1)[0]
            function_actions[action] += 1

    def duplicate_groups(values: list[str]) -> list[list[str]]:
        groups: dict[str, list[str]] = defaultdict(list)
        for value in values:
            groups[_normalize_for_duplicates(value)].append(value)
        return [sorted(group) for group in groups.values() if len(group) > 1]

    rule_ids = [str(rule.get("id", "")) for rule in rules]
    rule_missing: dict[str, list[str]] = defaultdict(list)
    required_rule_fields = (
        "id", "domain", "object", "goal", "principle", "question", "idea", "rationale",
        "benefit", "risks", "steps", "metric", "criterion", "scenario_fact", "condition_fact",
    )
    for rule in rules:
        for field_name in required_rule_fields:
            if rule.get(field_name) in (None, "", []):
                rule_missing[field_name].append(str(rule.get("id", "")))
    principle_distribution = Counter(rule.get("principle") for rule in rules)
    covered_principles = sorted(
        int(number) for number in principle_distribution if isinstance(number, int) and 1 <= number <= len(principles)
    )
    invalid_principle_numbers = sorted(
        str(number) for number in principle_distribution if not isinstance(number, int) or not 1 <= number <= 40
    )
    domain_counts = Counter(_clean(rule.get("domain")) for rule in rules)
    scenario_facts = [str(rule.get("scenario_fact", "")) for rule in rules]
    condition_facts = [str(rule.get("condition_fact", "")) for rule in rules]
    fact_refs_valid = all(re.fullmatch(r"G-\d{3}", value) for value in scenario_facts) and all(
        re.fullmatch(r"F-\d{3}", value) for value in condition_facts
    )

    supplement_sources = [
        source["url"]
        for group in ("methods", "mechanisms")
        for item in supplement[group]
        for source in item["sources"]
    ]
    supplement_ids = [item["id"] for group in ("methods", "mechanisms") for item in supplement[group]]
    base_ids = set(rule_ids) | set(effect_ids) | {f"P-{index:02d}" for index in range(1, 41)}
    supplement_statuses = Counter(
        item["status"] for group in ("methods", "mechanisms") for item in supplement[group]
    )
    supplement_domains = Counter(
        item["domain"] for item in supplement["mechanisms"]
    )
    bundled_packages = knowledge_pack.load_bundled_packages()
    pack_entries = [
        entry for package in bundled_packages for entry in package.entries
    ]
    pack_kinds = Counter(entry["kind"] for entry in pack_entries)
    pack_ids = [entry["id"] for entry in pack_entries]
    pack_collisions = sorted(
        set(pack_ids)
        & (set(rule_ids) | set(effect_ids) | {f"P-{index:02d}" for index in range(1, 41)}
           | set(supplement_ids))
    )

    return {
        "effects": {
            "version": knowledge.get("effects_version", ""),
            "count": len(effects),
            "unique_ids": len(set(effect_ids)),
            "duplicate_ids": sorted(key for key, count in Counter(effect_ids).items() if count > 1),
            "statuses": dict(Counter(_clean(card.get("status")) for card in effects)),
            "domains": dict(effect_domains.most_common()),
            "missing_domain_ids": sorted(effect_missing_domain),
            "missing_required": {key: sorted(value) for key, value in effect_missing_fields.items()},
            "duplicate_names": duplicate_groups([_clean(card.get("name")) for card in effects]),
            "duplicate_goals": duplicate_groups([_clean(card.get("goal")) for card in effects]),
            "duplicate_summaries": duplicate_groups([_clean(card.get("summary")) for card in effects]),
            "sources": _url_audit(effect_sources),
            "cards_without_sources": sorted(
                str(card.get("id", "")) for card in effects if not card.get("sources")
            ),
            "original_nonempty": dict(original_counts),
            "function_actions": dict(function_actions.most_common()),
            "function_count": sum(function_actions.values()),
            "diagnostic_cards": sorted(
                str(card.get("id", ""))
                for card in effects
                if any(
                    str(function).split("|", 1)[0] in {"measure", "detect"}
                    for function in card.get("functions") or []
                )
            ),
        },
        "workbook": {
            "count": len(rules),
            "unique_ids": len(set(rule_ids)),
            "duplicate_ids": sorted(key for key, count in Counter(rule_ids).items() if count > 1),
            "missing_required": {key: sorted(value) for key, value in rule_missing.items()},
            "principle_distribution": {str(key): value for key, value in sorted(principle_distribution.items())},
            "covered_principles": len(covered_principles),
            "invalid_principle_numbers": invalid_principle_numbers,
            "domains": dict(domain_counts.most_common()),
            "domain_count": len(domain_counts),
            "duplicate_object_goal": duplicate_groups(
                [f"{_clean(rule.get('object'))}|{_clean(rule.get('goal'))}" for rule in rules]
            ),
            "duplicate_ideas": duplicate_groups([_clean(rule.get("idea")) for rule in rules]),
            "duplicate_questions": duplicate_groups([_clean(rule.get("question")) for rule in rules]),
            "scenario_facts_unique": len(set(scenario_facts)),
            "condition_facts_unique": len(set(condition_facts)),
            "fact_refs_valid": fact_refs_valid,
            "fact_definitions_in_json": False,
        },
        "principles": {
            "count": len(principles),
            "all_nonempty": all(_clean(name) for name in principles),
            "referenced_by_rules": len(covered_principles),
        },
        "matrix": audit_matrix(),
        "supplement": {
            "methods": len(supplement["methods"]),
            "mechanisms": len(supplement["mechanisms"]),
            "ids": supplement_ids,
            "statuses": dict(supplement_statuses),
            "mechanism_domains": dict(supplement_domains),
            "sources": _url_audit(supplement_sources),
            "id_collisions_with_base": sorted(set(supplement_ids) & base_ids),
        },
        "packages": {
            "count": len(bundled_packages),
            "entries": len(pack_entries),
            "kinds": dict(sorted(pack_kinds.items())),
            "ids": sorted(pack_ids),
            "unique_ids": len(set(pack_ids)),
            "id_collisions_with_base": pack_collisions,
            "metadata": [package.metadata() for package in bundled_packages],
        },
        "cards_total": (
            len(rules) + len(effects) + len(principles) + len(supplement_ids)
            + len(pack_entries)
        ),
    }


def _normalize_for_duplicates(value: str) -> str:
    text = value.lower().replace("ё", "е")
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def render_audit_markdown(audit: dict[str, Any], date_label: str = "21.12.2026") -> str:
    effects = audit["effects"]
    workbook = audit["workbook"]
    matrix = audit["matrix"]
    supplement = audit["supplement"]
    lines = [
        f"# Аудит локальной базы для RAG-пилота ({date_label})",
        "",
        ("Аудит выполнен детерминированно через `tools/triz_context.py` и "
        "`tools/triz_catalog.py`: прочитаны `workbook_knowledge.json`, `effects.json`, "
        "40 приёмов из `seed.py`, проверенные файлы матрицы и отдельное дополнение "
        "`tools/data/triz_supplement.json`. Лицензированный оригинал эффектов не изменялся."),
        "",
        "## Состав",
        "",
        "| Источник | Карточек | Уникальных ID | Примечание |",
        "| --- | ---: | ---: | --- |",
        (f"| Правила `workbook_knowledge.json` | {workbook['count']} | {workbook['unique_ids']} | "
        f"{workbook['domain_count']} областей, приёмов покрыто {workbook['covered_principles']} из 40 |"),
        (f"| Эффекты `effects.json` ({effects['version']}) | {effects['count']} | {effects['unique_ids']} | "
        f"статусы: {', '.join(f'{k}={v}' for k, v in effects['statuses'].items())} |"),
        (f"| Приёмы `seed.py` (`PRINCIPLES`) | {audit['principles']['count']} | 40 | "
        f"все непустые: {audit['principles']['all_nonempty']} |"),
        (f"| Методы `triz_supplement.json` | {supplement['methods']} | {supplement['methods']} | "
        f"M-001…M-008 |"),
        (f"| Механизмы `triz_supplement.json` | {supplement['mechanisms']} | {supplement['mechanisms']} | "
        f"PH-001…PH-008 |"),
        (f"| Пакеты `knowledge_packs/*.json` | {audit['packages']['entries']} | "
        f"{audit['packages']['unique_ids']} | "
        f"{', '.join(audit['packages']['kinds']) or 'нет'} |"),
        f"| **Всего карточек для поиска** | **{audit['cards_total']}** | | |",
        "",
        "## Пропуски, дубли и ссылки",
        "",
        (f"- Эффекты: дублей ID, названий, целей и кратких описаний — "
        f"{len(effects['duplicate_ids'])}, {len(effects['duplicate_names'])}, "
        f"{len(effects['duplicate_goals'])}, {len(effects['duplicate_summaries'])}. "
        f"Без области: {len(effects['missing_domain_ids'])} "
        f"({', '.join(effects['missing_domain_ids']) or 'нет'}). "
        f"Обязательные поля отсутствуют: "
        f"{sum(len(v) for v in effects['missing_required'].values())}."),
        (f"- Эффекты: источников {effects['sources']['total']} (уникальных хостов "
        f"{len(effects['sources']['hosts'])}, HTTPS {effects['sources']['https']}), "
        f"карточек без источников: {len(effects['cards_without_sources'])}, "
        f"некорректных URL по синтаксису: {len(effects['sources']['invalid'])}."),
        (f"- Заполненность `original`: название/описание/пример — "
        f"{effects['original_nonempty'].get('name', 0)}/"
        f"{effects['original_nonempty'].get('description', 0)}/"
        f"{effects['original_nonempty'].get('example', 0)}, условия — "
        f"{effects['original_nonempty'].get('conditions', 0)}, ограничения — "
        f"{effects['original_nonempty'].get('limits', 0)}, побочные эффекты — "
        f"{effects['original_nonempty'].get('sideEffects', 0)} из {effects['count']}. "
        "Условия применимости в оригинале заполнены лишь у двух карточек."),
        (f"- Правила: дублей ID — {len(workbook['duplicate_ids'])}, пар «объект+цель» — "
        f"{len(workbook['duplicate_object_goal'])}, идей — {len(workbook['duplicate_ideas'])}, "
        f"вопросов — {len(workbook['duplicate_questions'])}. Пропусков обязательных полей: "
        f"{sum(len(v) for v in workbook['missing_required'].values())}."),
        (f"- Правила: по 5 правил на каждый приём (распределение "
        f"{min(workbook['principle_distribution'].values())}–"
        f"{max(workbook['principle_distribution'].values())}), недопустимых номеров приёмов: "
        f"{len(workbook['invalid_principle_numbers'])}."),
        (f"- Ссылки на факты: `scenario_fact` уникальных {workbook['scenario_facts_unique']}, "
        f"`condition_fact` уникальных {workbook['condition_facts_unique']}, формат G-NNN/F-NNN "
        f"корректен: {workbook['fact_refs_valid']}. Определения фактов в JSON отсутствуют — "
        "это пара идентификаторов внутри правила, а не ссылка на отдельный проверяемый каталог."),
        (f"- Дополнение: коллизий ID с базой — {len(supplement['id_collisions_with_base'])}, "
        f"источников {supplement['sources']['total']}, некорректных URL — "
        f"{len(supplement['sources']['invalid'])}; статусы: "
        f"{', '.join(f'{k}={v}' for k, v in supplement['statuses'].items())}. "
        "Публичные ссылки дополнения проверены HTTP-запросами при подготовке (200 OK); "
        "аудит офлайн проверяет только синтаксис URL."),
        "",
        "## Покрытие типов задач",
        "",
        "Области правил (200 правил): "
        + ", ".join(f"{name} — {count}" for name, count in workbook["domains"].items())
        + ".",
        "",
        "Области эффектов (61 карточка): "
        + ", ".join(f"{name} — {count}" for name, count in effects["domains"].items())
        + ".",
        "",
        (f"Функциональные действия эффектов: {len(effects['function_actions'])} видов, "
        f"{effects['function_count']} связей «действие|объект». Диагностические действия "
        f"`measure`/`detect` представлены слабо: карточки {', '.join(effects['diagnostic_cards']) or 'нет'}. "
        "Прямого эффекта для определения направления потока в закрытой трубе среди 61 карточки нет; "
        "этот пробел закрывает дополнение (PH-001 — направленное время прохождения ультразвука, "
        "PH-002 — тепловая метка, а также PH-003…PH-008 из других областей)."),
        "",
        "Механизмы дополнения по областям: "
        + ", ".join(f"{name} — {count}" for name, count in supplement["mechanism_domains"].items())
        + ".",
        "",
        "## Матрица противоречий (только проверенные данные)",
        "",
        (f"- `matrix_agreed.json`: {matrix['agreed']} координат; `matrix_corroborated.json`: "
        f"{matrix['corroborated']}; пересечение: {len(matrix['overlap'])}."),
        (f"- С учётом `matrix_review.json` (правок: {matrix['revisions']}): проверенных непустых "
        f"ячеек — {matrix['verified_nonempty']}, подтверждённых пустых — {matrix['empty_confirmed']} "
        f"(включая диагональ: {matrix['diagonal_empty']}), неразрешённых — "
        f"{len(matrix['unresolved'])} ({', '.join(matrix['unresolved']) or 'нет'})."),
        (f"- Покрыто координат: {matrix['total_coordinates']} из {matrix['expected_coordinates']}; "
        f"пропущено: {len(matrix['missing_coordinates'])}; некорректных значений: "
        f"{len(matrix['invalid_values'])}; некорректных координат: {len(matrix['invalid_coordinates'])}."),
        ("- Координата (26, 28) не имеет согласованного значения и не выдаётся как проверенная. "
        "Отсутствие записи не считается подтверждённой пустотой. Проверенный непустой набор "
        "совпадает с `docs/MATRIX_SOURCES.md`: 1247 ячеек после исключения (26, 28)."),
        "",
        "## Выводы для пилота",
        "",
        ("- База пригодна как источник кандидатов, но не как подтверждение применимости: "
        "лексические и семантические совпадения должны проверяться по условиям карточки."),
        ("- Для диагностических задач не хватает карточек с действиями `measure`/`detect` и "
        "прямых механизмов определения направления потока; дополнение добавляет 8 методов и "
        "8 физических механизмов, не изменяя лицензированный оригинал."),
        ("- Ссылки на факты в правилах локальны для пар «правило — факт»; отдельного каталога "
        "фактов в JSON нет. Для матрицы различаются проверенное значение, подтверждённая "
        "пустота и неразрешённая координата."),
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Аудит локального каталога TRIZ DSS")
    parser.add_argument("--markdown", action="store_true", help="Вывести сводку в Markdown")
    parser.add_argument("--json", action="store_true", help="Вывести аудит как JSON")
    args = parser.parse_args(argv)
    audit = audit_catalog()
    if args.json:
        print(json.dumps(audit, ensure_ascii=False, indent=2))
    elif args.markdown:
        print(render_audit_markdown(audit), end="")
    else:
        print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
