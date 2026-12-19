from threading import Event, get_ident

import pytest
from PySide6.QtCore import QTimer

from triz_dss import main


def test_analysis_keeps_ui_responsive_and_only_latest_request_wins(qtbot, monkeypatch):
    window = main.MainWindow()
    qtbot.addWidget(window)
    entered, release = Event(), Event()
    calls = []
    original = main.analyze
    gui_thread = get_ident()

    def delayed(text, **kwargs):
        calls.append((text, get_ident()))
        if len(calls) == 1:
            entered.set()
            assert release.wait(5)
            raise ValueError("Устаревшая ошибка")
        return original(text, **kwargs)

    monkeypatch.setattr(main, "analyze", delayed)
    warnings = []
    monkeypatch.setattr(main.QMessageBox, "warning", lambda *args: warnings.append(args))
    window.input.setPlainText("Первый запрос")
    window.run_analysis()
    try:
        qtbot.waitUntil(entered.is_set)
        tick = Event()
        QTimer.singleShot(0, tick.set)
        qtbot.waitUntil(tick.is_set)
        assert window.background.busy
        for text in ("Второй запрос", "Повысить производительность сервера"):
            window.input.setPlainText(text)
            window.run_analysis()
    finally:
        release.set()
    qtbot.waitUntil(lambda: not window.background.busy)
    assert [text for text, _ in calls] == ["Первый запрос", "Повысить производительность сервера"]
    assert all(thread != gui_thread for _, thread in calls)
    assert not warnings
    assert window.last_analysis_facts["object"] == "сервер"


@pytest.mark.parametrize("action", ["reset_task", "close"])
def test_discard_running_solution(qtbot, monkeypatch, action):
    window = main.MainWindow()
    qtbot.addWidget(window)
    window.show()
    entered, release = Event(), Event()
    original = main.solve
    threads = []

    def delayed(*args, **kwargs):
        threads.append(get_ident())
        entered.set()
        assert release.wait(5)
        return original(*args, **kwargs)

    monkeypatch.setattr(main, "solve", delayed)
    window.input.setPlainText("Повысить производительность сервера")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    try:
        qtbot.waitUntil(entered.is_set)
        assert threads != [get_ident()]
        getattr(window, action)()
    finally:
        release.set()
    qtbot.waitUntil(lambda: not window.background._running)
    assert window.last_result is None
    assert not window.solution_choices


def test_worker_failure_allows_retry(qtbot, monkeypatch):
    window = main.MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Повысить производительность сервера")

    def fail(*args, **kwargs):
        raise RuntimeError("Отказ обработчика")

    with monkeypatch.context() as patch:
        patch.setattr(main, "analyze", fail)
        window.run_analysis()
        qtbot.waitUntil(lambda: not window.background.busy)
        assert "Отказ обработчика" in window.output.toPlainText()
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy)
    assert window.current_question



def test_server_from_input_to_explanation_and_weights(qtbot, tmp_path):
    from triz_dss.infrastructure.database import create_database_engine

    engine = create_database_engine(tmp_path / "acceptance.sqlite")
    try:
        main.initialize_knowledge(engine)
        window = main.MainWindow(engine)
        qtbot.addWidget(window)
        window.show()
        window.input.setPlainText(
            "Необходимо увеличить производительность сервера без увеличения энергопотребления"
        )
        window.run_analysis()
        qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
        assert window.current_question == "repeated_operations"
        window.answers["repeated_operations"].setCurrentIndex(1)
        for _ in window.answers:
            window.next_button.click()
            qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
        assert window.current_question is None
        assert "Кеширование" in window.output.toPlainText()
        assert window.table.rowCount() == 40
        window.details_button.click()
        assert "Расчёт рейтинга" in window.output.toPlainText()
        original = window.last_result
        window.weight_fields["principle"].setValue(0)
        assert window.last_result is not None and window.last_result is not original
        assert "Кеширование" in window.output.toPlainText()
        window.reset_task()
        assert window.last_result is None and not window.output.toPlainText()
    finally:
        engine.dispose()
