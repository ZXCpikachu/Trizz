"""Детерминированный функциональный поиск по знаниям без GPU и интернета.

Использует нормализацию/стемминг, BM25-подобное ранжирование по полям карточки,
классификацию инженерных функций и (при наличии в сборке SQLite) FTS5 как
необязательный предфильтр. Результат — кандидаты для проверки, а не
подтверждение применимости.
"""

from __future__ import annotations

import math
import re
import sqlite3
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from triz_dss.infrastructure import engineering_functions, knowledge_dedup

_TOKEN_RE = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+")


def _terms(text: str) -> list[str]:
    return list(knowledge_dedup.stem_words(text))


def _match(left: str, right: str) -> bool:
    if left == right:
        return True
    shortest = min(len(left), len(right))
    return shortest >= 3 and (left.startswith(right) or right.startswith(left))


def fts5_available() -> bool:
    try:
        with sqlite3.connect(":memory:") as connection:
            connection.execute("CREATE VIRTUAL TABLE t USING fts5(x)")
        return True
    except sqlite3.Error:
        return False


def _fts5_ids(query: str, cards: Sequence[Mapping[str, Any]]) -> set[str] | None:
    """Вернуть ID-кандидаты через FTS5 или None, если FTS5 недоступен."""
    query_terms = _terms(query)
    if not query_terms:
        return set()
    try:
        connection = sqlite3.connect(":memory:")
    except sqlite3.Error:
        return None
    try:
        connection.execute("CREATE VIRTUAL TABLE cards_fts USING fts5(card_id, body)")
        connection.executemany(
            "INSERT INTO cards_fts(card_id, body) VALUES (?, ?)",
            [
                (
                    str(card["id"]),
                    " ".join(
                        [
                            str(card.get("name") or ""),
                            str(card.get("summary") or ""),
                            str(card.get("text") or ""),
                            " ".join(str(x) for x in card.get("aliases", [])),
                            " ".join(str(x) for x in card.get("function_keys", [])),
                        ]
                    ),
                )
                for card in cards
            ],
        )
        expression = " OR ".join(f'"{term}"*' for term in dict.fromkeys(query_terms))
        rows = connection.execute(
            "SELECT card_id FROM cards_fts WHERE cards_fts MATCH ?", (expression,)
        ).fetchall()
        return {str(row[0]) for row in rows}
    except sqlite3.Error:
        return None
    finally:
        connection.close()


def _card_field_tokens(card: Mapping[str, Any]) -> list[tuple[list[str], float]]:
    fields: list[tuple[list[str], float]] = []
    for item in card.get("fields", []) or []:
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            text, weight = item[0], item[1]
            try:
                numeric_weight = float(weight)
            except (TypeError, ValueError):
                numeric_weight = 1.0
            tokens = _terms(str(text))
            if tokens:
                fields.append((tokens, max(0.1, numeric_weight)))
    if not fields:
        tokens = _terms(
            " ".join(
                str(card.get(key) or "")
                for key in ("name", "summary", "text")
            )
        )
        fields = [(tokens, 1.0)] if tokens else []
    return fields


def search_knowledge(
    query: str,
    cards: Sequence[Mapping[str, Any]],
    *,
    limit: int = 5,
    kinds: Iterable[str] | None = None,
    use_fts5_prefilter: bool = True,
) -> dict[str, Any]:
    """Найти и ранжировать кандидатов знаний по BM25 и инженерным функциям."""
    query = " ".join(str(query or "").split())
    if not query or limit < 1:
        return {
            "query": query,
            "results": [],
            "query_functions": [],
            "meta": {"fts5_used": False, "candidates": 0},
        }
    kind_filter = set(kinds) if kinds is not None else None
    filtered = [
        card
        for card in cards
        if card.get("id")
        and (kind_filter is None or str(card.get("kind")) in kind_filter)
    ]
    if not filtered:
        return {
            "query": query,
            "results": [],
            "query_functions": engineering_functions.classify_text(query),
            "meta": {"fts5_used": False, "candidates": 0},
        }
    query_functions = engineering_functions.classify_text(query)
    query_terms = list(dict.fromkeys(_terms(query)))
    fts_ids: set[str] | None = None
    if use_fts5_prefilter:
        fts_ids = _fts5_ids(query, filtered)
    pool = (
        [card for card in filtered if str(card["id"]) in fts_ids]
        if fts_ids is not None
        else list(filtered)
    )
    if not pool:
        pool = list(filtered)

    prepared: list[tuple[Mapping[str, Any], list[tuple[list[str], float]]]] = [
        (card, _card_field_tokens(card)) for card in pool
    ]
    doc_count = len(prepared)
    average_len = sum(
        sum(len(tokens) for tokens, _ in fields) for _, fields in prepared
    ) / max(1, doc_count)
    if average_len <= 0:
        average_len = 1.0

    idf: dict[str, float] = {}
    for term in query_terms:
        df = 0
        for _card, fields in prepared:
            if any(
                any(_match(term, token) for token in tokens)
                for tokens, _weight in fields
            ):
                df += 1
        idf[term] = math.log(1.0 + (doc_count - df + 0.5) / (df + 0.5))

    ranked: list[dict[str, Any]] = []
    for card, fields in prepared:
        score = 0.0
        matched_terms: list[str] = []
        matched_fields = 0
        doc_length = sum(len(tokens) for tokens, _ in fields)
        for tokens, weight in fields:
            field_matches = 0
            for term in query_terms:
                if any(_match(term, token) for token in tokens):
                    tf = sum(1 for token in tokens if _match(term, token))
                    field_matches += 1
                    # BM25-подобный вклад с насыщением по частоте и длине поля.
                    denominator = tf + 1.2 * (0.25 + 0.75 * doc_length / average_len)
                    score += weight * idf.get(term, 0.0) * (tf * 2.2 / max(denominator, 0.1))
                    if term not in matched_terms:
                        matched_terms.append(term)
            if field_matches:
                matched_fields += 1
        card_functions = {str(key) for key in card.get("function_keys", [])}
        matched_functions = [
            key for key in query_functions if key in card_functions
        ]
        if matched_functions:
            score += 2.5 * len(matched_functions)
            score += 0.4 * len(
                matched_functions
            )  # приоритет прямого совпадения функции
        if score <= 0.0:
            continue
        ranked.append(
            {
                "id": str(card["id"]),
                "kind": str(card.get("kind") or ""),
                "name": str(card.get("name") or ""),
                "score": round(score, 6),
                "matched_terms": matched_terms,
                "matched_functions": matched_functions,
                "matched_fields": matched_fields,
                "status": str(card.get("status") or ""),
                "source": str(card.get("source") or ""),
                "requires_verification": True,
            }
        )
    ranked.sort(key=lambda item: (-item["score"], item["id"]))
    # Не допускать несколько почти одинаковых названий в верхней выдаче.
    unique: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for item in ranked:
        normalized_name = knowledge_dedup.normalize_text(item["name"])
        if normalized_name in seen_names:
            continue
        seen_names.add(normalized_name)
        unique.append(item)
        if len(unique) >= limit:
            break
    return {
        "query": query,
        "query_functions": query_functions,
        "results": unique,
        "meta": {
            "fts5_used": fts_ids is not None,
            "fts5_available": fts5_available() if use_fts5_prefilter else None,
            "candidates": len(pool),
            "query_terms": query_terms,
            "note": "Кандидаты требуют проверки применимости и ограничений пользователем.",
        },
    }


def search_function_coverage(cards: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Сводка покрытия инженерных функций карточками каталога."""
    counts: Counter[str] = Counter()
    for card in cards:
        for key in card.get("function_keys", []) or []:
            counts[str(key)] += 1
    all_keys = engineering_functions.function_keys()
    return {
        "functions": dict(sorted(counts.items())),
        "covered": [key for key in all_keys if counts.get(key, 0) > 0],
        "uncovered": [key for key in all_keys if counts.get(key, 0) == 0],
    }
