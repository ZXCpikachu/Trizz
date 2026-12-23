#!/usr/bin/env python3
"""Локальный поиск по карточкам TRIZ DSS: лексический, семантический и гибридный.

Лексический поиск использует токенизацию и стемминг tools/triz_context.py.
Семантический поиск использует компактную CPU ONNX-модель
intfloat/multilingual-e5-small (pinned snapshot, onnxruntime + tokenizers +
numpy только в изолированном окружении .local-ai/rag/venv). Гибридное
ранжирование объединяет оба списка через reciprocal rank fusion (RRF) по всем
типам карточек: правила, эффекты, приёмы, методы и механизмы.

Модуль импортируется без numpy/onnxruntime/tokenizers: тяжёлые зависимости
загружаются только при создании E5OnnxEmbedder. Кэш индекса — JSON по хешу
содержимого карточек и версии модели; сравнение lexical vs hybrid возможно на
одной и той же базе и одних и тех же запросах.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import triz_catalog
import triz_context

from triz_dss.infrastructure import engineering_functions

PROJECT_ROOT = TOOLS_DIR.parent
DEFAULT_MODEL_DIR = PROJECT_ROOT / ".local-ai" / "rag" / "models" / "multilingual-e5-small"
DEFAULT_CACHE_DIR = PROJECT_ROOT / ".local-ai" / "rag" / "cache"

MODEL_ID = "intfloat/multilingual-e5-small"
MODEL_REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
MODEL_FILE = "model_qint8_avx512_vnni.onnx"
TOKENIZER_FILE = "tokenizer.json"
MODEL_SHA256 = "dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88"
TOKENIZER_SHA256 = "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"
INDEX_FORMAT = "e5-multilingual-small-rrf-v1"
RRF_K = 60
QUERY_PREFIX = "query: "
PASSAGE_PREFIX = "passage: "
SUPPORTED_MODES = ("lexical", "semantic", "hybrid")


class SearchError(RuntimeError):
    """Явная ошибка поиска или подготовки модели."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_model_files(model_dir: Path = DEFAULT_MODEL_DIR) -> dict[str, Any]:
    """Проверить наличие и SHA-256 pinned snapshot модели и токенизатора."""
    model_dir = Path(model_dir)
    model_path = model_dir / MODEL_FILE
    tokenizer_path = model_dir / TOKENIZER_FILE
    missing = [str(path) for path in (model_path, tokenizer_path) if not path.is_file()]
    if missing:
        raise SearchError(
            "Не найдены файлы модели: "
            + ", ".join(missing)
            + ". Выполните tools/triz_rag.ps1 -PrepareOnly."
        )
    model_sha = _sha256_file(model_path)
    tokenizer_sha = _sha256_file(tokenizer_path)
    if model_sha != MODEL_SHA256:
        raise SearchError(
            f"SHA-256 модели не совпадает: получено {model_sha}, ожидалось {MODEL_SHA256}"
        )
    if tokenizer_sha != TOKENIZER_SHA256:
        raise SearchError(
            "SHA-256 токенизатора не совпадает: "
            f"получено {tokenizer_sha}, ожидалось {TOKENIZER_SHA256}"
        )
    return {
        "model_dir": str(model_dir),
        "model_file": MODEL_FILE,
        "model_sha256": model_sha,
        "tokenizer_file": TOKENIZER_FILE,
        "tokenizer_sha256": tokenizer_sha,
        "model_id": MODEL_ID,
        "revision": MODEL_REVISION,
    }


class E5OnnxEmbedder:
    """CPU-эмбеддер e5-small на ONNX: attention mask mean pooling и L2."""

    def __init__(
        self,
        model_dir: Path = DEFAULT_MODEL_DIR,
        *,
        max_length: int = 512,
        batch_size: int = 16,
        intra_op_threads: int | None = None,
    ) -> None:
        try:
            import numpy as np
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except ImportError as exc:  # pragma: no cover - проверяется в окружении пилота
            raise SearchError(
                "Для семантического поиска нужны numpy, onnxruntime и tokenizers "
                "в изолированном окружении .local-ai/rag/venv."
            ) from exc
        info = verify_model_files(model_dir)
        self._np = np
        self.model_dir = Path(model_dir)
        self.max_length = int(max_length)
        self.batch_size = max(1, int(batch_size))
        self.model_version = (
            f"{MODEL_ID}@{MODEL_REVISION}:{info['model_sha256'][:16]}:"
            f"{info['tokenizer_sha256'][:16]}"
        )
        self.model_info = info

        options = ort.SessionOptions()
        threads = intra_op_threads or min(8, os.cpu_count() or 1)
        options.intra_op_num_threads = max(1, int(threads))
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self._session = ort.InferenceSession(
            str(self.model_dir / MODEL_FILE),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        self._input_names = {item.name for item in self._session.get_inputs()}
        self._tokenizer = Tokenizer.from_file(str(self.model_dir / TOKENIZER_FILE))
        self._tokenizer.enable_truncation(max_length=self.max_length)
        pad_id = self._tokenizer.token_to_id("<pad>")
        self._pad_id = int(pad_id) if pad_id is not None else 1

    def _encode(self, texts: list[str]) -> list[Any]:
        if not texts:
            return []
        encodings = [self._tokenizer.encode(text) for text in texts]
        max_len = max(1, max(len(encoding.ids) for encoding in encodings))
        np = self._np
        input_ids = np.full((len(texts), max_len), self._pad_id, dtype=np.int64)
        attention_mask = np.zeros((len(texts), max_len), dtype=np.int64)
        for row, encoding in enumerate(encodings):
            length = len(encoding.ids)
            input_ids[row, :length] = encoding.ids
            attention_mask[row, :length] = encoding.attention_mask
        feeds: dict[str, Any] = {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
        }
        if "token_type_ids" in self._input_names:
            feeds["token_type_ids"] = np.zeros_like(input_ids)
        outputs = self._session.run(None, feeds)
        hidden = outputs[0]
        mask = attention_mask[..., None].astype(np.float32)
        summed = (hidden * mask).sum(axis=1)
        counts = np.maximum(mask.sum(axis=1), 1e-9)
        pooled = summed / counts
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        norms = np.maximum(norms, 1e-12)
        return (pooled / norms).astype(np.float32).tolist()

    def embed_queries(self, texts: Sequence[str]) -> list[list[float]]:
        return self._embed_with_prefix(QUERY_PREFIX, texts)

    def embed_passages(self, texts: Sequence[str]) -> list[list[float]]:
        return self._embed_with_prefix(PASSAGE_PREFIX, texts)

    def _embed_with_prefix(self, prefix: str, texts: Sequence[str]) -> list[list[float]]:
        values = [prefix + str(text) for text in texts]
        vectors: list[list[float]] = []
        for start in range(0, len(values), self.batch_size):
            batch = values[start : start + self.batch_size]
            vectors.extend(self._encode(batch))
        return vectors


def card_embedding_text(card: dict[str, Any]) -> str:
    kind_label = triz_catalog.KIND_LABELS.get(card["kind"], card["kind"])
    return f"{kind_label}: {card['name']}. {card['text']}"


def _to_vector(value: Any) -> list[float]:
    if hasattr(value, "tolist"):
        value = value.tolist()
    if not isinstance(value, (list, tuple)):
        raise SearchError("Эмбеддер вернул не последовательность чисел")
    return [float(item) for item in value]


def _normalize(vector: Sequence[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if norm <= 0.0:
        raise SearchError("Нулевой вектор эмбеддинга")
    return [value / norm for value in vector]


def _dot(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right):
        raise SearchError(f"Размерности эмбеддингов не совпадают: {len(left)} и {len(right)}")
    return sum(a * b for a, b in zip(left, right, strict=True))


_LEXICAL_INDEX_CACHE: dict[str, dict[str, Any]] = {}
_LEXICAL_CACHE_ORDER: list[str] = []
_LEXICAL_CACHE_LIMIT = 4


def _lexical_fingerprint(cards: list[dict[str, Any]]) -> str:
    digest = hashlib.sha256()
    for card in cards:
        digest.update(str(card.get("id", "")).encode("utf-8"))
        digest.update(b"\x1f")
        for item in card.get("fields", []) or []:
            if not isinstance(item, (list, tuple)) or len(item) < 2:
                continue
            digest.update(str(item[0]).encode("utf-8"))
            digest.update(b"\x1e")
            digest.update(str(item[1]).encode("utf-8"))
            digest.update(b"\x1d")
        digest.update(b"\x1c")
    return digest.hexdigest()


def _prepared_lexical_index(cards: list[dict[str, Any]]) -> dict[str, Any]:
    """Инвертированный индекс полей один раз на версию каталога."""
    key = _lexical_fingerprint(cards)
    cached = _LEXICAL_INDEX_CACHE.get(key)
    if cached is not None:
        return cached
    postings: dict[str, list[tuple[int, int, int]]] = {}
    field_weights: list[list[int]] = []
    function_keys: list[frozenset[str]] = []
    card_ids: list[str] = []
    for card_index, card in enumerate(cards):
        weights: list[int] = []
        for text, weight in card.get("fields", []) or []:
            tokens = triz_context.tokenize(str(text))
            if not tokens:
                continue
            field_index = len(weights)
            numeric_weight = int(weight)
            weights.append(numeric_weight)
            for token in set(tokens):
                postings.setdefault(token, []).append(
                    (card_index, field_index, numeric_weight)
                )
        field_weights.append(weights)
        function_keys.append(
            frozenset(str(key) for key in card.get("function_keys", []) or [])
        )
        card_ids.append(str(card.get("id", "")))
    index = {
        "tokens": tuple(sorted(postings)),
        "postings": {token: tuple(rows) for token, rows in postings.items()},
        "field_weights": field_weights,
        "function_keys": function_keys,
        "card_ids": card_ids,
    }
    if len(_LEXICAL_CACHE_ORDER) >= _LEXICAL_CACHE_LIMIT:
        old = _LEXICAL_CACHE_ORDER.pop(0)
        _LEXICAL_INDEX_CACHE.pop(old, None)
    _LEXICAL_INDEX_CACHE[key] = index
    _LEXICAL_CACHE_ORDER.append(key)
    return index


def lexical_ranking(query: str, cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Лексическое ранжирование по полям карточек с IDF и функциями.

    Инвертированный индекс токенов кэшируется по отпечатку содержимого;
    запрос не перебирает все слова всех полей базы.
    """
    terms = triz_context.query_terms(query)
    if not terms or not cards:
        return []
    query_functions = set(engineering_functions.classify_text(query))
    index = _prepared_lexical_index(cards)
    unique_tokens: tuple[str, ...] = index["tokens"]
    postings: dict[str, tuple[tuple[int, int, int], ...]] = index["postings"]
    term_hits: list[tuple[str, dict[int, set[int]]]] = []
    for term in terms:
        by_card: dict[int, set[int]] = {}
        for token in unique_tokens:
            if not triz_context.tokens_match(term, token):
                continue
            for card_index, field_index, _weight in postings.get(token, ()):
                by_card.setdefault(card_index, set()).add(field_index)
        term_hits.append((term, by_card))
    idf: dict[str, float] = {}
    for term, by_card in term_hits:
        document_frequency = len(by_card)
        idf[term] = math.log(
            (len(cards) + 1) / (document_frequency + 1)
        ) + 1.0
    scores: dict[int, float] = {}
    matched_fields: dict[int, set[int]] = {}
    first_field: dict[int, dict[int, int]] = {}
    weights_by_card = index["field_weights"]
    for term_index, (term, by_card) in enumerate(term_hits):
        term_idf = idf[term]
        for card_index, field_indexes in by_card.items():
            weights = weights_by_card[card_index]
            score = scores.get(card_index, 0.0)
            for field_index in field_indexes:
                score += weights[field_index] * term_idf
            scores[card_index] = score
            matched_fields.setdefault(card_index, set()).update(field_indexes)
            first_field.setdefault(card_index, {})[term_index] = min(field_indexes)
    function_keys = index["function_keys"]
    ranked: list[dict[str, Any]] = []
    for card_index, card in enumerate(cards):
        score = scores.get(card_index, 0.0)
        card_functions = function_keys[card_index]
        matched_functions = sorted(query_functions & card_functions)
        if matched_functions:
            score += 2.5 * len(matched_functions)
        if score > 0.0:
            order = first_field.get(card_index, {})
            matched = [
                terms[term_index]
                for term_index in sorted(order, key=lambda i: (order[i], i))
            ]
            ranked.append(
                {
                    "id": index["card_ids"][card_index],
                    "score": round(score, 6),
                    "matched_terms": matched,
                    "matched_functions": matched_functions,
                    "matched_fields": len(matched_fields.get(card_index, set())),
                }
            )
    ranked.sort(key=lambda item: (-item["score"], item["id"]))
    for rank, item in enumerate(ranked, start=1):
        item["rank"] = rank
    return ranked

def rrf_fuse(
    rankings: dict[str, Sequence[dict[str, Any]]],
    *,
    k: int = RRF_K,
    weights: dict[str, float] | None = None,
) -> list[dict[str, Any]]:
    """Reciprocal rank fusion: score(d) = sum_i w_i / (k + rank_i(d))."""
    if k <= 0:
        raise ValueError("Параметр k в RRF должен быть положительным")
    fused: dict[str, dict[str, Any]] = {}
    for name, ranking in rankings.items():
        weight = 1.0 if weights is None else float(weights.get(name, 1.0))
        for rank, item in enumerate(ranking, start=1):
            card_id = str(item["id"])
            entry = fused.setdefault(
                card_id, {"id": card_id, "score": 0.0, "components": {}}
            )
            contribution = weight / (k + rank)
            entry["score"] += contribution
            entry["components"][name] = {
                "rank": rank,
                "score": item.get("score"),
                "contribution": contribution,
            }
    ordered = sorted(fused.values(), key=lambda entry: (-entry["score"], entry["id"]))
    for rank, entry in enumerate(ordered, start=1):
        entry["rank"] = rank
        entry["score"] = round(entry["score"], 8)
    return ordered


def content_hash(cards: list[dict[str, Any]], model_version: str) -> str:
    payload = {
        "format": INDEX_FORMAT,
        "model_version": model_version,
        "cards": [[card["id"], card_embedding_text(card)] for card in cards],
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _valid_cached_index(
    data: Any,
    *,
    digest: str,
    model_version: str,
    cards: list[dict[str, Any]],
) -> bool:
    if not isinstance(data, dict):
        return False
    if data.get("format") != INDEX_FORMAT or data.get("content_hash") != digest:
        return False
    if data.get("model_version") != model_version:
        return False
    ids = data.get("ids")
    vectors = data.get("vectors")
    expected_ids = [card["id"] for card in cards]
    if ids != expected_ids or not isinstance(vectors, list) or len(vectors) != len(cards):
        return False
    dimension: int | None = None
    for vector in vectors:
        if not isinstance(vector, list) or not vector:
            return False
        if dimension is None:
            dimension = len(vector)
        elif len(vector) != dimension:
            return False
    return True


def load_or_build_index(
    cards: list[dict[str, Any]],
    embedder: Any,
    *,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Загрузить кэш индекса по хешу содержимого и версии модели или построить его."""
    model_version = str(getattr(embedder, "model_version", "unknown"))
    digest = content_hash(cards, model_version)
    cache_dir = Path(cache_dir)
    cache_path = cache_dir / f"index-{digest[:24]}.json"
    if use_cache and cache_path.is_file():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cached = None
        if _valid_cached_index(
            cached, digest=digest, model_version=model_version, cards=cards
        ):
            return {
                "ids": list(cached["ids"]),
                "vectors": cached["vectors"],
                "cache_hit": True,
                "cache_path": str(cache_path),
                "content_hash": digest,
                "model_version": model_version,
                "dimension": len(cached["vectors"][0]) if cached["vectors"] else 0,
            }
    raw_vectors = embedder.embed_passages([card_embedding_text(card) for card in cards])
    if len(raw_vectors) != len(cards):
        raise SearchError(
            f"Эмбеддер вернул {len(raw_vectors)} векторов для {len(cards)} карточек"
        )
    vectors = [_normalize(_to_vector(vector)) for vector in raw_vectors]
    dimension = len(vectors[0]) if vectors else 0
    if any(len(vector) != dimension for vector in vectors):
        raise SearchError("Эмбеддер вернул векторы разной размерности")
    index = {
        "format": INDEX_FORMAT,
        "content_hash": digest,
        "model_version": model_version,
        "ids": [card["id"] for card in cards],
        "vectors": vectors,
    }
    if use_cache:
        cache_dir.mkdir(parents=True, exist_ok=True)
        tmp_path = cache_path.with_name(
            f".{cache_path.name}.{os.getpid()}.tmp"
        )
        tmp_path.write_text(
            json.dumps(index, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        os.replace(tmp_path, cache_path)
    return {
        "ids": index["ids"],
        "vectors": vectors,
        "cache_hit": False,
        "cache_path": str(cache_path) if use_cache else None,
        "content_hash": digest,
        "model_version": model_version,
        "dimension": dimension,
    }


def _semantic_from_index(
    query: str,
    cards: list[dict[str, Any]],
    index: dict[str, Any],
    embedder: Any,
) -> list[dict[str, Any]]:
    query_vectors = embedder.embed_queries([query])
    if len(query_vectors) != 1:
        raise SearchError("Эмбеддер должен вернуть один вектор для запроса")
    query_vector = _normalize(_to_vector(query_vectors[0]))
    positions = {card_id: position for position, card_id in enumerate(index["ids"])}
    ranked: list[dict[str, Any]] = []
    for card in cards:
        position = positions.get(card["id"])
        if position is None:
            raise SearchError(f"В индексе нет карточки {card['id']}")
        score = _dot(query_vector, index["vectors"][position])
        ranked.append({"id": card["id"], "score": round(float(score), 6)})
    ranked.sort(key=lambda item: (-item["score"], item["id"]))
    for rank, item in enumerate(ranked, start=1):
        item["rank"] = rank
    return ranked


def _enrich_results(
    ordered: list[dict[str, Any]],
    cards_by_id: dict[str, dict[str, Any]],
    *,
    lexical_by_id: dict[str, dict[str, Any]],
    semantic_by_id: dict[str, dict[str, Any]],
    score_key: str,
    rrf: bool = False,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    type_counters: dict[str, int] = {}
    for entry in ordered:
        card_id = entry["id"]
        card = cards_by_id.get(card_id)
        if card is None:
            continue
        lexical = lexical_by_id.get(card_id)
        semantic = semantic_by_id.get(card_id)
        kind = card["kind"]
        type_counters[kind] = type_counters.get(kind, 0) + 1
        results.append(
            {
                "id": card_id,
                "kind": kind,
                "name": card["name"],
                "score": entry.get(score_key, entry.get("score")),
                "rank": entry.get("rank"),
                "type_rank": type_counters[kind],
                "lexical_rank": lexical.get("rank") if lexical else None,
                "lexical_score": lexical.get("score") if lexical else None,
                "semantic_rank": semantic.get("rank") if semantic else None,
                "semantic_score": semantic.get("score") if semantic else None,
                "rrf_score": entry.get("score") if rrf else None,
                "matched_terms": lexical.get("matched_terms", []) if lexical else [],
            }
        )
    return results


def _search_with_index(
    query: str,
    cards: list[dict[str, Any]],
    mode: str,
    *,
    index: dict[str, Any] | None,
    embedder: Any,
    rrf_k: int = RRF_K,
) -> list[dict[str, Any]]:
    if mode not in SUPPORTED_MODES:
        raise ValueError(f"Неизвестный режим поиска: {mode}")
    cards_by_id = triz_catalog.cards_by_id(cards)
    lexical = lexical_ranking(query, cards) if mode in {"lexical", "hybrid"} else []
    semantic: list[dict[str, Any]] = []
    if mode in {"semantic", "hybrid"}:
        if embedder is None or index is None:
            raise SearchError("Для семантического или гибридного поиска нужен эмбеддер")
        semantic = _semantic_from_index(query, cards, index, embedder)
    lexical_by_id = {item["id"]: item for item in lexical}
    semantic_by_id = {item["id"]: item for item in semantic}
    if mode == "lexical":
        ordered = lexical
        score_key = "score"
    elif mode == "semantic":
        ordered = semantic
        score_key = "score"
    else:
        fused = rrf_fuse({"lexical": lexical, "semantic": semantic}, k=rrf_k)
        ordered = fused
        score_key = "score"
    return _enrich_results(
        ordered,
        cards_by_id,
        lexical_by_id=lexical_by_id,
        semantic_by_id=semantic_by_id,
        score_key=score_key,
        rrf=mode == "hybrid",
    )


def _index_meta(index: dict[str, Any] | None) -> dict[str, Any]:
    if index is None:
        return {"used": False}
    return {
        "used": True,
        "cache_hit": bool(index.get("cache_hit")),
        "cache_path": index.get("cache_path"),
        "content_hash": index.get("content_hash"),
        "model_version": index.get("model_version"),
        "dimension": index.get("dimension"),
    }


def search_cards(
    query: str,
    cards: list[dict[str, Any]],
    mode: str = "hybrid",
    *,
    embedder: Any = None,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    use_cache: bool = True,
    limit: int | None = None,
    rrf_k: int = RRF_K,
) -> dict[str, Any]:
    """Поиск по карточкам в одном из режимов: lexical, semantic или hybrid."""
    index = None
    if mode in {"semantic", "hybrid"}:
        if embedder is None:
            raise SearchError(f"Для режима {mode} нужен эмбеддер")
        index = load_or_build_index(
            cards, embedder, cache_dir=cache_dir, use_cache=use_cache
        )
    results = _search_with_index(
        query, cards, mode, index=index, embedder=embedder, rrf_k=rrf_k
    )
    if limit is not None:
        results = results[: max(0, int(limit))]
    return {
        "query": query,
        "mode": mode,
        "results": results,
        "meta": _index_meta(index),
    }


def search_queries(
    queries: Sequence[str],
    cards: list[dict[str, Any]],
    mode: str = "hybrid",
    *,
    embedder: Any = None,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    use_cache: bool = True,
    limit: int | None = None,
    rrf_k: int = RRF_K,
) -> dict[str, Any]:
    """Поиск по нескольким формулировкам и объединение списков через RRF."""
    unique_queries: list[str] = []
    for query in queries:
        cleaned = " ".join(str(query).split())
        if cleaned and cleaned not in unique_queries:
            unique_queries.append(cleaned)
    if not unique_queries:
        raise SearchError("Нет поисковых формулировок")
    index = None
    if mode in {"semantic", "hybrid"}:
        if embedder is None:
            raise SearchError(f"Для режима {mode} нужен эмбеддер")
        index = load_or_build_index(
            cards, embedder, cache_dir=cache_dir, use_cache=use_cache
        )
    per_query: dict[str, list[dict[str, Any]]] = {}
    for query in unique_queries:
        per_query[query] = _search_with_index(
            query, cards, mode, index=index, embedder=embedder, rrf_k=rrf_k
        )
    if len(unique_queries) == 1:
        aggregated = [
            dict(item, query_ranks={unique_queries[0]: item["rank"]})
            for item in per_query[unique_queries[0]]
        ]
    else:
        fused = rrf_fuse(
            {f"q{index + 1}": per_query[query] for index, query in enumerate(unique_queries)},
            k=rrf_k,
        )
        cards_by_id = triz_catalog.cards_by_id(cards)
        aggregated = []
        type_counters: dict[str, int] = {}
        for entry in fused:
            card = cards_by_id.get(entry["id"])
            if card is None:
                continue
            query_ranks: dict[str, int] = {}
            best_query = ""
            best_rank = 10**9
            for index_no, query in enumerate(unique_queries, start=1):
                component = entry["components"].get(f"q{index_no}")
                if component:
                    query_ranks[query] = component["rank"]
                    if component["rank"] < best_rank:
                        best_rank = component["rank"]
                        best_query = query
            best_item = next(
                item for item in per_query[best_query] if item["id"] == entry["id"]
            )
            kind = card["kind"]
            type_counters[kind] = type_counters.get(kind, 0) + 1
            aggregated.append(
                {
                    "id": entry["id"],
                    "kind": kind,
                    "name": card["name"],
                    "score": entry["score"],
                    "rank": entry["rank"],
                    "type_rank": type_counters[kind],
                    "lexical_rank": best_item.get("lexical_rank"),
                    "lexical_score": best_item.get("lexical_score"),
                    "semantic_rank": best_item.get("semantic_rank"),
                    "semantic_score": best_item.get("semantic_score"),
                    "rrf_score": entry["score"],
                    "matched_terms": best_item.get("matched_terms", []),
                    "query_ranks": query_ranks,
                    "best_query": best_query,
                }
            )
    if limit is not None:
        aggregated = aggregated[: max(0, int(limit))]
    return {
        "queries": unique_queries,
        "mode": mode,
        "results": aggregated,
        "per_query": {
            query: items[:10] for query, items in per_query.items()
        },
        "meta": _index_meta(index),
        "rrf_k": rrf_k,
    }


def build_default_embedder(model_dir: Path = DEFAULT_MODEL_DIR) -> E5OnnxEmbedder:
    return E5OnnxEmbedder(model_dir)


def _format_result_line(item: dict[str, Any], show_kind: bool = True) -> str:
    kind = triz_catalog.KIND_LABELS.get(item.get("kind", ""), item.get("kind", ""))
    prefix = f"[{kind}] " if show_kind else ""
    ranks = []
    if item.get("lexical_rank") is not None:
        ranks.append(f"lex={item['lexical_rank']}")
    if item.get("semantic_rank") is not None:
        ranks.append(f"sem={item['semantic_rank']}")
    suffix = f" ({', '.join(ranks)})" if ranks else ""
    return f"{item['rank']}. {prefix}{item['id']} — {item['name']}{suffix}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Локальный поиск по карточкам TRIZ DSS (lexical / semantic / hybrid)"
    )
    parser.add_argument("--query", action="append", required=True, help="Поисковый запрос")
    parser.add_argument(
        "--mode",
        choices=["lexical", "semantic", "hybrid", "compare"],
        default="compare",
    )
    parser.add_argument("--limit", type=int, default=8)
    parser.add_argument("--rrf-k", type=int, default=RRF_K)
    parser.add_argument("--model-dir", default=str(DEFAULT_MODEL_DIR))
    parser.add_argument("--cache-dir", default=str(DEFAULT_CACHE_DIR))
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    cards = triz_catalog.build_cards()
    embedder = None
    try:
        if args.mode in {"semantic", "hybrid", "compare"}:
            embedder = E5OnnxEmbedder(Path(args.model_dir))
        output: dict[str, Any] = {"queries": []}
        for query in args.query:
            if args.mode == "compare":
                lexical = search_cards(
                    query, cards, "lexical", limit=args.limit, rrf_k=args.rrf_k
                )
                hybrid = search_cards(
                    query,
                    cards,
                    "hybrid",
                    embedder=embedder,
                    cache_dir=Path(args.cache_dir),
                    use_cache=not args.no_cache,
                    limit=args.limit,
                    rrf_k=args.rrf_k,
                )
                output["queries"].append(
                    {
                        "query": query,
                        "lexical": lexical["results"],
                        "hybrid": hybrid["results"],
                        "hybrid_meta": hybrid["meta"],
                    }
                )
            else:
                result = search_cards(
                    query,
                    cards,
                    args.mode,
                    embedder=embedder,
                    cache_dir=Path(args.cache_dir),
                    use_cache=not args.no_cache,
                    limit=args.limit,
                    rrf_k=args.rrf_k,
                )
                output["queries"].append(result)
    except (SearchError, ValueError) as exc:
        print(f"Ошибка поиска: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0
    for entry in output["queries"]:
        print(f"Запрос: {entry['query']}")
        if args.mode == "compare":
            print("  Лексический:")
            for item in entry["lexical"]:
                print("    " + _format_result_line(item))
            print("  Гибридный (RRF):")
            for item in entry["hybrid"]:
                print("    " + _format_result_line(item))
            meta = entry["hybrid_meta"]
            print(
                f"  Индекс: cache_hit={meta.get('cache_hit')}, "
                f"content_hash={str(meta.get('content_hash'))[:16]}…"
            )
        else:
            for item in entry["results"]:
                print("  " + _format_result_line(item))
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
