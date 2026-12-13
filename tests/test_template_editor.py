import pytest
from sqlalchemy.orm import Session

from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.expert_knowledge import seed_expert_knowledge
from triz_dss.infrastructure.models import SolutionTemplate
from triz_dss.infrastructure.seed import seed_principles
from triz_dss.infrastructure.template_editor import (
    create_template,
    delete_template,
    update_template,
)
from triz_dss.template_dialog import TemplateDialog


def test_template_editor_validation_and_persistence(qtbot, tmp_path):
    engine = create_database_engine(tmp_path / "kb.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_expert_knowledge(session)
        session.commit()
        with pytest.raises(ValueError):
            update_template(session, "cache", "", "Текст", "Риск", True)
        assert session.get(SolutionTemplate, "cache").title != ""
    dialog = TemplateDialog(engine)
    qtbot.addWidget(dialog)
    index = dialog.selector.findData("cache")
    dialog.selector.setCurrentIndex(index)
    dialog.title_field.setText("Обновлённый шаблон")
    dialog.enabled_field.setChecked(False)
    dialog.principle_field.setCurrentIndex(dialog.principle_field.findData(2))
    dialog.rule_field.setCurrentIndex(dialog.rule_field.findData("IT_VARIABLE"))
    dialog.save()
    with Session(engine) as session:
        item = session.get(SolutionTemplate, "cache")
        assert item.title == "Обновлённый шаблон"
        assert not item.enabled
        assert item.principle_id == 2
        assert item.rule_id == "IT_VARIABLE"


def test_create_delete_and_protect_builtin_template(tmp_path):
    engine = create_database_engine(tmp_path / "kb.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_expert_knowledge(session)
        session.commit()
        with pytest.raises(ValueError):
            create_template(session, "bad id", "Имя", 1, "IT_REPEAT", "Текст", "Риск")
        with pytest.raises(ValueError):
            create_template(session, "user_1", "Имя", 1, "missing", "Текст", "Риск")
        create_template(session, "user_1", "Имя", 1, "IT_REPEAT", "Текст", "Риск")
        session.commit()
        with pytest.raises(ValueError):
            delete_template(session, "cache")
        with pytest.raises(ValueError):
            delete_template(session, "hypothesis_CPU_AREA")
        with pytest.raises(ValueError):
            delete_template(session, "WB_S-081")
        delete_template(session, "user_1")
        session.commit()
        assert session.get(SolutionTemplate, "user_1") is None


def test_create_and_delete_through_dialog(qtbot, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QInputDialog, QMessageBox

    engine = create_database_engine(tmp_path / "gui.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_expert_knowledge(session)
        session.commit()
    dialog = TemplateDialog(engine)
    qtbot.addWidget(dialog)
    monkeypatch.setattr(QInputDialog, "getText", lambda *args: ("new_rule_template", True))
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    dialog.title_field.setText("Новый шаблон")
    dialog.text_field.setPlainText("Проверить предложение")
    dialog.risks_field.setPlainText("Нужна проверка")
    dialog.create_template()
    assert dialog.selector.currentData() == "new_rule_template"
    dialog.delete()
    with Session(engine) as session:
        assert session.get(SolutionTemplate, "new_rule_template") is None
