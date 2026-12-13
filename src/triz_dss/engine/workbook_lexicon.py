"""Лексические совпадения книги являются предположениями, а не фактами правил."""

import re
from functools import lru_cache
from typing import Any

from triz_dss.engine.normalization import normalized_fact
from triz_dss.engine.text import tokenize

_NEGATIONS = {"не", "без", "вместо", "кроме", "нет", "нельзя", "недопустимо", "запрещено"}
_NEGATION_EXCEPTIONS = {"только", "просто", "лишь"}
_TRAILING_STEMS = ("нужн", "требова", "использова", "применя", "задействова")


def _preceded_by_negation(lemmas: tuple[str, ...]) -> bool:
    for index, lemma in enumerate(lemmas):
        if lemma in _NEGATIONS - {"не", "нет"}:
            return True
        if lemma == "не":
            if index + 1 < len(lemmas) and lemmas[index + 1] in _NEGATION_EXCEPTIONS:
                continue
            return True
        if lemma == "нет":
            return True
    return False


def _negated_after(lemmas: tuple[str, ...]) -> bool:
    for index, lemma in enumerate(lemmas):
        if lemma == "не":
            if index + 1 < len(lemmas) and lemmas[index + 1] in _NEGATION_EXCEPTIONS:
                continue
            if any(following.startswith(_TRAILING_STEMS) for following in lemmas[index + 1:index + 3]):
                return True
        if lemma == "нет" and index + 1 < len(lemmas) and lemmas[index + 1] == "необходимости":
            return True
    return False


@lru_cache(maxsize=32768)
def _lemmas(phrase: str) -> tuple[str, ...]:
    return tuple(token.lemma.replace("ё", "е") for token in tokenize(phrase))


def match_workbook_lexicon(
    text: str, entries: list[dict[str, Any]], domain: object,
    alias_domains: set[str] | None = None,
) -> dict[str, tuple[str, ...]]:
    """Сопоставить последовательности лемм, сохраняя неоднозначность."""
    sentences = [_lemmas(part) for part in re.split(r"[.!?;]", text)]
    results: dict[str, set[tuple[int, int, int, str]]] = {kind: set() for kind in
                                                          ("object", "goal", "metric", "condition", "principle")}
    origins: dict[tuple[int, int, int, str], set[str]] = {}
    for entry in entries:
        phrase = entry["phrase"]
        kind = entry["kind"]
        if kind not in results or not isinstance(phrase, str) or not phrase.strip():
            continue
        domain_name = normalized_fact(domain)
        related = entry.get("related", ())
        related_names = ({normalized_fact(item) for item in related}
                         if isinstance(related, (list, tuple, set, frozenset)) else set())
        if (domain_name and entry.get("domain")
                and domain_name != normalized_fact(entry["domain"])
                and domain_name not in related_names):
            continue
        needle = _lemmas(phrase)
        if not needle:
            continue
        for sentence_index, sentence in enumerate(sentences):
            for start in range(len(sentence) - len(needle) + 1):
                if sentence[start:start + len(needle)] != needle:
                    continue
                end = start + len(needle)
                if kind in {"goal", "object"} and (
                        _preceded_by_negation(sentence[:start])
                        or _negated_after(sentence[end:])):
                    continue
                canonical = entry.get("canonical", phrase).casefold()
                match = (sentence_index, start, end, canonical)
                results[kind].add(match)
                if kind == "object" and "canonical" in entry and entry.get("domain"):
                    origins.setdefault(match, set()).add(entry["domain"])
    selected: dict[str, tuple[str, ...]] = {}
    for kind, matches in results.items():
        phrases = set()
        for sentence_index, start, end, phrase in matches:
            if any(other_sentence == sentence_index and other_start <= start and other_end >= end
                   and (other_start < start or other_end > end)
                   for other_sentence, other_start, other_end, _ in matches):
                continue
            if alias_domains is not None and kind == "object":
                alias_domains.update(origins.get((sentence_index, start, end, phrase), ()))
            phrases.add(phrase)
        selected[kind] = tuple(sorted(phrases))
    return selected
