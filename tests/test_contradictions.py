import pytest

from triz_dss.engine.text import analyze


def test_physical_contradiction_is_potential_and_keeps_evidence():
    text = "Конструкция должна быть жёсткой при эксплуатации и гибкой при транспортировке."
    result = analyze(text)
    physical = [item for item in result.contradictions if item.kind == "потенциальное физическое"]
    assert len(physical) == 1
    assert {physical[0].improving, physical[0].worsening} == {"жесткий", "гибкий"}
    assert physical[0].evidence in text


def test_negated_or_alternative_physical_conditions_do_not_assert_conflict():
    for text in ("Конструкция не должна быть жёсткой и гибкой одновременно.",
                 "Конструкция должна быть жёсткой и не гибкой.",
                 "Конструкция должна быть жёсткой или гибкой."):
        assert not any("физическое" in item.kind for item in analyze(text).contradictions)


def test_general_contradiction_does_not_force_engineering_matrix():
    text = "Необходимо повысить качество обслуживания без увеличения количества сотрудников."
    result = analyze(text)
    general = [item for item in result.contradictions if item.kind == "потенциальное обобщённое"]
    assert len(general) == 1
    assert general[0].improving == "повысить качество обслуживания"
    assert "сотрудников" in general[0].worsening
    assert result.facts["goal"] == "повысить качество обслуживания"


@pytest.mark.parametrize("text", [
    "Не следует повысить качество обслуживания без увеличения сотрудников.",
    "Повысить качество обслуживания без увеличения сотрудников не нужно.",
    "Повысить качество обслуживания без увеличения сотрудников не требуется.",
    "Нет необходимости повысить качество обслуживания без увеличения сотрудников.",
])
def test_negated_general_goal_is_not_treated_as_goal(text):
    result = analyze(text)
    assert not any("обобщённое" in item.kind for item in result.contradictions)
    assert "goal" not in result.facts


def test_multiple_physical_conflicts_in_separate_sentences():
    text = ("Конструкция должна быть жёсткой и гибкой. "
            "Контейнер должен быть горячим и холодным при разных условиях.")
    result = analyze(text)
    assert sum(item.kind == "потенциальное физическое" for item in result.contradictions) == 2


def test_server_conflict_is_not_duplicated_as_general():
    result = analyze("Увеличить производительность сервера без увеличения энергопотребления.")
    assert sum(item.kind == "потенциальное техническое" for item in result.contradictions) == 1
    assert not any(item.kind == "потенциальное обобщённое" for item in result.contradictions)


@pytest.mark.parametrize(("text", "improving", "worsening"), [
    ("Нужно уменьшить потери тепла, сохранив прочность.",
     "уменьшить потери тепла", "прочность"),
    ("Требуется повысить качество, но при этом не ухудшить скорость обслуживания.",
     "повысить качество", "скорость обслуживания"),
    ("Требуется устранить вибрацию без изменения габаритов.",
     "устранить вибрацию", "изменения габаритов"),
    ("Нужно улучшить качество при ограниченном бюджете.",
     "улучшить качество", "бюджете"),
])
def test_general_construction_patterns_are_potential(text, improving, worsening):
    result = analyze(text)
    general = [item for item in result.contradictions if "обобщённое" in item.kind]
    assert len(general) == 1
    assert general[0].improving == improving
    assert general[0].worsening == worsening
    assert general[0].evidence in text


@pytest.mark.parametrize(("text", "improving", "worsening"), [
    ("Чем больше мощность, тем меньше срок службы.", "мощность", "срок службы"),
    ("При увеличении нагрузки возникает перегрев.", "нагрузки", "перегрев"),
])
def test_causal_construction_patterns_are_technical(text, improving, worsening):
    result = analyze(text)
    technical = [item for item in result.contradictions if "техническое" in item.kind]
    assert len(technical) == 1
    assert technical[0].improving == improving
    assert technical[0].worsening == worsening


def test_simultaneous_requirements_are_not_a_proven_contradiction():
    result = analyze("Необходимо одновременно обеспечить скорость и надёжность.")
    assert not result.contradictions
    assert result.facts["simultaneous_requirements"] == ("скорость", "надёжность")


def test_negated_causal_construction_is_not_a_contradiction():
    for text in ("При увеличении нагрузки не возникает перегрев.",
                 "Нельзя, чтобы при увеличении нагрузки возникал перегрев."):
        assert not any("техническое" in item.kind for item in analyze(text).contradictions)


@pytest.mark.parametrize(("text", "separation"), [
    ("Конструкция должна быть жёсткой при эксплуатации и гибкой при транспортировке.",
     "по условиям"),
    ("Клапан должен быть открытым во время работы и закрытым после остановки.",
     "во времени"),
    ("Конструкция должна быть жёсткой внутри и гибкой снаружи.",
     "в пространстве"),
    ("Система должна быть жёсткой и гибкой в разных частях.",
     "между системой и её частями"),
])
def test_physical_separation_rules(text, separation):
    physical = [item for item in analyze(text).contradictions if "физическое" in item.kind]
    assert len(physical) == 1
    assert separation in physical[0].separation


def test_physical_contradiction_is_shown_in_window(qtbot):
    from triz_dss.main import MainWindow

    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Конструкция должна быть жёсткой при эксплуатации и гибкой при транспортировке.")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "потенциальное физическое" in window.output.toPlainText()
