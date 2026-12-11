"""Проверка 120 синтетических задач, предоставленных вместе с базой знаний."""

import json
from pathlib import Path

from sqlalchemy.orm import Session

from triz_dss.engine.workflow import solve
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.expert_knowledge import load_expert_knowledge, seed_expert_knowledge
from triz_dss.infrastructure.rule_editor import applicable_questions
from triz_dss.infrastructure.seed import seed_principles


def test_workbook_synthetic_cases(tmp_path):
    cases = json.loads((Path(__file__).parent / "data/workbook_cases.json").read_text(encoding="utf-8"))
    assert len(cases) == 120
    engine = create_database_engine(tmp_path / "cases.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_principles(db)
        seed_expert_knowledge(db)
        db.commit()
        rules, templates = load_expert_knowledge(db)
        for case in cases:
            facts = {"domain": case["domain"]}
            for name, value in case["facts"].items():
                number = name.split("-")[1]
                key = "workbook_" + name if name.startswith("G-") else "custom_rule_WB_R-" + number
                facts[key] = value
            result = solve(facts, rules=rules, templates=templates)
            fired = set(result.fired_rules)
            assert {"WB_" + rid for rid in case["required"]} <= fired, case["id"]
            assert not ({"WB_" + rid for rid in case["forbidden"]} & fired), case["id"]
            actual = {f"P-{r.template.principle:03}" for r in result.recommendations}
            assert set(case["principles"]) <= actual, case["id"]
            shown = dict(applicable_questions(db, facts))
            for question in case["questions"]:
                assert "custom_rule_WB_R-" + question.split("-")[1] in shown, case["id"]
