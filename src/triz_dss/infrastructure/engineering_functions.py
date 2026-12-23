"""Нормализованная классификация инженерных функций (RU/EN синонимы).

Модуль не зависит от GUI, БД и тяжёлых библиотек. Используется RAG-каталогом,
детерминированным поиском и импортом знаний.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from importlib.resources import files
from typing import Any

_TOKEN_RE = re.compile(r"[a-zа-я0-9]+")
_IGNORED = frozenset(
    {
        "и", "в", "во", "на", "по", "под", "над", "при", "про", "для", "с", "со",
        "к", "из", "от", "до", "не", "ни", "без", "или", "либо", "что", "как",
        "это", "этот", "эта", "эти", "его", "ее", "их", "она", "они", "оно",
        "уже", "еще", "только", "через", "после", "перед", "между", "если",
        "чем", "так", "же", "бы", "ли", "the", "a", "an", "of", "to", "in",
        "on", "for", "and", "or",
    }
)
_ENDINGS = tuple(
    sorted(
        {
            "иями", "ями", "ами", "ого", "его", "ому", "ему", "ыми", "ими",
            "ией", "иях", "иям", "ием", "ать", "ять", "ить", "еть", "уть",
            "ия", "ие", "ии", "ию", "ая", "яя", "ое", "ее", "ые", "ых",
            "их", "ую", "юю", "ей", "ой", "ый", "ий", "ем", "ом", "ам",
            "ям", "ах", "ях", "ов", "ев", "ть", "ти", "ся", "сь", "а", "я",
            "о", "е", "ы", "и", "у", "ю", "й", "ь",
        },
        key=len,
        reverse=True,
    )
)


def normalize_text(value: str) -> str:
    text = " ".join(str(value or "").casefold().replace("ё", "е").split())
    return " ".join(_TOKEN_RE.findall(text))


def _stem(word: str) -> str:
    if len(word) <= 4:
        return word
    for ending in _ENDINGS:
        if len(word) - len(ending) >= 3 and word.endswith(ending):
            return word[: -len(ending)]
    return word


def tokens(value: str) -> tuple[str, ...]:
    result: list[str] = []
    for raw in _TOKEN_RE.findall(str(value or "").casefold().replace("ё", "е")):
        if raw in _IGNORED:
            continue
        stem = _stem(raw)
        if stem and stem not in _IGNORED:
            result.append(stem)
    return tuple(result)


def _tokens_match(left: str, right: str) -> bool:
    if left == right:
        return True
    shortest = min(len(left), len(right))
    # Префиксное совпадение только для достаточно длинных токенов:
    # иначе короткие слова («под», «про») дают ложные функции («подать»).
    return shortest >= 4 and (left.startswith(right) or right.startswith(left))


@lru_cache(maxsize=1)
def load_function_lexicon() -> dict[str, Any]:
    resource = files("triz_dss.infrastructure").joinpath(
        "data", "engineering_functions.json"
    )
    data = json.loads(resource.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("functions"), list):
        raise TypeError("Повреждён справочник инженерных функций")
    keys: set[str] = set()
    for item in data["functions"]:
        if not isinstance(item, dict):
            raise TypeError("Запись инженерной функции должна быть объектом")
        key = str(item.get("key") or "").strip()
        label = str(item.get("label") or "").strip()
        if not key or key in keys or not label:
            raise ValueError(f"Некорректная или повторная функция: {key!r}")
        keys.add(key)
    return data


@lru_cache(maxsize=1)
def function_keys() -> tuple[str, ...]:
    return tuple(str(item["key"]) for item in load_function_lexicon()["functions"])


@lru_cache(maxsize=1)
def _label_map() -> dict[str, str]:
    return {
        str(item["key"]): str(item["label"])
        for item in load_function_lexicon()["functions"]
    }


def function_label(key: str) -> str:
    return _label_map().get(key, key)


@lru_cache(maxsize=1)
def _action_map() -> dict[str, tuple[str, ...]]:
    mapping: dict[str, list[str]] = {}
    for item in load_function_lexicon()["functions"]:
        key = str(item["key"])
        mapping.setdefault(key, []).append(key)
        for action in item.get("actions", []):
            mapping.setdefault(str(action), []).append(key)
    return {key: tuple(dict.fromkeys(values)) for key, values in mapping.items()}


def keys_for_actions(actions: list[str] | tuple[str, ...]) -> list[str]:
    """Сопоставить теги действий существующих эффектов с ключами функций."""
    mapping = _action_map()
    result: list[str] = []
    for action in actions:
        result.extend(mapping.get(str(action).strip(), ()))
    return list(dict.fromkeys(result))


def keys_for_tags(tags: list[str] | tuple[str, ...]) -> list[str]:
    """Нормализовать теги карточек без расширения канонического ключа.

    Теги вида ``move|liquid`` берут действие до ``|``. Если основа уже
    является каноническим ключом функции, она сохраняется как есть; иначе
    выполняется обычное сопоставление действий. Это не даёт ``measure``
    автоматически превращаться в ``determine_direction``/``determine_speed``.
    """
    available = set(function_keys())
    mapping = _action_map()
    result: list[str] = []
    for raw in tags:
        base = str(raw or "").strip().split("|", 1)[0].strip()
        if not base:
            continue
        if base in available:
            result.append(base)
        else:
            result.extend(mapping.get(base, ()))
    return list(dict.fromkeys(result))


@lru_cache(maxsize=1)
def _alias_index() -> tuple[
    dict[str, tuple[str, ...]], dict[str, tuple[tuple[tuple[str, ...], str], ...]]
]:
    """Индекс алиасов: точные токены и бакеты по первым 4 символам."""
    exact: dict[str, list[str]] = {}
    buckets: dict[str, list[tuple[tuple[str, ...], str]]] = {}
    for item in load_function_lexicon()["functions"]:
        key = str(item["key"])
        aliases = [str(item.get("label") or ""), key]
        aliases.extend(str(alias) for alias in item.get("aliases", []))
        seen: set[tuple[str, ...]] = set()
        for alias in aliases:
            alias_tokens = tokens(alias)
            if not alias_tokens or alias_tokens in seen:
                continue
            seen.add(alias_tokens)
            if len(alias_tokens) == 1:
                exact.setdefault(alias_tokens[0], []).append(key)
            prefix = alias_tokens[0][:4]
            buckets.setdefault(prefix, []).append((alias_tokens, key))
    return (
        {token: tuple(dict.fromkeys(keys)) for token, keys in exact.items()},
        {prefix: tuple(entries) for prefix, entries in buckets.items()},
    )


def classify_text(text: str) -> list[str]:
    """Найти ключи инженерных функций по русским/английским словам запроса."""
    query_tokens = tokens(text)
    if not query_tokens:
        return []
    query_set = set(query_tokens)
    exact, buckets = _alias_index()
    matched: list[str] = []
    candidate_keys: set[str] = set()
    for token in query_tokens:
        for key in exact.get(token, ()):
            candidate_keys.add(key)
    # Фразовые/префиксные совпадения по бакетам первых 4 символов.
    prefixes = {token[:4] for token in query_tokens}
    queried_alias_list: list[tuple[tuple[str, ...], str]] = []
    for prefix in prefixes:
        queried_alias_list.extend(buckets.get(prefix, ()))
    for alias_tokens, key in queried_alias_list:
        if key in candidate_keys:
            continue
        if all(
            any(_tokens_match(alias_token, query_token) for query_token in query_set)
            for alias_token in alias_tokens
        ):
            candidate_keys.add(key)
    for item in load_function_lexicon()["functions"]:
        key = str(item["key"])
        if key in candidate_keys:
            matched.append(key)
    return matched


def function_labels(keys: list[str] | tuple[str, ...]) -> list[str]:
    labels: list[str] = []
    for key in keys:
        label = function_label(str(key))
        if label and label not in labels:
            labels.append(label)
    return labels


def function_search_text(keys: list[str] | tuple[str, ...]) -> str:
    parts: list[str] = []
    entries = {str(item["key"]): item for item in load_function_lexicon()["functions"]}
    for key in keys:
        parts.append(str(key))
        parts.append(function_label(str(key)))
        item = entries.get(str(key))
        if item is not None:
            parts.extend(str(alias) for alias in item.get("aliases", []))
    return " ".join(dict.fromkeys(part for part in parts if part))


def source_path() -> str:
    return str(files("triz_dss.infrastructure").joinpath("data", "engineering_functions.json"))
