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


def test_physical_contradiction_is_shown_in_window(qtbot):
    from triz_dss.main import MainWindow

    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Конструкция должна быть жёсткой при эксплуатации и гибкой при транспортировке.")
    window.run_analysis()
    assert "потенциальное физическое" in window.output.toPlainText()
