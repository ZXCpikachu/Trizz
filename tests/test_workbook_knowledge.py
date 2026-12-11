"""Проверка двух независимых условий загруженных гипотез."""

import json
from importlib.resources import files

from sqlalchemy.orm import Session

from triz_dss.engine.workflow import solve
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.expert_knowledge import load_expert_knowledge, seed_expert_knowledge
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
        assert len(rules) == len(templates) == 219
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
            assert rid in solve(facts, rules=rules, templates=templates).fired_rules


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
    assert "workbook_G-001" in window.custom_answers
    assert "custom_rule_WB_R-001" not in window.custom_answers
    window.custom_answers["workbook_G-001"].setCurrentIndex(1)
    window.run_analysis()
    assert "custom_rule_WB_R-001" in window.custom_answers
    window.run_solutions()
    assert "WB_R-001" not in window.output.toPlainText()
    window.custom_answers["custom_rule_WB_R-001"].setCurrentIndex(1)
    window.run_solutions()
    assert "WB_R-001" in window.output.toPlainText()
    window.overrides["goal"].setText("другая цель")
    assert not window.custom_answers
