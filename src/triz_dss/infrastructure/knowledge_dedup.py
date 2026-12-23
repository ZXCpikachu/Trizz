"""Многоуровневая дедупликация знаний TRIZ DSS (stdlib).

Различает полные/частичные дубликаты, альтернативные названия, родственные
сущности разных типов и конфликты. Автоматическое объединение выполняется
только для полного совпадения содержимого одного типа; остальное — кандидаты
на ручную проверку. Высокое текстовое сходство само по себе не объединяет
разные физические принципы или методы.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import re
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from triz_dss.infrastructure import engineering_functions

_rf_fuzz: Any = None
try:
    from rapidfuzz import fuzz as _rapidfuzz_fuzz

    _rf_fuzz = _rapidfuzz_fuzz
except ImportError:  # pragma: no cover - необязательное ускорение
    pass

_SPACE_RE = re.compile(r"[^\w]+", re.UNICODE)
_ENDINGS = (
    "иями", "ями", "ами", "ого", "его", "ому", "ему", "ыми", "ими", "ией", "иях",
    "иям", "ием", "ать", "ять", "ить", "еть", "уть", "ая", "яя", "ое", "ее", "ие",
    "ые", "ых", "их", "ую", "юю", "ей", "ой", "ый", "ий", "ем", "ом", "ам", "ям",
    "ах", "ях", "ов", "ев", "ть", "ти", "ся", "сь", "а", "я", "о", "е", "ы", "и",
    "у", "ю", "й", "ь",
)
_STOP_TOKENS = frozenset(
    {"и", "в", "во", "на", "по", "для", "с", "со", "к", "из", "от", "до", "не", "без", "или", "метод", "метода", "эффект", "принцип", "the", "of", "and", "for"}
)


def normalize_text(value: Any) -> str:
    text = " ".join(str(value or "").casefold().replace("ё", "е").split())
    return " ".join(_SPACE_RE.sub(" ", text).split())


def stem_words(value: Any) -> tuple[str, ...]:
    result: list[str] = []
    for word in normalize_text(value).split():
        stem = word
        for ending in _ENDINGS:
            if len(word) - len(ending) >= 3 and word.endswith(ending):
                stem = word[: -len(ending)]
                break
        if len(stem) >= 2 and stem not in _STOP_TOKENS:
            result.append(stem)
    return tuple(dict.fromkeys(result))


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item or "").strip()]
    text = str(value).strip()
    return [text] if text else []


def _entry_from_card(card: Mapping[str, Any]) -> dict[str, Any]:
    raw_record = card.get("record")
    record: Mapping[str, Any] = raw_record if isinstance(raw_record, Mapping) else {}
    raw_original = record.get("original")
    original: Mapping[str, Any] = raw_original if isinstance(raw_original, Mapping) else {}
    kind = str(card.get("kind") or "")
    name = str(card.get("name") or record.get("name") or "")
    aliases = _as_list(record.get("aliases") or card.get("aliases"))
    functions = _as_list(record.get("functions") or card.get("functions"))
    function_keys = list(card.get("function_keys") or [])
    if not function_keys:
        function_keys = engineering_functions.keys_for_tags(functions)
        # Для reference_only текстовые совпадения не создают инженерные
        # функции: иначе десятки справочных эффектов получают общие «move»/
        # «separate» и порождают ложные пары «родственных» дубликатов.
        if not card.get("reference_only") and not record.get("reference_only"):
            for key in engineering_functions.classify_text(
                " ".join([name, str(record.get("purpose") or ""), str(record.get("summary") or "")])
            ):
                if key not in function_keys:
                    function_keys.append(key)
    conditions = _as_list(record.get("conditions"))
    if not conditions and original:
        conditions = _as_list(original.get("conditions"))
    contraindications = _as_list(record.get("contraindications"))
    if not contraindications and original:
        contraindications = _as_list(original.get("limits"))
    steps = _as_list(record.get("steps"))
    if not steps and original:
        steps = _as_list(original.get("description"))
    checks = _as_list(record.get("check"))
    summary = str(
        card.get("summary")
        or record.get("summary")
        or record.get("purpose")
        or record.get("idea")
        or record.get("goal")
        or ""
    )
    domain = str(record.get("domain") or original.get("domain") or "")
    return {
        "id": str(card.get("id") or record.get("id") or ""),
        "kind": kind,
        "name": name,
        "aliases": aliases,
        "domain": domain,
        "summary": summary,
        "functions": functions,
        "function_keys": list(dict.fromkeys(function_keys)),
        "conditions": conditions,
        "contraindications": contraindications,
        "steps": steps,
        "check": checks,
        "source": str(card.get("source") or ""),
        "status": str(card.get("status") or ""),
        "reference_only": bool(card.get("reference_only", False)),
    }


def _normalized_entry(entry: Mapping[str, Any]) -> dict[str, Any]:
    if "record" in entry or "fields" in entry:
        entry = _entry_from_card(entry)
    return {
        "id": str(entry.get("id") or ""),
        "kind": str(entry.get("kind") or ""),
        "name": str(entry.get("name") or ""),
        "aliases": _as_list(entry.get("aliases")),
        "domain": str(entry.get("domain") or ""),
        "summary": str(
            entry.get("summary") or entry.get("purpose") or entry.get("goal") or ""
        ),
        "functions": _as_list(entry.get("functions")),
        "function_keys": list(
            dict.fromkeys(
                _as_list(entry.get("function_keys"))
                + engineering_functions.keys_for_actions(_as_list(entry.get("functions")))
            )
        ),
        "conditions": _as_list(entry.get("conditions")),
        "contraindications": _as_list(entry.get("contraindications")),
        "steps": _as_list(entry.get("steps")),
        "check": _as_list(entry.get("check") or entry.get("checks")),
        "source": str(entry.get("source") or entry.get("provenance") or ""),
        "status": str(entry.get("status") or ""),
        "reference_only": bool(entry.get("reference_only", False)),
    }


def _core_payload(entry: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "kind": entry["kind"],
        "name": normalize_text(entry["name"]),
        "domain": normalize_text(entry["domain"]),
        "summary": normalize_text(entry["summary"]),
        "function_keys": sorted(set(entry["function_keys"])),
        "conditions": sorted(normalize_text(item) for item in entry["conditions"]),
        "contraindications": sorted(
            normalize_text(item) for item in entry["contraindications"]
        ),
        "steps": sorted(normalize_text(item) for item in entry["steps"]),
        "check": sorted(normalize_text(item) for item in entry["check"]),
    }


def content_hash(entry: Mapping[str, Any]) -> str:
    normalized = _normalized_entry(entry)
    payload = json.dumps(
        _core_payload(normalized), ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _all_name_variants(entry: Mapping[str, Any]) -> set[str]:
    names = [entry["name"], *entry["aliases"]]
    return {normalize_text(name) for name in names if normalize_text(name)}


def _token_set(*values: Any) -> set[str]:
    result: set[str] = set()
    for value in values:
        if isinstance(value, (list, tuple, set)):
            for item in value:
                result.update(stem_words(item))
        else:
            result.update(stem_words(value))
    return result


def _ratio(left: str, right: str, *, fast: bool = False) -> float:
    if not left or not right:
        return 0.0
    # Для пар со справочными (reference_only) записями допустимо быстрое
    # LCS-сходство RapidFuzz; базовые карточки считаем прежним difflib,
    # чтобы сохранить воспроизводимость их аудита.
    if fast and _rf_fuzz is not None:
        return float(_rf_fuzz.ratio(left, right)) / 100.0
    return difflib.SequenceMatcher(None, left, right).ratio()


@dataclass(frozen=True)
class DuplicateFinding:
    id_a: str
    id_b: str
    classification: str
    confidence: float
    reasons: tuple[str, ...] = ()
    manual_review: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "id_a": self.id_a,
            "id_b": self.id_b,
            "classification": self.classification,
            "confidence": round(self.confidence, 3),
            "reasons": list(self.reasons),
            "manual_review": self.manual_review,
        }


@dataclass
class DedupReport:
    entries_total: int = 0
    findings: list[DuplicateFinding] = field(default_factory=list)
    by_classification: dict[str, int] = field(default_factory=dict)

    def summary(self) -> dict[str, Any]:
        counts: dict[str, int] = defaultdict(int)
        for item in self.findings:
            counts[item.classification] += 1
        return {
            "entries_total": self.entries_total,
            "findings": len(self.findings),
            "by_classification": dict(sorted(counts.items())),
            "manual_review": sum(1 for item in self.findings if item.manual_review),
        }


def find_duplicates(
    entries: Iterable[Mapping[str, Any]],
    *,
    fuzzy_threshold: float = 0.84,
    partial_threshold: float = 0.58,
) -> DedupReport:
    """Найти дубликаты/связи, не выполняя автоматического объединения."""
    if not 0.5 <= fuzzy_threshold <= 1.0 or not 0.2 <= partial_threshold <= 1.0:
        raise ValueError("Некорректные пороги дедупликации")
    normalized = [_normalized_entry(entry) for entry in entries]
    normalized = [entry for entry in normalized if entry["id"]]
    report = DedupReport(entries_total=len(normalized))
    hashes = {entry["id"]: content_hash(entry) for entry in normalized}
    by_name: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    by_hash: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for entry in normalized:
        for name in _all_name_variants(entry):
            by_name[(entry["kind"], name)].append(entry)
        by_hash[(entry["kind"], hashes[entry["id"]])].append(entry)

    seen_pairs: set[tuple[str, str]] = set()

    def add(a: str, b: str, classification: str, confidence: float, *reasons: str) -> None:
        key = (a, b) if a <= b else (b, a)
        if key in seen_pairs or a == b:
            return
        seen_pairs.add(key)
        report.findings.append(
            DuplicateFinding(
                id_a=key[0],
                id_b=key[1],
                classification=classification,
                confidence=confidence,
                reasons=tuple(reasons),
                manual_review=classification != "exact_duplicate",
            )
        )

    for group in by_hash.values():
        for index, left in enumerate(group):
            for right in group[index + 1 :]:
                add(
                    left["id"], right["id"], "exact_duplicate", 1.0,
                    "одинаковый тип и контрольная сумма содержимого",
                )

    variant_owner: dict[tuple[str, str], str] = {}
    for entry in normalized:
        for variant in _all_name_variants(entry):
            key = (entry["kind"], variant)
            owner = variant_owner.get(key)
            if owner is not None and owner != entry["id"]:
                add(
                    entry["id"], owner, "alias_duplicate", 0.95,
                    "совпадает нормализованное название или альтернативное имя",
                )
            else:
                variant_owner[key] = entry["id"]

    by_kind: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in normalized:
        by_kind[entry["kind"]].append(entry)
    cache: dict[str, dict[str, Any]] = {}
    for entry in normalized:
        names = sorted(_all_name_variants(entry))
        cache[entry["id"]] = {
            "names": names,
            "main_name": normalize_text(entry["name"]),
            "tokens": _token_set(entry["name"], entry["aliases"], entry["conditions"]),
            "functions": frozenset(entry["function_keys"]),
            "domain": normalize_text(entry["domain"]),
            "summary": normalize_text(entry["summary"]),
            "summary_tokens": frozenset(stem_words(entry["summary"])),
            "conditions": " | ".join(sorted(normalize_text(x) for x in entry["conditions"])),
            "contraindications": " | ".join(
                sorted(normalize_text(x) for x in entry["contraindications"])
            ),
            "reference_only": bool(entry.get("reference_only", False)),
        }
    for kind, kind_entries in by_kind.items():
        if kind == "principle":
            # Названия приёмов («Предварительное действие» и т. п.) близки
            # лексически, но это разные предписанные методологические приёмы.
            continue
        for left_index, left in enumerate(kind_entries):
            left_cache = cache[left["id"]]
            left_hash = hashes[left["id"]]
            for right in kind_entries[left_index + 1 :]:
                if hashes[right["id"]] == left_hash:
                    continue
                right_cache = cache[right["id"]]
                left_tokens = left_cache["tokens"]
                right_tokens = right_cache["tokens"]
                left_functions = left_cache["functions"]
                right_functions = right_cache["functions"]
                common_tokens = left_tokens & right_tokens
                common_functions = left_functions & right_functions
                if not common_tokens and not common_functions:
                    continue
                fast = (
                    left_cache["reference_only"]
                    or right_cache["reference_only"]
                )
                token_overlap = (
                    len(common_tokens)
                    / max(1, len(left_tokens) + len(right_tokens) - len(common_tokens))
                )
                function_overlap = (
                    len(common_functions)
                    / max(
                        1,
                        len(left_functions) + len(right_functions)
                        - len(common_functions),
                    )
                    if left_functions and right_functions
                    else 0.0
                )
                name_sim = _ratio(
                    left_cache["main_name"], right_cache["main_name"], fast=fast
                )
                if name_sim < 0.5:
                    # Альтернативные названия сравниваем только при высоком
                    # совпадении токенов, чтобы не перебирать все пары слов.
                    for a in left_cache["names"]:
                        if a == left_cache["main_name"]:
                            continue
                        a_tokens = set(a.split())
                        for b in right_cache["names"]:
                            b_tokens = set(b.split())
                            overlap = len(a_tokens & b_tokens) / max(
                                1, len(a_tokens | b_tokens)
                            )
                            if overlap >= 0.75:
                                name_sim = max(name_sim, _ratio(a, b, fast=fast))
                if (
                    name_sim < 0.55
                    and token_overlap < 0.4
                    and function_overlap < 0.5
                ):
                    continue
                same_domain = bool(
                    left_cache["domain"]
                    and left_cache["domain"] == right_cache["domain"]
                )
                left_summary = left_cache["summary"]
                right_summary = right_cache["summary"]
                summary_sim = 0.0
                if left_summary and right_summary:
                    if not fast:
                        summary_sim = _ratio(left_summary, right_summary)
                    else:
                        left_summary_tokens = left_cache["summary_tokens"]
                        right_summary_tokens = right_cache["summary_tokens"]
                        shared_summary_tokens = (
                            left_summary_tokens & right_summary_tokens
                        )
                        # Дешёвый предфильтр длинных описаний справочных
                        # карточек: без общих основ и при непохожих
                        # названиях/токенах не считаем сходство по абзацам.
                        if (
                            shared_summary_tokens
                            or name_sim >= 0.68
                            or token_overlap >= 0.4
                            or min(len(left_summary), len(right_summary)) < 30
                        ):
                            summary_sim = _ratio(
                                left_summary, right_summary, fast=True
                            )
                conditions_sim = (
                    _ratio(
                        left_cache["conditions"],
                        right_cache["conditions"],
                        fast=fast,
                    )
                    if left_cache["conditions"] and right_cache["conditions"]
                    else 0.0
                )
                critical_conflict = bool(
                    left_cache["main_name"]
                    and left_cache["main_name"] == right_cache["main_name"]
                    and (
                        (
                            left_cache["conditions"]
                            and right_cache["conditions"]
                            and conditions_sim < 0.5
                        )
                        or (
                            left_cache["contraindications"]
                            and right_cache["contraindications"]
                            and _ratio(
                                left_cache["contraindications"],
                                right_cache["contraindications"],
                                fast=fast,
                            )
                            < 0.5
                        )
                    )
                )
                if critical_conflict:
                    add(
                        left["id"], right["id"], "conflict_manual_review", max(name_sim, 0.7),
                        "совпадает название, но различаются условия/ограничения",
                    )
                    continue
                if name_sim >= fuzzy_threshold and (
                    summary_sim >= partial_threshold
                    or (function_overlap >= 0.5 and name_sim >= 0.9)
                    or not left["summary"]
                    or not right["summary"]
                ):
                    add(
                        left["id"], right["id"], "partial_duplicate", name_sim,
                        f"сходство названий {name_sim:.2f}, описаний {summary_sim:.2f}, "
                        f"функций {function_overlap:.2f}",
                    )
                elif (
                    name_sim >= 0.68
                    and summary_sim >= 0.7
                    and (same_domain or not left["domain"] or not right["domain"])
                ) or (token_overlap >= 0.62 and summary_sim >= 0.75):
                    add(
                        left["id"], right["id"], "possible_partial_duplicate",
                        max(name_sim, token_overlap),
                        "высокая близость названия/токенов и описания; требуется ручная проверка",
                    )
                elif (
                    function_overlap >= 0.8
                    and summary_sim >= 0.45
                    and same_domain
                    and (kind != "rule" or name_sim >= 0.45 or summary_sim >= 0.7)
                ):
                    add(
                        left["id"], right["id"], "related_or_partial", function_overlap,
                        "совпадают функции и область, но названия различаются",
                    )

    # Одинаковое описание при разных названиях — кандидат в синонимы/варианты
    # (например, Electrodeposition/Electroplating). Не объединяется автоматически.
    by_summary: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for entry in normalized:
        summary_text = normalize_text(entry.get("summary") or "")
        if len(summary_text) >= 30 and entry.get("kind") != "principle":
            by_summary[(str(entry.get("kind") or ""), summary_text)].append(entry)
    for group in by_summary.values():
        if len(group) < 2:
            continue
        for index, left in enumerate(group):
            for right in group[index + 1 :]:
                add(
                    left["id"], right["id"], "possible_synonym", 0.85,
                    "одинаковое описание при разных названиях; проверить синоним/вариант вручную",
                )

    # Близкие по префиксу описания с разными названиями: кандидат в синонимы
    # (например, Electrodeposition/Electroplating), только ручная проверка.
    by_summary_prefix: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for entry in normalized:
        summary_text = normalize_text(entry.get("summary") or "")
        if len(summary_text) >= 40 and entry.get("kind") != "principle":
            by_summary_prefix[
                (str(entry.get("kind") or ""), summary_text[:60])
            ].append(entry)
    for group in by_summary_prefix.values():
        if len(group) < 2:
            continue
        for index, left in enumerate(group):
            for right in group[index + 1 :]:
                key = tuple(sorted((left["id"], right["id"])))
                if key in seen_pairs:
                    continue
                summary_sim = _ratio(
                    normalize_text(left.get("summary") or ""),
                    normalize_text(right.get("summary") or ""),
                    fast=True,
                )
                if summary_sim >= 0.82:
                    add(
                        left["id"], right["id"], "possible_synonym", summary_sim,
                        f"описания совпадают на {summary_sim:.2f} при разных названиях; "
                        "проверить синоним/вариант вручную",
                    )

    # Родственные сущности разных типов: совпадение имён/алиасов, но не дубль.
    all_by_variant: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in normalized:
        for variant in _all_name_variants(entry):
            all_by_variant[variant].append(entry)
    for variant, group in all_by_variant.items():
        if len({item["kind"] for item in group}) < 2:
            continue
        for index, left in enumerate(group):
            for right in group[index + 1 :]:
                if left["kind"] == right["kind"]:
                    continue
                add(
                    left["id"], right["id"], "related_entity", 0.9,
                    f"совпадает имя/алиас «{variant}» при разных типах",
                )
    report.by_classification = dict(
        sorted(
            (key, sum(1 for item in report.findings if item.classification == key))
            for key in {item.classification for item in report.findings}
        )
    )
    return report


def choose_canonical(entries: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Выбрать наиболее достоверную запись для группы полных дубликатов."""
    priority = {
        "base": 5, "reviewed": 5, "verified": 5, "curated_public": 4,
        "source_checked": 4, "imported": 3, "hypothesis": 2, "": 1,
    }

    def key(entry: Mapping[str, Any]) -> tuple[int, int, int, str]:
        status = normalize_text(entry.get("status") or "")
        source = str(entry.get("source") or entry.get("provenance") or "")
        return (
            -int(bool(source)),
            -priority.get(status, 1),
            -len(json.dumps(entry, ensure_ascii=False, sort_keys=True)),
            str(entry.get("id") or ""),
        )

    return dict(min(entries, key=key))


def merge_missing_fields(
    primary: Mapping[str, Any], secondary: Mapping[str, Any]
) -> tuple[dict[str, Any], list[str]]:
    """Дополнить каноническую запись отсутствующими сведениями без конфликтов.

    Возвращает (объединённая запись, список конфликтов). Конфликтующие
    непустые значения не перезаписываются и требуют ручной проверки.
    """
    merged = dict(primary)
    conflicts: list[str] = []
    list_fields = (
        "aliases", "conditions", "contraindications", "steps", "check", "functions",
        "function_keys", "sources", "links",
    )
    scalar_fields = ("summary", "domain", "status")
    for field_name in list_fields:
        left = _as_list(merged.get(field_name))
        right = _as_list(secondary.get(field_name))
        normalized_seen = {normalize_text(item) for item in left}
        for item in right:
            norm = normalize_text(item)
            if norm and norm not in normalized_seen:
                left.append(item)
                normalized_seen.add(norm)
        if left:
            merged[field_name] = left
    for field_name in scalar_fields:
        left_value = str(merged.get(field_name) or "").strip()
        right_value = str(secondary.get(field_name) or "").strip()
        if not left_value and right_value:
            merged[field_name] = right_value
        elif left_value and right_value and normalize_text(left_value) != normalize_text(right_value):
            conflicts.append(field_name)
    return merged, conflicts
