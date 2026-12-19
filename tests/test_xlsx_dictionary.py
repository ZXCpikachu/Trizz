from pathlib import Path

import pytest
from openpyxl import Workbook
from PySide6.QtWidgets import QFileDialog, QMessageBox
from sqlalchemy import select
from sqlalchemy.orm import Session

from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.models import Domain
from triz_dss.infrastructure.xlsx_dictionary import (
    apply_dictionary,
    load_aliases,
    preview_dictionary,
)
from triz_dss.main import MainWindow


def make_book(path: Path, extra=()):
    book = Workbook()
    sheet = book.active
    sheet.title = " Domains "
    sheet.append(["domain_name", "DOMAIN_ID", "enabled"])
    sheet.append(["Электроника", "D1", True])
    sheet.append(["Отключена", "D2", False])
    sheet = book.create_sheet("Dictionary")
    sheet.append(["term_type", "term", "domain_id", "canonical_term", "is_ambiguous"])
    sheet.append(["domain", "микросхемы", "D1"])
    sheet.append(["object", "CPU", "D1", "процессор"])
    sheet.append(["object", " cpu ", "D1", "процессор"])
    sheet.append(["goal", "улучшить теплоотвод", "D1", "улучшить охлаждение процессора"])
    sheet.append(["object", "чип", "D2", "процессор"])
    sheet.append(["object", "ядро", "D1", "процессор", True])
    for row in extra:
        sheet.append(row)
    book.create_sheet("Rules")
    book.save(path)


@pytest.fixture()
def data(tmp_path):
    engine = create_database_engine(tmp_path / "test.sqlite")
    migrate(engine)
    path = tmp_path / "test.xlsx"
    make_book(path)
    yield engine, path
    engine.dispose()


def test_preview_is_read_only_and_import_idempotent(data):
    engine, path = data
    with Session(engine) as db:
        plan = preview_dictionary(path, db)
        assert plan.keywords == {("электроника", "микросхема")}
        assert len(plan.aliases) == 2 and plan.skipped == 3
        assert plan.other_sheets == ["Rules"]
        assert db.scalar(select(Domain)) is None
        apply_dictionary(plan, db)
        db.commit()
    with Session(engine) as db:
        again = preview_dictionary(path, db)
        assert not (again.domains or again.keywords or again.aliases)
        assert len(load_aliases(db)) == 2


@pytest.mark.parametrize("bad", [
    ["object", "CPU", "D1", "вентилятор"],
    ["object", "GPU", "D3", "видеокарта"],
    ["object", "=A2", "D1", "формула"],
])
def test_bad_row_rejected_before_writes(data, bad):
    engine, path = data
    make_book(path, [bad])
    with Session(engine) as db, pytest.raises(ValueError, match="строка 8"):
        preview_dictionary(path, db)


@pytest.mark.parametrize("confirm", [True, False])
def test_gui_import_and_analysis(data, qtbot, monkeypatch, confirm):
    engine, path = data
    window = MainWindow(engine)
    qtbot.addWidget(window)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(path), ""))
    answer = QMessageBox.StandardButton.Yes if confirm else QMessageBox.StandardButton.No
    monkeypatch.setattr(QMessageBox, "exec", lambda *_: answer)
    monkeypatch.setattr(QMessageBox, "information", lambda *_: None)
    window.import_button.click()
    qtbot.waitUntil(window.import_button.isEnabled)
    window.input.setPlainText("CPU: улучшить теплоотвод")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    text = window.output.toPlainText()
    assert ("Область: электроника" in text) == confirm
    assert ("Объект: процессор" in text) == confirm
    assert ("Цель: улучшить охлаждение процессора" in text) == confirm
    assert all(key.startswith("basic_") for key in window.custom_answers)
    if confirm:
        assert not window.custom_answers
    window.input.setPlainText("Для CPU нужно улучшить теплоотвод без увеличения шума")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert ("Цель: улучшить охлаждение процессора" in window.output.toPlainText()) == confirm
