"""Ошибки локальной БД не должны выходить из слотов интерфейса."""

from PySide6.QtWidgets import QMessageBox
from sqlalchemy.exc import SQLAlchemyError

from triz_dss.engine.domains import DOMAIN_TERMS
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.main import MainWindow


def _fail(*_args, **_kwargs):
    raise SQLAlchemyError("forced database error")


def test_analysis_reports_db_error_instead_of_raising(qtbot, tmp_path, monkeypatch):
    engine = create_database_engine(tmp_path / "analysis.sqlite")
    migrate(engine)
    window = MainWindow(engine)
    qtbot.addWidget(window)
    messages = []
    monkeypatch.setattr(QMessageBox, "warning",
                        lambda _parent, title, text: messages.append((title, text)))
    monkeypatch.setattr("triz_dss.main.workbook_scenario_questions", _fail)
    window.input.setPlainText("Повысить производительность сервера")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert messages
    assert messages[0][0] == "Ошибка базы знаний"
    assert "forced database error" in messages[0][1]
    engine.dispose()


def test_solutions_report_db_error_instead_of_raising(qtbot, tmp_path, monkeypatch):
    engine = create_database_engine(tmp_path / "solutions.sqlite")
    migrate(engine)
    window = MainWindow(engine)
    qtbot.addWidget(window)
    messages = []
    monkeypatch.setattr(QMessageBox, "warning",
                        lambda _parent, title, text: messages.append((title, text)))
    monkeypatch.setattr("triz_dss.main.load_expert_knowledge", _fail)
    window.input.setPlainText("Повысить производительность сервера")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert messages
    assert messages[0][0] == "Ошибка базы знаний"
    engine.dispose()


def test_refresh_domains_falls_back_to_builtin_terms(qtbot, tmp_path, monkeypatch):
    engine = create_database_engine(tmp_path / "domains.sqlite")
    migrate(engine)
    window = MainWindow(engine)
    qtbot.addWidget(window)
    monkeypatch.setattr("triz_dss.main.load_domain_terms", _fail)
    window._refresh_domains()
    assert "Ошибка базы знаний" in window.notice.text()
    assert window.domain_choice.count() == len(DOMAIN_TERMS)
    engine.dispose()
