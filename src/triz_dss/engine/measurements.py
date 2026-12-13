"""Явные числовые ограничения и измерения конкретного варианта."""

import re
from dataclasses import dataclass, replace
from decimal import Decimal
from typing import Final

from triz_dss.domain.models import AnalysisSession
from triz_dss.engine.constraints import Requirement, textual_requirements
from triz_dss.engine.quantities import Bound, Quantity, extract_quantities


@dataclass(frozen=True)
class Measure:
    key: str
    label: str
    unit: str

MEASURES: Final = {
    "noise_db": Measure("noise_db", "Уровень шума", "дБ"),
    "temperature_c": Measure("temperature_c", "Температура", "°C"),
    "power_w": Measure("power_w", "Мощность", "Вт"),
    "cost_rub": Measure("cost_rub", "Стоимость", "руб."),
    "duration_s": Measure("duration_s", "Время", "с"),
    "length_m": Measure("length_m", "Длина", "м"),
    "volume_l": Measure("volume_l", "Объём", "л"),
    "mass_kg": Measure("mass_kg", "Масса", "кг"),
}

_DUTY = r"(?:(?:не\s+)?должн\w*\s+быть\s*)?"
_NAMES = {
    "noise_db": re.compile(r"\b(?:уровень шума|шум)\s+" + _DUTY + r"$", re.IGNORECASE),
    "temperature_c": re.compile(r"\bтемпература(?: процессора)?\s+" + _DUTY + r"$", re.IGNORECASE),
    "power_w": re.compile(r"\b(?:мощность|мощности)\s+" + _DUTY + r"$", re.IGNORECASE),
    "cost_rub": re.compile(r"\b(?:бюджет|стоимость|стоимости|затраты|затрат)\s+" + _DUTY + r"$", re.IGNORECASE),
    "duration_s": re.compile(r"\b(?:срок|время|времени|длительность|длительности)\s+" + _DUTY + r"$", re.IGNORECASE),
    "length_m": re.compile(r"\b(?:длина|длины)\s+" + _DUTY + r"$", re.IGNORECASE),
    "volume_l": re.compile(r"\bобъ[её]м(?:а)?\s+" + _DUTY + r"$", re.IGNORECASE),
    "mass_kg": re.compile(r"\b(?:масса|массы|вес|веса)\s+" + _DUTY + r"$", re.IGNORECASE),
}
_UNITS = {
    "noise_db": {"дБ": Decimal(1)}, "temperature_c": {"°C": Decimal(1)},
    "power_w": {"Вт": Decimal(1), "кВт": Decimal(1000)},
    "cost_rub": {"руб.": Decimal(1)},
    "duration_s": {"мс": Decimal("0.001"), "с": Decimal(1), "мин": Decimal(60), "ч": Decimal(3600)},
    "length_m": {"мм": Decimal("0.001"), "см": Decimal("0.01"), "м": Decimal(1)},
    "volume_l": {"мл": Decimal("0.001"), "л": Decimal(1)},
    "mass_kg": {"г": Decimal("0.001"), "кг": Decimal(1)},
}
_OPERATORS = {Bound.UPPER_INCLUSIVE: "lte", Bound.UPPER_EXCLUSIVE: "lt",
              Bound.LOWER_INCLUSIVE: "gte", Bound.LOWER_EXCLUSIVE: "gt"}
_BOUND_END = re.compile(r"(?:не\s+(?:более|больше|выше|менее|меньше|ниже)|"
                        r"менее|меньше|ниже|более|больше|выше)\s*$", re.IGNORECASE)


def quantitative_requirements(text: str, quantities: list[Quantity]) -> tuple[Requirement, ...]:
    """Распознать границу только при соседнем явном названии характеристики."""
    result = []
    for index, quantity in enumerate(quantities, start=1):
        if quantity.bound not in _OPERATORS:
            continue
        prefix = text[max(0, quantity.start - 100):quantity.start]
        before_bound = _BOUND_END.sub("", prefix)
        # Верхняя граница из «не превышать мощность 100 Вт» не имеет
        # сравнительного слова, поэтому удалять из префикса нечего.
        if before_bound == prefix and quantity.bound is Bound.UNSPECIFIED:
            continue
        for key, pattern in _NAMES.items():
            factor = _UNITS[key].get(quantity.unit)
            name_match = pattern.search(before_bound)
            if factor is None or name_match is None:
                continue
            preceding = re.split(r"[,.;:!?]", before_bound[:name_match.start()])[-1]
            if re.search(r"\b(?:снизить|уменьшить|увеличить|повысить|изменение|снижение|рост)\s*$",
                         preceding, re.IGNORECASE):
                continue
            clause = re.split(r"[,.;:!?]", prefix)[-1]
            optional = bool(re.search(r"\bжелательно\b|\bпо\s+возможности\b",
                                      clause, re.IGNORECASE))
            description = f"{MEASURES[key].label}: {quantity.bound.value} {quantity.original}"
            if optional:
                description = "Желательно — " + description
            result.append(Requirement(
                id=f"numeric_{index}", description=description,
                condition={"fact": key, "operator": _OPERATORS[quantity.bound],
                           "value": quantity.value * factor},
                mandatory=not optional,
            ))
            break
    return tuple(result)


def task_requirements(session: AnalysisSession, manual: str = "") -> tuple[Requirement, ...]:
    """Одна проверка на каждое распознанное условие, включая ручные ограничения."""
    quantities = session.facts["quantities"]
    numeric = list(quantitative_requirements(session.text, quantities))
    represented = {
        f"{quantities[int(item.id.split('_')[1]) - 1].bound.value} "
        f"{quantities[int(item.id.split('_')[1]) - 1].original}" for item in numeric
    }
    descriptions = []
    normalized = session.text.casefold().replace("ё", "е")
    for item in session.constraints:
        if item.description in represented:
            continue
        description = item.description
        if "без " + description in normalized:
            description = "без " + description
        descriptions.append(("" if item.mandatory else "Желательно ") + description)
    for index, clause in enumerate(manual.split(";")):
        clause = clause.strip()
        if not clause:
            continue
        parsed = quantitative_requirements(clause, extract_quantities(clause))
        if not parsed:
            descriptions.append(clause)
        else:
            for req in parsed:
                numeric.append(replace(req, id=f"numeric_manual_{index}_{req.id}"))
    return textual_requirements(tuple(dict.fromkeys(descriptions))) + tuple(numeric)
