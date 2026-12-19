import pytest
from sqlalchemy.orm import Session

from triz_dss.engine.domains import DOMAIN_TERMS
from triz_dss.engine.text import analyze
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.domain_repository import (
    create_domain,
    delete_domain,
    list_domains,
    load_domain_terms,
    seed_domains,
    update_domain,
)


def test_seed_edit_and_classification_preserve_user_changes(tmp_path):
    engine = create_database_engine(tmp_path / "domains.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_domains(session)
        session.commit()
        domains = list_domains(session)
        assert len(domains) == len(DOMAIN_TERMS)
        medical = next(item for item in domains if item.name == "медицина")
        update_domain(session, medical.id, "стетоскоп", True)
        session.commit()
        seed_domains(session)
        terms = load_domain_terms(session)
        assert terms["медицина"] == frozenset({"стетоскоп"})
        assert analyze("Как улучшить качество стетоскопа", terms).facts["domain"] == "медицина"
        assert "domain" not in analyze("Как улучшить качество стетоскопа", {}).facts


def test_validate_before_mutation_and_protect_builtin(tmp_path):
    engine = create_database_engine(tmp_path / "domains.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_domains(session)
        item = create_domain(session, "морское дело", "судно, корабль")
        session.commit()
        with pytest.raises(ValueError):
            update_domain(session, item.id, "несколько слов", True)
        assert {keyword.term for keyword in item.keywords} == {"судно", "корабль"}
        delete_domain(session, item.id)
        session.commit()
        assert "морское дело" not in load_domain_terms(session)
        builtin = next(item for item in list_domains(session) if item.name == "медицина")
        with pytest.raises(ValueError):
            delete_domain(session, builtin.id)


def test_gui_edit_affects_application_analysis(qtbot, tmp_path):
    from triz_dss.domain_dialog import DomainDialog
    from triz_dss.main import MainWindow

    engine = create_database_engine(tmp_path / "domains-gui.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_domains(session)
        session.commit()
    dialog = DomainDialog(engine)
    qtbot.addWidget(dialog)
    index = dialog.selector.findText("медицина")
    dialog.selector.setCurrentIndex(index)
    dialog.keywords.setPlainText("стетоскоп")
    dialog.save()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    window.input.setPlainText("Как улучшить качество стетоскопа")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Область: медицина" in window.output.toPlainText()
