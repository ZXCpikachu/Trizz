from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.models import Principle, PrincipleReference
from triz_dss.infrastructure.principle_reference import DESCRIPTIONS, seed_principle_references
from triz_dss.infrastructure.seed import seed_principles


def test_sourced_descriptions_preserve_user_data(tmp_path):
    engine = create_database_engine(tmp_path / "principles.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        principle = session.get(Principle, 1)
        assert principle is not None
        principle.description = "Моё описание"
        seed_principle_references(session)
        session.commit()
        seed_principle_references(session)
        assert len(DESCRIPTIONS) == 40
        assert len(session.scalars(select(PrincipleReference)).all()) == 40
        assert session.get(Principle, 1).description == "Моё описание"
        assert "части" in session.get(PrincipleReference, 1).description


def test_principle_dialog_saves_user_description(qtbot, tmp_path):
    from triz_dss.principle_dialog import PrincipleDialog

    engine = create_database_engine(tmp_path / "gui.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_principle_references(session)
        session.commit()
    dialog = PrincipleDialog(engine)
    qtbot.addWidget(dialog)
    assert dialog.selector.count() == 40
    assert "части" in dialog.reference.text()
    dialog.description.setPlainText("Описание пользователя")
    dialog.enabled.setChecked(False)
    dialog.save()
    with Session(engine) as session:
        assert session.get(Principle, 1).description == "Описание пользователя"
        assert not session.get(Principle, 1).enabled
        assert "части" in session.get(PrincipleReference, 1).description
