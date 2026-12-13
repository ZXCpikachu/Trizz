from triz_dss.engine.workflow import solve


def test_workflow_uses_confirmed_facts_and_returns_all_assessments():
    facts = {"domain": "информационные технологии", "object": "сервер",
             "goal": "повысить производительность", "repeated_operations": True, "variable_load": False}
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
    assert all(not assessment.accepted for assessment in result.assessments)
    assert all(assessment.evidence["rules"] is None for assessment in result.assessments)


def test_controlled_facts_ignore_case():
    result = solve({"domain": "Информационные технологии", "object": "Сервер",
                    "goal": "Повысить производительность", "repeated_operations": True})
    assert [item.template.id for item in result.recommendations] == ["cache"]


def test_new_expert_hypotheses_require_individual_confirmation():
    base = {"domain": "информационные технологии", "object": "сервер", "goal": "повысить производительность"}
    assert not solve(base).recommendations
    result = solve({**base, "redundant_operations": True, "precomputation_possible": False})
    assert [item.template.id for item in result.recommendations] == ["eliminate"]
    result = solve({**base, "redundant_operations": False, "precomputation_possible": True})
    assert [item.template.id for item in result.recommendations] == ["precompute"]
    assert result.recommendations[0].conditional


def test_server_optimizations_require_matching_goal():
    base = {"domain": "информационные технологии", "object": "сервер", "repeated_operations": True}
    assert not solve(base).recommendations
    assert not solve({**base, "goal": "снизить стоимость"}).recommendations
    assert solve({**base, "goal": "повысить производительность"}).recommendations


def test_confirmed_empty_cell_does_not_change_rule_assessments():
    facts = {
        "domain": "информационные технологии", "object": "сервер",
        "goal": "повысить производительность", "repeated_operations": True,
    }
    without_matrix = solve(facts)
    with_empty = solve(facts, ())
    assert without_matrix.recommendations
    assert [r.template for r in with_empty.recommendations] == [r.template for r in without_matrix.recommendations]
    assert [r.rating for r in with_empty.recommendations] == [r.rating for r in without_matrix.recommendations]
    assert with_empty.assessments == without_matrix.assessments
    assert with_empty.matrix_available
    assert not without_matrix.matrix_available
