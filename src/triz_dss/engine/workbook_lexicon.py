"""Лексические совпадения книги являются предположениями, а не фактами правил."""

import re
from functools import lru_cache
from typing import Any

from triz_dss.engine.text import tokenize

_NEGATIONS = {"не", "без", "нельзя", "недопустимо", "запрещено"}


@lru_cache(maxsize=2048)
def _lemmas(phrase: str) -> tuple[str, ...]:
    return tuple(token.lemma.replace("ё", "е") for token in tokenize(phrase))


def match_workbook_lexicon(
    text: str, entries: list[dict[str, Any]], domain: object
) -> dict[str, tuple[str, ...]]:
    """Сопоставить последовательности лемм, сохраняя неоднозначность."""
    sentences = [_lemmas(part) for part in re.split(r"[.!?;]", text)]
    results: dict[str, set[tuple[int, int, int, str]]] = {kind: set() for kind in
                                                          ("object", "goal", "metric", "condition", "principle")}
    for entry in entries:
        phrase = entry["phrase"]
        kind = entry["kind"]
        if kind not in results or not isinstance(phrase, str) or not phrase.strip():
            continue
        if domain and entry.get("domain") and domain != entry["domain"]:
            continue
        needle = _lemmas(phrase)
        if not needle:
            continue
        for sentence_index, sentence in enumerate(sentences):
            for start in range(len(sentence) - len(needle) + 1):
                if sentence[start:start + len(needle)] != needle:
                    continue
                if kind == "goal" and _NEGATIONS.intersection(sentence[:start]):
                    continue
                results[kind].add((sentence_index, start, start + len(needle), phrase.casefold()))
    selected: dict[str, tuple[str, ...]] = {}
    for kind, matches in results.items():
        phrases = set()
        for sentence_index, start, end, phrase in matches:
            if any(other_sentence == sentence_index and other_start <= start and other_end >= end
                   and (other_start < start or other_end > end)
                   for other_sentence, other_start, other_end, _ in matches):
                continue
            phrases.add(phrase)
        selected[kind] = tuple(sorted(phrases))
    return selected
