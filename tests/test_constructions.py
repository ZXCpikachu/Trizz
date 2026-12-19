"""Безопасные пользовательские конструкции и их редактор."""

import pytest
from sqlalchemy.orm import Session

from triz_dss.engine.constructions import (
    Construction,
    detect_custom,
    validate_construction,
)
from triz_dss.engine.text import analyze
from triz_dss.infrastructure.construction_repository import (
    create_construction,
    delete_construction,
    list_constructions,
    load_constructions,
    update_construction,
)
from triz_dss.infrastructure.database import create_database_engine, migrate


@pytest.mark.parametrize("template", [
    "снизить {X}",
    "{X} без {Y} и {Y}",
    "снизить {X} без {Z}",
    "снизить X без Y",
    "снизить {X} без {Y} {",
])
def test_invalid_templates_are_rejected(template):
    with pytest.raises(ValueError):
        validate_construction(template, "обобщённое")


def test_unknown_kind_is_rejected():
    with pytest.raises(ValueError):
        validate_construction("снизить {X} без {Y}", "случайное")


def test_custom_construction_detects_potential_conflict():
    item = Construction(1, "уменьшить {X} с сохранением {Y}", "обобщённое")
    result = analyze("Нужно уменьшить расход с сохранением скорости.", constructions=(item,))
    custom = [entry for entry in result.contradictions if "обобщённое" in entry.kind]
    assert len(custom) == 1
    assert custom[0].improving == "расход"
    assert custom[0].worsening == "скорости"
    assert custom[0].evidence in result.text


def test_custom_construction_respects_negation_and_disabled_state():
    item = Construction(1, "снизить {X} при сохранении {Y}", "техническое")
    assert not detect_custom("Нельзя снизить расход при сохранении скорости.", (item,))
    disabled = Construction(2, item.template, item.kind, enabled=False)
    assert not detect_custom("Снизить расход при сохранении скорости.", (disabled,))


def test_construction_storage_validates_and_loads_only_enabled(tmp_path):
    engine = create_database_engine(tmp_path / "constructions.sqlite")
    migrate(engine)
    with Session(engine) as session:
        item = create_construction(session, "снизить {X} при сохранении {Y}", "обобщённое")
        session.commit()
        assert [entry.id for entry in list_constructions(session)] == [item.id]
        assert load_constructions(session)[0].template == "снизить {X} при сохранении {Y}"
        update_construction(session, item.id, "уменьшить {X} без {Y}", "техническое", False)
        session.commit()
        assert not load_constructions(session)
        assert len(load_constructions(session, enabled_only=False)) == 1
        with pytest.raises(ValueError):
            create_construction(session, "уменьшить {X} без {Y}", "техническое")
        delete_construction(session, item.id)
        session.commit()
        assert not list_constructions(session)


def test_constructor_dialog_adds_and_updates(qtbot, tmp_path):
    from triz_dss.construction_dialog import ConstructionDialog

    engine = create_database_engine(tmp_path / "dialog.sqlite")
    migrate(engine)
    dialog = ConstructionDialog(engine)
    qtbot.addWidget(dialog)
    dialog.template.setText("снизить {X} при сохранении {Y}")
    dialog.kind.setCurrentIndex(dialog.kind.findData("обобщённое"))
    dialog.add()
    assert dialog.selector.count() == 1
    assert dialog.selector.currentText().startswith("снизить {X}")

    dialog.template.setText("уменьшить {X} без {Y}")
    dialog.kind.setCurrentIndex(dialog.kind.findData("техническое"))
    dialog.enabled.setChecked(False)
    dialog.save()
    with Session(engine) as session:
        saved = list_constructions(session)[0]
        assert saved.kind == "техническое"
        assert not saved.enabled
    engine.dispose()


def test_main_window_uses_saved_constructions(qtbot, tmp_path):
    from triz_dss.main import MainWindow

    engine = create_database_engine(tmp_path / "main.sqlite")
    migrate(engine)
    with Session(engine) as session:
        create_construction(session, "снизить {X} при сохранении {Y}", "обобщённое")
        session.commit()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    window.input.setPlainText("Нужно снизить расход при сохранении скорости.")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "потенциальное обобщённое" in window.output.toPlainText()
    engine.dispose()
