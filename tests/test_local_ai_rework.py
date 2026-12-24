"""Регрессии переработанного ИИ-сценария: GUI, task card, раунды, идеи, оценки."""

from __future__ import annotations

import json
import re
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QLabel, QPushButton

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for _path in (TESTS, ROOT / "tools", ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import triz_catalog
import triz_gui_worker
import triz_pipeline
from local_ai_helpers import (
    PH1_NAME,
    PH1_SOURCE,
    PH2_NAME,
    PH2_SOURCE,
    TASK,
    make_analysis,
    make_result,
)
from test_local_ai_gui import FakeBackend

from triz_dss.application.local_ai import (
    CRITERIA,
    AnalysisPayload,
    AnalyzeRequest,
    AnswerGroup,
    AnswerItem,
    ClarificationMessage,
    ClarificationMethod,
    ConstraintStatus,
    ContinueRequest,
    LocalAIResult,
    MethodResult,
    PreliminaryEstimate,
    ProgressMessage,
    ResultMessage,
    RetrievalPayload,
    RuntimeStatus,
    TaskCard,
    TaskCardMessage,
    TaskContextEdits,
    apply_task_edits,
    edits_prompt_text,
    parse_worker_message,
    task_digest,
    validate_catalog_references,
)
from triz_dss.engine.ranking import DEFAULT_WEIGHTS, rank
from triz_dss.main import MainWindow
from triz_dss.ui.local_ai import LocalAITab


def _labels_text(widget: Any) -> str:
    return "\n".join(label.text() for label in widget.findChildren(QLabel))


def _set_spin(tab: LocalAITab, method_id: str, values: dict[str, float | None]) -> None:
    spins = tab._criteria_spins[method_id]
    for criterion, value in values.items():
        spins[criterion].setValue(-0.01 if value is None else value)


# --------------------------------------------------------------------- main window
def test_main_window_default_routes_to_ai_and_explicit_no_ai_and_unavailable_choice(
    qtbot: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    fake = FakeBackend()
    fake.auto_clarify = False
    window.local_ai.set_backend(fake)
    window.input.setPlainText(TASK)

    # Главная кнопка по умолчанию запускает ИИ-сценарий (локальный Qwen).
    window.analyze_button.click()
    assert len(fake.started) == 1 and fake.busy
    assert window.mode_combo.currentData() == "ai"
    assert window.output.isHidden()
    assert not window.local_ai.progress_widget.isHidden()
    request_id = fake.started[0][0]
    fake.emit_result(request_id, make_result(task=TASK))
    qtbot.waitUntil(
        lambda: not fake.busy and window.local_ai._current_result is not None, timeout=5000
    )
    assert "Проанализировать задачу" in window.analyze_button.text()
    # Дублирующей кнопки запуска ИИ в панели прогресса нет.
    assert window.local_ai.start_button.isHidden()

    # Явный режим «Без ИИ» выполняет старый детерминированный расчёт.
    deterministic_calls: list[int] = []
    monkeypatch.setattr(window, "run_analysis", lambda: deterministic_calls.append(1))
    window.mode_combo.setCurrentIndex(window.mode_combo.findData("no_ai"))
    window.analyze_button.click()
    assert deterministic_calls == [1]
    assert not fake.started[1:]

    # Недоступный ИИ не подменяется молча: пользователь получает явный выбор.
    unavailable = FakeBackend(
        status=RuntimeStatus(available=False, message="Локальный ИИ недоступен: нет Qwen.")
    )
    window.local_ai.set_backend(unavailable)
    window.mode_combo.setCurrentIndex(window.mode_combo.findData("ai"))
    choices: list[str] = []
    monkeypatch.setattr(
        window,
        "_ask_unavailable_choice",
        lambda problem: choices.append(problem) or "cancel",
    )
    window.analyze_button.click()
    assert choices == ["Локальный ИИ недоступен: нет Qwen."]
    assert not unavailable.started
    assert deterministic_calls == [1]  # без выбора «Без ИИ» подмены не было
    monkeypatch.setattr(window, "_ask_unavailable_choice", lambda problem: "no_ai")
    window.analyze_button.click()
    assert window.mode_combo.currentData() == "no_ai"
    assert deterministic_calls == [1, 1]


def test_main_window_task_card_autofill_manual_edits_and_suppressed_priority(
    qtbot: Any,
) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    fake = FakeBackend()
    fake.auto_clarify = False
    window.local_ai.set_backend(fake)
    window.input.setPlainText(TASK)
    window.analyze_button.click()
    request_id = fake.started[-1][0]

    card = TaskCard(
        domain="гидравлика",
        object="труба",
        goal="определить направление потока",
        conditions=["вода в трубе", "труба заполнена"],
        constraints=["не вскрывать"],
        resources=["ультразвуковой расходомер"],
        technical_contradiction="нужно измерить без вскрытия",
        physical_contradiction="стенка должна пропускать сигнал и быть герметичной",
        ideal_result="направление определяется без контакта со средой",
        unknowns=["материал стенки"],
    )
    analysis = make_analysis().model_copy(update={"task_card": card})
    fake.task_card.emit(TaskCardMessage(id=request_id, task_card=card, analysis=analysis))

    assert window.overrides["domain"].text() == "гидравлика"
    assert window.overrides["object"].text() == "труба"
    assert window.overrides["goal"].text() == "определить направление потока"
    assert window.overrides["resources"].text() == "ультразвуковой расходомер"
    assert window.overrides["limits"].text() == "не вскрывать"
    assert window.overrides["conditions"].text() == "вода в трубе; труба заполнена"
    assert window.overrides["technical_contradiction"].text()
    assert window.overrides["physical_contradiction"].text()
    assert window.overrides["ideal_result"].text()
    # Дополнительные поля скрыты до раскрытия, статус — предположение модели.
    assert window.fact_cards["conditions"].isHidden()
    assert window.fact_cards["domain"].status.text() == "предположение"
    window.extra_facts_button.setChecked(True)
    assert not window.fact_cards["conditions"].isHidden()
    assert not window.fact_cards["ideal_result"].isHidden()

    # Ручная правка и снятие факта имеют приоритет над новой карточкой модели.
    window.overrides["goal"].setText("моя цель")
    assert "goal" in window.ai_edited_fields
    window.fact_cards["object"].cleared.emit()
    assert "object" in window.suppressed_facts
    card2 = card.model_copy(
        update={
            "goal": "цель модели 2",
            "object": "другая труба",
            "domain": "механика",
            "conditions": ["условие модели 2"],
        }
    )
    analysis2 = make_analysis().model_copy(update={"task_card": card2})
    fake.task_card.emit(TaskCardMessage(id=request_id, task_card=card2, analysis=analysis2))
    assert window.overrides["goal"].text() == "моя цель"
    assert window.overrides["object"].text() == ""
    assert window.overrides["domain"].text() == "механика"
    assert "условие модели 2" in window.overrides["conditions"].text()
    assert window.fact_cards["goal"].status.text() == "подтверждено"
    assert window.fact_cards["object"].status.text() == "не указано"

    edits = window._ai_edits()
    assert edits is not None
    assert edits.values["goal"] == "моя цель"
    assert "object" in edits.suppressed

    # Правки и снятые факты передаются worker даже без вопросов (в analyze-запросе).
    fake.emit_result(request_id, make_result(task=TASK))
    qtbot.waitUntil(lambda: not fake.busy, timeout=5000)
    fake.edits_sent.clear()
    fake.started.clear()
    window.analyze_button.click()
    assert fake.edits_sent
    sent_edits = fake.edits_sent[-1]
    assert isinstance(sent_edits, TaskContextEdits)
    assert sent_edits.values["goal"] == "моя цель"
    assert "object" in sent_edits.suppressed


def test_main_window_dynamic_rounds_during_clarification_and_manual_edit_not_overwritten(
    qtbot: Any,
) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    fake = FakeBackend()
    fake.auto_clarify = False
    window.local_ai.set_backend(fake)
    window.input.setPlainText(TASK)
    window.analyze_button.click()
    request_id = fake.started[-1][0]

    round1 = ClarificationMessage(
        id=request_id,
        goal="определить направление потока",
        analysis=make_analysis(),
        methods=[
            ClarificationMethod(
                id="PH-001",
                name=PH1_NAME,
                kind="mechanism",
                source=PH1_SOURCE,
                status="verified",
                reason="Первый вопрос раунда.",
                questions=["Труба стальная?"],
            )
        ],
        round=1,
        max_rounds=2,
    )
    window.show()
    window.tabs.setCurrentIndex(3)
    fake.clarification.emit(round1)
    assert window.tabs.currentIndex() == 0
    assert window.local_ai.results_widget.isAncestorOf(window.local_ai.question_label)
    assert window.local_ai.question_label.isVisible()
    assert window.local_ai.continue_button.isVisible()
    assert not window.local_ai.clarification_analysis.isVisible()
    assert not window.local_ai.clarification_box.isHidden()
    assert "Труба стальная?" in _labels_text(window.local_ai.clarification_methods)
    assert "раунд 1 из 2" in window.local_ai.question_progress.text()

    # Пользователь правит поле во время уточнений; ручная правка не затирается карточкой.
    window.overrides["goal"].setText("моя цель из GUI")
    card = TaskCard(goal="цель от модели")
    analysis = make_analysis().model_copy(update={"task_card": card})
    fake.task_card.emit(TaskCardMessage(id=request_id, task_card=card, analysis=analysis))
    assert window.overrides["goal"].text() == "моя цель из GUI"

    sent: list[tuple[int | None, bool, TaskContextEdits | None, list[AnswerGroup]]] = []

    def on_send(
        rid: str,
        groups: list[AnswerGroup],
        round_no: int | None,
        finish: bool,
        edits: TaskContextEdits | None,
    ) -> None:
        sent.append((round_no, finish, edits, groups))
        if len(sent) == 1:
            round2 = ClarificationMessage(
                id=rid,
                goal="определить направление потока",
                analysis=make_analysis(),
                methods=[
                    ClarificationMethod(
                        id="PH-002",
                        name=PH2_NAME,
                        kind="mechanism",
                        source=PH2_SOURCE,
                        status="verified",
                        reason="Модель сформировала следующий вопрос по ответу «Да».",
                        questions=["Доступ к поверхности подтверждён?"],
                    )
                ],
                round=2,
                max_rounds=2,
            )
            QTimer.singleShot(0, lambda: fake.clarification.emit(round2))
        else:
            QTimer.singleShot(
                0, lambda: fake._emit_result(rid, groups, TASK, answered=True)
            )

    fake.on_send_answers = on_send
    window.local_ai._answer_choices[0][3].click()
    window.local_ai.continue_button.click()
    qtbot.waitUntil(
        lambda: "Доступ к поверхности подтверждён?"
        in _labels_text(window.local_ai.clarification_methods),
        timeout=5000,
    )
    assert "раунд 2 из 2" in window.local_ai.question_progress.text()
    assert "Ответьте на вопрос" in window.notice.text()
    assert "анализ продолжается" not in window.notice.text()
    assert window.local_ai.question_label.isVisible()
    assert sent[0][0] == 1 and sent[0][1] is False
    assert sent[0][2] is not None
    assert sent[0][2].values["goal"] == "моя цель из GUI"
    round1_groups = sent[0][3]
    assert round1_groups[0].answers[0].answer == "Да"

    window.local_ai._answer_choices[0][4].click()
    window.local_ai._answer_choices[0][5].click()
    window.local_ai.finish_button.click()
    qtbot.waitUntil(
        lambda: window.local_ai._current_result is not None and not fake.busy, timeout=5000
    )
    assert len(sent) == 2
    assert sent[1][0] == 2 and sent[1][1] is True
    assert sent[1][3][0].answers[0].answer == ""
    assert window.overrides["goal"].text() == "моя цель из GUI"
    assert not window.local_ai.result_box.isHidden()


def test_result_cards_ai_preliminary_scores_user_overrides_ranking_and_model_ideas(
    qtbot: Any,
) -> None:
    base = make_result(task=TASK)
    catalog_method = base.methods[0].model_copy(
        update={
            "preliminary_scores": {
                "goal": PreliminaryEstimate(value=0.5, rationale="Соответствует цели."),
                "risks": PreliminaryEstimate(value=None, rationale="Риск не оценён."),
            }
        }
    )
    idea = MethodResult(
        id="IDEA-001",
        origin="model",
        name="Корреляционный акустический способ",
        kind="idea",
        source="Идея модели",
        status="model_idea",
        reason="Подходит по условиям задачи.",
        questions=[],
        essence="Сравнить шумовые сигналы двух датчиков и оценить направленный сдвиг.",
        steps=["Установить два датчика", "Сравнить корреляцию сигналов"],
        confirmed=["Трубу нельзя вскрывать."],
        hypotheses=["Сигнал различим на фоне шума."],
        data_gaps=["Материал стенки."],
        resources=["Два акустических датчика"],
        calculations=["L = v * t = 100 м (при v = 1000 м/с, t = 0,1 с)"],
        pros=["Не требует вскрытия"],
        cons=["Нужен доступ к двум точкам"],
        risks=["Помехи от арматуры"],
        limitations=["Требуется прямой участок трубы"],
        verdict="conditional",
        conditions_met=[],
        conditions_unclear=["Материал стенки."],
        contraindications_triggered=[],
        critique="Нужно проверить корреляцию на реальном участке.",
        verification=["Проверить знак сдвига на контрольном стенде."],
        card_conditions=[],
        card_contraindications=[],
        card_steps=[],
        card_checks=[],
        preliminary_scores={
            "goal": PreliminaryEstimate(value=0.9, rationale="Точно отвечает цели."),
            "constraints": PreliminaryEstimate(value=0.8, rationale="Не вскрывает трубу."),
            "risks": PreliminaryEstimate(value=None, rationale="Недостаточно данных."),
        },
    )
    result = base.model_copy(update={"methods": [catalog_method, idea]})
    validate_catalog_references(result, triz_catalog.cards_by_id(triz_catalog.build_cards()))

    holder = {"text": TASK}
    backend = FakeBackend()
    backend.auto_clarify = False
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.show()
    tab.start_analysis()
    request_id = backend.started[-1][0]
    backend.emit_result(request_id, result)
    qtbot.waitUntil(
        lambda: tab._current_result is not None and not tab._running, timeout=5000
    )

    cards_text = _labels_text(tab.methods_widget)
    for forbidden in (
        "Собственная идея модели",
        "Идея модели",
        "IDEA-001",
        "model_idea",
        "Тип: idea",
    ):
        assert forbidden not in cards_text
    assert tab._method_cards["IDEA-001"].title() == "Корреляционный акустический способ"
    assert tab._method_cards["IDEA-001"].accessibleName() == "Корреляционный акустический способ"
    assert "IDEA-001" not in tab._method_cards["IDEA-001"].title()
    assert tab._method_cards["PH-001"].title() == PH1_NAME
    assert tab._method_cards["PH-001"].accessibleName() == PH1_NAME
    assert "tools/data/triz_supplement.json" in cards_text
    assert "PH-001" not in cards_text
    assert "Карточка каталога" in cards_text
    # Доступные подписи некаталожного решения не содержат технических меток.
    idea_combo = tab._constraint_combos["IDEA-001"]
    assert "IDEA-001" not in idea_combo.accessibleName()
    assert "Корреляционный акустический способ" in idea_combo.accessibleName()
    assert "IDEA-001" not in tab._criteria_spins["IDEA-001"]["goal"].accessibleName()
    assert "Корреляционный акустический способ" in tab._criteria_spins["IDEA-001"]["goal"].accessibleName()
    assert PH1_NAME in tab._constraint_combos["PH-001"].accessibleName()
    assert "Суть решения:" in cards_text
    assert "Ресурсы:" in cards_text
    assert "Расчёты (только по известным данным):" in cards_text
    assert "Плюсы:" in cards_text and "Минусы:" in cards_text
    assert "Ограничения:" in cards_text and "Риски:" in cards_text
    assert "Экспериментальная проверка (модель):" in cards_text

    # Предварительные оценки ИИ подставлены в редактируемые поля; неизвестное — None.
    assert abs(tab._criteria_spins["IDEA-001"]["goal"].value() - 0.9) < 1e-6
    assert abs(tab._criteria_spins["IDEA-001"]["constraints"].value() - 0.8) < 1e-6
    assert tab._criteria_spins["IDEA-001"]["risks"].value() <= -0.005
    assert tab._criteria_spins["PH-001"]["risks"].value() <= -0.005
    assert "Точно отвечает цели." in tab._preliminary_labels["IDEA-001"]["goal"].text()
    assert "Недостаточно данных." in tab._preliminary_labels["IDEA-001"]["risks"].text()
    assert "Соответствует цели." in tab._preliminary_labels["PH-001"]["goal"].text()

    # Единый rank(DEFAULT_WEIGHTS); карточка каталога и идея модели сравниваются одинаково.
    equal = {criterion: 0.6 for criterion in CRITERIA}
    _set_spin(tab, "PH-001", equal)
    _set_spin(tab, "IDEA-001", equal)
    for method_id in ("PH-001", "IDEA-001"):
        combo = tab._constraint_combos[method_id]
        combo.setCurrentIndex(combo.findData(ConstraintStatus.satisfied.value))
    tab.confirm_review_button.click()
    expected = rank(equal, DEFAULT_WEIGHTS)
    assert expected.score is not None
    assert f"{expected.score:.1f} из 100" in tab._rating_labels["PH-001"].text()
    assert f"{expected.score:.1f} из 100" in tab._rating_labels["IDEA-001"].text()
    assert "равные баллы" in tab.rating_summary.text()  # нет бонуса за каталог/идею

    # Пользовательское изменение оценки перекрывает предварительную оценку ИИ.
    better = {criterion: 0.9 for criterion in CRITERIA}
    _set_spin(tab, "IDEA-001", better)
    summary_lines = [
        line
        for line in tab.rating_summary.text().splitlines()
        if line[:2].rstrip(".").isdigit()
    ]
    assert summary_lines and "Корреляционный акустический способ" in summary_lines[0]
    assert "IDEA-001" not in tab.rating_summary.text()
    assert "Победитель: Корреляционный акустический способ" in tab.rating_summary.text()
    # Рациональное обоснование ИИ остаётся видимым, хотя поле изменено пользователем.
    assert "Точно отвечает цели." in tab._preliminary_labels["IDEA-001"]["goal"].text()
    assert "Предварительная сортировка" in tab.rating_summary.text()
    assert "Итоговая рекомендация после ручной проверки ограничений" in tab.rating_summary.text()

    # Неподтверждённые обязательные ограничения не дают итоговой рекомендации.
    idea_combo = tab._constraint_combos["IDEA-001"]
    idea_combo.setCurrentIndex(idea_combo.findData(ConstraintStatus.unchecked.value))
    assert "не проверены" in tab._recommendation_labels["IDEA-001"].text()
    assert "Победитель: Корреляционный акустический способ" not in tab.rating_summary.text()
    catalog_combo = tab._constraint_combos["PH-001"]
    catalog_combo.setCurrentIndex(catalog_combo.findData(ConstraintStatus.unchecked.value))
    assert "Победитель не определён" in tab.rating_summary.text()
    assert "нет рекомендованных" in tab.rating_summary.text()


def test_non_catalog_question_hides_technical_labels_and_keeps_internal_id(
    qtbot: Any,
) -> None:
    holder = {"text": TASK}
    backend = FakeBackend()
    backend.auto_clarify = False
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.show()
    sent: list[list[AnswerGroup]] = []

    def on_send(
        rid: str,
        groups: list[AnswerGroup],
        round_no: int | None,
        finish: bool,
        edits: TaskContextEdits | None,
    ) -> None:
        sent.append(groups)
        QTimer.singleShot(0, lambda: backend._emit_result(rid, groups, TASK, answered=True))

    backend.on_send_answers = on_send
    tab.start_analysis()
    request_id = backend.started[-1][0]
    message = ClarificationMessage(
        id=request_id,
        goal="определить направление потока",
        analysis=make_analysis(),
        methods=[
            ClarificationMethod(
                id="IDEA-007",
                name="Корреляционный акустический способ",
                kind="idea",
                source="Идея модели",
                status="model_idea",
                reason="Подходит по условиям задачи.",
                questions=["Есть доступ к поверхности?"],
            )
        ],
        round=1,
    )
    backend.clarification.emit(message)
    visible = _labels_text(tab.clarification_methods)
    accessible = " ".join(
        label.accessibleName() for label in tab.clarification_methods.findChildren(QLabel)
    )
    for forbidden in (
        "IDEA-007",
        "IDEA-",
        "Идея модели",
        "Собственная идея",
        "model_idea",
        "тип: idea",
        "Тип: idea",
    ):
        assert forbidden not in visible
        assert forbidden not in accessible
    assert "Корреляционный акустический способ" in visible
    assert "Есть доступ к поверхности?" in visible
    tab._answer_choices[0][3].click()
    tab.continue_button.click()
    qtbot.waitUntil(
        lambda: tab._current_result is not None and not tab._running, timeout=5000
    )
    assert sent and sent[0][0].id == "IDEA-007"  # внутренний ID сохранён
    user_text = tab.user_text.text()
    assert "IDEA-007" not in user_text
    assert "Корреляционный акустический способ | Есть доступ к поверхности?: Да" in user_text


def test_real_widget_signals_isolate_ai_and_no_ai_modes(qtbot: Any) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    task = "Необходимо увеличить производительность сервера без увеличения энергопотребления."

    # В «Без ИИ» реальный запуск показывает старый опросник.
    window.mode_combo.setCurrentIndex(window.mode_combo.findData("no_ai"))
    window.input.setPlainText(task)
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.current_question is not None
    assert window.question_card.isVisible()

    # Переключение в ИИ после старого вопроса: старый опросник скрыт и сброшен.
    window.mode_combo.setCurrentIndex(window.mode_combo.findData("ai"))
    assert window.question_card.isHidden()
    assert window.current_question is None
    assert not window.background.busy
    assert window.output.isHidden()
    assert not window.local_ai.questions_widget.isHidden()
    assert not window.local_ai.progress_widget.isHidden()
    assert window.solve_button.isHidden()
    assert window.action_hint.isHidden()

    # Реальный сигнал выбора области в ИИ не запускает детерминированный анализ.
    window.domain_choice.setCurrentIndex(0)
    window.domain_choice.activated.emit(0)
    assert not window.background.busy
    assert window.question_card.isHidden() and window.current_question is None

    # Кнопок примера и новой задачи нет; изменение текста не показывает старый опросник.
    assert {
        button.text()
        for button in window.findChildren(QPushButton)
    }.isdisjoint({"Подставить пример", "Новая задача"})
    window.input.setPlainText("Другая задача про направление потока")
    qtbot.wait(20)
    assert window.input.toPlainText().startswith("Другая задача")
    assert not window.background.busy
    assert window.question_card.isHidden() and window.current_question is None

    # Автозаполнение ИИ и ручная правка не запускают старый опросник.
    fake = FakeBackend()
    fake.auto_clarify = False
    window.local_ai.set_backend(fake)
    window.analyze_button.click()
    request_id = fake.started[-1][0]
    card = TaskCard(domain="гидравлика", object="труба", goal="определить направление")
    analysis = make_analysis().model_copy(update={"task_card": card})
    fake.task_card.emit(
        TaskCardMessage(id=request_id, task_card=card, analysis=analysis)
    )
    assert window.overrides["object"].text() == "труба"
    assert window.overrides["domain"].text() == "гидравлика"
    assert window.question_card.isHidden() and window.current_question is None
    assert not window.background.busy
    window.overrides["goal"].setText("моя цель")
    assert window.question_card.isHidden() and not window.background.busy

    # В ИИ показываются только ИИ-вопросы Да/Нет/Неизвестно.
    fake.clarification.emit(
        ClarificationMessage(
            id=request_id,
            goal="определить направление",
            analysis=analysis,
            methods=[
                ClarificationMethod(
                    id="PH-001",
                    name=PH1_NAME,
                    kind="mechanism",
                    source=PH1_SOURCE,
                    status="verified",
                    reason="Подходит.",
                    questions=["Труба стальная?"],
                )
            ],
            round=1,
        )
    )
    assert not window.local_ai.clarification_box.isHidden()
    assert window.question_card.isHidden()
    service_buttons = window.local_ai._answer_choices[0]
    assert service_buttons[3].text() == "Да"
    assert service_buttons[4].text() == "Нет"
    assert service_buttons[5].text() == "Неизвестно"

    # Переключение в «Без ИИ» отменяет/скрывает ИИ, чистит незаффиксированные подсказки,
    # не воскрешает старый опросник и игнорирует запоздалые события ИИ.
    window.mode_combo.setCurrentIndex(window.mode_combo.findData("no_ai"))
    assert fake.cancel_calls >= 1
    assert window.local_ai.clarification_box.isHidden()
    assert window.local_ai.questions_widget.isHidden()
    assert window.local_ai.progress_widget.isHidden()
    assert not window.local_ai.results_widget.isHidden()
    assert not window.output.isHidden()
    assert not window.solve_button.isHidden()
    assert not window.action_hint.isHidden()
    assert window.question_card.isHidden() and window.current_question is None
    assert window.overrides["object"].text() == ""
    assert window.overrides["goal"].text() == "моя цель"

    fake.emit_result(request_id, make_result(task=window.input.toPlainText()))
    qtbot.wait(20)
    assert window.local_ai._current_result is None
    assert window.local_ai.result_box.isHidden()
    late_card = TaskCard(object="поздняя труба")
    fake.task_card.emit(
        TaskCardMessage(
            id=request_id,
            task_card=late_card,
            analysis=make_analysis().model_copy(update={"task_card": late_card}),
        )
    )
    assert window.overrides["object"].text() == ""

    # В «Без ИИ» реальные сигналы снова запускают старый детерминированный расчёт/опросник.
    window.input.setPlainText(task)
    assert window.output.toPlainText() == ""
    window.domain_choice.setCurrentIndex(0)
    window.domain_choice.activated.emit(0)
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.output.toPlainText() != ""
    assert bool(window.question_card.isVisible()) == (window.current_question is not None)
    assert window.local_ai.questions_widget.isHidden()
    assert not window.local_ai.backend.busy


# --------------------------------------------------------------------- pipeline prompts
def test_prompts_require_independent_ideas_known_data_and_no_model_total_score() -> None:
    cards = triz_catalog.build_cards()
    cards_by_id = triz_catalog.cards_by_id(cards)
    cards_sample = [cards_by_id["PH-001"], cards_by_id["PH-002"]]
    analysis = {
        "facts": ["в трубе течёт вода"],
        "unknowns": ["материал стенки"],
        "goal": "определить направление потока",
        "search_queries": ["направление потока в трубе"],
        "task_card": {
            "domain": "гидравлика",
            "object": "труба",
            "goal": "определить направление потока",
            "conditions": ["вода в трубе"],
            "constraints": ["не вскрывать"],
            "resources": [],
            "technical_contradiction": "",
            "physical_contradiction": "",
            "ideal_result": "",
            "unknowns": ["материал стенки"],
        },
    }
    selection_prompt = triz_pipeline.build_selection_prompt(
        "задача", analysis, cards_sample, 4, repeated=True, answers_text="- PH-001 | Труба стальная?: Да"
    )
    assert "независимых идей" in selection_prompt
    assert "одна конкретная идея допустима и при непустом каталоге" in selection_prompt
    assert '"selected":[]' in selection_prompt
    assert "IDEA-001" not in selection_prompt
    assert "preliminary_estimates" not in selection_prompt
    assert "пустой selected запрещён" not in selection_prompt
    assert "Компактная схема ответа" in selection_prompt
    assert '"name":"Конкретная независимая идея"' in selection_prompt
    assert '"steps":["первый шаг"]' in selection_prompt
    assert '"hypotheses":["что нужно проверить"]' in selection_prompt
    assert '"verification":["как проверить экспериментально"]' in selection_prompt
    empty_prompt = triz_pipeline.build_selection_prompt("задача", analysis, [], 4)
    assert "Каталог пуст" in empty_prompt
    assert '"selected":[]' in empty_prompt
    assert "независимых идей" in empty_prompt

    selection = {"selected": [{"id": "PH-001", "reason": "подходит"}]}
    applications = {
        "applications": [
            {
                "id": "PH-001",
                "steps": ["шаг"],
                "confirmed": [],
                "hypotheses": ["проверить"],
                "data_gaps": [],
            }
        ]
    }
    app_prompt = triz_pipeline.build_application_prompt(
        "задача", analysis, cards_sample[:1], selection
    )
    assert "essence" in app_prompt and "resources" in app_prompt and "calculations" in app_prompt
    assert "pros" in app_prompt and "cons" in app_prompt and "risks" in app_prompt
    assert "limitations" in app_prompt and "preliminary_estimates" in app_prompt
    assert "только по известным величинам с единицами" in app_prompt
    assert "не итоговый балл" in app_prompt
    crit_prompt = triz_pipeline.build_critique_prompt(
        "задача", analysis, cards_sample[:1], selection, applications
    )
    assert "не выдумывай числовые оценки" in crit_prompt.lower() or "не выдумывай" in crit_prompt.lower()
    assert "итоговый рейтинг" in crit_prompt or "балл" in crit_prompt


# --------------------------------------------------------------------- worker rounds/ideas
class MultiRoundRunner:
    """Фейковый LLM: каждый раунд задаёт новый вопрос, проверяет накопление ответов."""

    QUESTIONS = (
        "Труба стальная?",
        "Есть доступ к поверхности?",
        "Нагрев допустим?",
        "Поток ламинарный?",
        "Труба заполнена жидкостью?",
        "Материал стенки известен?",
    )

    def __init__(self) -> None:
        self.selection_calls = 0
        self.prompts: list[tuple[str, str]] = []

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        if "Дополнительные независимые идеи" in prompt:
            return json.dumps({"ideas": []}, ensure_ascii=False)
        self.prompts.append((stage, prompt))
        if stage == "initial_questions":
            return json.dumps({"questions": ["Возможна установка датчиков?", "Допустима остановка потока?"]})
        if stage == "analysis":
            facts = ["в трубе течёт вода"]
            if "Уточнения пользователя" in prompt:
                facts.append("пользователь дал уточнения")
            return json.dumps(
                {
                    "facts": facts,
                    "unknowns": ["материал стенки"],
                    "goal": "определить направление потока",
                    "search_queries": ["направление потока воды в трубе"],
                },
                ensure_ascii=False,
            )
        if stage == "selection":
            self.selection_calls += 1
            match = re.search(r"Допустимые ID: ([^\n]+)", prompt)
            assert match is not None
            allowed = [part.strip() for part in match.group(1).split(",") if part.strip()]
            index = min(self.selection_calls - 1, len(self.QUESTIONS) - 1)
            questions = [self.QUESTIONS[index]]
            if self.selection_calls == 2:
                # Повтор уже заданного вопроса должен быть отфильтрован дедупликацией.
                questions = [self.QUESTIONS[0], self.QUESTIONS[1]]
            return json.dumps(
                {
                    "selected": [
                        {
                            "id": allowed[0],
                            "reason": f"Выбор раунда {self.selection_calls}.",
                            "questions": questions,
                        }
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "application":
            match = re.search(r"Для каждой карточки из списка \(([^)]+)\)", prompt)
            assert match is not None
            ids = [part.strip() for part in match.group(1).split(",") if part.strip()]
            return json.dumps(
                {
                    "applications": [
                        {
                            "id": card_id,
                            "essence": "Суть решения.",
                            "steps": ["Шаг применения."],
                            "confirmed": [],
                            "hypotheses": ["Требует проверки."],
                            "data_gaps": [],
                            "resources": ["Датчик"],
                            "calculations": [],
                            "pros": ["Плюс"],
                            "cons": ["Минус"],
                            "risks": ["Риск"],
                            "limitations": ["Ограничение"],
                            "preliminary_estimates": {
                                "goal": {"value": 0.7, "rationale": "Предварительно."},
                                "risks": {"value": None, "rationale": "Неизвестно."},
                            },
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "critique":
            match = re.search(r"Для каждого ID из списка \(([^)]+)\)", prompt)
            assert match is not None
            ids = [part.strip() for part in match.group(1).split(",") if part.strip()]
            return json.dumps(
                {
                    "critiques": [
                        {
                            "id": card_id,
                            "verdict": "conditional",
                            "conditions_met": [],
                            "conditions_unclear": ["Материал стенки."],
                            "contraindications_triggered": [],
                            "critique": "Нужна проверка.",
                            "verification": ["Провести эксперимент."],
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        raise AssertionError(f"неожиданная стадия: {stage}")


def test_worker_dynamic_rounds_dedupe_max_five_and_prior_answers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    messages: list[Any] = []
    lock = threading.Lock()

    def capture(message: Any) -> None:
        with lock:
            messages.append(message)

    monkeypatch.setattr(triz_gui_worker, "emit_model", capture)
    tmp_root = tmp_path / "tmp"
    request = AnalyzeRequest(
        id="req-rounds",
        task=TASK,
        retrieval_mode="lexical",
        max_cards=3,
        max_methods=2,
        tmp_dir=str(tmp_root / "job"),
    )
    cards_by_id = triz_catalog.cards_by_id(triz_catalog.build_cards())
    runner = MultiRoundRunner()
    session = triz_gui_worker.WorkerSession(
        request,
        runner_factory=lambda _tmp: runner,
        cards=[cards_by_id["PH-001"], cards_by_id["PH-002"]],
        cache_dir=tmp_path / "cache",
        tmp_root=tmp_root,
        check_local_resources=False,
    )
    thread = threading.Thread(target=session.run, daemon=True)
    thread.start()
    handled = 0
    deadline = time.monotonic() + 30
    while thread.is_alive() and time.monotonic() < deadline:
        with lock:
            clarifications = [m for m in messages if isinstance(m, ClarificationMessage)]
        if len(clarifications) > handled:
            current = clarifications[handled]
            handled += 1
            method = current.methods[0]
            if current.round == 1:
                answer = "Да"
            elif current.round == 2:
                answer = "Нет"
            else:
                answer = "Да"
            ok = session.provide_answers(
                [
                    AnswerGroup(
                        id=method.id,
                        answers=[
                            AnswerItem(question=question, answer=answer)
                            for question in method.questions
                        ],
                    )
                ],
                round_no=current.round,
            )
            assert ok
        time.sleep(0.02)
    thread.join(timeout=20)
    assert not thread.is_alive()
    assert not any(isinstance(m, triz_gui_worker.ErrorMessage) for m in messages)
    clarifications = [m for m in messages if isinstance(m, ClarificationMessage)]
    assert [c.round for c in clarifications] == [1, 2]
    assert all(c.max_rounds == 2 for c in clarifications)
    first_questions = [c.methods[0].questions for c in clarifications]
    # Вопрос 1 не повторяется во втором раунде, хотя модель вернула его снова.
    assert first_questions[0] == ["Труба стальная?", "Возможна установка датчиков?"]
    assert first_questions[1] == ["Есть доступ к поверхности?"]
    assert len({tuple(q) for q in first_questions}) == 2
    result = next(m for m in messages if isinstance(m, ResultMessage)).result
    assert result.answers_used is True
    assert result.selection_fallback is False
    assert result.clarification_skipped is False
    # Повторный выбор получил накопленные ответы; после двух автоматических
    # раундов цикл уточнений завершён.
    selection_prompts = [
        prompt for stage, prompt in runner.prompts if stage == "selection"
    ]
    assert len(selection_prompts) >= 3  # первичный + 2 повторных после каждого раунда
    assert "Труба стальная?: Да — пользователь подтвердил это условие" in selection_prompts[-1]
    assert "Есть доступ к поверхности?: Нет — пользователь опроверг это условие" in selection_prompts[-1]
    assert any(
        isinstance(m, ProgressMessage)
        and m.stage.value == "clarification"
        and m.state.value == "done"
        and "предел раундов" in m.message
        for m in messages
    )
    # Итоговый результат содержит предварительные оценки и подробные поля.
    method = result.methods[0]
    assert method.essence == "Суть решения."
    assert method.preliminary_scores["goal"].value == 0.7
    assert method.preliminary_scores["risks"].value is None
    assert result.retrieval.issued_ids


class EmptyCatalogIdeaRunner:
    """Каталог пуст: модель возвращает только собственную идею с локальным ID."""

    def __init__(self) -> None:
        self.prompts: list[tuple[str, str]] = []

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        if "Дополнительные независимые идеи" in prompt:
            return json.dumps({"ideas": []}, ensure_ascii=False)
        self.prompts.append((stage, prompt))
        if stage == "analysis":
            return json.dumps(
                {
                    "facts": ["факт модели", "снятый факт"],
                    "unknowns": ["Труба заполнена водой?", "Возможна установка датчиков?"],
                    "goal": "цель модели",
                    "search_queries": ["направление потока в трубе"],
                    "task_card": {
                        "domain": "гидравлика",
                        "object": "труба",
                        "goal": "цель модели",
                        "conditions": ["условие модели"],
                        "constraints": ["старое ограничение"],
                        "resources": ["старый ресурс"],
                        "technical_contradiction": "",
                        "physical_contradiction": "",
                        "ideal_result": "",
                        "unknowns": ["неизвестно модели"],
                    },
                },
                ensure_ascii=False,
            )
        if stage == "selection":
            assert "Допустимые ID:" not in prompt
            assert "Каталог пуст" in prompt
            return json.dumps(
                {
                    "selected": [],
                    "ideas": [
                        {
                            "name": "Акустическая корреляция",
                            "reason": "Не требует вскрытия трубы.",
                            "essence": "Сравнить сигналы двух датчиков.",
                            "steps": ["Установить датчики", "Сравнить корреляцию"],
                            "confirmed": ["Трубу нельзя вскрывать."],
                            "hypotheses": ["Сигнал различим."],
                            "data_gaps": ["Материал стенки."],
                            "resources": ["Два датчика"],
                            "calculations": [],
                            "pros": ["Без вскрытия"],
                            "cons": ["Нужен доступ"],
                            "risks": ["Помехи"],
                            "limitations": ["Прямой участок"],
                            "verification": ["Проверить на стенде."],
                            "preliminary_estimates": {
                                "goal": {"value": 0.8, "rationale": "Соответствует цели."},
                                "risks": {"value": None, "rationale": "Недостаточно данных."},
                            },
                        }
                    ],
                },
                ensure_ascii=False,
            )
        if stage == "application":
            return json.dumps(
                {
                    "applications": [
                        {
                            "id": "IDEA-001",
                            "essence": "Корреляционная оценка направления.",
                            "steps": ["Установить датчики", "Оценить сдвиг"],
                            "confirmed": ["Трубу нельзя вскрывать."],
                            "hypotheses": ["Сигнал различим."],
                            "data_gaps": ["Материал стенки."],
                            "resources": ["Два датчика"],
                            "calculations": ["L = v * t = 100 м (при v = 1000 м/с, t = 0,1 с)"],
                            "pros": ["Без вскрытия"],
                            "cons": ["Нужен доступ"],
                            "risks": ["Помехи"],
                            "limitations": ["Прямой участок"],
                            "preliminary_estimates": {
                                "goal": {"value": 0.8, "rationale": "Соответствует цели."},
                                "risks": {"value": None, "rationale": "Недостаточно данных."},
                            },
                        }
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "critique":
            return json.dumps(
                {
                    "critiques": [
                        {
                            "id": "IDEA-001",
                            "verdict": "conditional",
                            "conditions_met": [],
                            "conditions_unclear": ["Материал стенки."],
                            "contraindications_triggered": [],
                            "critique": "Нужна проверка на стенде.",
                            "verification": ["Проверить знак сдвига."],
                        }
                    ]
                },
                ensure_ascii=False,
            )
        raise AssertionError(f"неожиданная стадия: {stage}")


def test_worker_empty_catalog_model_idea_edits_priority_and_initial_questions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    messages: list[Any] = []
    monkeypatch.setattr(triz_gui_worker, "emit_model", messages.append)
    tmp_root = tmp_path / "tmp"
    edits = TaskContextEdits(
        values={"goal": "цель пользователя", "constraints": "не вскрывать"},
        suppressed=["object", "снятый факт"],
    )
    request = AnalyzeRequest(
        id="req-idea",
        task=TASK,
        retrieval_mode="lexical",
        max_cards=3,
        max_methods=2,
        tmp_dir=str(tmp_root / "job"),
        user_edits=edits,
    )
    runner = EmptyCatalogIdeaRunner()
    session = triz_gui_worker.WorkerSession(
        request,
        runner_factory=lambda _tmp: runner,
        cards=[],
        cache_dir=tmp_path / "cache",
        tmp_root=tmp_root,
        check_local_resources=False,
    )
    def capture(message: Any) -> None:
        messages.append(message)
        if isinstance(message, triz_gui_worker.ClarificationMessage):
            assert session.provide_continue(finish=True)

    monkeypatch.setattr(triz_gui_worker, "emit_model", capture)
    session.run()
    assert not any(isinstance(m, triz_gui_worker.ErrorMessage) for m in messages)
    assert any(isinstance(m, ClarificationMessage) for m in messages)
    task_cards = [m for m in messages if isinstance(m, TaskCardMessage)]
    assert task_cards
    card = task_cards[-1].task_card
    assert card.goal == "цель пользователя"
    assert card.object == ""
    assert card.constraints == ["не вскрывать"]
    assert card.conditions == ["условие модели"]
    result = next(m for m in messages if isinstance(m, ResultMessage)).result
    assert result.clarification_skipped is False
    assert result.answers_used is False
    assert result.retrieval.issued_ids == []
    assert result.retrieval.mode == "lexical"
    assert result.retrieval_status
    assert result.methods[0].id == "IDEA-001"
    assert result.methods[0].origin == "model"
    assert result.methods[0].source == "Идея модели"
    assert result.methods[0].kind == "idea"
    assert result.methods[0].status == "model_idea"
    assert result.methods[0].steps == ["Установить датчики", "Оценить сдвиг"]
    assert result.methods[0].preliminary_scores["goal"].value == 0.8
    assert result.methods[0].preliminary_scores["goal"].rationale == "Соответствует цели."
    assert result.methods[0].preliminary_scores["risks"].value is None
    assert "снятый факт" not in result.analysis.facts
    assert "факт модели" in result.analysis.facts
    assert result.analysis.task_card.goal == "цель пользователя"
    validate_catalog_references(result, {})
    assert any(
        isinstance(m, ProgressMessage)
        and m.stage.value == "clarification"
        and m.state.value == "waiting"
        for m in messages
    )
    analysis_prompt = next(prompt for stage, prompt in runner.prompts if stage == "analysis")
    assert "Правки пользователя" in analysis_prompt
    assert "цель пользователя" in analysis_prompt
    assert "снято/исключено пользователем: object; снятый факт" in analysis_prompt
    selection_prompt = next(prompt for stage, prompt in runner.prompts if stage == "selection")
    assert "независимых идей" in selection_prompt
    assert "Компактная схема ответа" in selection_prompt
    app_prompt = next(prompt for stage, prompt in runner.prompts if stage == "application")
    assert "IDEA-001" in app_prompt
    assert "только по известным величинам с единицами" in app_prompt
    assert "не итоговый балл" in app_prompt
    crit_prompt = next(prompt for stage, prompt in runner.prompts if stage == "critique")
    assert "IDEA-001" in crit_prompt


# --------------------------------------------------------------------- contract
def test_contract_task_edits_continue_and_model_idea_validation() -> None:
    card = TaskCard(domain="гидравлика", object="труба", goal="цель", constraints=["старое"],
                    conditions=["условие"], resources=["ресурс"])
    edits = TaskContextEdits(values={"goal": "новая цель", "constraints": "a; b"},
                             suppressed=["object", "условие"])
    merged = apply_task_edits(card, edits)
    assert merged.goal == "новая цель"
    assert merged.object == ""
    assert merged.constraints == ["a", "b"]
    assert merged.conditions == []
    assert "Правки пользователя" in edits_prompt_text(edits)
    assert edits_prompt_text(None) == ""
    with pytest.raises(ValueError):
        TaskContextEdits(values={"unknown": "x"})
    with pytest.raises(ValueError):
        TaskContextEdits(values={"goal": "x" * 4001})

    continue_request = parse_worker_message(
        json.dumps(
            {
                "type": "progress",
                "id": "r1",
                "stage": "clarification",
                "state": "done",
                "message": "ok",
            }
        )
    )
    assert isinstance(continue_request, ProgressMessage)
    parsed_continue = ContinueRequest.model_validate(
        {"type": "continue", "id": "r1", "round": 2, "finish": True,
         "user_edits": {"values": {"goal": "g"}, "suppressed": ["object"]}}
    )
    assert parsed_continue.round == 2 and parsed_continue.finish is True
    parsed_card = parse_worker_message(
        TaskCardMessage(
            id="r1",
            task_card=card,
            analysis=AnalysisPayload(
                facts=["факт"], unknowns=[], goal="цель", search_queries=["запрос"], task_card=card
            ),
        ).model_dump_json()
    )
    assert isinstance(parsed_card, TaskCardMessage)
    assert parsed_card.task_card.domain == "гидравлика"

    # Идея модели с локальным ID и источником «Идея модели» допустима без каталога.
    idea = MethodResult(
        id="IDEA-001",
        origin="model",
        name="Идея",
        kind="idea",
        source="Идея модели",
        status="model_idea",
        reason="Обоснование",
        questions=[],
        steps=["шаг"],
        hypotheses=["проверить"],
        verdict="conditional",
        critique="критика",
        verification=["эксперимент"],
        preliminary_scores={"goal": PreliminaryEstimate(value=0.5, rationale="ок")},
    )
    stage = {
        "analysis": {"attempts": 1, "retries": 0, "elapsed_seconds": 1.0},
        "selection": {"attempts": 1, "retries": 0, "elapsed_seconds": 1.0},
        "application": {"attempts": 1, "retries": 0, "elapsed_seconds": 1.0},
        "critique": {"attempts": 1, "retries": 0, "elapsed_seconds": 1.0},
    }
    result = LocalAIResult(
        task_sha256=task_digest("задача"),
        offline=True,
        answers_used=False,
        analysis=AnalysisPayload(
            facts=["факт"], unknowns=[], goal="цель", search_queries=["запрос"]
        ),
        retrieval=RetrievalPayload(mode="lexical", queries=["запрос"], issued_ids=[], top=[]),
        methods=[idea],
        stage_meta=stage,
        elapsed_seconds=1.0,
        clarification_skipped=True,
    )
    validate_catalog_references(result, {})
    bad_idea = idea.model_copy(update={"source": "каталог"})
    with pytest.raises(ValueError, match="источник"):
        validate_catalog_references(result.model_copy(update={"methods": [bad_idea]}), {})
    bad_id = idea.model_copy(update={"id": "PH-999"})
    with pytest.raises(ValueError, match="IDEA-NNN"):
        validate_catalog_references(result.model_copy(update={"methods": [bad_id]}), {})


def test_pipeline_validation_ideas_and_task_card() -> None:
    analysis = triz_pipeline.validate_analysis(
        {
            "facts": ["факт"],
            "unknowns": [],
            "goal": "цель",
            "search_queries": ["запрос"],
            "task_card": {
                "domain": "гидравлика",
                "object": None,
                "goal": "цель",
                "conditions": ["условие"],
                "constraints": None,
                "resources": [],
                "technical_contradiction": "",
                "physical_contradiction": "",
                "ideal_result": "",
                "unknowns": [],
            },
        }
    )
    assert analysis["task_card"]["domain"] == "гидравлика"
    assert analysis["task_card"]["object"] == ""
    assert analysis["task_card"]["constraints"] == []

    selected, rejected = triz_pipeline.validate_selection_working(
        {
            "selected": [],
            "ideas": [
                {
                    "name": "Идея",
                    "reason": "Подходит",
                    "essence": "Суть",
                    "steps": ["шаг"],
                    "confirmed": [],
                    "hypotheses": ["проверить"],
                    "data_gaps": [],
                    "resources": [],
                    "calculations": [],
                    "pros": [],
                    "cons": [],
                    "risks": [],
                    "limitations": [],
                    "verification": ["эксперимент"],
                    "preliminary_estimates": {
                        "goal": {"value": 0.6, "rationale": "ок"},
                        "risks": {"value": None, "rationale": "неизвестно"},
                    },
                }
            ],
        },
        allowed_ids=set(),
        max_methods=4,
        allow_empty_catalog=True,
    )
    assert selected["selected"] == [] and selected["ideas"][0]["name"] == "Идея"
    assert rejected == []
    with pytest.raises(triz_pipeline.ValidationError):
        triz_pipeline.validate_selection_working(
            {
                "selected": [{"id": "PH-999", "reason": "x", "questions": ["Труба стальная?"]}],
                "ideas": [],
            },
            allowed_ids={"PH-001"},
            max_methods=4,
        )
    with pytest.raises(triz_pipeline.ValidationError):
        triz_pipeline.validate_selection_working(
            {
                "selected": [],
                "ideas": [
                    {
                        "name": "Идея",
                        "reason": "Подходит",
                        "essence": "Суть",
                        "steps": ["шаг"],
                        "hypotheses": ["проверить"],
                        "verification": ["эксперимент"],
                        "preliminary_estimates": {
                            "goal": {"value": 1.5, "rationale": "вне диапазона"}
                        },
                    }
                ],
            },
            allowed_ids=set(),
            max_methods=4,
            allow_empty_catalog=True,
        )


def test_ai_questions_in_results_visible_with_hidden_sidebar_and_clean_restart(
    qtbot: Any,
) -> None:
    window = MainWindow()
    qtbot.addWidget(window)
    fake = FakeBackend()
    fake.auto_clarify = False
    window.local_ai.set_backend(fake)
    window.show()
    content = window.local_ai.results_widget.widget()
    assert content.isAncestorOf(window.question_card)
    assert content.isAncestorOf(window.local_ai.questions_widget)
    assert not window.left_panel.isAncestorOf(window.question_card)
    layout = window.local_ai.results_content_layout
    assert layout.indexOf(window.question_card) < layout.indexOf(
        window.local_ai.questions_widget
    )
    assert layout.indexOf(window.local_ai.questions_widget) < layout.indexOf(
        window.local_ai.result_box
    )

    window.sidebar_toggle.click()
    assert window.left_panel.isHidden()
    window.input.setPlainText(TASK)
    window.overrides["goal"].setText("ручная цель")
    window.tabs.setCurrentIndex(3)
    window.analyze_button.click()
    assert len(fake.started) == 1
    request_id, _started_task = fake.started[-1]
    assert fake.edits_sent and fake.edits_sent[-1].values["goal"] == "ручная цель"

    card = TaskCard(
        domain="гидравлика",
        object="труба",
        goal="определить направление потока",
    )
    analysis = make_analysis().model_copy(update={"task_card": card})
    fake.task_card.emit(
        TaskCardMessage(id=request_id, task_card=card, analysis=analysis)
    )
    message = ClarificationMessage(
        id=request_id,
        goal="определить направление потока",
        analysis=analysis,
        methods=[
            ClarificationMethod(
                id="PH-001",
                name=PH1_NAME,
                kind="mechanism",
                source=PH1_SOURCE,
                status="verified",
                reason="Подходит.",
                questions=["Труба стальная?"],
            )
        ],
        round=1,
    )
    fake.clarification.emit(message)
    assert window.tabs.currentIndex() == 0
    assert window.local_ai.questions_widget.isVisible()
    assert window.local_ai.clarification_box.isVisible()
    assert window.question_card.isHidden()
    assert "Труба стальная?" in _labels_text(window.local_ai.clarification_methods)
    assert window.local_ai.results_widget.verticalScrollBar().value() == 0

    # Повтор того же раунда не создаёт дублей старых вопросов.
    fake.clarification.emit(message)
    assert _labels_text(window.local_ai.clarification_methods).count(
        "Труба стальная?"
    ) == 1
    window.local_ai._answer_choices[0][3].click()
    window.overrides["resources"].setText("датчик")

    # Изменённый текст запускает новый анализ без прошлых фактов, ответов и правок.
    new_task = "Снизить шум насоса без потери напора"
    window.input.setPlainText(new_task)
    assert window.overrides["goal"].text() == ""
    assert window.overrides["resources"].text() == ""
    assert window.overrides["object"].text() == ""
    assert window.local_ai.clarification_box.isHidden()
    assert window.local_ai._answer_choices == []
    assert window.local_ai._answer_history == []
    assert window.local_ai._clarification is None
    assert window.question_card.isHidden() and window.current_question is None
    edits_before = len(fake.edits_sent)
    window.analyze_button.click()
    assert len(fake.started) == 2
    assert fake.started[-1][1] == new_task
    assert len(fake.edits_sent) == edits_before
    assert window.local_ai._current_result is None
