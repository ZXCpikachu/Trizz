"""Регрессии отбора вопросов облачного ИИ без сети: разрешение нагрева PH-002."""

from __future__ import annotations

import json
import re
import sys
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable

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
    LLMProvider,
    ProviderCheckMessage,
    ResultMessage,
)

EXACT_TASK = (
    "Как определить направление потока воды внутри трубы, не вскрывая её "
    "и не останавливая подачу воды?"
)
HEAT_QUESTION = (
    "Допустим ли кратковременный локальный нагрев трубы снаружи для создания тепловой метки?"
)
GENERIC_QUESTIONS = [
    "Труба заполнена жидкостью?",
    "Труба стальная?",
    "Есть доступ к наружной поверхности?",
    "Насос включён?",
    "Вода содержит примеси?",
]


class CloudQuestionRunner:
    """Воспроизводимый ответ облачного провайдера без реального сетевого запроса."""

    def __init__(self, questions: list[str] | None = None, *, task: str = EXACT_TASK) -> None:
        self.questions = list(questions if questions is not None else ["Труба заполнена водой?"])
        self.task = task
        self.stage_calls: Counter[str] = Counter()
        self.prompts: list[tuple[str, str]] = []
        self.allowed_ids: list[list[str]] = []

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
            return json.dumps(
                {
                    "facts": [
                        "в трубе течёт вода",
                        "трубу нельзя вскрывать",
                        "подачу воды нельзя останавливать",
                    ],
                    "unknowns": [
                        "материал трубы",
                        "доступ к наружной поверхности",
                        "допустимость локального нагрева",
                    ],
                    "goal": "определить направление потока воды в трубе без вскрытия",
                    "search_queries": [
                        "направление потока воды в трубе",
                        "тепловая метка направление потока",
                    ],
                    "task_card": {
                        "domain": "гидравлика",
                        "object": "труба",
                        "goal": "определить направление потока воды",
                        "conditions": ["вода в трубе"],
                        "constraints": ["не вскрывать", "не останавливать подачу воды"],
                        "resources": [],
                        "technical_contradiction": "",
                        "physical_contradiction": "",
                        "ideal_result": "",
                        "unknowns": ["материал трубы", "допустимость нагрева"],
                    },
                },
                ensure_ascii=False,
            )
        if stage == "selection":
            match = re.search(r"Допустимые ID: ([^\n]+)", prompt)
            allowed = (
                [part.strip() for part in match.group(1).split(",") if part.strip()]
                if match
                else []
            )
            self.allowed_ids.append(allowed)
            assert "PH-002" in allowed, allowed
            return json.dumps(
                {
                    "selected": [
                        {
                            "id": "PH-002",
                            "reason": "Тепловая метка релевантна определению направления потока.",
                            "questions": self.questions,
                        }
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "application":
            match = re.search(r"Для каждой карточки из списка \(([^)]+)\)", prompt)
            ids = (
                [part.strip() for part in match.group(1).split(",") if part.strip()]
                if match
                else []
            )
            return json.dumps(
                {
                    "applications": [
                        {
                            "id": card_id,
                            "steps": ["Создать тепловую метку и измерить отклик."],
                            "confirmed": ["Труба не вскрывается."],
                            "hypotheses": ["Тепловая метка регистрируется датчиками."],
                            "data_gaps": ["Материал стенки."],
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "critique":
            match = re.search(r"Для каждого ID из списка \(([^)]+)\)", prompt)
            ids = (
                [part.strip() for part in match.group(1).split(",") if part.strip()]
                if match
                else []
            )
            return json.dumps(
                {
                    "critiques": [
                        {
                            "id": card_id,
                            "verdict": "conditional",
                            "conditions_met": [],
                            "conditions_unclear": ["Материал стенки."],
                            "contraindications_triggered": [],
                            "critique": "Нужна проверка условий нагрева.",
                            "verification": ["Проверить допустимость нагрева."],
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        raise AssertionError(f"неожиданная стадия: {stage}")


def _run_cloud_session(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    runner: CloudQuestionRunner,
    *,
    answer: Callable[[str, str, int], str] | None = None,
) -> list[Any]:
    cards = triz_catalog.build_cards()
    tmp_root = tmp_path / "tmp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    request = AnalyzeRequest(
        id=f"req-cloud-{time.monotonic_ns()}",
        task=runner.task,
        retrieval_mode="lexical",
        max_cards=5,
        max_methods=4,
        tmp_dir=str(tmp_root / "job"),
        provider=LLMProvider.opencode_go,
        api_key="OFFLINE_REPRODUCIBLE_PROVIDER_KEY",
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
    deadline = time.monotonic() + 20
    while thread.is_alive() and time.monotonic() < deadline:
        with lock:
            clarifications = [
                message for message in messages if isinstance(message, ClarificationMessage)
            ]
        if len(clarifications) > handled:
            current = clarifications[handled]
            handled += 1
            groups = [
                AnswerGroup(
                    id=method.id,
                    answers=[
                        AnswerItem(
                            question=question,
                            answer=answer(question, method.id, current.round)
                            if answer is not None
                            else "",
                        )
                        for question in method.questions
                    ],
                )
                for method in current.methods
            ]
            assert session.provide_answers(groups, round_no=current.round)
        time.sleep(0.02)
    thread.join(timeout=20)
    assert not thread.is_alive()
    assert not any(isinstance(message, ErrorMessage) for message in messages)
    # Ответы облачного провайдера получены через реальный WorkerSession, без сети.
    assert runner.allowed_ids
    return messages


def test_cloud_ph002_injects_heat_permission_question_from_method_knowledge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = CloudQuestionRunner(["Труба заполнена водой?"])
    messages = _run_cloud_session(tmp_path, monkeypatch, runner)
    clarifications = [
        message for message in messages if isinstance(message, ClarificationMessage)
    ]
    assert clarifications
    first = clarifications[0]
    by_id = {method.id: method for method in first.methods}
    assert "PH-002" in by_id
    assert by_id["PH-002"].questions == [
        HEAT_QUESTION,
        "Труба заполнена водой?",
    ]
    # Ответ провайдера не содержал вопроса о нагреве; вопрос добавлен из знаний метода.
    assert HEAT_QUESTION not in runner.questions
    result = next(message for message in messages if isinstance(message, ResultMessage)).result
    assert "PH-002" in [method.id for method in result.methods]


def test_cloud_ph002_respects_limit_and_deduplicates_heat_question(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = CloudQuestionRunner([*GENERIC_QUESTIONS, HEAT_QUESTION])
    messages = _run_cloud_session(tmp_path, monkeypatch, runner)
    clarifications = [
        message for message in messages if isinstance(message, ClarificationMessage)
    ]
    assert clarifications
    by_id = {method.id: method for method in clarifications[0].methods}
    questions = by_id["PH-002"].questions
    assert len(questions) == 5
    assert questions[0] == HEAT_QUESTION
    assert questions[1:] == GENERIC_QUESTIONS[:4]
    all_shown = [
        question
        for message in clarifications
        for method in message.methods
        for question in method.questions
    ]
    assert all_shown.count(HEAT_QUESTION) == 1


def test_cloud_ph002_does_not_repeat_after_explicit_answer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = CloudQuestionRunner(["Труба заполнена водой?"])

    def answer(question: str, _method_id: str, _round_no: int) -> str:
        if question == HEAT_QUESTION:
            return "Нет"
        return ""

    messages = _run_cloud_session(tmp_path, monkeypatch, runner, answer=answer)
    clarifications = [
        message for message in messages if isinstance(message, ClarificationMessage)
    ]
    shown = [
        question
        for message in clarifications
        for method in message.methods
        for question in method.questions
    ]
    assert shown.count(HEAT_QUESTION) == 1
    assert runner.stage_calls["selection"] >= 2
    result = next(message for message in messages if isinstance(message, ResultMessage)).result
    assert result.answers_used is True


@pytest.mark.parametrize(
    "heating_clause",
    ["Локальный нагрев разрешён.", "Локальный нагрев запрещён.", "Локальный нагрев недоступен."],
)
def test_cloud_ph002_skips_heat_question_when_heat_status_is_explicit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    heating_clause: str,
) -> None:
    task = f"{EXACT_TASK} {heating_clause}"
    runner = CloudQuestionRunner(["Труба заполнена водой?"], task=task)
    messages = _run_cloud_session(tmp_path, monkeypatch, runner)
    clarifications = [
        message for message in messages if isinstance(message, ClarificationMessage)
    ]
    shown = [
        question
        for message in clarifications
        for method in message.methods
        for question in method.questions
    ]
    assert HEAT_QUESTION not in shown
