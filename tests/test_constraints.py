from triz_dss.domain.models import ConstraintStatus
from triz_dss.engine.constraints import Requirement, check_constraints
from triz_dss.engine.workflow import solve


def test_constraint_truth_and_unknown():
    requirement = Requirement("power", "Мощность не больше 100 Вт",
                              {"fact": "power", "operator": "lte", "value": 100})
    assert check_constraints((requirement,), {"power": 90})[0].status is ConstraintStatus.SATISFIED
    assert check_constraints((requirement,), {"power": 101})[0].status is ConstraintStatus.VIOLATED
    assert check_constraints((requirement,), {})[0].status is ConstraintStatus.UNKNOWN


def test_mandatory_constraint_filters_only_confirmed_violation():
    facts = {"domain": "информационные технологии", "object": "сервер", "goal": "повысить производительность", "repeated_operations": True}
    requirement = Requirement("power", "Не более 100 Вт",
                              {"fact": "power", "operator": "lte", "value": 100})
    assert not solve(facts, requirements=(requirement,), solution_facts={"cache": {"power": 101}}).recommendations
    unknown = solve(facts, requirements=(requirement,), solution_facts={"cache": {}}).recommendations[0]
    assert unknown.conditional
    assert unknown.constraint_checks[0].status is ConstraintStatus.UNKNOWN
    satisfied = solve(facts, requirements=(requirement,), solution_facts={"cache": {"power": 90}}).recommendations[0]
    assert satisfied.constraint_checks[0].status is ConstraintStatus.SATISFIED


def test_optional_constraint_changes_rating_without_filtering():
    facts = {"domain": "информационные технологии", "object": "сервер", "goal": "повысить производительность", "repeated_operations": True}
    requirement = Requirement("budget", "В пределах бюджета",
                              {"fact": "cost", "operator": "lte", "value": 10}, mandatory=False)
    good = solve(facts, requirements=(requirement,), solution_facts={"cache": {"cost": 5}}).recommendations[0]
    bad = solve(facts, requirements=(requirement,), solution_facts={"cache": {"cost": 15}}).recommendations[0]
    assert good.rating.score > bad.rating.score


def test_unknown_optional_constraint_does_not_claim_complete_score():
    facts = {"domain": "информационные технологии", "object": "сервер", "goal": "повысить производительность", "repeated_operations": True}
    requirements = (
        Requirement("budget", "Бюджет", {"fact": "cost", "operator": "lte", "value": 10}, False),
        Requirement("time", "Время", {"fact": "time", "operator": "lte", "value": 10}, False),
    )
    result = solve(facts, requirements=requirements, solution_facts={"cache": {"cost": 5}})
    assert result.recommendations[0].rating.normalized["constraints"] is None
