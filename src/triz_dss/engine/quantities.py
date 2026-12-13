"""Извлечение чисел с единицами и явно заданными границами."""

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum


class Bound(Enum):
    UPPER_INCLUSIVE = "не более"
    UPPER_EXCLUSIVE = "менее"
    LOWER_INCLUSIVE = "не менее"
    LOWER_EXCLUSIVE = "более"
    UNSPECIFIED = "не определена"


@dataclass(frozen=True)
class Quantity:
    value: Decimal
    unit: str
    original: str
    start: int
    end: int
    bound: Bound = Bound.UNSPECIFIED


_UNITS = {"°c": "°C", "°с": "°C", "дб": "дБ", "квт": "кВт", "вт": "Вт", "мс": "мс", "с": "с", "мин": "мин", "ч": "ч",
          "мм": "мм", "см": "см", "м": "м", "кг": "кг", "г": "г", "мл": "мл", "л": "л", "руб": "руб.", "%": "%"}
_PATTERN = re.compile(
    r"(?<![\w.,])(?P<number>[+-]?\d+(?:[.,]\d+)?)\s*"
    r"(?P<unit>°[cс]|дб|квт|вт|мс|мин|мм|см|м|с|ч|кг|г|мл|л|руб\.?|%)(?![\w])", re.IGNORECASE,
)
_BOUNDS = (
    (re.compile(r"не\s+(?:более|больше|выше)\s*$", re.IGNORECASE), Bound.UPPER_INCLUSIVE),
    (re.compile(r"(?:менее|меньше|ниже)\s*$", re.IGNORECASE), Bound.UPPER_EXCLUSIVE),
    (re.compile(r"не\s+(?:менее|меньше|ниже)\s*$", re.IGNORECASE), Bound.LOWER_INCLUSIVE),
    (re.compile(r"(?:более|больше|выше)\s*$", re.IGNORECASE), Bound.LOWER_EXCLUSIVE),
)
# «Не допускать мощность более 100 Вт» означает верхнюю границу, а не нижнюю.
_LIMIT_NEGATION = re.compile(
    r"\b(?:не\s+допуска\w*|не\s+превыша\w*|избега\w*|"
    r"не\s+должн\w*\s+быть|не\s+следует|нельзя)\b",
    re.IGNORECASE,
)
_LIMIT_VERBS = re.compile(
    r"\b(?:не\s+допуска\w*|не\s+превыша\w*|избега\w*)\b",
    re.IGNORECASE,
)
_CONTRAST = re.compile(r"\b(?:но|однако|зато)\b", re.IGNORECASE)
_BOUND_START = re.compile(
    r"(?:не\s+)?(?:более|менее|больше|меньше|выше|ниже)\b",
    re.IGNORECASE,
)
_BOUND_INVERSION = {
    Bound.LOWER_EXCLUSIVE: Bound.UPPER_INCLUSIVE,
    Bound.UPPER_EXCLUSIVE: Bound.LOWER_INCLUSIVE,
}


def _clause_start(text: str, position: int, *, comma: bool = False) -> int:
    start = max(text.rfind(mark, 0, position) for mark in ".!?;") + 1
    if comma:
        comma_position = text.rfind(",", start, position)
        if comma_position >= start:
            tail = text[comma_position + 1:position].lstrip()
            if not _BOUND_START.match(tail):
                start = comma_position + 1
    return start


def _negated_limit(text: str, position: int) -> bool:
    """Отрицание предела в клаузе; противопоставление закрывает область действия."""
    clause = text[_clause_start(text, position):position]
    marker = _LIMIT_NEGATION.search(clause)
    return marker is not None and _CONTRAST.search(clause[marker.end():]) is None


def extract_quantities(text: str) -> list[Quantity]:
    """Границы распознаются только в непосредственно предшествующем контексте."""
    result = []
    for match in _PATTERN.finditer(text):
        try:
            value = Decimal(match.group("number").replace(",", "."))
        except InvalidOperation:
            continue
        prefix = text[max(0, match.start() - 24):match.start()]
        bound = Bound.UNSPECIFIED
        # Отрицательные сравнительные конструкции должны проверяться до обычных.
        for pattern, candidate in (_BOUNDS[0], _BOUNDS[2], _BOUNDS[1], _BOUNDS[3]):
            if pattern.search(prefix):
                bound = candidate
                break
        if bound in _BOUND_INVERSION and _negated_limit(text, match.start()):
            bound = _BOUND_INVERSION[bound]
        elif bound is Bound.UNSPECIFIED:
            start = _clause_start(text, match.start(), comma=True)
            clause = text[start:match.start()]
            if _LIMIT_VERBS.search(clause) and _CONTRAST.search(clause) is None:
                bound = Bound.UPPER_INCLUSIVE
        unit = _UNITS[match.group("unit").lower().rstrip(".")]
        result.append(Quantity(value, unit, match.group(), match.start(), match.end(), bound))
    return result
