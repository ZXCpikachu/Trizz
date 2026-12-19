"""Сквозная передача ограничений и осторожное извлечение целей."""

from triz_dss.domain.models import ConstraintStatus
from triz_dss.engine.constraints import textual_requirements
from triz_dss.engine.text import analyze
from triz_dss.engine.workflow import solve
from triz_dss.main import MainWindow


def test_explicit_goal_and_unknown_text_constraints():
    session = analyze("Необходимо снизить потери тепла, сохранив прочность. Расход не более 100 Вт.")
    assert session.facts["goal"] == "снизить потери тепла"
    assert {item.description for item in session.constraints} >= {"сохранив прочность", "не более 100 Вт"}
    requirements = textual_requirements(tuple(item.description for item in session.constraints))
    facts = {"domain": "информационные технологии", "object": "сервер",
             "goal": "повысить производительность", "repeated_operations": True}
    result = solve(facts, requirements=requirements)
    assert result.recommendations
    assert all(check.status is ConstraintStatus.UNKNOWN
               for check in result.recommendations[0].constraint_checks)
    assert result.recommendations[0].conditional


def test_negated_and_multiple_explicit_goals_are_not_guessed():
    for text in ("Не нужно снизить потери тепла в здании.",
                 "Снизить потери тепла в здании не нужно.",
                 "Снизить потери тепла в здании не требуется.",
                 "Нет необходимости снизить потери тепла в здании."):
        assert "goal" not in analyze(text).facts
    result = analyze("Нужно снизить потери тепла. Требуется увеличить срок службы.")
    assert "goal" not in result.facts


def test_negated_goal_does_not_trigger_performance_rules():
    for text in (("Повышать производительность сервера не нужно. "
                  "Повторяющиеся вычисления есть."),
                 ("Нет необходимости повышать производительность сервера. "
                  "Повторяющиеся вычисления есть.")):
        session = analyze(text)
        facts = dict(session.facts)
        facts["repeated_operations"] = True
        assert not solve(facts).recommendations


def test_negated_object_does_not_trigger_server_rules():
    for text in (("Повысить производительность без сервера. "
                  "Повторяющиеся вычисления есть."),
                 ("Не использовать сервер, повысить производительность. "
                  "Повторяющиеся вычисления есть."),
                 ("Сервер не нужен, повысить производительность. "
                  "Повторяющиеся вычисления есть.")):
        session = analyze(text)
        facts = dict(session.facts)
        facts["repeated_operations"] = True
        assert not solve(facts).recommendations


def test_solution_window_explains_unchecked_limits(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера без увеличения энергопотребления.")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Кеширование" in window.output.toPlainText()
    assert "увеличения энергопотребления" in window.output.toPlainText()
    assert "не проверено" in window.output.toPlainText()



def test_explanation_includes_known_context_and_actual_matrix_evidence():
    facts = {"domain": "информационные технологии", "object": "сервер",
             "goal": "повысить производительность", "repeated_operations": True}
    included = solve(facts, (10,)).recommendations[0].explanation
    excluded = solve(facts, (1,)).recommendations[0].explanation
    unknown = solve(facts).recommendations[0].explanation
    assert "объект: сервер" in included
    assert "содержит этот приём" in included
    assert "не содержит этот приём" in excluded
    assert "Матрица не использована" in unknown



def test_identical_recommendations_merge_without_losing_rule_trace():
    from triz_dss.domain.models import Rule
    from triz_dss.engine.workflow import Template

    rules = (
        Rule("A", {"fact": "confirmed", "operator": "equals", "value": True}, {"matched_A": True}),
        Rule("B", {"fact": "confirmed", "operator": "equals", "value": True}, {"matched_B": True}),
    )
    templates = (
        Template("a", "Одинаковая идея", 1, "A", "Разделить операцию", "Проверить риски"),
        Template("b", "Одинаковая идея", 1, "B", "Разделить операцию", "Проверить риски"),
        Template("c", "Одинаковая идея", 1, "B", "Разделить операцию", "Другие риски"),
    )
    result = solve({"confirmed": True}, rules=rules, templates=templates)
    assert set(result.fired_rules) == {"A", "B"}
    assert len(result.recommendations) == 1
    merged = next(item for item in result.recommendations if item.template.id == "a")
    assert "правило A" in merged.explanation
    assert "правило B" in merged.explanation
    assert merged.template.risks.splitlines() == ["Проверить риски", "Другие риски"]
