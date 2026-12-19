"""Числовые ограничения применяются только к указанному пользователем решению."""

from decimal import Decimal

import pytest
from PySide6.QtWidgets import QInputDialog

from triz_dss.domain.models import ConstraintStatus
from triz_dss.engine.constraints import check_constraints
from triz_dss.engine.measurements import quantitative_requirements, task_requirements
from triz_dss.engine.quantities import extract_quantities
from triz_dss.engine.text import analyze
from triz_dss.engine.workflow import solve
from triz_dss.main import MainWindow


def test_named_bounds_convert_units_and_preserve_unknown():
    text = "Мощность не более 1,5 кВт; масса менее 800 г; время не менее 2 мин."
    requirements = quantitative_requirements(text, extract_quantities(text))
    assert [(r.condition["fact"], r.condition["operator"], r.condition["value"]) for r in requirements] == [
        ("power_w", "lte", Decimal(1500)), ("mass_kg", "lt", Decimal("0.8")),
        ("duration_s", "gte", Decimal(120)),
    ]
    assert all(c.status is ConstraintStatus.UNKNOWN for c in check_constraints(requirements, {}))
    checks = check_constraints(requirements, {"power_w": Decimal(1500), "mass_kg": Decimal("0.8"),
                                               "duration_s": Decimal(121)})
    assert [c.status for c in checks] == [ConstraintStatus.SATISFIED, ConstraintStatus.VIOLATED,
                                          ConstraintStatus.SATISFIED]


def test_ambiguous_quantities_do_not_turn_into_solution_measurements():
    for text in ("Уменьшить мощность не более 100 Вт.", "Без увеличения потребления, не более 100 Вт.",
                 "Цена 100 руб.", "Масса не более 10 с."):
        assert not quantitative_requirements(text, extract_quantities(text))


def test_non_performance_goal_does_not_invent_performance_contradiction():
    session = analyze("Необходимо снизить потери тепла без увеличения стоимости.")
    assert all(item.improving != "производительность" for item in session.contradictions)


def test_user_measurement_filters_only_selected_solution_and_can_be_cleared(qtbot, monkeypatch):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера. Мощность не более 100 Вт.")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Кеширование" in window.output.toPlainText()
    assert "не проверено" in window.output.toPlainText()

    def choose(_parent, title, _label, items, *_args):
        return (next(item for item in items if item.startswith("cache —")) if title == "Решение"
                else items[0]), True

    monkeypatch.setattr(QInputDialog, "getItem", choose)
    monkeypatch.setattr(QInputDialog, "getText", lambda *_args, **_kwargs: ("101", True))
    window.enter_solution_measurement()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Исключено: Кеширование" in window.output.toPlainText()
    assert "Кеширование повторных вычислений — условно применимо" not in window.output.toPlainText()
    assert window.solution_measurements["cache"]["power_w"] == Decimal(101)
    monkeypatch.setattr(QInputDialog, "getText", lambda *_args, **_kwargs: ("100", True))
    window.enter_solution_measurement()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Кеширование" in window.output.toPlainText()
    assert "соблюдено" in window.output.toPlainText()
    window.input.setPlainText("Другая задача без прежних измерений")
    assert not window.solution_measurements



def test_explicit_preference_affects_rating_without_excluding_solution():
    text = "Желательно мощность не более 100 Вт."
    requirements = quantitative_requirements(text, extract_quantities(text))
    assert len(requirements) == 1 and not requirements[0].mandatory
    facts = {"domain": "информационные технологии", "object": "сервер",
             "goal": "повысить производительность", "repeated_operations": True}
    good = solve(facts, requirements=requirements, solution_facts={"cache": {"power_w": Decimal(90)}})
    bad = solve(facts, requirements=requirements, solution_facts={"cache": {"power_w": Decimal(110)}})
    assert good.recommendations and bad.recommendations
    assert good.recommendations[0].rating.score > bad.recommendations[0].rating.score
    assert bad.recommendations[0].constraint_checks[0].status is ConstraintStatus.VIOLATED


def test_length_and_volume_use_distinct_units():
    text = "Длина не более 150 см. Объём не менее 750 мл."
    limits = quantitative_requirements(text, extract_quantities(text))
    assert [(r.condition["fact"], r.condition["value"]) for r in limits] == [
        ("length_m", Decimal("1.5")), ("volume_l", Decimal("0.75")),
    ]
    assert [c.status for c in check_constraints(limits, {"length_m": Decimal(2)})] == [
        ConstraintStatus.VIOLATED, ConstraintStatus.UNKNOWN,
    ]


@pytest.mark.parametrize(("text", "fact", "operator", "value"), [
    ("Не допускать мощность более 100 Вт", "power_w", "lte", Decimal(100)),
    ("Не допускать шум выше 35 дБ", "noise_db", "lte", Decimal(35)),
    ("Не допускается температура более 70 °C", "temperature_c", "lte", Decimal(70)),
    ("Мощность не должна быть более 100 Вт", "power_w", "lte", Decimal(100)),
    ("Не превышать мощность 100 Вт", "power_w", "lte", Decimal(100)),
    ("Не превышать шум 35 дБ", "noise_db", "lte", Decimal(35)),
    ("Не допускать мощность менее 100 Вт", "power_w", "gte", Decimal(100)),
    ("Не допускать шум ниже 35 дБ", "noise_db", "gte", Decimal(35)),
])
def test_negated_limits_keep_the_intended_direction(text, fact, operator, value):
    requirements = quantitative_requirements(text, extract_quantities(text))
    assert len(requirements) == 1
    requirement = requirements[0]
    assert requirement.condition == {"fact": fact, "operator": operator, "value": value}
    assert requirement.description.casefold().startswith(("мощность", "уровень шума", "температура"))


def test_negated_upper_limit_filters_only_violation():
    session = analyze("Повысить производительность сервера. Не допускать мощность более 100 Вт.")
    requirements = task_requirements(session)
    facts = dict(session.facts)
    facts["repeated_operations"] = True
    good = solve(facts, requirements=requirements,
                 solution_facts={"cache": {"power_w": Decimal(90)}})
    bad = solve(facts, requirements=requirements,
                solution_facts={"cache": {"power_w": Decimal(110)}})
    assert good.recommendations
    assert not bad.recommendations
    assert "не более 100 Вт" in bad.exclusions["cache"]
    assert good.recommendations[0].constraint_checks[0].status is ConstraintStatus.SATISFIED
