import pytest

from triz_dss.engine.ranking import DEFAULT_WEIGHTS, rank
from triz_dss.engine.workflow import Recommendation, Template, WorkflowResult, reweight


def test_reweight_changes_order_without_losing_unknowns():
    first = Template("a", "A", 1, "A", "A", "риск")
    second = Template("b", "B", 2, "B", "B", "риск")
    one = Recommendation(first, rank({"goal": 0.9, "risks": 0.9}, DEFAULT_WEIGHTS), True, "")
    two = Recommendation(second, rank({"goal": 0.2, "risks": 0.1}, DEFAULT_WEIGHTS), True, "")
    result = WorkflowResult((one, two), (), (), False)
    goal_weights = {key: float(key == "goal") for key in DEFAULT_WEIGHTS}
    risk_weights = {key: float(key == "risks") for key in DEFAULT_WEIGHTS}
    assert reweight(result, goal_weights).recommendations[0].template.id == "a"
    by_risk = reweight(result, risk_weights)
    assert by_risk.recommendations[0].template.id == "b"
    assert by_risk.recommendations[0].rating.normalized["feasibility"] is None
    assert result.recommendations[0].rating.normalized["risks"] == pytest.approx(0.1)


def test_weight_changes_do_not_reanalyze(qtbot, monkeypatch):
    from triz_dss.main import MainWindow

    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.last_result is not None
    monkeypatch.setattr(window, "_analyze", lambda: (_ for _ in ()).throw(AssertionError("повторный анализ")))
    window.weight_fields["principle"].setValue(0)
    assert window.last_result.recommendations[0].rating.normalized['goal'] == 1
    window.weight_fields['goal'].setValue(0)
    assert "Рейтинг: не определён" in window.output.toPlainText()
    window.reset_weights()
    assert "Кеширование" in window.output.toPlainText()
    window.weight_fields["goal"].setValue(50)
    window.mode.activated.emit(0)
    assert window._weights()["goal"] == 25
    window.mode.activated.emit(1)
    assert window._weights()["goal"] == 50
    window.overrides["object"].setText("насос")
    assert window.last_result is None


def test_all_zero_weights_rejected_even_without_recommendations():
    result = WorkflowResult((), (), (), False)
    with pytest.raises(ValueError):
        reweight(result, {key: 0.0 for key in DEFAULT_WEIGHTS})


def test_unknown_score_sorts_after_known_zero():
    known = Template("z", "Known", 1, "Z", "Z", "риск")
    unknown = Template("a", "Unknown", 2, "A", "A", "риск")
    one = Recommendation(known, rank({"goal": 0.0}, DEFAULT_WEIGHTS), True, "")
    two = Recommendation(unknown, rank({}, DEFAULT_WEIGHTS), True, "")
    weights = {key: float(key == "goal") for key in DEFAULT_WEIGHTS}
    result = reweight(WorkflowResult((two, one), (), (), False), weights)
    assert [item.template.id for item in result.recommendations] == ["z", "a"]


def test_gui_all_zero_weights_and_restore(qtbot):
    from triz_dss.main import MainWindow

    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    for field in window.weight_fields.values():
        field.setValue(0)
    assert "Все веса равны нулю" in window.output.toPlainText()
    window.reset_weights()
    assert "Кеширование" in window.output.toPlainText()
