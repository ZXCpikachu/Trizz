import pytest
from sqlalchemy.orm import Session

from triz_dss.engine.workflow import solve
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.domain_repository import create_domain, seed_domains
from triz_dss.infrastructure.expert_knowledge import load_expert_knowledge, seed_expert_knowledge
from triz_dss.infrastructure.rule_editor import create_rule, delete_rule, set_rule_enabled
from triz_dss.infrastructure.seed import seed_principles
from triz_dss.infrastructure.template_editor import create_template


def test_rule_creation_and_linked_template(qtbot, tmp_path):
    from triz_dss.rule_dialog import RuleDialog

    engine = create_database_engine(tmp_path / "rules.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_domains(session)
        seed_expert_knowledge(session)
        session.commit()
        with pytest.raises(ValueError):
            create_rule(session, "bad id", "variable_load", True)
        create_rule(session, "USER_RULE", "variable_load", True)
        create_template(session, "user_template", "Гипотеза", 15, "USER_RULE", "Проверить", "Риск")
        session.commit()
        rules, templates = load_expert_knowledge(session)
        facts = {"domain": "информационные технологии", "object": "сервер", "variable_load": True}
        assert "user_template" in [item.template.id for item in solve(facts, rules=rules, templates=templates).recommendations]
        with pytest.raises(ValueError):
            delete_rule(session, "USER_RULE")
        with pytest.raises(ValueError):
            delete_rule(session, "WB_R-001")
        with pytest.raises(ValueError):
            delete_rule(session, "CPU_AREA")
        set_rule_enabled(session, "USER_RULE", False)
        session.commit()
        rules, templates = load_expert_knowledge(session)
        assert "user_template" not in [item.template.id for item in solve(facts, rules=rules, templates=templates).recommendations]
    dialog = RuleDialog(engine)
    qtbot.addWidget(dialog)
    assert dialog.selector.findData("USER_RULE") >= 0


def test_create_and_delete_rule_through_dialog(qtbot, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QInputDialog, QMessageBox

    from triz_dss.infrastructure.models import ProductionRule
    from triz_dss.rule_dialog import RuleDialog

    engine = create_database_engine(tmp_path / "rules_gui.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_domains(session)
        seed_expert_knowledge(session)
        session.commit()
    dialog = RuleDialog(engine)
    qtbot.addWidget(dialog)
    monkeypatch.setattr(QInputDialog, "getText", lambda *args: ("UI_RULE", True))
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    dialog.add_rule()
    assert dialog.selector.currentData() == "UI_RULE"
    dialog.close()
    engine.dispose()

    from triz_dss.main import initialize_knowledge

    engine = create_database_engine(tmp_path / "rules_gui.sqlite")
    initialize_knowledge(engine)
    reopened = RuleDialog(engine)
    qtbot.addWidget(reopened)
    index = reopened.selector.findData("UI_RULE")
    assert index >= 0
    reopened.selector.setCurrentIndex(index)
    reopened.remove_rule()
    with Session(engine) as session:
        assert session.get(ProductionRule, "UI_RULE") is None
    engine.dispose()


def test_custom_rule_question_supports_another_domain(qtbot, tmp_path):
    from triz_dss.main import MainWindow

    engine = create_database_engine(tmp_path / "custom-domain.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_domains(session)
        seed_expert_knowledge(session)
        create_rule(session, "MED_1", "custom_condition", True, domain="медицина",
                    object_name="пациент", question="Доступна удалённая консультация?")
        create_template(session, "med_template", "Проверить консультацию", 1, "MED_1",
                        "Исследовать удалённую консультацию", "Требует проверки")
        session.commit()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    window.input.setPlainText("Нужно сократить ожидание пациента")
    window.overrides["object"].setText("пациент")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "custom_rule_MED_1" in window.custom_answers
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Проверить консультацию" not in window.output.toPlainText()
    window.custom_answers["custom_rule_MED_1"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Проверить консультацию" in window.output.toPlainText()
    window.input.setPlainText("Нужно сократить ожидание пациента в клинике")
    assert not window.custom_answers


def test_custom_domain_case_is_ignored(qtbot, tmp_path):
    from triz_dss.main import MainWindow

    engine = create_database_engine(tmp_path / "custom-domain-case.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_domains(session)
        seed_expert_knowledge(session)
        create_domain(session, "Медицина", "пациент")
        create_rule(session, "CASE_1", "custom_condition", True, domain="Медицина",
                    object_name="пациент", question="Доступна консультация?")
        create_template(session, "case_template", "Проверить консультацию", 1, "CASE_1",
                        "Исследовать консультацию", "Требует проверки")
        session.commit()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    window.input.setPlainText("Нужно сократить ожидание пациента")
    window.overrides["domain"].setText("медицина")
    window.overrides["object"].setText("пациент")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "custom_rule_CASE_1" in window.custom_answers
    window.custom_answers["custom_rule_CASE_1"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Проверить консультацию" in window.output.toPlainText()
    engine.dispose()


def test_custom_rule_created_using_form(qtbot, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QInputDialog

    from triz_dss.infrastructure.models import ProductionRule
    from triz_dss.rule_dialog import RuleDialog

    engine = create_database_engine(tmp_path / "custom-form.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_domains(session)
        seed_expert_knowledge(session)
        session.commit()
    dialog = RuleDialog(engine)
    qtbot.addWidget(dialog)
    dialog.domain.setCurrentIndex(dialog.domain.findData("медицина"))
    dialog.object_name.setText("пациент")
    dialog.fact.setCurrentIndex(dialog.fact.findData("custom_condition"))
    dialog.question.setText("Нужна ли консультация?")
    monkeypatch.setattr(QInputDialog, "getText", lambda *args: ("FORM_RULE", True))
    dialog.add_rule()
    with Session(engine) as session:
        rule = session.get(ProductionRule, "FORM_RULE")
        assert rule is not None
        assert rule.question == "Нужна ли консультация?"
        assert rule.conditions["all"][0]["value"] == "медицина"
        assert rule.conditions["all"][2]["fact"] == "custom_rule_FORM_RULE"


def test_question_requires_enabled_template_and_principle(tmp_path):
    from triz_dss.infrastructure.models import Principle, SolutionTemplate
    from triz_dss.infrastructure.rule_editor import applicable_questions

    engine = create_database_engine(tmp_path / "necessary.sqlite")
    migrate(engine)
    facts = {"domain": "медицина", "object": "пациент"}
    with Session(engine) as session:
        seed_principles(session)
        seed_domains(session)
        create_rule(session, "Q1", "custom_condition", True, domain="медицина",
                    object_name="пациент", question="Доступно?")
        assert applicable_questions(session, facts) == []
        create_template(session, "q_template", "Гипотеза", 1, "Q1", "Исследовать", "Риск")
        assert applicable_questions(session, facts) == [("custom_rule_Q1", "Доступно?")]
        template = session.get(SolutionTemplate, "q_template")
        assert template is not None
        template.enabled = False
        session.flush()
        assert applicable_questions(session, facts) == []
        template.enabled = True
        principle = session.get(Principle, 1)
        assert principle is not None
        principle.enabled = False
        session.flush()
        assert applicable_questions(session, facts) == []
