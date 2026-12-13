"""Детерминированное сопоставление фраз без статистических моделей.

Порядок соответствует ТЗ §6.1: точная фраза, нормализованная фраза,
словарь синонимов и только затем нечёткое сравнение RapidFuzz. Нечёткий
порог настраивается и не применяется к отрицаниям автоматически.
"""

import re
from dataclasses import dataclass
from functools import lru_cache

from rapidfuzz import fuzz

DEFAULT_FUZZY_THRESHOLD = 0.85
_WORD = re.compile(r"[а-яёa-z0-9]+", re.IGNORECASE)

# Каноническая лемма → авторские варианты. Это неполный словарь, а
# проверяемая эвристика; пользовательские словари имеют приоритет выше.
SYNONYMS: dict[str, tuple[str, ...]] = {
    "производительность": ("быстродействие", "скорость работы", "скорость обработки"),
    "энергопотребление": ("расход энергии", "потребление энергии", "потребляемая мощность"),
    "надежность": ("безотказность", "долговечность"),
    "стоимость": ("затраты", "цена", "расходы", "издержки"),
    "шум": ("уровень шума", "громкость"),
    "сотрудники": ("персонал", "работники"),
    "масса": ("вес",),
    "температура": ("нагрев", "перегрев"),
    "время": ("длительность", "быстрота"),
    "ресурс": ("срок службы", "ресурс работы"),
    "память": ("оперативная память", "озу"),
    "сервер": ("серверная", "хост"),
    "процессор": ("цпу", "cpu"),
    "станок": ("оборудование", "агрегат"),
    "автомобиль": ("машина", "транспортное средство"),
    "фундамент": ("основание", "опора"),
    "урожай": ("урожайность", "сбор"),
    "склад": ("хранилище",),
    "пациент": ("больной",),
    "ученик": ("школьник", "обучающийся"),
}


def normalize_text(text: str) -> str:
    """Нижний регистр, ё→е, единые тире/кавычки и пробелы."""
    value = text.casefold().replace("ё", "е")
    value = value.replace("«", '"').replace("»", '"').replace("“", '"').replace("”", '"')
    value = value.replace("—", "-").replace("–", "-")
    return " ".join(value.split())


@lru_cache(maxsize=4096)
def variants(term: str) -> tuple[str, ...]:
    canonical = normalize_text(term)
    extra = SYNONYMS.get(canonical, ())
    return tuple(dict.fromkeys((canonical, *(normalize_text(item) for item in extra))))


@lru_cache(maxsize=4096)
def _phrase_pattern(phrase: str) -> re.Pattern[str]:
    words = [re.escape(item) for item in _WORD.findall(normalize_text(phrase))]
    if not words:
        return re.compile(r"$^")
    return re.compile(r"(?<![а-яёa-z0-9])" + r"\s+".join(words) + r"(?![а-яёa-z0-9])")


def _position(text: str, phrase: str) -> tuple[int, int] | None:
    match = _phrase_pattern(phrase).search(normalize_text(text))
    return (match.start(), match.end()) if match else None


def _fuzzy_position(
    text: str, phrase: str, threshold: float,
) -> tuple[int, int, float] | None:
    """Сравнить фразу с окнами той же длины; вернуть лучший допустимый вариант."""
    needle = normalize_text(phrase)
    needle_words = needle.split()
    if not needle_words:
        return None
    normalized = normalize_text(text)
    words = list(_WORD.finditer(normalized))
    best: tuple[int, int, float] | None = None
    sizes = {len(needle_words), max(1, len(needle_words) - 1), len(needle_words) + 1}
    for size in sorted(sizes):
        for start in range(len(words) - size + 1):
            window = words[start:start + size]
            candidate = " ".join(item.group() for item in window)
            score = fuzz.ratio(needle, candidate) / 100
            if score < threshold:
                continue
            match = (window[0].start(), window[-1].end(), score)
            if best is None or score > best[2]:
                best = match
    return best


@dataclass(frozen=True)
class TermMatch:
    canonical: str
    variant: str
    method: str
    confidence: float
    start: int
    end: int


def find_term(
    text: str, term: str, threshold: float = DEFAULT_FUZZY_THRESHOLD,
) -> TermMatch | None:
    """Найти термин по приоритету ТЗ; нечёткий поиск идёт последним."""
    raw = text
    canonical = normalize_text(term)
    if not canonical:
        return None
    for variant in variants(canonical):
        exact_match = re.search(
            r"(?<![а-яёa-z0-9])" + re.escape(variant) + r"(?![а-яёa-z0-9])", raw,
        )
        if exact_match is not None:
            method = "точное совпадение" if variant == canonical else "синоним"
            confidence = 1.0 if method == "точное совпадение" else 0.88
            return TermMatch(canonical, variant, method, confidence,
                             exact_match.start(), exact_match.end())
    for variant in variants(canonical):
        position = _position(raw, variant)
        if position is not None:
            method = "нормализованное совпадение" if variant == canonical else "синоним"
            confidence = 0.98 if variant == canonical else 0.88
            return TermMatch(canonical, variant, method, confidence, *position)
    fuzzy = _fuzzy_position(raw, canonical, threshold)
    if fuzzy is not None:
        start, end, score = fuzzy
        return TermMatch(canonical, canonical, "нечёткое совпадение",
                         round(score, 2), start, end)
    return None


def source_fragment(text: str, match: TermMatch) -> str:
    """Фрагмент исходного текста вокруг найденного совпадения."""
    if 0 <= match.start < match.end <= len(text):
        return text[match.start:match.end].strip()
    return match.variant
