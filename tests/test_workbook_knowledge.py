"""Проверка двух независимых условий загруженных гипотез."""

import json
from importlib.resources import files

from sqlalchemy.orm import Session

from triz_dss.engine.workflow import solve
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.expert_knowledge import (
    WORKBOOK_METRICS,
    load_expert_knowledge,
    seed_expert_knowledge,
)
from triz_dss.infrastructure.models import SolutionTemplate
from triz_dss.infrastructure.rule_editor import applicable_questions, workbook_scenario_questions
from triz_dss.infrastructure.seed import seed_principles
from triz_dss.main import MainWindow


def test_all_workbook_rules_require_both_confirmations(tmp_path):
    resource = files("triz_dss.infrastructure").joinpath("data", "workbook_knowledge.json")
    entries = json.loads(resource.read_text(encoding="utf-8"))["rules"]
    assert len(entries) == 200
    engine = create_database_engine(tmp_path / "knowledge.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_principles(db)
        seed_expert_knowledge(db)
        db.commit()
        rules, templates = load_expert_knowledge(db)
        assert len(rules) == 351
        assert len(templates) == 424
        alternatives = json.loads(resource.parent.joinpath("alternatives.json").read_text(encoding="utf-8"))
        assert set(alternatives) == {entry["id"] for entry in entries}
        assert sum("condition" in a for a in alternatives.values()) == 127
        for entry in entries:
            rid = "WB_" + entry["id"]
            scenario = "workbook_" + entry["scenario_fact"]
            condition = "custom_rule_" + rid
            facts = {"domain": entry["domain"]}
            assert scenario in dict(workbook_scenario_questions(db, facts))
            assert condition not in dict(applicable_questions(db, facts))
            assert rid not in solve(facts, rules=rules, templates=templates).fired_rules
            facts[scenario] = False
            facts[condition] = True
            assert rid not in solve(facts, rules=rules, templates=templates).fired_rules
            facts[scenario] = True
            assert condition in dict(applicable_questions(db, facts))
            for answer in (None, False):
                facts[condition] = answer
                assert rid not in solve(facts, rules=rules, templates=templates).fired_rules
            facts[condition] = True
            result = solve(facts, rules=rules, templates=templates)
            assert rid in result.fired_rules
            if "condition" in alternatives[entry["id"]]:
                extra = condition + "_ALT"
                assert extra in dict(applicable_questions(db, facts))
                assert len(result.recommendations) == 1
                facts[extra] = False
                rejected = solve(facts, rules=rules, templates=templates)
                assert [v.template.rule_id for v in rejected.recommendations] == [rid]
                facts[extra] = True
                result = solve(facts, rules=rules, templates=templates)
                assert rid + "_ALT" in result.fired_rules
            assert all(r.rating.normalized["goal"] == 1 for r in result.recommendations)
            variants = [r.template for r in result.recommendations]
            assert {v.title for v in variants} == {entry["idea"], alternatives[entry["id"]]["title"]}
            metric = WORKBOOK_METRICS.get(entry["id"], entry["metric"])
            assert all(r.conditional for r in result.recommendations)
            assert all("\nПоказатель: " + metric + "\nКритерий: " in v.recommendation for v in variants)
            assert any("«" + metric + "»" in v.recommendation for v in variants)
            assert len(variants) == len({v.title for v in variants}) == 2
            assert all(v.principle == entry["principle"] and v.risks
                       and "Обоснование:" in v.recommendation for v in variants)


def test_workbook_two_step_flow_in_window(qtbot, tmp_path):
    engine = create_database_engine(tmp_path / "knowledge.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_principles(db)
        seed_expert_knowledge(db)
        db.commit()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    window.input.setPlainText("Нужно ускорить обновления монолитного сервиса")
    window.overrides["domain"].setText("информационные технологии")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "workbook_G-001" in window.custom_answers
    assert "custom_rule_WB_R-001" not in window.custom_answers
    window.custom_answers["workbook_G-001"].setCurrentIndex(1)
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "custom_rule_WB_R-001" in window.custom_answers
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "WB_R-001" not in window.output.toPlainText()
    window.custom_answers["custom_rule_WB_R-001"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    output = window.output.toPlainText()
    assert "Выделить независимо развёртываемые модули" in output
    assert "Разделить сборку и тесты" in output
    assert "Независимые функции можно проверять параллельно" in output
    assert "учтены предварительные оценки" in output
    assert "оценено 4 из 8" in output
    window.details_button.click()
    assert "Независимые границы функций" in window.output.toPlainText()
    assert "Сколько компонентов и сред" in window.output.toPlainText()
    assert "WB_R-001" in window.output.toPlainText()
    window.overrides["goal"].setText("другая цель")
    assert not window.custom_answers



def test_scenario_questions_prioritize_matching_object_and_goal_without_confirming(tmp_path):
    engine = create_database_engine(tmp_path / "priority.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_principles(db)
        seed_expert_knowledge(db)
        db.commit()
        resource = files("triz_dss.infrastructure").joinpath("data", "workbook_knowledge.json")
        entries = json.loads(resource.read_text(encoding="utf-8"))["rules"]
        entry = next(item for item in entries if item["id"] == "R-121")
        base = {"domain": entry["domain"]}
        unsorted = workbook_scenario_questions(db, base)
        key = "workbook_" + entry["scenario_fact"]
        assert unsorted[0][0] != key
        facts = {**base, "object": entry["object"], "goal": entry["goal"]}
        upper = {**facts, "domain": entry["domain"].upper()}
        assert key in dict(workbook_scenario_questions(db, upper, matched_only=True))
        prioritized = workbook_scenario_questions(db, facts)
        assert prioritized[0][0] == key
        assert set(prioritized) == set(unsorted)
        assert not workbook_scenario_questions(db, base, matched_only=True)
        assert key in dict(workbook_scenario_questions(db, facts, matched_only=True))
        assert not workbook_scenario_questions(db, {**base, "object": "другой объект"}, matched_only=True)
        assert not any(name.startswith("workbook_G-") for name in facts)
        rules, templates = load_expert_knowledge(db)
        assert "WB_R-121" not in solve(facts, rules=rules, templates=templates).fired_rules


def test_conditional_pickup_in_window(qtbot, tmp_path):
    engine = create_database_engine(tmp_path / "pickup.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_principles(db)
        seed_expert_knowledge(db)
        db.commit()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    window.input.setPlainText("Нужно сократить задержку поставки заказа")
    window.overrides["domain"].setText("логистика")
    window.overrides["object"].setText("Заказ")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    window.custom_answers["workbook_G-004"].setCurrentIndex(1)
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    base = "custom_rule_WB_R-004"
    extra = base + "_ALT"
    assert extra not in window.custom_answers
    window.custom_answers[base].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Разделить поставку" in window.output.toPlainText()
    assert "с самовывозом готовой части" not in window.output.toPlainText()
    window.custom_answers[extra].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "с самовывозом готовой части" in window.output.toPlainText()
    window.custom_answers[base].setCurrentIndex(0)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert extra not in window.custom_answers
    assert not window.last_result.recommendations


def test_metric_upgrade_preserves_edits(tmp_path):
    engine = create_database_engine(tmp_path / "upgrade.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_principles(db)
        seed_expert_knowledge(db)
        db.commit()
        base = db.get(SolutionTemplate, "WB_S-170")
        alt = db.get(SolutionTemplate, "WB_S-170_ALT")
        edited = db.get(SolutionTemplate, "WB_S-199")
        assert base and alt and edited
        current = base.recommendation
        assert "Стоимость обслуживания" in current
        base.recommendation = current.replace(WORKBOOK_METRICS["R-170"], "Доступная ёмкость")
        alt.recommendation = alt.recommendation.split("\nПоказатель:")[0]
        alt.enabled = False
        edited.recommendation = "Мой собственный протокол"
        db.commit()
        for _ in range(2):
            seed_expert_knowledge(db)
            db.commit()
            assert base.recommendation == current
            assert alt.recommendation.count("Показатель: Стоимость обслуживания") == 1
            assert not alt.enabled
            assert edited.recommendation == "Мой собственный протокол"
