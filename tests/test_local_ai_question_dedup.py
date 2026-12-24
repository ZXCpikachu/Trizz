"""Worker: один видимый уникальный вопрос за раунд, перефразы и очередь."""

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
from local_ai_helpers import TASK

from triz_dss.application.local_ai import (
    AnalyzeRequest,
    AnswerGroup,
    AnswerItem,
    ClarificationMessage,
    ErrorMessage,
    ProgressMessage,
    ResultMessage,
    validate_catalog_references,
)

Q_ACCESS = "Есть ли доступ к наружной поверхности трубы?"
Q_PARAPHRASE = "Доступна ли наружная поверхность трубы?"
Q_INNER = "Есть ли доступ к внутренней поверхности трубы?"
Q_OBJECT = "Есть ли доступ к наружной поверхности насоса?"
Q_ACTION_IN = "Можно ли вводить трассер?"
Q_ACTION_OUT = "Можно ли выводить трассер?"
Q_NEW = "Можно ли перекрыть поток воды?"


def _ids_from_prompt(prompt: str, pattern: str) -> list[str]:
    match = re.search(pattern, prompt)
    assert match is not None, prompt[:500]
    return [part.strip() for part in match.group(1).split(",") if part.strip()]


class DedupRunner:
    """Фейковый LLM с управляемыми selection-ответами по номеру вызова."""

    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.stage_calls: Counter[str] = Counter()
        self.prompts: list[tuple[str, str]] = []
        self.issued_ids: list[str] = []

    def cancel(self) -> None:
        pass

    def _analysis_payload(self) -> dict[str, Any]:
        return {
            "facts": ["в трубе течёт вода", "трубу нельзя вскрывать"],
            "unknowns": ["материал трубы"],
            "goal": "определить направление потока воды в трубе без вскрытия",
            "search_queries": ["направление потока воды в трубе"],
        }

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        if "Дополнительные независимые идеи" in prompt:
            return json.dumps({"ideas": []}, ensure_ascii=False)
        self.prompts.append((stage, prompt))
        self.stage_calls[stage] += 1
        if stage == "initial_questions":
            return json.dumps({"questions": ["Возможна установка датчиков?", "Допустима остановка потока?"]})
        if stage == "analysis":
            return json.dumps(self._analysis_payload(), ensure_ascii=False)
        if stage == "application":
            ids = _ids_from_prompt(prompt, r"Для каждой карточки из списка \(([^)]+)\)")
            return json.dumps(
                {
                    "applications": [
                        {
                            "id": card_id,
                            "steps": ["Шаг применения."],
                            "confirmed": ["Труба не вскрывается."],
                            "hypotheses": ["Условная идея."],
                            "data_gaps": ["Материал стенки."],
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "critique":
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
                            "critique": "Нужна проверка.",
                            "verification": ["Проверить доступ."],
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        if stage != "selection":
            raise AssertionError(f"неожиданная стадия: {stage}")

        call = self.stage_calls["selection"]
        if self.mode == "single":
            allowed = _ids_from_prompt(prompt, r"Допустимые ID: ([^\n]+)")
            self.issued_ids = allowed[:1]
            return json.dumps(
                {
                    "selected": [
                        {
                            "id": allowed[0],
                            "reason": "Первый метод.",
                            "questions": [Q_ACCESS],
                        }
                    ]
                },
                ensure_ascii=False,
            )
        if self.mode == "all_unknown":
            assert call == 1
            allowed = _ids_from_prompt(prompt, r"Допустимые ID: ([^\n]+)")
            self.issued_ids = allowed[:3]
            return json.dumps(
                {
                    "selected": [
                        {
                            "id": allowed[0],
                            "reason": "Первый метод.",
                            "questions": [Q_ACCESS, Q_PARAPHRASE, Q_INNER],
                        },
                        {
                            "id": allowed[1],
                            "reason": "Второй метод.",
                            "questions": [Q_ACCESS, Q_PARAPHRASE, Q_OBJECT],
                        },
                        {
                            "id": allowed[2],
                            "reason": "Третий метод.",
                            "questions": [Q_ACTION_IN, Q_ACTION_OUT, Q_ACCESS],
                        },
                    ]
                },
                ensure_ascii=False,
            )
        if self.mode == "dynamic":
            allowed = _ids_from_prompt(prompt, r"Допустимые ID: ([^\n]+)")
            if call == 1:
                self.issued_ids = allowed[:2]
                return json.dumps(
                    {
                        "selected": [
                            {
                                "id": allowed[0],
                                "reason": "Первый метод.",
                                "questions": [Q_ACCESS, Q_PARAPHRASE, Q_INNER],
                            },
                            {
                                "id": allowed[1],
                                "reason": "Второй метод.",
                                "questions": [Q_ACCESS, Q_OBJECT, Q_ACTION_IN],
                            },
                        ]
                    },
                    ensure_ascii=False,
                )
            if call == 2:
                return json.dumps(
                    {
                        "selected": [
                            {
                                "id": allowed[0],
                                "reason": "Повторный выбор первого метода.",
                                "questions": [Q_PARAPHRASE, Q_INNER, Q_NEW],
                            },
                            {
                                "id": allowed[1],
                                "reason": "Повторный выбор второго метода.",
                                "questions": [Q_ACTION_IN],
                            },
                        ]
                    },
                    ensure_ascii=False,
                )
            assert call == 3
            return json.dumps(
                {
                    "selected": [
                        {
                            "id": allowed[0],
                            "reason": "Третий выбор первого метода.",
                            "questions": [Q_ACCESS, Q_NEW, Q_PARAPHRASE],
                        },
                        {
                            "id": allowed[1],
                            "reason": "Третий выбор второго метода.",
                            "questions": [Q_ACTION_IN],
                        },
                    ]
                },
                ensure_ascii=False,
            )
        raise AssertionError(f"неизвестный режим: {self.mode}")

    def prompts_for(self, stage: str) -> list[str]:
        return [prompt for name, prompt in self.prompts if name == stage]


def _run_session(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    runner: DedupRunner,
    *,
    answers_by_round: dict[int, str] | None = None,
) -> tuple[list[Any], list[Any]]:
    cards = triz_catalog.build_cards()
    tmp_root = tmp_path / "tmp"
    request = AnalyzeRequest(
        id=f"req-{runner.mode}-{time.monotonic_ns()}",
        task=TASK,
        retrieval_mode="lexical",
        max_cards=5,
        max_methods=4,
        tmp_dir=str(tmp_root / "job"),
    )
    messages: list[Any] = []
    lock = threading.Lock()

    def capture(message: Any) -> None:
        with lock:
            messages.append(message)

    monkeypatch.setattr(triz_gui_worker, "emit_model", capture)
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
    handled = 0
    deadline = time.monotonic() + 15
    while thread.is_alive() and time.monotonic() < deadline:
        with lock:
            clarifications = [
                message for message in messages if isinstance(message, ClarificationMessage)
            ]
        if len(clarifications) > handled:
            current = clarifications[handled]
            handled += 1
            answer = (answers_by_round or {}).get(current.round, "")
            groups = [
                AnswerGroup(
                    id=method.id,
                    answers=[AnswerItem(question=question, answer=answer) for question in method.questions],
                )
                for method in current.methods
            ]
            assert session.provide_answers(groups, round_no=current.round)
        time.sleep(0.02)
    thread.join(timeout=20)
    assert not thread.is_alive()
    return messages, cards


def test_worker_shows_each_unique_question_once_and_keeps_distinct_conditions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = DedupRunner("all_unknown")
    messages, cards = _run_session(tmp_path, monkeypatch, runner)
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    clarifications = [
        message for message in messages if isinstance(message, ClarificationMessage)
    ]
    shown = [
        (method.id, question)
        for message in clarifications
        for method in message.methods
        for question in method.questions
    ]
    # Внутри карточки и между карточками убраны точный повтор и перефраз;
    # различающиеся условия, объекты и действия сохранены по одному разу.
    assert shown == [
        (runner.issued_ids[0], Q_ACCESS),
        (runner.issued_ids[0], Q_INNER),
        (runner.issued_ids[1], Q_OBJECT),
        (runner.issued_ids[2], Q_ACTION_IN),
        (runner.issued_ids[2], Q_ACTION_OUT),
    ]
    assert len(clarifications) == 1
    assert clarifications[0].round == 1
    assert [
        (method.id, method.questions) for method in clarifications[0].methods
    ] == [
        (runner.issued_ids[0], [Q_ACCESS, Q_INNER]),
        (runner.issued_ids[1], [Q_OBJECT]),
        (runner.issued_ids[2], [Q_ACTION_IN, Q_ACTION_OUT]),
    ]
    # Все ответы «Неизвестно»: повторные вызовы модели не делаются.
    assert runner.stage_calls["analysis"] == 1
    assert runner.stage_calls["selection"] == 1
    assert runner.stage_calls["application"] == 2
    assert runner.stage_calls["critique"] == 2
    result = next(m for m in messages if isinstance(m, ResultMessage)).result
    assert result.answers_used is False
    assert result.clarification_skipped is False
    validate_catalog_references(result, triz_catalog.cards_by_id(cards))
    progress = [
        m
        for m in messages
        if isinstance(m, ProgressMessage) and m.stage.value == "clarification"
    ]
    assert progress[-1].state.value == "done"
    assert "все ответы пропущены" in progress[-1].message.lower()


def test_worker_remembers_asked_after_unknown_and_yes_and_shows_next_unique(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = DedupRunner("dynamic")
    messages, cards = _run_session(
        tmp_path,
        monkeypatch,
        runner,
        answers_by_round={1: "Да", 2: "Нет"},
    )
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    clarifications = [
        message for message in messages if isinstance(message, ClarificationMessage)
    ]
    shown = [
        (message.round, method.id, question)
        for message in clarifications
        for method in message.methods
        for question in method.questions
    ]
    assert shown == [
        (1, runner.issued_ids[0], Q_ACCESS),
        (1, runner.issued_ids[0], Q_INNER),
        (1, runner.issued_ids[1], Q_OBJECT),
        (1, runner.issued_ids[1], Q_ACTION_IN),
        (2, runner.issued_ids[0], Q_NEW),
    ]
    # В первом раунде показаны все уникальные вопросы сразу; перефраз Q_ACCESS
    # и повторы уже заданных вопросов не показываются; ответы «Да»/«Нет»
    # вызывают повторный выбор, новый уникальный вопрос задаётся во втором раунде.
    assert runner.stage_calls["analysis"] == 3
    assert runner.stage_calls["selection"] == 3
    assert runner.stage_calls["application"] == 1
    assert runner.stage_calls["critique"] == 1
    result = next(m for m in messages if isinstance(m, ResultMessage)).result
    assert result.answers_used is True
    assert result.clarification_skipped is False
    validate_catalog_references(result, triz_catalog.cards_by_id(cards))
    assert [m.id for m in result.methods] == runner.issued_ids[:2]
    critique_prompt = runner.prompts_for("critique")[0]
    assert f"| {Q_ACCESS}: Да — пользователь подтвердил это условие" in critique_prompt
    assert f"| {Q_INNER}: Да — пользователь подтвердил это условие" in critique_prompt
    assert f"| {Q_OBJECT}: Да — пользователь подтвердил это условие" in critique_prompt
    assert f"| {Q_ACTION_IN}: Да — пользователь подтвердил это условие" in critique_prompt
    assert f"| {Q_NEW}: Нет — пользователь опроверг это условие" in critique_prompt


def test_worker_question_state_resets_for_new_task_and_stops_without_more_questions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for index in range(2):
        runner = DedupRunner("single")
        messages, cards = _run_session(
            tmp_path / f"run-{index}", monkeypatch, runner
        )
        assert not any(isinstance(m, ErrorMessage) for m in messages)
        clarifications = [
            message for message in messages if isinstance(message, ClarificationMessage)
        ]
        # Новый запуск снова показывает тот же вопрос и не тянет лишние раунды.
        assert len(clarifications) == 1
        assert clarifications[0].round == 1
        assert clarifications[0].methods[0].questions == [Q_ACCESS, "Возможна установка датчиков?"]
        assert runner.stage_calls["selection"] == 1
        result = next(m for m in messages if isinstance(m, ResultMessage)).result
        assert result.answers_used is False
        validate_catalog_references(result, triz_catalog.cards_by_id(cards))


def test_prioritize_shared_first_question_without_repeating_it() -> None:
    session = object.__new__(triz_gui_worker.WorkerSession)
    session.request = AnalyzeRequest(id="order", task=TASK, tmp_dir="test")
    items = [
        {
            "id": str(i),
            "name": "Тест",
            "kind": "idea",
            "source": "Тест",
            "status": "ok",
            "reason": "Проверка",
            "questions": [question],
        }
        for i, question in enumerate([Q_OBJECT, Q_ACCESS, Q_ACCESS, Q_INNER])
    ]
    found = session._question_methods({"selected": items}, asked=set())
    assert [item.questions[0] for item in found] == [Q_ACCESS, Q_OBJECT, Q_INNER]


@pytest.mark.parametrize("answer", ["Да", "Нет", ""])
def test_mount_once_across_methods_and_reselection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, answer: str
) -> None:
    variants = [
        "Можно ли поставить внешние датчики?",
        "Разрешён ли монтаж наружных датчиков?",
        "Допустима ли установка датчиков на внешней поверхности трубы?",
    ]
    for key, text in zip(("Q_ACCESS", "Q_PARAPHRASE", "Q_OBJECT"), variants, strict=True):
        monkeypatch.setitem(globals(), key, text)
    runner = DedupRunner("dynamic" if answer else "all_unknown")
    messages, _ = _run_session(tmp_path, monkeypatch, runner, answers_by_round={1: answer})
    shown = [
        question
        for message in messages
        if isinstance(message, ClarificationMessage)
        for method in message.methods
        for question in method.questions
    ]
    assert [q for q in shown if q in variants] == variants[:1]
    assert Q_INNER in shown
    assert any(isinstance(m, ResultMessage) for m in messages)
    if answer:
        assert any(variants[0] in text for text in runner.prompts_for("selection")[1:])
