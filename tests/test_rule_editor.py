import pytest
from sqlalchemy.orm import Session

from triz_dss.engine.workflow import solve
from triz_dss.infrastructure.database import create_database_engine, migrate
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
        seed_expert_knowledge(session)
        session.commit()
    dialog = RuleDialog(engine)
    qtbot.addWidget(dialog)
    monkeypatch.setattr(QInputDialog, "getText", lambda *args: ("UI_RULE", True))
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    dialog.add_rule()
    assert dialog.selector.currentData() == "UI_RULE"
    dialog.remove_rule()
    with Session(engine) as session:
        assert session.get(ProductionRule, "UI_RULE") is None
