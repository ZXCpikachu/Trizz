"""Гибридный расчёт применимости 40 приёмов по §12."""

import pytest

from triz_dss.domain.models import Rule
from triz_dss.engine.selection import assess_principles
from triz_dss.engine.workflow import Template, reassess, solve

FACTS = {"domain": "информационные технологии", "object": "сервер",
         "goal": "повысить производительность", "confirmed": True, "component": "кеш"}
RULE = Rule("R", {"all": [
    {"fact": "domain", "operator": "equals", "value": "информационные технологии"},
    {"fact": "object", "operator": "equals", "value": "сервер"},
    {"fact": "goal", "operator": "equals", "value": "повысить производительность"},
    {"fact": "confirmed", "operator": "equals", "value": True},
]}, {"matched_R": True})
TEMPLATE = Template("T", "Проверить кеш", 1, "R", "Проверить кеш", "Риск",
                    domain="информационные технологии", required=("component",))


def assessment(result, number=1):
    return result.assessments[number - 1]


def test_domain_and_facts_alone_do_not_accept():
    item = assess_principles({1: {"domain": 1.0, "facts": 1.0}})[0]
    assert item.score == pytest.approx(1.0)
    assert not item.accepted
    assert "Только область/факты" in item.reason


def test_domain_facts_and_rules_are_combined():
    result = solve(FACTS, rules=(RULE,), templates=(TEMPLATE,))
    item = assessment(result)
    assert item.evidence["domain"] == 1.0
    assert item.evidence["facts"] == 1.0
    assert item.evidence["rules"] == 1.0
    assert item.accepted
    assert [recommendation.template.id for recommendation in result.recommendations] == ["T"]


def test_domain_mismatch_is_zero_and_rule_false_is_zero():
    facts = {**FACTS, "domain": "медицина"}
    item = assessment(solve(facts, rules=(RULE,), templates=(TEMPLATE,)))
    assert item.evidence["domain"] == 0.0
    assert item.evidence["rules"] == 0.0


def test_unknown_rule_and_missing_fact_stay_unknown():
    facts = {"domain": "информационные технологии", "object": "сервер",
             "goal": "повысить производительность", "component": "кеш"}
    item = assessment(solve(facts, rules=(RULE,), templates=(TEMPLATE,)))
    assert item.evidence["rules"] is None
    assert item.evidence["facts"] == 0.5


def test_matrix_can_supply_the_primary_evidence():
    result = solve({"domain": "информационные технологии"}, matrix_principles=(1,))
    item = assessment(result)
    assert item.evidence["matrix"] == 1.0
    assert item.accepted
    assert not result.recommendations


def test_threshold_is_configurable_and_reassessment_keeps_recommendations():
    result = solve(FACTS, rules=(RULE,), templates=(TEMPLATE,))
    strict = reassess(result, 1.0)
    assert assessment(strict).accepted
    assert assessment(strict).reason == "Прошёл"
    assert strict.recommendations == result.recommendations
    with pytest.raises(ValueError):
        assess_principles({}, threshold=1.1)
