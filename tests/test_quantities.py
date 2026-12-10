from decimal import Decimal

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
