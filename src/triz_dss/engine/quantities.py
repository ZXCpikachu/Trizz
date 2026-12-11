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
        unit = _UNITS[match.group("unit").lower().rstrip(".")]
        result.append(Quantity(value, unit, match.group(), match.start(), match.end(), bound))
    return result
