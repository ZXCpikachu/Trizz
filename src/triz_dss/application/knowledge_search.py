"""Детерминированный функциональный поиск по знаниям без GPU и интернета.

Использует нормализацию/стемминг, BM25-подобное ранжирование по полям карточки,
инвертированный индекс (кэшируется по отпечатку содержимого каталога) и
классификацию инженерных функций. При наличии SQLite FTS5 остаётся доступным
как отдельная проверка совместимости, но на горячем пути не перестраивается.
Результат — кандидаты для проверки, а не подтверждение применимости.
"""

from __future__ import annotations

import bisect
import hashlib
import math
import re
import sqlite3
from collections import Counter, OrderedDict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from triz_dss.infrastructure import engineering_functions, knowledge_dedup

_TOKEN_RE = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+")

_FUNCTION_MATCH_BASE = 12.0
_FUNCTION_COVERAGE_BONUS = 8.0


# Служебные и общие глаголы формулировки задачи не несут технического
# признака: функцию определяют классификатор функций и тип задачи, а поиск
# должен опираться на объект, параметр, физический процесс и ограничение.
_SEARCH_STOP_STEMS = frozenset(
    {
        "под", "над", "при", "про", "определ", "най", "измер", "замер",
        "обнаруж", "выяв", "провер", "оцен", "обеспеч", "создат", "сниз",
        "повыс", "увелич", "уменьш", "устран", "локализ", "диагност",
        "контролир", "работ", "ограничен", "услови", "задач", "необходим",
        "требу", "возмож", "должен", "нужно", "использ", "примен", "позвол",
        "случа", "котор", "этот", "эта", "эти", "его", "ее", "их", "она",
        "они", "оно", "только", "также", "еще", "уже", "после", "перед",
        "через", "между", "если", "чем", "когда", "чтобы", "свой", "свои",
    }
)


def _terms(text: str) -> list[str]:
    return [
        term
        for term in knowledge_dedup.stem_words(text)
        if term not in _SEARCH_STOP_STEMS
    ]


def _match(left: str, right: str) -> bool:
    if left == right:
        return True
    shortest = min(len(left), len(right))
    # Префиксное совпадение только для достаточно длинных основ: короткая
    # основа «зон» не должна совпадать с «зонд» (ложное сходство).
    return shortest >= 4 and (left.startswith(right) or right.startswith(left))


def fts5_available() -> bool:
    try:
        with sqlite3.connect(":memory:") as connection:
            connection.execute("CREATE VIRTUAL TABLE t USING fts5(x)")
        return True
    except sqlite3.Error:
        return False


def _fts5_ids(query: str, cards: Sequence[Mapping[str, Any]]) -> set[str] | None:
    """Вернуть ID-кандидаты через FTS5 или None, если FTS5 недоступен.

    Вспомогательная функция для диагностики/совместимости; основной поиск
    использует кэшированный инвертированный индекс.
    """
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


_FIELD_TOKEN_CACHE: dict[str, tuple[str, tuple[tuple[tuple[str, ...], float], ...]]] = {}


def _card_field_signature(card: Mapping[str, Any]) -> str:
    digest = hashlib.sha256()
    fields = card.get("fields", []) or []
    if fields:
        for item in fields:
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                digest.update(str(item[0]).encode("utf-8"))
                digest.update(b"\x1f")
                digest.update(str(item[1]).encode("utf-8"))
                digest.update(b"\x1e")
    else:
        for key in ("name", "summary", "text"):
            digest.update(str(card.get(key) or "").encode("utf-8"))
            digest.update(b"\x1f")
    return digest.hexdigest()


def _card_field_tokens(
    card: Mapping[str, Any],
) -> tuple[tuple[tuple[str, ...], float], ...]:
    cache_key = str(card.get("id") or "")
    signature = _card_field_signature(card)
    if cache_key:
        cached = _FIELD_TOKEN_CACHE.get(cache_key)
        if cached is not None and cached[0] == signature:
            return cached[1]
    fields: list[tuple[tuple[str, ...], float]] = []
    for item in card.get("fields", []) or []:
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            text, weight = item[0], item[1]
            try:
                numeric_weight = float(weight)
            except (TypeError, ValueError):
                numeric_weight = 1.0
            tokens = tuple(_terms(str(text)))
            if tokens:
                fields.append((tokens, max(0.1, numeric_weight)))
    if not fields:
        tokens = tuple(
            _terms(
                " ".join(
                    str(card.get(key) or "")
                    for key in ("name", "summary", "text")
                )
            )
        )
        fields = [(tokens, 1.0)] if tokens else []
    frozen = tuple(fields)
    if cache_key:
        if len(_FIELD_TOKEN_CACHE) >= 8192:
            _FIELD_TOKEN_CACHE.clear()
        _FIELD_TOKEN_CACHE[cache_key] = (signature, frozen)
    return frozen


def _catalog_fingerprint(cards: Sequence[Mapping[str, Any]]) -> str:
    digest = hashlib.sha256()
    for card in cards:
        digest.update(str(card.get("id") or "").encode("utf-8"))
        digest.update(b"\x1f")
        digest.update(str(card.get("kind") or "").encode("utf-8"))
        digest.update(b"\x1f")
        digest.update(str(card.get("name") or "").encode("utf-8"))
        digest.update(b"\x1f")
        for key in card.get("function_keys", []) or []:
            digest.update(str(key).encode("utf-8"))
            digest.update(b",")
        digest.update(b"\x1e")
        for text, weight in _card_field_tokens(card):
            digest.update(str(weight).encode("utf-8"))
            digest.update(b":")
            digest.update(" ".join(text).encode("utf-8"))
            digest.update(b"\x1d")
        digest.update(b"\x1c")
    return digest.hexdigest()


@dataclass(frozen=True)
class _CatalogIndex:
    fingerprint: str
    cards: tuple[Mapping[str, Any], ...]
    fields: tuple[tuple[tuple[tuple[str, ...], float], ...], ...]
    function_keys: tuple[frozenset[str], ...]
    postings: Mapping[str, frozenset[int]]
    sorted_tokens: tuple[str, ...]

    def candidates_for(self, terms: Sequence[str]) -> set[int]:
        matched: set[int] = set()
        tokens = self.sorted_tokens
        for term in terms:
            if not term:
                continue
            if term in self.postings:
                matched.update(self.postings[term])
            if len(term) < 4:
                continue
            start = bisect.bisect_left(tokens, term)
            index = start
            while index < len(tokens) and tokens[index].startswith(term):
                matched.update(self.postings[tokens[index]])
                index += 1
            # Обратное префиксное совпадение: токен карточки короче запроса.
            for length in range(4, len(term)):
                if term[:length] in self.postings:
                    matched.update(self.postings[term[:length]])
        return matched


_INDEX_CACHE: OrderedDict[str, _CatalogIndex] = OrderedDict()
_INDEX_CACHE_LIMIT = 4


def clear_search_caches() -> None:
    """Сбросить кэши (для тестов и явной реиндексации после импорта)."""
    _FIELD_TOKEN_CACHE.clear()
    _INDEX_CACHE.clear()


def _build_index(cards: Sequence[Mapping[str, Any]]) -> _CatalogIndex:
    fields: list[tuple[tuple[tuple[str, ...], float], ...]] = []
    function_keys: list[frozenset[str]] = []
    postings_sets: dict[str, set[int]] = {}
    for index, card in enumerate(cards):
        card_fields = _card_field_tokens(card)
        fields.append(card_fields)
        function_keys.append(
            frozenset(str(key) for key in card.get("function_keys", []) or [])
        )
        for tokens, _weight in card_fields:
            for token in set(tokens):
                postings_sets.setdefault(token, set()).add(index)
    return _CatalogIndex(
        fingerprint="",
        cards=tuple(cards),
        fields=tuple(fields),
        function_keys=tuple(function_keys),
        postings={token: frozenset(ids) for token, ids in postings_sets.items()},
        sorted_tokens=tuple(sorted(postings_sets)),
    )


def _index_for_cards(cards: Sequence[Mapping[str, Any]]) -> tuple[_CatalogIndex, bool]:
    fingerprint = _catalog_fingerprint(cards)
    cached = _INDEX_CACHE.get(fingerprint)
    if cached is not None:
        _INDEX_CACHE.move_to_end(fingerprint)
        return cached, True
    index = _build_index(cards)
    index = _CatalogIndex(
        fingerprint=fingerprint,
        cards=index.cards,
        fields=index.fields,
        function_keys=index.function_keys,
        postings=index.postings,
        sorted_tokens=index.sorted_tokens,
    )
    _INDEX_CACHE[fingerprint] = index
    _INDEX_CACHE.move_to_end(fingerprint)
    while len(_INDEX_CACHE) > _INDEX_CACHE_LIMIT:
        _INDEX_CACHE.popitem(last=False)
    return index, False


def search_knowledge(
    query: str,
    cards: Sequence[Mapping[str, Any]],
    *,
    limit: int = 5,
    kinds: Iterable[str] | None = None,
    use_fts5_prefilter: bool = True,
) -> dict[str, Any]:
    """Найти и ранжировать кандидатов знаний по BM25 и инженерным функциям.

    Индекс строится один раз на отпечаток содержимого каталога; при изменении
    карточек (импорт, отключение, правка алиасов) отпечаток меняется и индекс
    перестраивается. Полный перебор базы на каждый запрос не выполняется.
    """
    query = " ".join(str(query or "").split())
    if not query or limit < 1:
        return {
            "query": query,
            "results": [],
            "query_functions": [],
            "meta": {"fts5_used": False, "candidates": 0, "prefilter": "none"},
        }
    query_functions = engineering_functions.classify_text(query)
    query_terms = list(dict.fromkeys(_terms(query)))
    if not query_terms:
        return {
            "query": query,
            "results": [],
            "query_functions": query_functions,
            "meta": {"fts5_used": False, "candidates": 0, "prefilter": "inverted_index"},
        }
    index, cache_hit = _index_for_cards(cards)
    kind_filter = set(kinds) if kinds is not None else None
    allowed_indices = {
        position
        for position, card in enumerate(index.cards)
        if card.get("id")
        and (kind_filter is None or str(card.get("kind")) in kind_filter)
    }
    if not allowed_indices:
        return {
            "query": query,
            "results": [],
            "query_functions": query_functions,
            "meta": {
                "fts5_used": False,
                "candidates": 0,
                "prefilter": "inverted_index",
                "index_cache_hit": cache_hit,
            },
        }
    if use_fts5_prefilter:
        candidate_indices = index.candidates_for(query_terms) & allowed_indices
        prefilter = "inverted_index"
    else:
        candidate_indices = allowed_indices
        prefilter = "none"
    if not candidate_indices:
        return {
            "query": query,
            "results": [],
            "query_functions": query_functions,
            "meta": {
                "fts5_used": False,
                "fts5_available": fts5_available(),
                "prefilter": prefilter,
                "candidates": 0,
                "query_terms": query_terms,
                "index_cache_hit": cache_hit,
                "note": "Совпадений по лексическим признакам нет.",
            },
        }
    pool = sorted(
        candidate_indices,
        key=lambda position: str(index.cards[position].get("id") or ""),
    )
    doc_count = len(pool)
    average_len = sum(
        sum(len(tokens) for tokens, _ in index.fields[position])
        for position in pool
    ) / max(1, doc_count)
    if average_len <= 0:
        average_len = 1.0

    # df считается только по кандидатам, прошедшим предфильтр.
    idf: dict[str, float] = {}
    for term in query_terms:
        df = 0
        for position in pool:
            if any(
                any(_match(term, token) for token in tokens)
                for tokens, _weight in index.fields[position]
            ):
                df += 1
        idf[term] = math.log(1.0 + (doc_count - df + 0.5) / (df + 0.5))

    ranked: list[dict[str, Any]] = []
    for position in pool:
        card = index.cards[position]
        fields = index.fields[position]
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
                    denominator = tf + 1.2 * (0.25 + 0.75 * doc_length / average_len)
                    score += (
                        weight
                        * idf.get(term, 0.0)
                        * (tf * 2.2 / max(denominator, 0.1))
                    )
                    if term not in matched_terms:
                        matched_terms.append(term)
            if field_matches:
                matched_fields += 1
        card_functions = index.function_keys[position]
        matched_functions = [
            key for key in query_functions if key in card_functions
        ]
        if matched_functions:
            score += _FUNCTION_MATCH_BASE * len(matched_functions)
            score += _FUNCTION_COVERAGE_BONUS * (
                len(matched_functions) / max(1, len(query_functions))
            )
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
            "fts5_used": False,
            "fts5_available": fts5_available() if use_fts5_prefilter else None,
            "prefilter": prefilter,
            "candidates": len(pool),
            "query_terms": query_terms,
            "index_cache_hit": cache_hit,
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
    missing = sorted(set(all_keys) - set(counts))
    return {
        "functions": dict(sorted(counts.items())),
        "covered": sorted(counts),
        "missing": missing,
        "uncovered": missing,
        "cards": len(cards),
    }
