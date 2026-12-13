"""Осторожное извлечение явных физических и обобщённых противоречий."""

import re
from collections.abc import Callable, Iterable

from triz_dss.domain.models import Contradiction
from triz_dss.engine.negation import negated_after, negated_tail

_PAIRS = (("жесткий", "гибкий"), ("горячий", "холодный"), ("большой", "маленький"))
_MODAL = re.compile(r"(?<!не )\bдолж\w*\s+быть\b", re.IGNORECASE)
_GENERAL = re.compile(
    r"\b(?P<verb>повысить|увеличить|улучшить|снизить|уменьшить|сократить)\s+"
    r"(?P<target>[^,.!?;]{1,120}?)\s+без\s+(?P<limit>[^,.!?;]{1,120})", re.IGNORECASE,
)
_NEGATION = frozenset({"не", "нет", "нельзя", "запрещено", "недопустимо"})


def detect_physical(text: str, lemmatize: Callable[[str], Iterable[str]]) -> list[Contradiction]:
    """Явные противоположные свойства и требование к одному объекту в одном предложении."""
    results = []
    for part in re.split(r"[.!?;]+", text):
        part = part.strip()
        if not part or _MODAL.search(part) is None:
            continue
        lemmas = {lemma.casefold().replace("ё", "е") for lemma in lemmatize(part)}
        if _NEGATION.intersection(lemmas):
            # Без синтаксического разбора область действия отрицания неясна.
            continue
        if "и" not in lemmas and "одновременно" not in lemmas:
            continue
        for first, second in _PAIRS:
            if first in lemmas and second in lemmas:
                results.append(Contradiction(kind="потенциальное физическое", improving=first,
                                             worsening=second, evidence=part))
    return results


def detect_general(text: str) -> list[Contradiction]:
    """Явная цель с конструкцией «без ...» — возможный конфликт, не доказанная причинность."""
    results = []
    for match in _GENERAL.finditer(text):
        prefix = text[max(0, match.start() - 40):match.start()].casefold()
        prefix = re.split(r"[,.!?;:]", prefix)[-1]
        preceding = re.findall(r"[а-яё]+", prefix)[-3:]
        if (_NEGATION.intersection(preceding) or negated_after(text, match.end())
                or negated_tail(match.group("limit"))):
            continue
        goal = f"{match.group('verb')} {match.group('target').strip()}"
        results.append(Contradiction(kind="потенциальное обобщённое", improving=goal,
                                     worsening=match.group("limit").strip(), evidence=match.group()))
    return results
