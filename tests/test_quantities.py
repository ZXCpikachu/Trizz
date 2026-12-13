from decimal import Decimal

import pytest

from triz_dss.engine.quantities import Bound, extract_quantities
from triz_dss.engine.text import analyze


def test_extract_numbers_units_boundaries_and_original_offsets():
    text = "Потребление не более 1,5 кВт, масса не менее 20 кг и время менее 3 мс"
    values = extract_quantities(text)
    assert [(item.value, item.unit, item.bound) for item in values] == [
        (Decimal("1.5"), "кВт", Bound.UPPER_INCLUSIVE),
        (Decimal(20), "кг", Bound.LOWER_INCLUSIVE),
        (Decimal(3), "мс", Bound.UPPER_EXCLUSIVE),
    ]
    assert all(text[item.start:item.end] == item.original for item in values)


def test_unknown_direction_and_units_are_not_invented():
    values = extract_quantities("Температура 20 кг, скорость 10 и деталь 12abc")
    assert len(values) == 1
    assert values[0].bound is Bound.UNSPECIFIED
    assert not extract_quantities("показатель 10 и 12abc")


def test_quantities_available_in_session():
    session = analyze("Нагрузка сервера не выше 800 Вт")
    assert session.facts["quantities"][0].value == Decimal(800)
    assert session.facts["quantities"][0].bound is Bound.UPPER_INCLUSIVE


def test_comparison_negation_and_unit_prefixes():
    values = extract_quantities("не меньше 2 кг, больше 3 г и до 5 кВт")
    assert [item.bound for item in values] == [Bound.LOWER_INCLUSIVE, Bound.LOWER_EXCLUSIVE,
                                               Bound.UNSPECIFIED]
    assert [item.unit for item in values] == ["кг", "г", "кВт"]


@pytest.mark.parametrize(("text", "expected"), [
    ("Не допускать мощность более 100 Вт", Bound.UPPER_INCLUSIVE),
    ("Не допускать шум выше 35 дБ", Bound.UPPER_INCLUSIVE),
    ("Не допускается температура более 70 °C", Bound.UPPER_INCLUSIVE),
    ("Мощность не должна быть более 100 Вт", Bound.UPPER_INCLUSIVE),
    ("Не превышать мощность 100 Вт", Bound.UPPER_INCLUSIVE),
    ("Избегать шума 35 дБ", Bound.UPPER_INCLUSIVE),
    ("Не допускать мощность менее 100 Вт", Bound.LOWER_INCLUSIVE),
    ("Не допускать шум ниже 35 дБ", Bound.LOWER_INCLUSIVE),
    ("Мощность не менее 100 Вт", Bound.LOWER_INCLUSIVE),
])
def test_negated_limit_inverts_only_positive_comparisons(text, expected):
    assert extract_quantities(text)[0].bound is expected


def test_contrast_closes_negated_limit_scope():
    values = extract_quantities("Не допускать шум более 35 дБ, но мощность более 50 Вт")
    assert [item.bound for item in values] == [Bound.UPPER_INCLUSIVE, Bound.LOWER_EXCLUSIVE]
