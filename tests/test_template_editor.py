import pytest
from sqlalchemy.orm import Session

from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.expert_knowledge import seed_expert_knowledge
from triz_dss.infrastructure.models import SolutionTemplate
from triz_dss.infrastructure.seed import seed_principles
from triz_dss.infrastructure.template_editor import update_template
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
    dialog.save()
    with Session(engine) as session:
        item = session.get(SolutionTemplate, "cache")
        assert item.title == "Обновлённый шаблон"
        assert not item.enabled
