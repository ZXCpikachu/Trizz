"""Ответы Да/Нет/пропуск: формат, effective_task и промпты повторного пересчёта."""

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
    ResultMessage,
    validate_catalog_references,
)

Q1 = "Труба стальная?"
Q2 = "Есть ли доступ к наружной поверхности?"
Q3 = "Труба заполнена жидкостью?"
ANSWERS = {Q1: "Да", Q2: "Нет", Q3: ""}


def _ids_from_prompt(prompt: str, pattern: str) -> list[str]:
    match = re.search(pattern, prompt)
    assert match is not None
    return [part.strip() for part in match.group(1).split(",") if part.strip()]


class YesNoRunner:
    def __init__(self) -> None:
        self.stage_calls: Counter[str] = Counter()
        self.prompts: list[tuple[str, str]] = []

    def cancel(self) -> None:
        pass

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        if "Дополнительные независимые идеи" in prompt:
            return json.dumps({"ideas": []}, ensure_ascii=False)
        self.prompts.append((stage, prompt))
        self.stage_calls[stage] += 1
        if stage == "analysis":
            if self.stage_calls["analysis"] == 1:
                return json.dumps(
                    {
                        "facts": ["в трубе течёт вода", "трубу нельзя вскрывать"],
                        "unknowns": ["материал и доступ к трубе"],
                        "goal": "определить направление потока воды в трубе без вскрытия",
                        "search_queries": ["направление потока воды в трубе"],
                    },
                    ensure_ascii=False,
                )
            return json.dumps(
                {
                    "facts": [
                        "в трубе течёт вода",
                        "пользователь подтвердил: труба стальная",
                        "пользователь опроверг: доступ к наружной поверхности",
                    ],
                    "unknowns": ["заполненность трубы неизвестна (ответ пропущен)"],
                    "goal": "определить направление потока воды в трубе без вскрытия",
                    "search_queries": ["направление потока воды в трубе"],
                },
                ensure_ascii=False,
            )
        if stage == "selection":
            allowed = _ids_from_prompt(prompt, r"Допустимые ID: ([^\n]+)")
            if self.stage_calls["selection"] == 1:
                questions = [Q1, Q2, Q3]
                reason = "Первичное обоснование выбора карточки."
            else:
                questions = [Q1, Q2, Q3]
                reason = "Повторное обоснование: учтены ответы Да, Нет и пропуск."
            return json.dumps(
                {
                    "selected": [
                        {
                            "id": allowed[0],
                            "reason": reason,
                            "questions": questions,
                        }
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "application":
            ids = _ids_from_prompt(prompt, r"Для каждой карточки из списка \(([^)]+)\)")
            return json.dumps(
                {
                    "applications": [
                        {
                            "id": card_id,
                            "steps": [
                                "Учесть подтверждённое условие «Да» и адаптировать шаги с учётом ответа «Нет»."
                            ],
                            "confirmed": ["Труба стальная."],
                            "hypotheses": ["Доступ к поверхности можно организовать."],
                            "data_gaps": ["Заполненность трубы неизвестна."],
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
                            "conditions_met": ["Пользователь подтвердил: труба стальная."],
                            "conditions_unclear": [
                                "Доступ к наружной поверхности опровергнут ответом «Нет».",
                                "Заполненность трубы неизвестна (пропуск).",
                            ],
                            "contraindications_triggered": [],
                            "critique": "Учтены ответы «Да», «Нет» и пропуск.",
                            "verification": ["Проверить возможность доступа к поверхности."],
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        raise AssertionError(f"неожиданная стадия: {stage}")

    def prompts_for(self, stage: str) -> list[str]:
        return [prompt for name, prompt in self.prompts if name == stage]


def test_format_answers_yes_no_and_skip_semantics() -> None:
    groups = [
        AnswerGroup(
            id="PH-001",
            answers=[
                AnswerItem(question=Q1, answer="Да"),
                AnswerItem(question=Q2, answer="Нет"),
                AnswerItem(question=Q3, answer=""),
            ],
        )
    ]
    text = triz_gui_worker.format_answers(groups)
    assert f"- PH-001 | {Q1}: Да — пользователь подтвердил это условие" in text
    assert f"- PH-001 | {Q2}: Нет — пользователь опроверг это условие" in text
    assert f"- PH-001 | {Q3}: пропуск — неизвестно" in text
    assert "неизвестно" in text.lower()

    # Все ответы пустые: вопросы явно помечаются как неизвестные, а worker
    # не запускает повторный анализ (has_user_answers == False).
    skipped = [
        AnswerGroup(
            id="PH-001",
            answers=[
                AnswerItem(question=Q1, answer=""),
                AnswerItem(question=Q2, answer=""),
                AnswerItem(question=Q3, answer=""),
            ],
        )
    ]
    assert triz_gui_worker.has_user_answers(skipped) is False
    assert triz_gui_worker.has_user_answers(groups) is True
    skipped_text = triz_gui_worker.format_answers(skipped)
    assert skipped_text.count("пропуск — неизвестно") == 3
    assert Q1 in skipped_text and Q2 in skipped_text and Q3 in skipped_text
    assert triz_gui_worker.format_answers(None) == ""

    # Обратная совместимость с текстовым ответом (не Да/Нет).
    legacy = [
        AnswerGroup(
            id="PH-001",
            answers=[AnswerItem(question=Q1, answer="труба стальная, доступ снаружи есть")],
        )
    ]
    legacy_text = triz_gui_worker.format_answers(legacy)
    assert "труба стальная, доступ снаружи есть — ответ пользователя (текст)" in legacy_text


def test_worker_yes_no_skip_answers_reach_all_repeated_prompts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cards = triz_catalog.build_cards()
    cards_by_id = triz_catalog.cards_by_id(cards)
    tmp_root = tmp_path / "tmp"
    request = AnalyzeRequest(
        id="req-yes-no",
        task=TASK,
        retrieval_mode="lexical",
        max_cards=5,
        max_methods=2,
        tmp_dir=str(tmp_root / "job"),
    )
    runner = YesNoRunner()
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
    deadline = time.monotonic() + 10
    clarification: ClarificationMessage | None = None
    while time.monotonic() < deadline:
        with lock:
            for message in messages:
                if isinstance(message, ClarificationMessage):
                    clarification = message
        if clarification is not None:
            break
        time.sleep(0.02)
    assert clarification is not None
    method = clarification.methods[0]
    assert method.questions == [Q1]
    assert len(clarification.methods) == 1
    answers_map = {Q1: "Да", Q2: "Нет", Q3: ""}
    assert session.provide_answers(
        [
            AnswerGroup(
                id=method.id,
                answers=[AnswerItem(question=Q1, answer=answers_map[Q1])],
            )
        ],
        round_no=clarification.round,
    )
    # Один видимый вопрос за раунд; ответы Да/Нет/пропуск накапливаются.
    handled = 1
    deadline = time.monotonic() + 15
    while thread.is_alive() and time.monotonic() < deadline:
        with lock:
            clarifications = [
                message for message in messages if isinstance(message, ClarificationMessage)
            ]
        if len(clarifications) > handled:
            current = clarifications[handled]
            handled += 1
            assert len(current.methods) == 1
            assert len(current.methods[0].questions) == 1
            current_method = current.methods[0]
            question = current_method.questions[0]
            assert session.provide_answers(
                [
                    AnswerGroup(
                        id=current_method.id,
                        answers=[
                            AnswerItem(
                                question=question,
                                answer=answers_map.get(question, ""),
                            )
                        ],
                    )
                ],
                round_no=current.round,
            )
        time.sleep(0.02)
    thread.join(timeout=15)
    assert not thread.is_alive()
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    clarifications = [
        m for m in messages if isinstance(m, ClarificationMessage)
    ]
    assert [c.methods[0].questions[0] for c in clarifications] == [Q1, Q2, Q3]
    assert [c.round for c in clarifications] == [1, 2, 3]
    assert runner.stage_calls["selection"] == 3  # 1 первичный + 2 повторных
    assert runner.stage_calls["analysis"] == 3
    result_messages = [m for m in messages if isinstance(m, ResultMessage)]
    assert len(result_messages) == 1
    result = result_messages[0].result
    assert result.answers_used is True
    assert result.selection_fallback is False
    assert result.methods[0].id == method.id
    assert result.methods[0].name == cards_by_id[method.id]["name"]
    assert result.methods[0].reason.startswith("Повторное обоснование")
    assert result.methods[0].questions == [Q1, Q2, Q3]
    assert "пользователь подтвердил: труба стальная" in result.analysis.facts
    assert any("опроверг" in fact for fact in result.analysis.facts)
    assert "заполненность трубы неизвестна" in " ".join(result.analysis.unknowns)
    validate_catalog_references(result, cards_by_id)

    answer_lines = [
        f"- {method.id} | {Q1}: Да — пользователь подтвердил это условие",
        f"- {method.id} | {Q2}: Нет — пользователь опроверг это условие",
        f"- {method.id} | {Q3}: пропуск — неизвестно",
    ]
    common_rules = (
        "«Да» — пользователь подтвердил условие",
        "«Нет» — пользователь опроверг условие",
        "пропуск или пустой ответ — неизвестно",
        "исключай или адаптируй несовместимые решения",
        "явно покажи, как ответы пользователя повлияли",
        "только по известным величинам с единицами измерения",
        "не выдумывай числа",
        "итоговый рейтинг не выставляй",
    )
    for stage in ("analysis", "selection", "application", "critique"):
        prompt_list = runner.prompts_for(stage)
        assert len(prompt_list) >= 3 if stage in {"analysis", "selection"} else len(prompt_list) >= 1
        for prompt in prompt_list:
            for fragment in common_rules:
                assert fragment in prompt, (stage, fragment)
            assert "Правила интерпретации уточнений пользователя" in prompt
        repeated_prompt = prompt_list[-1]
        if stage in {"analysis", "selection"}:
            # Последний повторный промпт модели построен после ответов Q1/Q2;
            # Q3 («Неизвестно») не требует нового вызова модели.
            for line in answer_lines[:2]:
                assert line in repeated_prompt, (stage, line)
        else:
            # Финальные стадии получают все накопленные ответы, включая пропуск.
            for line in answer_lines:
                assert line in repeated_prompt, (stage, line)
        assert TASK in repeated_prompt
    # Дополнительные требования к вопросам и отдельным стадиям.
    selection_repeated = runner.prompts_for("selection")[-1]
    assert "закрытые вопросы об одном условии" in selection_repeated
    assert "Пример корректного JSON" in selection_repeated
    application_prompt = runner.prompts_for("application")[0]
    assert "Если ответ «Нет» опровергает условие или делает шаг несовместимым" in application_prompt
    critique_prompt = runner.prompts_for("critique")[0]
    assert "Если ответ пользователя «Нет» опровергает условие карточки" in critique_prompt
    assert "ПРЕДВАРИТЕЛЬНЫЕ кандидаты" not in application_prompt
    assert "ПРЕДВАРИТЕЛЬНЫЕ кандидаты" not in critique_prompt
    assert not (tmp_root / "job").exists()
    assert session.finished.is_set()
