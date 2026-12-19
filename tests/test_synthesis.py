from dataclasses import replace

import pytest
from sqlalchemy.orm import Session

from triz_dss.engine.constraints import textual_requirements
from triz_dss.engine.synthesis import Template, validate_text
from triz_dss.engine.workflow import solve
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.domain_repository import seed_domains
from triz_dss.infrastructure.expert_knowledge import load_expert_knowledge, seed_expert_knowledge
from triz_dss.infrastructure.models import SolutionTemplate
from triz_dss.infrastructure.rule_editor import applicable_questions, create_rule
from triz_dss.infrastructure.seed import seed_principles
from triz_dss.infrastructure.template_editor import update_template
from triz_dss.main import MainWindow

FACTS = {"domain": "информационные технологии", "object": "сервер", "goal": "повысить производительность",
         "repeated_operations": True, "variable_load": True}
BASE = Template("A", "Настроить {object}", 1, "IT_REPEAT",
                "Изменить {component}. [[resource|Использовать {resource}.]]", "Проверить {constraint}",
                details={"steps": "{goal} / {improving_parameter} / {worsening_parameter}"})
VALUES = dict(FACTS, component="кеш", limits="бюджет", improving_parameter="скорость",
              worsening_parameter="мощность")


def test_render_and_replay():
    result = solve(VALUES, templates=(BASE,))
    item = result.recommendations[0].template
    assert item.title == "Настроить сервер"
    assert item.recommendation == "Изменить кеш."
    assert item.risks == "Проверить бюджет"
    assert item.details["steps"] == "повысить производительность / скорость / мощность"
    assert solve(VALUES, templates=(BASE,)) == result
    assert solve(dict(VALUES, resources="память"), templates=(BASE,)).recommendations[
        0].template.recommendation == "Изменить кеш. Использовать память."
    assert "Компонент" in solve(FACTS, templates=(BASE,)).exclusions["A"]
    assert not solve(VALUES, templates=(replace(BASE, required=("resource",)),)).recommendations
    assert not solve(VALUES, templates=(replace(BASE, domain="иная"),)).recommendations


@pytest.mark.parametrize("value", ["{object.__class__}", "{x}", "{}", "{goal", "[[goal|[[object|x]]]]"])
def test_invalid_tokens(value):
    with pytest.raises(ValueError):
        validate_text(value)


def test_dedup_and_block():
    duplicate = replace(BASE, id="B", principle=2, title="Другое название", rule_id="IT_VARIABLE",
                        recommendation="  ИЗМЕНИТЬ   кеш! ", risks="Задержка")
    pair = (duplicate, BASE)
    result = solve(VALUES, templates=pair)
    assert result == solve(VALUES, templates=pair[::-1])
    assert len(result.recommendations) == 1
    assert "Задержка" in result.recommendations[0].template.risks
    requirements = textual_requirements(("без перегрева",))
    result = solve(VALUES, templates=pair, requirements=requirements,
                   solution_facts={"A": {"constraint_text_1": False}})
    assert not result.recommendations
    assert len(solve(VALUES, templates=(BASE, replace(duplicate, recommendation="Не изменять кеш"))).recommendations) == 2


def test_pair_requires_mutual_consent_and_no_unchecked_limits():
    a = replace(BASE, partners=("B",))
    b = replace(BASE, id="B", recommendation="Разделить поток")
    assert not solve(VALUES, templates=(a, b)).combinations
    pair = (a, replace(b, partners=("A",)))
    assert solve(VALUES, templates=pair, mandatory_constraints_present=False).combinations == (("A", "B"),)
    assert not solve(VALUES, templates=pair, requirements=textual_requirements(("предел",))).combinations
    assert not solve(VALUES, templates=(a, replace(pair[1], blocked_by="IT_VARIABLE"))).combinations


def test_config_from_db_and_gui(qtbot, tmp_path):
    engine = create_database_engine(tmp_path / "test.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_domains(db)
        seed_principles(db)
        seed_expert_knowledge(db)
        create_rule(db, "DENY", "custom_condition", True, question="Запрещено?")
        update_template(db, "cache", "{object}", "Настроить {component} [[repeated_operations|повторно]]",
                        "Проверить {resource}", True)
        row = db.get(SolutionTemplate, "cache")
        row.evaluation = {"generation": {"blocked_by": "DENY", "required": ["resource"]}}
        db.commit()
        assert ("custom_rule_DENY", "Запрещено?") in applicable_questions(db, FACTS)
        rules, templates = load_expert_knowledge(db)
        assert "cache" in solve(dict(VALUES, resources="диск"), rules=rules, templates=templates).exclusions
    w = MainWindow(engine)
    qtbot.addWidget(w)
    w.input.setPlainText("Повысить производительность сервера")
    w.overrides["component"].setText("кеш")
    w.answers["repeated_operations"].setCurrentIndex(1)
    w.run_analysis()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    w.custom_answers["custom_rule_DENY"].setCurrentIndex(2)
    w.run_solutions()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert "{object}" not in w.output.toPlainText()
    assert "Доступные ресурсы" in w.output.toPlainText()
    w.overrides["resources"].setText("диск")
    w.run_solutions()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert "Настроить кеш повторно" in w.output.toPlainText()
    assert "Проверить диск" in w.output.toPlainText()
    w.custom_answers["custom_rule_DENY"].setCurrentIndex(1)
    w.run_solutions()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert "cache" not in w.solution_choices
    engine.dispose()


def test_explicit_equivalence_and_general_text():
    one = replace(BASE, action_group="trial")
    two = replace(BASE, id="B", action_group="trial", recommendation="Альтернативная формулировка")
    assert len(solve(VALUES, templates=(one, two)).recommendations) == 1
    general = replace(BASE, recommendation="Дробление.", generic_texts=("Дробление",))
    assert not solve(VALUES, templates=(general,)).recommendations
