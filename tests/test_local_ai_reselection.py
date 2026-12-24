"""Регрессия повторного выбора в worker: пустой selected, fallback, ошибки, успех."""

from __future__ import annotations

import json
import re
import sys
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for _path in (TESTS, ROOT / "tools", ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import triz_catalog
import triz_gui_worker
import triz_pipeline

from triz_dss.application.local_ai import (
    AnalyzeRequest,
    AnswerGroup,
    AnswerItem,
    CancelledMessage,
    ClarificationMessage,
    ErrorMessage,
    ProgressMessage,
    ResultMessage,
    validate_catalog_references,
)

TASK = "Инженерная задача"
QUESTION = "Время пиков прогнозируемо?"
ANSWER = "Да"
ANSWER_MARKER = f"{QUESTION}: {ANSWER}"


def _ids_from_prompt(prompt: str, pattern: str) -> list[str]:
    match = re.search(pattern, prompt)
    assert match is not None, prompt[:500]
    return [part.strip() for part in match.group(1).split(",") if part.strip()]


class ReselectionRunner:
    """Фейковый LLM: реальные ответы каталога/поиска, фиктивные JSON стадий."""

    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.selection_calls = 0
        self.application_calls = 0
        self.critique_calls = 0
        self.prompts: list[tuple[str, str]] = []
        self.stage_calls: Counter[str] = Counter()
        self.initial_card_id = ""
        self.repeated_allowed_ids: list[list[str]] = []
        self.new_selected_id = ""

    def cancel(self) -> None:
        pass

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        if "Дополнительные независимые идеи" in prompt:
            return json.dumps({"ideas": []}, ensure_ascii=False)
        self.prompts.append((stage, prompt))
        self.stage_calls[stage] += 1
        if stage == "initial_questions":
            return json.dumps({"questions": ["Возможна установка датчиков?", "Допустима остановка потока?"]})
        if stage == "analysis":
            if ANSWER_MARKER in prompt:
                return json.dumps(
                    {
                        "facts": [
                            "в трубе течёт вода",
                            "пользователь сообщил: время пиков прогнозируемо — да",
                        ],
                        "unknowns": ["материал трубы"],
                        "goal": "определить направление потока воды в трубе без вскрытия",
                        "search_queries": ["шум компрессора"],
                    },
                    ensure_ascii=False,
                )
            return json.dumps(
                {
                    "facts": ["в трубе течёт вода", "трубу нельзя вскрывать"],
                    "unknowns": ["материал и диаметр трубы"],
                    "goal": "определить направление потока воды в трубе без вскрытия",
                    "search_queries": ["направление потока воды в трубе"],
                },
                ensure_ascii=False,
            )
        if stage == "selection":
            self.selection_calls += 1
            if self.mode == "primary_empty":
                return json.dumps({"selected": []}, ensure_ascii=False)
            if self.mode == "primary_open_retry":
                allowed = _ids_from_prompt(prompt, r"Допустимые ID: ([^\n]+)")
                if self.selection_calls in {1, 2}:
                    self.initial_card_id = allowed[0]
                    question = (
                        "Как определить материал трубы?"
                        if self.selection_calls == 1
                        else "Труба стальная?"
                    )
                    return json.dumps(
                        {
                            "selected": [
                                {
                                    "id": self.initial_card_id,
                                    "reason": "Исходное обоснование применимости.",
                                    "questions": [question],
                                }
                            ]
                        },
                        ensure_ascii=False,
                    )
                self.repeated_allowed_ids.append(allowed)
                chosen = next(
                    (card_id for card_id in allowed if card_id != self.initial_card_id),
                    allowed[0],
                )
                self.new_selected_id = chosen
                return json.dumps(
                    {
                        "selected": [
                            {
                                "id": chosen,
                                "reason": "Перевыбранное обоснование с учётом ответов.",
                                "questions": ["Труба стальная?"],
                            }
                        ]
                    },
                    ensure_ascii=False,
                )
            if self.selection_calls == 1:
                allowed = _ids_from_prompt(prompt, r"Допустимые ID: ([^\n]+)")
                self.initial_card_id = allowed[0]
                return json.dumps(
                    {
                        "selected": [
                            {
                                "id": self.initial_card_id,
                                "reason": "Исходное обоснование применимости.",
                                "questions": [QUESTION],
                            }
                        ]
                    },
                    ensure_ascii=False,
                )
            allowed = _ids_from_prompt(prompt, r"Допустимые ID: ([^\n]+)")
            self.repeated_allowed_ids.append(allowed)
            if self.mode in {"success", "open_retry"}:
                candidates = [card_id for card_id in allowed if card_id != self.initial_card_id]
                chosen = candidates[-1] if candidates else allowed[0]
                self.new_selected_id = chosen
                if self.mode == "open_retry" and self.selection_calls == 2:
                    question = "Как определить материал трубы?"
                elif self.mode == "open_retry":
                    question = "Труба стальная?"
                else:
                    question = "Достаточно ли данных для применения?"
                return json.dumps(
                    {
                        "selected": [
                            {
                                "id": chosen,
                                "reason": "Перевыбранное обоснование с учётом ответов.",
                                "questions": [question],
                            }
                        ]
                    },
                    ensure_ascii=False,
                )
            if self.mode == "fallback":
                return json.dumps({"selected": []}, ensure_ascii=False)
            if self.mode == "api_error":
                if self.selection_calls == 2:
                    return json.dumps({"selected": []}, ensure_ascii=False)
                raise triz_pipeline.LLMError(
                    "DeepSeek API: превышен лимит запросов (HTTP 429). Повторите позже."
                )
            if self.mode == "cancel":
                raise triz_pipeline.PipelineCancelled("Запуск остановлен пользователем")
            raise AssertionError(f"неизвестный режим: {self.mode}")
        if stage == "application":
            self.application_calls += 1
            ids = _ids_from_prompt(
                prompt, r"Для каждой карточки из списка \(([^)]+)\)"
            )
            return json.dumps(
                {
                    "applications": [
                        {
                            "id": card_id,
                            "steps": ["Шаг применения с учётом ответов пользователя."],
                            "confirmed": ["Труба не вскрывается."],
                            "hypotheses": ["Условная идея требует проверки."],
                            "data_gaps": ["Материал стенки."],
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "critique":
            self.critique_calls += 1
            ids = _ids_from_prompt(prompt, r"Для каждого ID из списка \(([^)]+)\)")
            return json.dumps(
                {
                    "critiques": [
                        {
                            "id": card_id,
                            "verdict": "conditional",
                            "conditions_met": [],
                            "conditions_unclear": ["Материал стенки."],
                            "contraindications_triggered": [],
                            "critique": "Нужно проверить применимость с учётом ответов.",
                            "verification": ["Проверить материал и доступ."],
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        raise AssertionError(f"неожиданная стадия: {stage}")

    def prompts_for(self, stage: str) -> list[str]:
        return [prompt for name, prompt in self.prompts if name == stage]


def _capture_messages(monkeypatch: pytest.MonkeyPatch) -> tuple[list[Any], threading.Lock]:
    messages: list[Any] = []
    lock = threading.Lock()

    def capture(message: Any) -> None:
        with lock:
            messages.append(message)

    monkeypatch.setattr(triz_gui_worker, "emit_model", capture)
    return messages, lock


def _wait_for(
    predicate: Any,
    messages: list[Any],
    lock: threading.Lock,
    timeout: float = 10.0,
) -> Any:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with lock:
            for message in messages:
                if predicate(message):
                    return message
        time.sleep(0.02)
    return None


def _run_session(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    runner: ReselectionRunner,
    *,
    answer: str | None = ANSWER,
    wait_clarification: bool = True,
) -> tuple[Any, list[Any], threading.Thread]:
    cards = triz_catalog.build_cards()
    tmp_root = tmp_path / "tmp"
    request = AnalyzeRequest(
        id=f"req-{runner.mode}",
        task=TASK,
        retrieval_mode="lexical",
        max_cards=2,
        max_methods=2,
        tmp_dir=str(tmp_root / "job"),
    )
    messages, lock = _capture_messages(monkeypatch)
    session = triz_gui_worker.WorkerSession(
        request,
        runner_factory=lambda _tmp: runner,
        cards=cards,
        cache_dir=tmp_path / "cache",
        tmp_root=tmp_root,
        check_local_resources=False,
    )
    thread = threading.Thread(target=session.run, daemon=True)
    thread.start()
    if wait_clarification:
        clarification = _wait_for(
            lambda m: isinstance(m, ClarificationMessage), messages, lock
        )
        assert isinstance(clarification, ClarificationMessage)
        if answer is not None:
            method = clarification.methods[0]
            ok = session.provide_answers(
                [
                    AnswerGroup(
                        id=method.id,
                        answers=[
                            AnswerItem(question=question, answer=answer if index == 0 else "")
                            for index, question in enumerate(method.questions)
                        ],
                    )
                ]
            )
            assert ok
        # Последующие раунды уточнений завершаем досрочно, сохраняя ответы первого.
        handled = 1
        deadline = time.monotonic() + 20
        while thread.is_alive() and time.monotonic() < deadline:
            with lock:
                clarifications = [
                    message for message in messages if isinstance(message, ClarificationMessage)
                ]
            if len(clarifications) > handled:
                current = clarifications[handled]
                handled += 1
                assert session.provide_continue(finish=True, round_no=current.round)
            time.sleep(0.02)
    thread.join(timeout=20)
    assert not thread.is_alive()
    return session, messages, thread


def test_worker_two_empty_repeated_selections_use_previous_selection_as_preliminary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = ReselectionRunner("fallback")
    cards_by_id = triz_catalog.cards_by_id(triz_catalog.build_cards())
    session, messages, _thread = _run_session(tmp_path, monkeypatch, runner)
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    result_messages = [m for m in messages if isinstance(m, ResultMessage)]
    assert len(result_messages) == 1
    result = result_messages[0].result
    assert result.answers_used is True
    assert result.selection_fallback is True
    assert result.methods[0].id == runner.initial_card_id
    assert result.methods[0].name == cards_by_id[runner.initial_card_id]["name"]
    assert len(result.methods) == 1  # только исходные проверенные варианты
    assert result.stage_meta["selection"].attempts == 2
    assert result.stage_meta["selection"].retries == 1
    validate_catalog_references(result, cards_by_id)

    # Повторный пул: исходная выбранная карточка + новая карточка поиска в пределах max_cards.
    assert len(runner.repeated_allowed_ids) == 2  # две валидационные попытки
    assert all(len(ids) <= 2 for ids in runner.repeated_allowed_ids)
    for allowed in runner.repeated_allowed_ids:
        assert allowed[0] == runner.initial_card_id
        assert len(set(allowed)) == len(allowed)
        assert len(allowed) == 2 and allowed[1] != runner.initial_card_id
    assert result.retrieval.issued_ids == runner.repeated_allowed_ids[0]
    assert {entry.id for entry in result.retrieval.top} == set(result.retrieval.issued_ids)

    # Повторный промпт явно отличает полученные ответы от выбора решения.
    repeated_selection_prompts = runner.prompts_for("selection")[1:]
    assert len(repeated_selection_prompts) == 2
    for prompt in repeated_selection_prompts:
        assert "ПОВТОРНЫЙ выбор" in prompt
        assert ANSWER_MARKER in prompt
        assert "не задавай их повторно" in prompt
        assert "пустой selected запрещён" not in prompt
        assert "selected может быть []" in prompt
        assert "questions обязательно" in prompt
        assert "исходные проверенные карточки" in prompt

    # Application/critique получили обновлённые effective_task и анализ и требование перепроверки.
    assert runner.application_calls == 1
    assert runner.critique_calls == 1
    app_prompt = runner.prompts_for("application")[0]
    crit_prompt = runner.prompts_for("critique")[0]
    for prompt in (app_prompt, crit_prompt):
        assert ANSWER_MARKER in prompt
        assert "пользователь сообщил: время пиков прогнозируемо — да" in prompt
        assert "ПРЕДВАРИТЕЛЬНЫЕ кандидаты" in prompt
        assert "перепроверь применимость" in prompt.lower()
        assert "не считай предыдущий выбор подтверждённым" in prompt
    assert _ids_from_prompt(
        app_prompt, r"Для каждой карточки из списка \(([^)]+)\)"
    ) == [runner.initial_card_id]
    assert _ids_from_prompt(
        crit_prompt, r"Для каждого ID из списка \(([^)]+)\)"
    ) == [runner.initial_card_id]

    # Прогресс не выдаёт fallback за успешный повторный подбор: state=error, без done.
    selection_progress = [
        m
        for m in messages
        if isinstance(m, ProgressMessage) and m.stage.value == "selection"
    ]
    assert [(m.state.value) for m in selection_progress] == ["running", "done", "running", "error"]
    assert "исходные карточки" in selection_progress[-1].message
    assert "предварительные кандидаты" in selection_progress[-1].message
    assert not (tmp_path / "tmp" / "job").exists()
    assert session.finished.is_set()


def test_worker_primary_empty_selection_is_clear_error_not_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = ReselectionRunner("primary_empty")
    session, messages, _thread = _run_session(
        tmp_path, monkeypatch, runner, wait_clarification=False
    )
    errors = [m for m in messages if isinstance(m, ErrorMessage)]
    assert len(errors) == 1
    assert errors[0].code == "pipeline"
    assert errors[0].stage == "selection"
    # После двух точных пустых ответов worker делает один ограниченный запрос идеи;
    # если и он не дал валидной идеи — понятное русское сообщение без selected.
    assert errors[0].message == triz_pipeline.NO_SOLUTIONS_MESSAGE
    assert "selected:" not in errors[0].message
    assert not any(isinstance(m, ResultMessage) for m in messages)
    assert not any(isinstance(m, ClarificationMessage) for m in messages)
    assert runner.selection_calls == 3
    assert runner.application_calls == 0 and runner.critique_calls == 0
    selection_prompts = runner.prompts_for("selection")
    assert len(selection_prompts) == 3
    assert all("ПОВТОРНЫЙ выбор" not in prompt for prompt in selection_prompts)
    # Третий запрос — плоская схема одной идеи без selected.
    assert '"selected"' not in selection_prompts[2]
    assert '"name"' in selection_prompts[2] and '"steps"' in selection_prompts[2]
    assert '"hypotheses"' in selection_prompts[2] and '"verification"' in selection_prompts[2]
    assert not (tmp_path / "tmp" / "job").exists()
    assert session.finished.is_set()


def test_worker_primary_open_question_gets_corrective_retry_in_gui_flow(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = ReselectionRunner("primary_open_retry")
    _session, messages, _thread = _run_session(tmp_path, monkeypatch, runner, answer=ANSWER)
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    clarification = next(
        (m for m in messages if isinstance(m, ClarificationMessage)), None
    )
    assert isinstance(clarification, ClarificationMessage)
    assert clarification.methods[0].questions == ["Труба стальная?", "Возможна установка датчиков?"]
    selection_prompts = runner.prompts_for("selection")
    assert len(selection_prompts) == 3  # 2 первичных (повтор после ошибки) + 1 повторный
    retry_prompt = selection_prompts[1]
    assert "Предыдущий ответ не прошёл проверку" in retry_prompt
    assert "открытый вопрос" in retry_prompt
    assert "закрытый вопрос" in retry_prompt
    assert "Как определить материал трубы?" not in retry_prompt
    assert "ПОВТОРНЫЙ выбор" not in selection_prompts[0]
    assert "ПОВТОРНЫЙ выбор" not in retry_prompt
    result_messages = [m for m in messages if isinstance(m, ResultMessage)]
    assert len(result_messages) == 1
    result = result_messages[0].result
    assert result.selection_fallback is False
    assert result.answers_used is True
    assert result.methods[0].questions == ["Труба стальная?"]


def test_worker_repeated_selection_api_error_is_not_replaced_by_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = ReselectionRunner("api_error")
    _session, messages, _thread = _run_session(tmp_path, monkeypatch, runner)
    errors = [m for m in messages if isinstance(m, ErrorMessage)]
    assert len(errors) == 1
    assert errors[0].stage == "selection"
    assert "ошибка вызова LLM" in errors[0].message
    assert "HTTP 429" in errors[0].message
    assert not any(isinstance(m, ResultMessage) for m in messages)
    assert not any(isinstance(m, CancelledMessage) for m in messages)
    assert runner.application_calls == 0 and runner.critique_calls == 0
    assert runner.stage_calls["selection"] == 3  # 1 первичный + 2 повторных
    repeated_prompts = runner.prompts_for("selection")[1:]
    assert len(repeated_prompts) == 2
    assert all("ПОВТОРНЫЙ выбор" in prompt for prompt in repeated_prompts)


def test_worker_repeated_selection_cancel_is_not_replaced_by_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = ReselectionRunner("cancel")
    _session, messages, _thread = _run_session(tmp_path, monkeypatch, runner)
    assert any(isinstance(m, CancelledMessage) for m in messages)
    assert not any(isinstance(m, ResultMessage) for m in messages)
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert runner.application_calls == 0 and runner.critique_calls == 0
    assert runner.stage_calls["selection"] == 2  # 1 первичный + 1 отменённый повторный


def test_worker_repeated_selection_success_uses_new_selection_without_fallback_warning(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = ReselectionRunner("success")
    cards_by_id = triz_catalog.cards_by_id(triz_catalog.build_cards())
    _session, messages, _thread = _run_session(tmp_path, monkeypatch, runner)
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    result_messages = [m for m in messages if isinstance(m, ResultMessage)]
    assert len(result_messages) == 1
    result = result_messages[0].result
    assert result.answers_used is True
    assert result.selection_fallback is False
    assert runner.new_selected_id and runner.new_selected_id != runner.initial_card_id
    assert result.methods[0].id == runner.new_selected_id
    assert result.methods[0].name == cards_by_id[runner.new_selected_id]["name"]
    assert len(runner.repeated_allowed_ids) == 1
    allowed = runner.repeated_allowed_ids[0]
    assert allowed[0] == runner.initial_card_id
    assert runner.new_selected_id in allowed
    assert result.retrieval.issued_ids == allowed
    assert {entry.id for entry in result.retrieval.top} == set(allowed)
    validate_catalog_references(result, cards_by_id)
    assert result.stage_meta["selection"].attempts == 1

    app_prompt = runner.prompts_for("application")[0]
    crit_prompt = runner.prompts_for("critique")[0]
    for prompt in (app_prompt, crit_prompt):
        assert ANSWER_MARKER in prompt
        assert "ПРЕДВАРИТЕЛЬНЫЕ кандидаты" not in prompt
        assert "не считай предыдущий выбор подтверждённым" not in prompt
    assert _ids_from_prompt(
        app_prompt, r"Для каждой карточки из списка \(([^)]+)\)"
    ) == [runner.new_selected_id]
    assert _ids_from_prompt(
        crit_prompt, r"Для каждого ID из списка \(([^)]+)\)"
    ) == [runner.new_selected_id]
    repeated_prompt = runner.prompts_for("selection")[1]
    assert "ПОВТОРНЫЙ выбор" in repeated_prompt
    assert "пустой selected запрещён" not in repeated_prompt
    assert "selected может быть []" in repeated_prompt
    selection_progress = [
        m
        for m in messages
        if isinstance(m, ProgressMessage) and m.stage.value == "selection"
    ]
    assert [m.state.value for m in selection_progress] == ["running", "done", "running", "done"]
    assert all(m.state.value != "error" for m in selection_progress)


def test_worker_repeated_open_question_filtered_without_retry_or_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = ReselectionRunner("open_retry")
    cards_by_id = triz_catalog.cards_by_id(triz_catalog.build_cards())
    _session, messages, _thread = _run_session(tmp_path, monkeypatch, runner)
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    result_messages = [m for m in messages if isinstance(m, ResultMessage)]
    assert len(result_messages) == 1
    result = result_messages[0].result
    assert result.selection_fallback is False
    assert result.answers_used is True
    assert result.methods[0].id == runner.new_selected_id
    assert result.methods[0].name == cards_by_id[runner.new_selected_id]["name"]
    # Повторный выбор после ответов не блокируется и не повторяется из-за эвристики
    # вопросов: плохой вопрос отфильтрован, метод сохранён без искусственного вопроса.
    assert result.stage_meta["selection"].attempts == 1
    assert result.stage_meta["selection"].retries == 0
    assert result.methods[0].questions == []
    validate_catalog_references(result, cards_by_id)
    selection_prompts = runner.prompts_for("selection")
    assert len(selection_prompts) == 2  # 1 первичный + 1 повторный без повтора
    repeated_prompt = selection_prompts[1]
    assert "ПОВТОРНЫЙ выбор" in repeated_prompt
    assert "Предыдущий ответ не прошёл проверку" not in repeated_prompt
    app_prompt = runner.prompts_for("application")[0]
    crit_prompt = runner.prompts_for("critique")[0]
    for prompt in (app_prompt, crit_prompt):
        assert "ПРЕДВАРИТЕЛЬНЫЕ кандидаты" not in prompt
        assert "не считай предыдущий выбор подтверждённым" not in prompt
