"""pytest-qt offscreen тесты вкладки «Локальный ИИ» с фейковым backend."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import QLabel, QPushButton

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for _path in (TESTS, ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from local_ai_helpers import (
    PH1_NAME,
    PH2_NAME,
    TASK,
    make_clarification,
    make_result,
)

from triz_dss.application.local_ai import (
    CRITERIA,
    AnswerGroup,
    CancelledMessage,
    ConstraintStatus,
    ErrorMessage,
    LocalAIResult,
    LocalAIStartError,
    ProgressMessage,
    ResultMessage,
    RuntimeStatus,
)
from triz_dss.engine.ranking import DEFAULT_WEIGHTS, rank
from triz_dss.infrastructure.local_ai import LocalAIRuntime, LocalAIWorkerProcess
from triz_dss.main import MainWindow
from triz_dss.ui.local_ai import LocalAITab


class FakeBackend(QObject):
    progress = Signal(object)
    task_card = Signal(object)
    clarification = Signal(object)
    result = Signal(object)
    error = Signal(object)
    cancelled = Signal(object)
    finished = Signal()

    def __init__(self, status: RuntimeStatus | None = None, *, verdict2: str = "not_applicable") -> None:
        super().__init__()
        self.status = status or RuntimeStatus(
            available=True, message="Локальный ИИ доступен (фейковый backend)."
        )
        self.verdict2 = verdict2
        self.busy = False
        self.auto_clarify = True
        self.started: list[tuple[str, str]] = []
        self.answers_sent: list[tuple[str, list[AnswerGroup]]] = []
        self.finish_flags: list[bool] = []
        self.edits_sent: list[Any] = []
        self.cancel_calls = 0
        self.shutdown_calls = 0
        self.last_task = ""
        self.on_send_answers: Any = None

    def availability(self) -> RuntimeStatus:
        return self.status

    def refresh_availability(self) -> RuntimeStatus:
        return self.status

    def start_analysis(self, request_id: str, task: str, **kwargs: Any) -> None:
        if self.busy:
            raise LocalAIStartError("уже выполняется")
        if not self.status.available:
            raise LocalAIStartError(self.status.message)
        self.busy = True
        self.last_task = task
        self.started.append((request_id, task))
        if "user_edits" in kwargs:
            self.edits_sent.append(kwargs["user_edits"])
        if self.auto_clarify:
            QTimer.singleShot(0, lambda: self._emit_clarification(request_id))

    def _emit_clarification(self, request_id: str) -> None:
        if not self.busy or not self.started or self.started[-1][0] != request_id:
            return
        self.progress.emit(
            ProgressMessage(id=request_id, stage="analysis", state="running", message="Разбор задачи")
        )
        self.progress.emit(
            ProgressMessage(
                id=request_id,
                stage="analysis",
                state="done",
                message="Разбор задачи завершён",
                attempts=1,
                elapsed_seconds=1.2,
            )
        )
        self.progress.emit(
            ProgressMessage(
                id=request_id,
                stage="clarification",
                state="waiting",
                message="Ожидание ответов пользователя",
            )
        )
        self.clarification.emit(make_clarification(request_id))

    def send_answers(
        self,
        request_id: str,
        groups: list[AnswerGroup],
        *,
        round_no: int | None = None,
        finish: bool = False,
        user_edits: Any = None,
    ) -> bool:
        if not self.busy or not self.started or self.started[-1][0] != request_id:
            return False
        self.answers_sent.append((request_id, groups))
        self.finish_flags.append(finish)
        if user_edits is not None:
            self.edits_sent.append(user_edits)
        if callable(self.on_send_answers):
            self.on_send_answers(request_id, groups, round_no, finish, user_edits)
            return True
        task = self.last_task
        QTimer.singleShot(0, lambda: self._emit_result(request_id, groups, task))
        return True

    def send_continue(
        self,
        request_id: str,
        *,
        round_no: int | None = None,
        finish: bool = False,
        user_edits: Any = None,
    ) -> bool:
        if not self.busy or not self.started or self.started[-1][0] != request_id:
            return False
        self.finish_flags.append(finish)
        if user_edits is not None:
            self.edits_sent.append(user_edits)
        task = self.last_task
        QTimer.singleShot(
            0,
            lambda: self._emit_result(
                request_id,
                [],
                task,
                answered=False,
            ),
        )
        return True

    def _emit_result(
        self,
        request_id: str,
        groups: list[AnswerGroup],
        task: str,
        *,
        answered: bool | None = None,
    ) -> None:
        if not self.busy:
            return
        if answered is None:
            answered = any(item.answer for group in groups for item in group.answers)
        self.progress.emit(
            ProgressMessage(
                id=request_id, stage="application", state="running", message="Применение методов"
            )
        )
        self.progress.emit(
            ProgressMessage(
                id=request_id,
                stage="critique",
                state="done",
                message="Критика завершена",
                attempts=1,
                elapsed_seconds=2.0,
            )
        )
        self.busy = False
        self.result.emit(
            ResultMessage(
                id=request_id,
                result=make_result(task=task, answers_used=answered, verdict2=self.verdict2),
            )
        )
        self.finished.emit()

    def emit_error(self, request_id: str, code: str, message: str, stage: str | None = None) -> None:
        self.busy = False
        self.error.emit(ErrorMessage(id=request_id, code=code, stage=stage, message=message))
        self.finished.emit()

    def emit_result(self, request_id: str, result: LocalAIResult) -> None:
        self.busy = False
        self.result.emit(ResultMessage(id=request_id, result=result))
        self.finished.emit()

    def cancel(self) -> None:
        self.cancel_calls += 1
        if self.busy:
            request_id = self.started[-1][0] if self.started else "unknown"
            self.busy = False
            self.cancelled.emit(CancelledMessage(id=request_id))
            self.finished.emit()

    def shutdown(self) -> None:
        self.shutdown_calls += 1
        self.busy = False


def _labels_text(widget: Any) -> str:
    return "\n".join(label.text() for label in widget.findChildren(QLabel))


def _set_spin(tab: LocalAITab, method_id: str, values: dict[str, float | None]) -> None:
    spins = tab._criteria_spins[method_id]
    for criterion, value in values.items():
        spins[criterion].setValue(-0.01 if value is None else value)


def _start_until_clarification(qtbot: Any, tab: LocalAITab) -> None:
    tab.start_analysis()
    qtbot.waitUntil(lambda: not tab.clarification_box.isHidden(), timeout=5000)


def _finish_with_answers(
    qtbot: Any, tab: LocalAITab, *, skip_all: bool = False
) -> None:
    if skip_all:
        tab.skip_button.click()
    else:
        tab.continue_button.click()
    qtbot.waitUntil(
        lambda: tab._current_result is not None and not tab._running, timeout=5000
    )


def test_main_window_keeps_ai_under_knowledge_and_has_explicit_no_ai_mode(qtbot: Any) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    titles = [window.tabs.tabText(index) for index in range(window.tabs.count())]
    assert titles == ["Результаты", "40 приёмов", "Матрица и оценка", "База знаний"]
    assert "Локальный ИИ" not in titles
    assert window.tabs.currentIndex() == 0
    assert not window.tabs.isTabEnabled(1)
    knowledge_titles = [
        window.knowledge_tabs.tabText(index)
        for index in range(window.knowledge_tabs.count())
    ]
    assert knowledge_titles == ["Каталог и знания", "Настройки ИИ"]
    assert window.knowledge_tabs.isAncestorOf(window.local_ai.settings_widget)
    # Основной сценарий по умолчанию — ИИ-анализ; «Без ИИ» — явный выбор.
    assert window.mode_combo.currentData() == "ai"
    assert window.mode_combo.currentIndex() == 0
    assert window.mode_combo.itemData(1) == "no_ai"
    assert "Qwen" in window.mode_combo.currentText()
    # Детерминированный режим сохраняется и доступен как явный выбор.
    window.mode_combo.setCurrentIndex(window.mode_combo.findData("no_ai"))
    window.input.setPlainText(
        "Необходимо увеличить производительность сервера без увеличения энергопотребления."
    )
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.fact_cards["domain"].status.text() == "предположение"
    assert not window.local_ai.backend.busy
    assert window.local_ai.user_text.text() == "Текст задачи ещё не передан."
    assert window.mode_combo.currentData() == "no_ai"


def test_local_ai_scenario_clarification_facts_constraints_and_rating(qtbot: Any) -> None:
    holder = {"text": TASK}
    backend = FakeBackend(verdict2="not_applicable")
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.show()

    assert tab.start_button.isEnabled()
    assert "доступен" in tab.status_label.text()
    assert tab.user_box.title() == "Сообщено пользователем"
    assert tab.analysis_label.textFormat() == Qt.TextFormat.PlainText
    assert tab.user_text.textFormat() == Qt.TextFormat.PlainText

    _start_until_clarification(qtbot, tab)
    assert tab.user_text.text() == TASK
    assert "определить направление потока" in tab.clarification_analysis.text()
    assert tab.question_label.text() == "Вопросы модели:"
    assert "Вопросов: 3" in tab.question_progress.text()
    assert "раунд 1 из 2" in tab.question_progress.text()
    assert "Модель считает фактами" in tab.clarification_analysis.text()
    assert "Текущая структурированная карточка задачи" in tab.clarification_analysis.text()
    assert tab.continue_button.isEnabled() and tab.finish_button.isEnabled()
    assert not tab.start_button.isEnabled()
    assert tab.cancel_button.isEnabled()
    choices = tab._answer_choices
    assert [choice[2] for choice in choices] == [
        "Труба стальная?",
        "Есть ли доступ к наружной поверхности?",
        "Допустим ли локальный нагрев?",
    ]
    questions_text = _labels_text(tab.clarification_methods)
    assert PH1_NAME in questions_text and PH2_NAME in questions_text
    assert "PH-001" not in questions_text and "PH-002" not in questions_text
    assert choices[0][3].text() == "Да" and choices[0][4].text() == "Нет"
    assert choices[0][5].text() == "Неизвестно"
    assert all(choice[5].isChecked() for choice in choices)

    # Все вопросы раунда показаны сразу; ответы отправляются одним нажатием.
    choices[0][3].click()
    choices[1][4].click()
    tab.continue_button.click()
    qtbot.waitUntil(
        lambda: tab._current_result is not None and not tab._running, timeout=5000
    )

    assert len(backend.answers_sent) == 1
    _rid, groups = backend.answers_sent[0]
    by_id = {group.id: group for group in groups}
    assert [(item.question, item.answer) for item in by_id["PH-001"].answers] == [
        ("Труба стальная?", "Да"),
        ("Есть ли доступ к наружной поверхности?", "Нет"),
    ]
    assert [(item.question, item.answer) for item in by_id["PH-002"].answers] == [
        ("Допустим ли локальный нагрев?", ""),
    ]
    assert backend.finish_flags == [False]

    assert tab.user_text.textFormat() == Qt.TextFormat.PlainText
    assert "Труба стальная?: Да" in tab.user_text.text()
    assert TASK in tab.user_text.text()
    assert tab.analysis_label.textFormat() == Qt.TextFormat.PlainText
    assert "Разбор модели" in tab.analysis_label.text()
    assert "Сообщено пользователем" not in tab.analysis_label.text()
    assert "в трубе течёт вода" in tab.analysis_label.text()

    assert not tab.result_box.isHidden()
    cards_text = _labels_text(tab.methods_widget)
    assert PH1_NAME in cards_text and PH2_NAME in cards_text
    assert "tools/data/triz_supplement.json" in cards_text
    assert "PH-001" not in cards_text
    assert "Шаги применения (модель)" in cards_text
    assert "Почему выбрано (модель)" in cards_text
    assert "Условия карточки каталога" in cards_text
    assert "Противопоказания карточки каталога" in cards_text
    assert "Проверки (модель)" in cards_text
    assert "Гипотезы модели" in cards_text
    assert "Критика модели" in cards_text
    assert "Экспериментальная проверка (модель)" in cards_text
    assert tab._method_cards["PH-001"].title() == PH1_NAME

    # Подробности карточки раскрываются по кнопке.
    details_buttons = [
        button for button in tab.findChildren(QPushButton) if button.text() == "Подробнее"
    ]
    assert len(details_buttons) == 2

    checks = tab._confirmed_checks["PH-001"]
    assert len(checks) == 1 and not checks[0].isChecked()
    assert tab._confirmed_labels["PH-001"].text().startswith("Подтверждено пользователем: 0 из 1")
    checks[0].setChecked(True)
    assert tab._confirmed_labels["PH-001"].text().startswith("Подтверждено пользователем: 1 из 1")

    combo1 = tab._constraint_combos["PH-001"]
    combo2 = tab._constraint_combos["PH-002"]
    assert combo1.currentData() == ConstraintStatus.unchecked.value
    assert "не проверены" in tab._recommendation_labels["PH-001"].text()
    assert "Не рекомендуется" in tab._recommendation_labels["PH-001"].text()
    assert "Предварительная сортировка" in tab.rating_summary.text()
    assert "не является итоговой рекомендацией" in tab.rating_summary.text()
    assert "Победитель:" not in tab.rating_summary.text()

    combo1.setCurrentIndex(combo1.findData(ConstraintStatus.satisfied.value))
    assert "Рекомендуется условно" in tab._recommendation_labels["PH-001"].text()
    combo2.setCurrentIndex(combo2.findData(ConstraintStatus.satisfied.value))
    assert "отклонено критикой" in tab._recommendation_labels["PH-002"].text()
    assert "Не рекомендуется" in tab._recommendation_labels["PH-002"].text()

    seven = {criterion: 0.6 for criterion in CRITERIA}
    seven["risks"] = None
    _set_spin(tab, "PH-001", seven)
    expected_partial = rank(
        {name: (None if name == "risks" else 0.6) for name in DEFAULT_WEIGHTS}, DEFAULT_WEIGHTS
    )
    assert expected_partial.score is not None
    assert f"{expected_partial.score:.1f}" in tab._rating_labels["PH-001"].text()
    assert f"{expected_partial.coverage * 100:.0f}%" in tab._rating_labels["PH-001"].text()
    assert "неполный" in tab._rating_labels["PH-001"].text()

    values = {criterion: 0.6 for criterion in CRITERIA}
    _set_spin(tab, "PH-001", values)
    expected_full = rank(values, DEFAULT_WEIGHTS)
    assert expected_full.score is not None and expected_full.coverage == 1.0
    assert f"{expected_full.score:.1f} из 100" in tab._rating_labels["PH-001"].text()
    assert "полнота: 100%" in tab._rating_labels["PH-001"].text()
    # Без ручного подтверждения итоговой рекомендации нет.
    assert "Победитель:" not in tab.rating_summary.text()
    tab.confirm_review_button.click()
    assert "Итоговая рекомендация после ручной проверки ограничений" in tab.rating_summary.text()
    assert "Победитель: " + PH1_NAME in tab.rating_summary.text()
    assert "PH-001" not in tab.rating_summary.text()
    lines = [line for line in tab.rating_summary.text().splitlines() if line[:2].rstrip(".").isdigit()]
    assert lines and PH1_NAME in lines[0]

    combo1.setCurrentIndex(combo1.findData(ConstraintStatus.violated.value))
    assert "Исключено" in tab._recommendation_labels["PH-001"].text()
    assert "Победитель не определён" in tab.rating_summary.text()
    assert "нет рекомендованных" in tab.rating_summary.text()
    assert "исключено" in tab.rating_summary.text()

    # Новый запуск сбрасывает подтверждения, статусы и оценки.
    tab.start_analysis()
    qtbot.waitUntil(lambda: not tab.clarification_box.isHidden(), timeout=5000)
    tab.finish_button.click()
    qtbot.waitUntil(lambda: tab._current_result is not None and not tab._running, timeout=5000)
    assert not tab._confirmed_checks["PH-001"][0].isChecked()
    assert tab._confirmed_labels["PH-001"].text().startswith("Подтверждено пользователем: 0 из 1")
    assert tab._constraint_combos["PH-001"].currentData() == ConstraintStatus.unchecked.value
    assert tab._criteria_spins["PH-001"]["risks"].value() <= -0.005
    assert "полнота: 0%" in tab._rating_labels["PH-001"].text()
    assert "Победитель:" not in tab.rating_summary.text()
    assert len(backend.answers_sent) == 2
    assert backend.finish_flags[-1] is True
    assert all(
        item.answer == ""
        for _rid, sent_groups in backend.answers_sent[1:]
        for group in sent_groups
        for item in group.answers
    )


def test_clarification_shows_all_questions_at_once_yes_no_unknown_and_finish_early(
    qtbot: Any,
) -> None:
    holder = {"text": TASK}
    backend = FakeBackend()
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.show()
    _start_until_clarification(qtbot, tab)
    hint_text = _labels_text(tab.clarification_box)
    assert "«Да»" in hint_text and "«Нет»" in hint_text and "«Неизвестно»" in hint_text
    assert "сразу все" in hint_text and "досрочно" in hint_text
    choices = tab._answer_choices
    assert len(choices) == 3
    assert all(choice[5].isChecked() for choice in choices)

    # Эксклюзивный выбор и смена ответа в строке первого вопроса.
    first_yes, first_no, first_unknown = choices[0][3], choices[0][4], choices[0][5]
    first_yes.click()
    assert first_yes.isChecked() and not first_no.isChecked()
    first_no.click()
    assert first_no.isChecked() and not first_yes.isChecked()
    first_unknown.click()
    assert first_unknown.isChecked()
    first_yes.click()
    choices[1][4].click()
    tab.finish_button.click()
    qtbot.waitUntil(
        lambda: tab._current_result is not None and not tab._running, timeout=5000
    )
    _rid, groups = backend.answers_sent[-1]
    by_id = {group.id: group for group in groups}
    assert [(item.question, item.answer) for item in by_id["PH-001"].answers] == [
        ("Труба стальная?", "Да"),
        ("Есть ли доступ к наружной поверхности?", "Нет"),
    ]
    assert [(item.question, item.answer) for item in by_id["PH-002"].answers] == [
        ("Допустим ли локальный нагрев?", ""),
    ]
    assert backend.finish_flags[-1] is True
    user_text = tab.user_text.text()
    assert f"• {PH1_NAME} | Труба стальная?: Да" in user_text
    assert f"• {PH1_NAME} | Есть ли доступ к наружной поверхности?: Нет" in user_text
    assert PH2_NAME not in user_text
    assert "PH-001" not in user_text
    assert "Уточнения переданы" in tab.notice.text()
    assert all(
        spin.value() <= -0.005
        for spins in tab._criteria_spins.values()
        for spin in spins.values()
    )

    # Досрочное завершение без ответов отправляет пустые ответы и finish=True.
    tab.start_analysis()
    qtbot.waitUntil(lambda: not tab.clarification_box.isHidden(), timeout=5000)
    assert all(choice[5].isChecked() for choice in tab._answer_choices)
    tab.finish_button.click()
    qtbot.waitUntil(
        lambda: tab._current_result is not None and not tab._running, timeout=5000
    )
    _rid2, skipped_groups = backend.answers_sent[-1]
    assert all(
        item.answer == "" for group in skipped_groups for item in group.answers
    )
    assert backend.finish_flags[-1] is True
    assert tab.user_text.text() == TASK
    assert "завершены досрочно" in tab.notice.text()


def test_winner_requires_complete_and_comparable_ratings(qtbot: Any) -> None:
    holder = {"text": TASK}
    backend = FakeBackend(verdict2="supported")
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    _start_until_clarification(qtbot, tab)
    tab.finish_button.click()
    qtbot.waitUntil(lambda: tab._current_result is not None and not tab._running, timeout=5000)
    assert tab.user_text.text() == TASK
    assert "завершены досрочно" in tab.notice.text()

    for method_id in ("PH-001", "PH-002"):
        combo = tab._constraint_combos[method_id]
        combo.setCurrentIndex(combo.findData(ConstraintStatus.satisfied.value))
    assert "Рекомендуется" in tab._recommendation_labels["PH-001"].text()
    assert "Рекомендуется" in tab._recommendation_labels["PH-002"].text()
    tab.confirm_review_button.click()

    same = {criterion: 0.5 for criterion in CRITERIA}
    _set_spin(tab, "PH-001", same)
    _set_spin(tab, "PH-002", same)
    assert "равные баллы" in tab.rating_summary.text()
    assert "Победитель: " not in tab.rating_summary.text()

    better = {criterion: 0.9 for criterion in CRITERIA}
    _set_spin(tab, "PH-002", better)
    lines = [line for line in tab.rating_summary.text().splitlines() if line[:2].rstrip(".").isdigit()]
    assert lines and PH2_NAME in lines[0]
    assert "Победитель: " + PH2_NAME in tab.rating_summary.text()

    _set_spin(
        tab,
        "PH-002",
        {criterion: (0.9 if criterion == "goal" else None) for criterion in CRITERIA},
    )
    assert "оценки неполные" in tab.rating_summary.text()
    assert "Победитель: " not in tab.rating_summary.text()


def test_unavailable_runtime_empty_task_busy_and_error(qtbot: Any, tmp_path: Path) -> None:
    # Реальный backend с отсутствующими компонентами: понятное сообщение, штатный режим доступен.
    missing_root = tmp_path / "no_project"
    runtime = LocalAIRuntime.discover(missing_root)
    real_backend = LocalAIWorkerProcess(runtime)
    unavailable_tab = LocalAITab(lambda: TASK, backend=real_backend)
    qtbot.addWidget(unavailable_tab)
    assert not unavailable_tab.start_button.isEnabled()
    assert "Локальный ИИ недоступен" in unavailable_tab.status_label.text()
    assert "Штатный режим приложения доступен" in unavailable_tab.status_label.text()
    unavailable_tab.start_analysis()
    assert "недоступен" in unavailable_tab.notice.text().lower()
    assert not real_backend.busy

    holder = {"text": ""}
    fake = FakeBackend()
    fake.auto_clarify = False
    tab = LocalAITab(lambda: holder["text"], backend=fake)
    qtbot.addWidget(tab)
    tab.start_analysis()
    assert "Сначала введите задачу" in tab.notice.text()
    assert not fake.started

    holder["text"] = TASK
    tab.start_analysis()
    assert tab._running and len(fake.started) == 1
    request_id = fake.started[0][0]
    assert not tab.start_button.isEnabled()
    tab.start_analysis()
    assert "параллельный запуск запрещён" in tab.notice.text()
    assert len(fake.started) == 1

    fake.emit_error(request_id, "llm", "llama-cli не найден (фейк)", stage="analysis")
    qtbot.waitUntil(lambda: not tab._running, timeout=5000)
    assert "Ошибка локального анализа: llama-cli не найден (фейк)" in tab.notice.text()
    assert tab.start_button.isEnabled()
    assert not tab.cancel_button.isEnabled()
    assert tab.result_box.isHidden()

    # После ошибки можно повторить запуск и отменить его кнопкой.
    tab.start_analysis()
    assert tab._running and len(fake.started) == 2
    tab.cancel_button.click()
    qtbot.waitUntil(lambda: not tab._running, timeout=5000)
    assert fake.cancel_calls == 1
    assert "отменён" in tab.notice.text().lower()
    assert tab.start_button.isEnabled()
    assert not tab.cancel_button.isEnabled()


def test_task_change_cancels_resets_and_rejects_stale_result(qtbot: Any) -> None:
    holder = {"text": TASK}
    fake = FakeBackend()
    fake.auto_clarify = False
    tab = LocalAITab(lambda: holder["text"], backend=fake)
    qtbot.addWidget(tab)

    tab.start_analysis()
    assert tab._running
    holder["text"] = "Другая задача: снизить шум компрессора"
    tab.task_changed()
    qtbot.waitUntil(lambda: not tab._running, timeout=5000)
    assert fake.cancel_calls == 1
    assert "изменена" in tab.stage_label.text().lower()
    assert tab.result_box.isHidden()
    assert tab._current_result is None
    assert tab.user_text.text() == "Текст задачи ещё не передан."
    assert tab.clarification_box.isHidden()

    # Устаревший результат с прежним request_id не принимается.
    stale_id = fake.started[0][0]
    fake.emit_result(stale_id, make_result(task=TASK))
    assert tab._current_result is None
    assert tab.result_box.isHidden()

    # Результат с несовпадающим хешем задачи (текст изменился без сигнала) отклоняется.
    holder["text"] = TASK
    tab.start_analysis()
    request_id = fake.started[-1][0]
    fake.emit_result(request_id, make_result(task=TASK))
    qtbot.waitUntil(lambda: not tab._running, timeout=5000)
    assert tab._current_result is not None

    tab.start_analysis()
    request_id = fake.started[-1][0]
    holder["text"] = "Текст задачи изменён в обход сигнала"
    fake.emit_result(request_id, make_result(task=TASK))
    qtbot.waitUntil(lambda: not tab._running, timeout=5000)
    assert tab._current_result is None
    assert "устарел" in tab.notice.text().lower()
    assert tab.result_box.isHidden()


def test_close_event_calls_local_ai_shutdown(qtbot: Any) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    fake = FakeBackend()
    window.local_ai.backend = fake
    window.close()
    assert fake.shutdown_calls == 1


def test_result_with_empty_questions_and_skipped_clarification_renders(qtbot: Any) -> None:
    holder = {"text": TASK}
    backend = FakeBackend()
    backend.auto_clarify = False
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.start_analysis()
    request_id = backend.started[-1][0]
    base = make_result(task=TASK)
    methods = [
        base.methods[0].model_copy(update={"questions": []}),
        base.methods[1],
    ]
    result = base.model_copy(
        update={"methods": methods, "clarification_skipped": True}
    )
    backend.emit_result(request_id, result)
    qtbot.waitUntil(lambda: tab._current_result is not None and not tab._running, timeout=5000)
    assert not tab.result_box.isHidden()
    assert tab._method_cards["PH-001"].title() == PH1_NAME
    assert "пригодных закрытых вопросов нет" in tab.analysis_label.text()
    assert "ожидание ответов пропущено" in tab.analysis_label.text()
    assert "PH-001" not in _labels_text(tab.methods_widget)


def test_selection_fallback_warning_is_visible_and_persistent(qtbot: Any) -> None:
    holder = {"text": TASK}
    backend = FakeBackend()
    backend.auto_clarify = False
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.show()
    tab.start_analysis()
    assert tab._running
    request_id = backend.started[-1][0]
    backend.emit_result(
        request_id,
        make_result(task=TASK, answers_used=True, selection_fallback=True),
    )
    qtbot.waitUntil(lambda: tab._current_result is not None and not tab._running, timeout=5000)
    assert not tab.result_box.isHidden()
    assert not tab.result_warning.isHidden()
    warning = tab.result_warning.text()
    assert "использован предыдущий выбор" in warning.lower()
    assert "предварительные кандидаты" in warning.lower()
    assert "не успешный повторный подбор" in warning.lower()
    assert "предупреждением" in tab.stage_label.text().lower()
    # Предупреждение остаётся в результате при ручной работе с ограничениями и оценками.
    combo = tab._constraint_combos["PH-001"]
    combo.setCurrentIndex(combo.findData(ConstraintStatus.satisfied.value))
    tab._criteria_spins["PH-001"]["risks"].setValue(0.2)
    assert not tab.result_warning.isHidden()
    assert tab.result_warning.text() == warning
    assert "предварительные кандидаты" in _labels_text(tab).lower()

    # Успешный повторный выбор (без флага) не показывает предупреждение.
    tab.start_analysis()
    request_id2 = backend.started[-1][0]
    backend.emit_result(request_id2, make_result(task=TASK, answers_used=True))
    qtbot.waitUntil(lambda: tab._current_result is not None and not tab._running, timeout=5000)
    assert tab.result_warning.isHidden()
    assert "не успешный повторный подбор" not in _labels_text(tab).lower()


def test_gui_ignores_duplicate_and_late_rounds_and_accumulates_answers(qtbot: Any) -> None:
    holder = {"text": TASK}
    backend = FakeBackend()
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.show()
    _start_until_clarification(qtbot, tab)
    request_id = backend.started[-1][0]
    base = make_clarification(request_id)
    original_text = tab.question_label.text()
    original_questions = [choice[2] for choice in tab._answer_choices]

    duplicate = base.model_copy(
        update={
            "methods": [
                base.methods[0].model_copy(update={"questions": ["Чужой дубль?"]})
            ]
        }
    )
    # Дубль текущего раунда до ответа не сбрасывает вопросы и не перерисовывает их.
    backend.clarification.emit(duplicate)
    assert tab.question_label.text() == original_text
    assert [choice[2] for choice in tab._answer_choices] == original_questions
    assert "Вопросов: 3" in tab.question_progress.text()
    assert tab._awaiting_answers and tab._running

    # Отвечаем на все вопросы одним нажатием; «Неизвестно» остаётся пустым ответом.
    choices = tab._answer_choices
    choices[0][3].click()
    choices[1][4].click()
    # Поздний дубль раунда 1 во время отправки ответов игнорируется.
    backend.clarification.emit(duplicate)
    assert [choice[2] for choice in tab._answer_choices] == original_questions

    round2 = base.model_copy(
        update={
            "round": 2,
            "methods": [
                base.methods[0].model_copy(
                    update={"questions": ["Материал стенки известен?"]}
                )
            ],
        }
    )
    calls = {"count": 0}

    def hook(
        rid: str,
        groups: list[AnswerGroup],
        round_no: int | None,
        finish: bool,
        user_edits: Any,
    ) -> None:
        calls["count"] += 1
        if calls["count"] == 1:
            # Поздний дубль раунда 1 приходит синхронно во время отправки ответов.
            backend.clarification.emit(base)
            QTimer.singleShot(0, lambda: backend.clarification.emit(round2))
        else:
            QTimer.singleShot(
                0, lambda: backend._emit_result(rid, groups, backend.last_task)
            )

    backend.on_send_answers = hook
    tab.continue_button.click()
    qtbot.waitUntil(
        lambda: not tab.clarification_box.isHidden()
        and any(
            "Материал стенки известен?" in choice[2]
            for choice in tab._answer_choices
        ),
        timeout=5000,
    )
    assert tab._clarification is not None and tab._clarification.round == 2
    assert tab._last_clarification_round == 2
    assert tab._round_items == [
        ("PH-001", PH1_NAME, "Материал стенки известен?")
    ]
    assert len(tab._answer_choices) == 1
    round1_text = tab.user_text.text()
    assert f"• {PH1_NAME} | Труба стальная?: Да" in round1_text
    assert f"• {PH1_NAME} | Есть ли доступ к наружной поверхности?: Нет" in round1_text
    assert "Допустим ли локальный нагрев?" not in round1_text
    assert TASK in round1_text

    tab._answer_choices[0][3].click()
    tab.continue_button.click()
    qtbot.waitUntil(
        lambda: tab._current_result is not None and not tab._running, timeout=5000
    )
    user_text = tab.user_text.text()
    assert f"• {PH1_NAME} | Труба стальная?: Да" in user_text
    assert f"• {PH1_NAME} | Есть ли доступ к наружной поверхности?: Нет" in user_text
    assert f"• {PH1_NAME} | Материал стенки известен?: Да" in user_text
    assert TASK in user_text
    assert len(backend.answers_sent) == 2
    _rid2, groups2 = backend.answers_sent[-1]
    assert [group.id for group in groups2] == ["PH-001"]
    assert [(item.question, item.answer) for item in groups2[0].answers] == [
        ("Материал стенки известен?", "Да")
    ]
    assert backend.finish_flags == [False, False]
    assert "Уточнения переданы" in tab.notice.text()

    # Новый запуск сбрасывает накопленные ответы и снова показывает все вопросы раунда 1.
    backend.on_send_answers = None
    tab.start_analysis()
    qtbot.waitUntil(lambda: not tab.clarification_box.isHidden(), timeout=5000)
    assert [choice[2] for choice in tab._answer_choices] == [
        "Труба стальная?",
        "Есть ли доступ к наружной поверхности?",
        "Допустим ли локальный нагрев?",
    ]
    assert "Вопросов: 3" in tab.question_progress.text()
    assert "раунд 1 из 2" in tab.question_progress.text()
    assert tab.user_text.text() == TASK
    assert tab._answer_history == []
    assert tab._last_clarification_round == 1
    tab.finish_button.click()
    qtbot.waitUntil(
        lambda: tab._current_result is not None and not tab._running, timeout=5000
    )
    assert tab.user_text.text() == TASK
    assert "завершены досрочно" in tab.notice.text()


def test_gui_finish_early_in_next_round_keeps_previous_answer_history(qtbot: Any) -> None:
    holder = {"text": TASK}
    backend = FakeBackend()
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.show()
    _start_until_clarification(qtbot, tab)
    request_id = backend.started[-1][0]
    base = make_clarification(request_id)
    round2 = base.model_copy(
        update={
            "round": 2,
            "methods": [
                base.methods[0].model_copy(
                    update={"questions": ["Материал стенки известен?"]}
                )
            ],
        }
    )
    calls = {"count": 0}

    def hook(
        rid: str,
        groups: list[AnswerGroup],
        round_no: int | None,
        finish: bool,
        user_edits: Any,
    ) -> None:
        calls["count"] += 1
        if calls["count"] == 1:
            QTimer.singleShot(0, lambda: backend.clarification.emit(round2))
        else:
            QTimer.singleShot(
                0, lambda: backend._emit_result(rid, groups, backend.last_task)
            )

    backend.on_send_answers = hook
    tab._answer_choices[0][3].click()
    tab.continue_button.click()
    qtbot.waitUntil(
        lambda: not tab.clarification_box.isHidden()
        and any(
            "Материал стенки известен?" in choice[2]
            for choice in tab._answer_choices
        ),
        timeout=5000,
    )
    # Во втором раунде ничего не отвечаем и завершаем досрочно.
    tab.finish_button.click()
    qtbot.waitUntil(
        lambda: tab._current_result is not None and not tab._running, timeout=5000
    )
    user_text = tab.user_text.text()
    assert f"• {PH1_NAME} | Труба стальная?: Да" in user_text
    assert "Материал стенки известен?: Да" not in user_text
    assert "завершены досрочно" in tab.notice.text()
    assert backend.finish_flags == [False, True]


def test_result_layout_summary_score_first_and_details_collapsed(qtbot: Any) -> None:
    holder = {"text": TASK}
    backend = FakeBackend()
    backend.auto_clarify = False
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.show()
    tab.start_analysis()
    request_id = backend.started[-1][0]
    base_result = make_result(task=TASK)
    first_method = base_result.methods[0].model_copy(
        update={"triz_principles": ["Дробление", "Посредник"]}
    )
    result_with_principles = base_result.model_copy(
        update={"methods": [first_method, base_result.methods[1]]}
    )
    backend.emit_result(request_id, result_with_principles)
    qtbot.waitUntil(lambda: tab._current_result is not None and not tab._running, timeout=5000)

    # Слово «черновик» в заголовке результата убрано.
    assert "черновик" not in tab.result_box.title().lower()
    # Сначала идут карточки решений; подробный разбор — ниже.
    result_layout = tab.result_box.layout()
    assert result_layout is not None
    ordered = [result_layout.itemAt(i).widget() for i in range(result_layout.count())]
    assert ordered.index(tab.methods_widget) < ordered.index(tab.answer_summary)
    assert ordered.index(tab.methods_widget) < ordered.index(tab.analysis_label)

    card = tab._method_cards["PH-001"]
    card_layout = card.layout()
    assert card_layout is not None
    # Сразу видны только описание решения и полученная оценка.
    first_label = card_layout.itemAt(0).widget()
    assert isinstance(first_label, QLabel) and first_label.text().startswith("Суть решения:")
    score_label = card_layout.itemAt(1).widget()
    assert score_label is tab._rating_labels["PH-001"]
    assert "Оценка:" in score_label.text()
    _set_spin(tab, "PH-001", {criterion: 0.6 for criterion in CRITERIA})
    assert "Оценка:" in score_label.text()
    assert "из 100" in score_label.text()
    principles_label = card_layout.itemAt(2).widget()
    assert isinstance(principles_label, QLabel)
    assert principles_label.text() == "Приёмы ТРИЗ: Дробление, Посредник"
    details_button = card_layout.itemAt(3).widget()
    details_widget = card_layout.itemAt(4).widget()
    assert isinstance(details_button, QPushButton) and details_button.text() == "Подробнее"
    assert details_widget.isHidden()
    assert details_widget.isAncestorOf(tab._constraint_combos["PH-001"])
    assert details_widget.isAncestorOf(tab._criteria_spins["PH-001"]["goal"])

    details_button.click()
    assert not details_widget.isHidden()
    assert details_button.text() == "Свернуть"
    details_button.click()
    assert details_widget.isHidden()
    assert details_button.text() == "Подробнее"
