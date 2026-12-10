from triz_dss.engine.workflow import solve


def test_workflow_uses_confirmed_facts_and_returns_all_assessments():
    facts = {"domain": "информационные технологии", "object": "сервер",
             "repeated_operations": True, "variable_load": False}
    result = solve(facts, (1, 10))
    assert len(result.assessments) == 40
    assert [r.template.id for r in result.recommendations] == ["cache"]
    assert result.fired_rules == ("IT_REPEAT",)
    assert result.recommendations[0].conditional
    assert result.recommendations[0].rating.completeness < 1
    assert result.matrix_available


def test_no_recommendations_without_confirmation():
    result = solve({"domain": "информационные технологии", "object": "сервер"})
    assert not result.recommendations
    assert not result.matrix_available
    assert all(assessment.score is None for assessment in result.assessments)
