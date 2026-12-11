from sqlalchemy import inspect
from sqlalchemy.orm import Session

from triz_dss.engine.workflow import solve
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.expert_knowledge import load_expert_knowledge, seed_expert_knowledge
from triz_dss.infrastructure.models import ProductionRule, SolutionTemplate
from triz_dss.infrastructure.seed import seed_principles


def test_seed_preserves_edits_and_scenario_uses_database(tmp_path):
    engine = create_database_engine(tmp_path / "kb.sqlite")
    migrate(engine)
    assert {"production_rules", "solution_templates"} <= set(inspect(engine).get_table_names())
    with Session(engine) as session:
        seed_principles(session)
        seed_expert_knowledge(session)
        session.commit()
        template = session.get(SolutionTemplate, "cache")
        assert template is not None
        template.title = "Проверяемый пользователем шаблон"
        session.commit()
        seed_expert_knowledge(session)
        rules, templates = load_expert_knowledge(session)
        facts = {"domain": "информационные технологии", "object": "сервер", "goal": "повысить производительность", "repeated_operations": True}
        result = solve(facts, rules=rules, templates=templates)
        assert result.recommendations[0].template.title == "Проверяемый пользователем шаблон"
        rule = session.get(ProductionRule, "IT_REPEAT")
        assert rule is not None
        rule.enabled = False
        session.commit()
        seed_expert_knowledge(session)
        rules, templates = load_expert_knowledge(session)
        assert not solve(facts, rules=rules, templates=templates).recommendations


def test_empty_database_does_not_fall_back_to_builtin_rules(tmp_path):
    engine = create_database_engine(tmp_path / "empty.sqlite")
    migrate(engine)
    with Session(engine) as session:
        rules, templates = load_expert_knowledge(session)
        facts = {"domain": "информационные технологии", "object": "сервер", "goal": "повысить производительность", "repeated_operations": True}
        assert not solve(facts, rules=rules, templates=templates).recommendations


def test_upgrade_from_original_schema_preserves_existing_data(tmp_path):
    from pathlib import Path

    from alembic import command
    from alembic.config import Config

    from triz_dss.infrastructure import database
    from triz_dss.infrastructure.models import Principle

    engine = create_database_engine(tmp_path / "existing.sqlite")
    config = Config()
    config.set_main_option("script_location", str(Path(database.__file__).parent / "migrations"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "0001")
    with Session(engine) as session:
        session.add(Principle(id=1, name="Пользовательский приём", description="Не изменять"))
        session.commit()
    migrate(engine)
    with Session(engine) as session:
        assert session.get(Principle, 1).description == "Не изменять"
        assert load_expert_knowledge(session) == ((), ())


def test_disabled_principle_removes_linked_recommendation(tmp_path):
    from triz_dss.infrastructure.models import Principle

    engine = create_database_engine(tmp_path / "disabled.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_expert_knowledge(session)
        principle = session.get(Principle, 10)
        assert principle is not None
        principle.enabled = False
        session.commit()
        rules, templates = load_expert_knowledge(session)
        facts = {"domain": "информационные технологии", "object": "сервер", "goal": "повысить производительность", "repeated_operations": True}
        assert not solve(facts, rules=rules, templates=templates).recommendations


def test_seed_adds_new_hypotheses_without_overwriting_existing_data(tmp_path):
    engine = create_database_engine(tmp_path / "seed.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_expert_knowledge(session)
        session.commit()
        item = session.get(SolutionTemplate, "eliminate")
        assert item is not None
        item.title = "Изменено пользователем"
        session.commit()
        seed_expert_knowledge(session)
        assert session.get(SolutionTemplate, "eliminate").title == "Изменено пользователем"
        assert session.get(ProductionRule, "IT_PRECOMPUTE") is not None


def test_non_server_scenarios_require_answers_and_preserve_edits(tmp_path):
    from triz_dss.infrastructure.expert_knowledge import EXTRA
    from triz_dss.infrastructure.rule_editor import applicable_questions

    engine = create_database_engine(tmp_path / "scenarios.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_expert_knowledge(session)
        session.commit()
        for rule_id, domain, obj, question, _, title, _, _ in EXTRA:
            facts = {"domain": domain, "object": obj}
            questions = applicable_questions(session, facts)
            assert (f"custom_rule_{rule_id}", question) in questions
            rules, templates = load_expert_knowledge(session)
            assert not solve(facts, rules=rules, templates=templates).recommendations
            facts[f"custom_rule_{rule_id}"] = False
            assert not solve(facts, rules=rules, templates=templates).recommendations
            facts[f"custom_rule_{rule_id}"] = True
            assert [r.template.title for r in solve(facts, rules=rules, templates=templates).recommendations] == [title]
            facts["object"] = "другой объект"
            assert not solve(facts, rules=rules, templates=templates).recommendations
        rule = session.get(ProductionRule, "MFG_BATCH")
        assert rule is not None
        rule.question = "Изменённый вопрос"
        session.commit()
        seed_expert_knowledge(session)
        assert session.get(ProductionRule, "MFG_BATCH").question == "Изменённый вопрос"
