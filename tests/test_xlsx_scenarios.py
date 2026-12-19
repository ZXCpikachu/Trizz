"""Связанные вопросы и условия без зависимости от пользовательского файла."""

import json

import pytest
from openpyxl import Workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.engine.workflow import solve
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.expert_knowledge import load_expert_knowledge
from triz_dss.infrastructure.models import ProductionRule, SolutionTemplate
from triz_dss.infrastructure.seed import seed_principles
from triz_dss.infrastructure.xlsx_dictionary import apply_dictionary, preview_dictionary
from triz_dss.infrastructure.xlsx_scenarios import scenario_prompts


def conditions(*keys):
    return json.dumps({"all": [{"fact": key, "operator": "equals", "value": True} for key in keys]})


def write_case(path, invalid=False):
    book = Workbook(write_only=True)

    def table(name, header, *rows):
        sheet = book.create_sheet(name)
        sheet.append(header.split())
        for row in rows:
            sheet.append(row)

    table("Domains", "domain_id domain_name", ["D1", "Техника"])
    table("Dictionary", "term_type term domain_id canonical_term context_required",
          ["object", "ЦП", "D1", "Процессор", "Процессор"])
    table("Objects", "object_id object_name domain_id", ["O1", "Процессор", "D1"])
    table("Goals", "goal_id goal_name domain_id", ["G1", "Охлаждение", "D1"])
    table("ScenarioDomains", "scenario_id domain_id", ["SCN1", "D1"])
    table("Scenarios", "scenario_id domain_id object_id goal_id scenario_fact scenario_name",
          ["SCN1", "D1", "O1", "G1", "scenario_SCN1", "Охлаждение"])
    table("Rules", "rule_id domain_id scenario_id object_id goal_id principle_id "
          "conditions_json conclusion_json priority enabled",
          ["R1", "D1", "SCN1", "O1", "G1", 17,
           conditions("scenario_SCN1", "applicable_R1", "resource_R1"),
           json.dumps({"matched_R1": not invalid}), 80, True])
    table("Resources", "resource_id resource_name", ["RES1", "Радиатор"])
    table("SolutionTemplates", "rule_id template_id scenario_id principle_id title recommendation "
          "risks implementation_steps required_resources expected_effect",
          ["R1", "TPL1", "SCN1", 17, "Площадь", "Проверить зазоры", "Шум",
           '["Измерить"]', '["RES1"]', "Охлаждение"])
    table("SolutionConstraints", "template_id required_fact verification_question compatibility",
          ["TPL1", "constraint_verified_TPL1_C1", "Q3", "conditional"])
    table("Questions", "question_id scenario_id fact_key question_text answer_type ask_condition_json",
          ["Q1", "SCN1", "applicable_R1", "Допустимо?", "boolean", conditions("scenario_SCN1")],
          ["Q2", "SCN1", "resource_R1", "Доступно?", "boolean",
           conditions("scenario_SCN1", "applicable_R1")],
          ["Q3", "SCN1", "constraint_verified_TPL1_C1", "Проверено?", "boolean",
           conditions("matched_R1")])
    book.save(path)


def test_confirmations_and_reimport(tmp_path):
    engine = create_database_engine(tmp_path / "test.sqlite")
    migrate(engine)
    path = tmp_path / "case.xlsx"
    with Session(engine) as db:
        seed_principles(db)
        write_case(path, invalid=True)
        with pytest.raises(ValueError, match="R1"):
            preview_dictionary(path, db)
        assert not db.scalar(select(ProductionRule))
        write_case(path)
        plan = preview_dictionary(path, db)
        assert len(plan.aliases) == len(plan.pairs) == 1
        apply_dictionary(plan, db)
        db.commit()
        stored = db.get(SolutionTemplate, "XL_TPL1")
        assert stored.evaluation["details"]["resources"] == "Радиатор"
        stored.evaluation = None
        db.commit()
        update = preview_dictionary(path, db)
        assert not update.pairs and update.enrich["XL_TPL1"]["steps"] == "1. Измерить"
        apply_dictionary(update, db)
        db.commit()
        assert not preview_dictionary(path, db).enrich
        rules, templates = load_expert_knowledge(db)
        facts = {"object": "процессор"}

        def results():
            return solve(facts, rules=rules, templates=templates).recommendations

        for key in ("xlsx_scenario_SCN1", "xlsx_applicable_R1", "xlsx_resource_R1"):
            assert scenario_prompts(db, facts)[-1][0] == key
            assert not results()
            facts[key] = True
        item = results()[0]
        assert item.conditional
        assert item.rating.completeness == 3 / 8
        assert item.rating.normalized["constraints"] is None
        assert item.rating.normalized["feasibility"] == 1
        assert item.rating.normalized["resources"] is None
        facts["xlsx_constraint_verified_TPL1_C1"] = False
        assert not results()
        facts["xlsx_constraint_verified_TPL1_C1"] = True
        assert results()[0].rating.completeness == 4 / 8
        assert results()[0].rating.normalized["constraints"] == 1
        assert results()[0].template.id == "XL_TPL1"
        facts["xlsx_scenario_SCN1"] = False
        assert not results()
        assert len(scenario_prompts(db, facts)) == 1
    engine.dispose()


def test_reimport_enriches_details_without_overwriting_existing_data(tmp_path):
    engine = create_database_engine(tmp_path / "enrich.sqlite")
    migrate(engine)
    path = tmp_path / "case.xlsx"
    write_case(path)
    with Session(engine) as db:
        seed_principles(db)
        apply_dictionary(preview_dictionary(path, db), db)
        db.commit()
        stored = db.get(SolutionTemplate, "XL_TPL1")
        stored.evaluation = {
            "scores": {"goal": 0.8},
            "generation": {"domain": "Техника"},
            "details": {"steps": "Пользовательский шаг"},
        }
        db.commit()
        update = preview_dictionary(path, db)
        assert "XL_TPL1" in update.enrich
        apply_dictionary(update, db)
        db.commit()
        evaluation = db.get(SolutionTemplate, "XL_TPL1").evaluation
        assert evaluation["scores"] == {"goal": 0.8}
        assert evaluation["generation"] == {"domain": "Техника"}
        assert evaluation["details"]["steps"] == "Пользовательский шаг"
        assert evaluation["details"]["resources"] == "Радиатор"
        assert not preview_dictionary(path, db).enrich
    engine.dispose()


def test_scenario_prompts_ignore_controlled_fact_case(tmp_path):
    engine = create_database_engine(tmp_path / "case.sqlite")
    migrate(engine)
    path = tmp_path / "case.xlsx"
    write_case(path)
    with Session(engine) as db:
        seed_principles(db)
        apply_dictionary(preview_dictionary(path, db), db)
        db.commit()
        prompts = scenario_prompts(db, {"domain": "техника", "object": "Процессор"})
        assert [key for key, _ in prompts] == ["xlsx_scenario_SCN1"]
    engine.dispose()


def test_question_branch_correction(qtbot, tmp_path):
    from triz_dss.main import MainWindow

    engine = create_database_engine(tmp_path / "branch.sqlite")
    migrate(engine)
    path = tmp_path / "branch.xlsx"
    write_case(path)
    with Session(engine) as db:
        seed_principles(db)
        apply_dictionary(preview_dictionary(path, db), db)
        db.commit()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    window.show()
    window.input.setPlainText("Нужно улучшить охлаждение")
    window.overrides["object"].setText("процессор")
    window.overrides["domain"].setText("техника")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    for key in ("xlsx_scenario_SCN1", "xlsx_applicable_R1", "xlsx_resource_R1"):
        assert window.current_question == key
        assert [k for k, b in window.custom_answers.items() if b.isVisible()] == [key]
        window.custom_answers[key].setCurrentIndex(1)
        window.next_button.click()
        qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.current_question == "xlsx_constraint_verified_TPL1_C1"
    window.next_button.click()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.last_result.recommendations
    window.back_button.click()
    window.back_button.click()
    window.custom_answers["xlsx_resource_R1"].setCurrentIndex(2)
    window.next_button.click()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "xlsx_constraint_verified_TPL1_C1" not in window.custom_answers
    assert not window.last_result.recommendations
    engine.dispose()
