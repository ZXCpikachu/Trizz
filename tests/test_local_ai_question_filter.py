"""Worker: фильтрация вопросов, методы без вопросов и пропуск ожидания."""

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
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for _path in (TESTS, ROOT / "tools", ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import triz_catalog
import triz_gui_worker
from local_ai_helpers import TASK, make_result

from triz_dss.application.local_ai import (
    AnalyzeRequest,
    AnswerGroup,
    AnswerItem,
    ClarificationMessage,
    ClarificationMethod,
    ErrorMessage,
    LocalAIResult,
    MethodResult,
    ProgressMessage,
    ResultMessage,
    validate_catalog_references,
)

QUESTION = "Труба стальная?"


def _ids_from_prompt(prompt: str, pattern: str) -> list[str]:
    match = re.search(pattern, prompt)
    assert match is not None
    return [part.strip() for part in match.group(1).split(",") if part.strip()]


class QuestionFilterRunner:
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

    def _application_payload(self, prompt: str) -> dict[str, Any]:
        ids = _ids_from_prompt(prompt, r"Для каждой карточки из списка \(([^)]+)\)")
        return {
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
        }

    def _critique_payload(self, prompt: str) -> dict[str, Any]:
        ids = _ids_from_prompt(prompt, r"Для каждого ID из списка \(([^)]+)\)")
        return {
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
        }

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        if "Дополнительные независимые идеи" in prompt:
            return json.dumps({"ideas": []}, ensure_ascii=False)
        self.prompts.append((stage, prompt))
        self.stage_calls[stage] += 1
        if stage == "analysis":
            return json.dumps(self._analysis_payload(), ensure_ascii=False)
        if stage == "application":
            return json.dumps(self._application_payload(prompt), ensure_ascii=False)
        if stage == "critique":
            return json.dumps(self._critique_payload(prompt), ensure_ascii=False)
        if stage != "selection":
            raise AssertionError(f"неожиданная стадия: {stage}")
        if self.mode == "all_bad_repeated" and self.stage_calls["selection"] >= 2:
            ids = self.issued_ids
            return json.dumps(
                {
                    "selected": [
                        {
                            "id": card_id,
                            "reason": "Повторное обоснование с учётом ответов.",
                            "questions": ["Есть ли доступ или нагрев?"]
                            if index == 0
                            else ["Труба стальная и заполнена водой?"],
                        }
                        for index, card_id in enumerate(ids)
                    ]
                },
                ensure_ascii=False,
            )
        if self.stage_calls["selection"] == 1:
            allowed = _ids_from_prompt(prompt, r"Допустимые ID: ([^\n]+)")
            self.issued_ids = allowed[:4]
            if self.mode == "mixed":
                return json.dumps(
                    {
                        "selected": [
                            {
                                "id": allowed[0],
                                "reason": "Первый метод.",
                                "questions": [
                                    "Труба стальная?",
                                    "Есть ли доступ к наружной поверхности?",
                                ],
                            },
                            {
                                "id": allowed[1],
                                "reason": "Второй метод.",
                                "questions": [
                                    "Труба стальная?",
                                    "Труба стальная или пластиковая?",
                                ],
                            },
                            {
                                "id": allowed[2],
                                "reason": "Третий метод.",
                                "questions": [
                                    "Труба заполнена жидкостью?",
                                    "Есть ли доступ либо нагрев?",
                                ],
                            },
                            {
                                "id": allowed[3],
                                "reason": "Четвёртый метод.",
                                "questions": [
                                    "Труба стальная и заполнена жидкостью?",
                                    "Есть ли доступ и материал?",
                                ],
                            },
                        ]
                    },
                    ensure_ascii=False,
                )
            if self.mode == "all_bad_primary":
                return json.dumps(
                    {
                        "selected": [
                            {
                                "id": allowed[0],
                                "reason": "Первый метод.",
                                "questions": ["Есть ли доступ или нагрев?"],
                            },
                            {
                                "id": allowed[1],
                                "reason": "Второй метод.",
                                "questions": ["Труба стальная и заполнена водой?"],
                            },
                        ]
                    },
                    ensure_ascii=False,
                )
            if self.mode == "all_bad_repeated":
                return json.dumps(
                    {
                        "selected": [
                            {
                                "id": allowed[0],
                                "reason": "Первый метод.",
                                "questions": ["Труба стальная?"],
                            },
                            {
                                "id": allowed[1],
                                "reason": "Второй метод.",
                                "questions": ["Есть ли доступ к наружной поверхности?"],
                            },
                        ]
                    },
                    ensure_ascii=False,
                )
        # Вторая попытка первичного выбора all_bad_primary: структура верна,
            # формулировки вопросов снова плохие — методы принимаются без вопросов.
        allowed = _ids_from_prompt(prompt, r"Допустимые ID: ([^\n]+)")
        self.issued_ids = allowed[:2]
        return json.dumps(
            {
                "selected": [
                    {
                        "id": allowed[0],
                        "reason": "Первый метод.",
                        "questions": ["Есть ли доступ или нагрев?"],
                    },
                    {
                        "id": allowed[1],
                        "reason": "Второй метод.",
                        "questions": ["Труба стальная и заполнена водой?"],
                    },
                ]
            },
            ensure_ascii=False,
        )

    def prompts_for(self, stage: str) -> list[str]:
        return [prompt for name, prompt in self.prompts if name == stage]


def _run_session(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    runner: QuestionFilterRunner,
    *,
    answer_questions: dict[str, str] | None = None,
    expect_clarification: bool = True,
) -> tuple[list[Any], Any]:
    cards = triz_catalog.build_cards()
    tmp_root = tmp_path / "tmp"
    request = AnalyzeRequest(
        id=f"req-{runner.mode}",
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
            groups: list[AnswerGroup] = []
            for method in current.methods:
                items = [
                    AnswerItem(
                        question=question,
                        answer=(answer_questions or {}).get(question, ""),
                    )
                    for question in method.questions
                ]
                groups.append(AnswerGroup(id=method.id, answers=items))
            assert session.provide_answers(groups, round_no=current.round)
        time.sleep(0.02)
    thread.join(timeout=20)
    assert not thread.is_alive()
    if expect_clarification:
        assert handled >= 1
    return messages, cards


def test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = QuestionFilterRunner("mixed")
    messages, cards = _run_session(tmp_path, monkeypatch, runner)
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    clarifications = [
        message for message in messages if isinstance(message, ClarificationMessage)
    ]
    assert len(clarifications) == 3
    assert all(
        len(message.methods) == 1 and len(message.methods[0].questions) == 1
        for message in clarifications
    )
    shown = [
        (message.methods[0].id, message.methods[0].questions[0])
        for message in clarifications
    ]
    # Первый метод даёт два уникальных вопроса; дубль «Труба стальная?» во
    # втором методе и непригодные формулировки не показываются.
    assert shown == [
        (runner.issued_ids[0], "Труба стальная?"),
        (runner.issued_ids[0], "Есть ли доступ к наружной поверхности?"),
        (runner.issued_ids[2], "Труба заполнена жидкостью?"),
    ]
    assert [message.round for message in clarifications] == [1, 2, 3]

    result = next(m for m in messages if isinstance(m, ResultMessage)).result
    assert result.answers_used is False
    assert result.clarification_skipped is False
    assert [m.id for m in result.methods] == runner.issued_ids
    assert [m.questions for m in result.methods] == [
        ["Труба стальная?", "Есть ли доступ к наружной поверхности?"],
        ["Труба стальная?"],
        ["Труба заполнена жидкостью?"],
        [],
    ]
    cards_by_id = triz_catalog.cards_by_id(cards)
    validate_catalog_references(result, cards_by_id)

    # Все 4 метода, включая метод без вопросов, дошли до application и critique
    # мини-пакетами не более 2 решений с сохранением исходного порядка.
    app_prompt_ids = [
        _ids_from_prompt(prompt, r"Для каждой карточки из списка \(([^)]+)\)")
        for prompt in runner.prompts_for("application")
    ]
    crit_prompt_ids = [
        _ids_from_prompt(prompt, r"Для каждого ID из списка \(([^)]+)\)")
        for prompt in runner.prompts_for("critique")
    ]
    assert app_prompt_ids == [runner.issued_ids[:2], runner.issued_ids[2:]]
    assert crit_prompt_ids == [runner.issued_ids[:2], runner.issued_ids[2:]]
    assert all(len(ids) <= 2 for ids in app_prompt_ids + crit_prompt_ids)
    assert runner.issued_ids[3] in result.retrieval.issued_ids


def test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = QuestionFilterRunner("all_bad_primary")
    messages, cards = _run_session(
        tmp_path, monkeypatch, runner, expect_clarification=False
    )
    assert not any(isinstance(m, ClarificationMessage) for m in messages)
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert runner.stage_calls["selection"] == 2  # один корректирующий повтор
    progress = [
        m
        for m in messages
        if isinstance(m, ProgressMessage) and m.stage.value == "clarification"
    ]
    assert progress and progress[-1].state.value == "done"
    assert "пригодных закрытых вопросов нет" in progress[-1].message.lower()
    assert "пропущено" in progress[-1].message.lower()
    result = next(m for m in messages if isinstance(m, ResultMessage)).result
    assert result.clarification_skipped is True
    assert result.answers_used is False
    assert result.selection_fallback is False
    assert [m.id for m in result.methods] == runner.issued_ids
    assert all(m.questions == [] for m in result.methods)
    validate_catalog_references(result, triz_catalog.cards_by_id(cards))
    app_prompt_ids = [
        _ids_from_prompt(prompt, r"Для каждой карточки из списка \(([^)]+)\)")
        for prompt in runner.prompts_for("application")
    ]
    crit_prompt_ids = [
        _ids_from_prompt(prompt, r"Для каждого ID из списка \(([^)]+)\)")
        for prompt in runner.prompts_for("critique")
    ]
    assert app_prompt_ids == [runner.issued_ids]
    assert crit_prompt_ids == [runner.issued_ids]
    assert all(len(ids) <= 2 for ids in app_prompt_ids + crit_prompt_ids)
    selection_prompts = runner.prompts_for("selection")
    assert len(selection_prompts) == 2
    assert "Предыдущий ответ не прошёл проверку" in selection_prompts[1]
    assert "закрытый вопрос" in selection_prompts[1]


def test_worker_repeated_bad_questions_accepts_methods_without_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = QuestionFilterRunner("all_bad_repeated")
    messages, cards = _run_session(
        tmp_path,
        monkeypatch,
        runner,
        answer_questions={"Труба стальная?": "Да"},
    )
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert runner.stage_calls["selection"] == 2  # 1 первичный + 1 повторный без повтора
    assert runner.stage_calls["application"] == 2
    assert runner.stage_calls["critique"] == 2
    result = next(m for m in messages if isinstance(m, ResultMessage)).result
    assert result.answers_used is True
    assert result.selection_fallback is False
    assert result.clarification_skipped is False
    assert [m.id for m in result.methods] == runner.issued_ids
    assert all(m.questions == [] for m in result.methods)
    assert result.stage_meta["selection"].attempts == 1
    validate_catalog_references(result, triz_catalog.cards_by_id(cards))
    repeated_prompt = runner.prompts_for("selection")[1]
    assert "ПОВТОРНЫЙ выбор" in repeated_prompt
    app_prompts = runner.prompts_for("application")
    crit_prompts = runner.prompts_for("critique")
    app_prompt_ids = [
        _ids_from_prompt(prompt, r"Для каждой карточки из списка \(([^)]+)\)")
        for prompt in app_prompts
    ]
    crit_prompt_ids = [
        _ids_from_prompt(prompt, r"Для каждого ID из списка \(([^)]+)\)")
        for prompt in crit_prompts
    ]
    assert app_prompt_ids == [runner.issued_ids[:2], runner.issued_ids[2:]]
    assert crit_prompt_ids == [runner.issued_ids[:2], runner.issued_ids[2:]]
    assert all("ПРЕДВАРИТЕЛЬНЫЕ кандидаты" not in prompt for prompt in app_prompts + crit_prompts)


def test_contract_allows_empty_questions_only_in_final_methods() -> None:
    result = make_result()
    raw_method = result.methods[0].model_dump(mode="json")
    with pytest.raises(ValidationError):
        ClarificationMethod.model_validate(
            {
                "id": "PH-001",
                "name": raw_method["name"],
                "kind": raw_method["kind"],
                "source": raw_method["source"],
                "status": raw_method["status"],
                "reason": raw_method["reason"],
                "questions": [],
            }
        )
    with pytest.raises(ValidationError):
        MethodResult.model_validate({**raw_method, "questions": [" "]})
    method = MethodResult.model_validate({**raw_method, "questions": []})
    assert method.questions == []

    data = json.loads(result.model_dump_json())
    data["methods"][0]["questions"] = []
    data["clarification_skipped"] = True
    parsed = LocalAIResult.model_validate(data)
    assert parsed.methods[0].questions == []
    assert parsed.clarification_skipped is True
