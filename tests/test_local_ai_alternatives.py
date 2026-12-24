"""Регрессии альтернатив: несколько принципов, дедупликация, лимиты и ошибки."""

from __future__ import annotations

import json
import re
import sys
import threading
import time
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
from local_ai_helpers import TASK

from triz_dss.application.local_ai import (
    AnalyzeRequest,
    AnswerGroup,
    AnswerItem,
    CancelledMessage,
    ClarificationMessage,
    ErrorMessage,
    ResultMessage,
    TaskContextEdits,
    validate_catalog_references,
)

ANALYSIS = {
    "facts": ["внутри трубы движется среда", "трубу нельзя вскрывать"],
    "unknowns": ["свойства среды", "доступ к внутренним частям"],
    "goal": "определить направление движения без вскрытия",
    "search_queries": ["направление потока в трубе"],
    "task_card": {
        "domain": "",
        "object": "труба",
        "goal": "определить направление движения без вскрытия",
        "conditions": ["среда внутри трубы"],
        "constraints": ["не вскрывать трубу"],
        "resources": [],
        "technical_contradiction": "",
        "physical_contradiction": "",
        "ideal_result": "",
        "unknowns": ["свойства среды"],
    },
}

IDEA_MAGNETIC = {
    "name": "Магнитная метка потока",
    "reason": "Регистрирует движение среды по внешнему полю.",
    "steps": ["Установить магнитный датчик снаружи", "Сравнить сигналы при движении"],
    "hypotheses": ["Поле различимо через стенку."],
    "verification": ["Проверить на контрольном участке."],
}
IDEA_OPTICAL = {
    "name": "Оптическая спекл-интерферометрия",
    "reason": "Отслеживает смещение рассеивателей в среде.",
    "steps": ["Осветить участок когерентным светом", "Сравнить спекл-картины"],
    "hypotheses": ["Рассеиватели есть в среде."],
    "verification": ["Сравнить картины до и после движения."],
}


def _ids_from_prompt(prompt: str, pattern: str) -> list[str]:
    match = re.search(pattern, prompt)
    assert match is not None, prompt[:500]
    return [part.strip() for part in match.group(1).split(",") if part.strip()]


class AlternativesRunner:
    def __init__(
        self,
        expansion_ideas: list[dict[str, Any]],
        *,
        expansion_error: BaseException | None = None,
    ) -> None:
        self.expansion_ideas = expansion_ideas
        self.expansion_error = expansion_error
        self.prompts: list[tuple[str, int, str]] = []
        self.expansion_prompts: list[str] = []
        self.selection_prompts: list[str] = []
        self.application_ids: list[list[str]] = []
        self.critique_ids: list[list[str]] = []
        self.initial_card_id = ""

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        if "Дополнительные независимые идеи" in prompt:
            self.expansion_prompts.append(prompt)
            if self.expansion_error is not None:
                raise self.expansion_error
            ideas = (
                self.expansion_ideas(self)
                if callable(self.expansion_ideas)
                else self.expansion_ideas
            )
            return json.dumps({"ideas": ideas}, ensure_ascii=False)
        self.prompts.append((stage, attempt, prompt))
        if stage == "initial_questions":
            return json.dumps({"questions": ["Возможна установка датчиков?", "Допустима остановка потока?"]})
        if stage == "analysis":
            return json.dumps(ANALYSIS, ensure_ascii=False)
        if stage == "selection":
            self.selection_prompts.append(prompt)
            allowed = _ids_from_prompt(prompt, r"Допустимые ID: ([^\n]+)")
            chosen = "PH-003" if "PH-003" in allowed else allowed[0]
            self.initial_card_id = chosen
            return json.dumps(
                {
                    "selected": [
                        {
                            "id": chosen,
                            "reason": "Подходит по ограничениям задачи.",
                            "questions": ["Труба стальная?"],
                        }
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "application":
            ids = _ids_from_prompt(
                prompt, r"Для каждой карточки из списка \(([^)]+)\)"
            )
            self.application_ids.append(ids)
            return json.dumps(
                {
                    "applications": [
                        {
                            "id": card_id,
                            "essence": "Суть применения.",
                            "steps": ["Шаг применения с объяснением соблюдения запретов."],
                            "confirmed": [],
                            "hypotheses": ["Требует проверки."],
                            "data_gaps": ["Не хватает данных."],
                            "limitations": ["Соблюдение запрета объяснено в шаге."],
                            "risks": ["Неизвестные свойства отмечены как риск."],
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "critique":
            ids = _ids_from_prompt(
                prompt, r"Для каждого ID из списка \(([^)]+)\)"
            )
            self.critique_ids.append(ids)
            return json.dumps(
                {
                    "critiques": [
                        {
                            "id": card_id,
                            "verdict": "conditional",
                            "conditions_met": [],
                            "conditions_unclear": ["Свойства среды не подтверждены."],
                            "contraindications_triggered": [],
                            "critique": "Нужно проверить соблюдение запретов и доступ.",
                            "verification": ["Проверить на стенде."],
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        raise AssertionError(f"неожиданная стадия: {stage}")


def _run_worker_with_answer(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    runner: AlternativesRunner,
    *,
    cards: list[dict[str, Any]],
    max_methods: int = 4,
    user_edits: TaskContextEdits | None = None,
) -> tuple[Any, list[Any], Any]:
    messages: list[Any] = []
    lock = threading.Lock()

    def capture(message: Any) -> None:
        with lock:
            messages.append(message)

    monkeypatch.setattr(triz_gui_worker, "emit_model", capture)
    tmp_root = tmp_path / "tmp"
    request = AnalyzeRequest(
        id="req-alternatives",
        task=TASK,
        retrieval_mode="lexical",
        max_cards=5,
        max_methods=max_methods,
        tmp_dir=str(tmp_root / "job"),
        user_edits=user_edits,
    )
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
            method = current.methods[0]
            ok = session.provide_answers(
                [
                    AnswerGroup(
                        id=method.id,
                        answers=[
                            AnswerItem(question=question, answer="Да")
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
    result_messages = [m for m in messages if isinstance(m, ResultMessage)]
    result = result_messages[0].result if result_messages else None
    return session, messages, result


# --------------------------------------------------------------------- prompts
def test_selection_prompt_requests_different_principles_without_hardcode() -> None:
    cards = triz_catalog.build_cards()
    issued = [cards[0], cards[1]]
    prompt = triz_pipeline.build_selection_prompt("Инженерная задача", ANALYSIS, issued, 4)
    assert "до 3 разных технических принципов" in prompt
    assert "ориентир, а не жёсткий потолок" in prompt
    assert "не повод подставлять неподходящие решения" in prompt
    assert "max_methods=4" in prompt
    assert "разные физические/технические принципы" in prompt
    assert "недостающие альтернативы предложи в ideas" in prompt
    assert "не считай неизвестные свойства" in prompt.lower()
    assert "жидкост" not in prompt.lower()


def test_application_and_critique_prompts_require_compliance_and_compact_ideas() -> None:
    idea_selection, idea_cards = triz_pipeline.build_idea_selection(
        [
            {
                "name": "Альтернативная идея",
                "reason": "Обоснование альтернативы.",
                "essence": "Суть альтернативы.",
                "steps": ["Уникальный шаг корреляции сигналов."],
                "hypotheses": ["Проверить сигнал."],
                "verification": ["Проверить на стенде."],
                "confirmed": [],
                "data_gaps": [],
                "resources": [],
                "calculations": [],
                "pros": [],
                "cons": [],
                "risks": [],
                "limitations": [],
                "preliminary_estimates": {},
            }
        ],
        {},
    )
    cards = triz_catalog.build_cards()
    catalog_card = next(card for card in cards if card["kind"] == "mechanism")
    selected_cards = [catalog_card, *idea_cards]
    selection = {
        "selected": [
            {
                "id": catalog_card["id"],
                "name": catalog_card["name"],
                "kind": catalog_card["kind"],
                "source": catalog_card["source"],
                "status": catalog_card["status"],
                "reason": "Подходит.",
                "questions": [],
            },
            *idea_selection["selected"],
        ]
    }
    app_prompt = triz_pipeline.build_application_prompt(
        "Инженерная задача", ANALYSIS, selected_cards, selection
    )
    crit_prompt = triz_pipeline.build_critique_prompt(
        "Инженерная задача",
        ANALYSIS,
        selected_cards,
        selection,
        {"applications": []},
    )
    for prompt in (app_prompt, crit_prompt):
        assert "как" in prompt and "соблюдены запреты" in prompt
        assert "Не считай неизвестные свойства" in prompt
        assert "внешние электроды или датчики на поверхности не доказывают контакт" in prompt
        assert "с рабочей средой" in prompt
        assert "данные идеи уже в «Выбор (JSON)»" in prompt
        assert prompt.count("Уникальный шаг корреляции сигналов.") == 1
        assert idea_cards[0]["source"] == triz_pipeline.MODEL_IDEA_SOURCE
        assert catalog_card["source"] in prompt
    assert "conditions_unclear/contraindications_triggered" in crit_prompt
    # Раздельные лимиты стадий сохранены и увеличены для нескольких методов.
    assert triz_pipeline.STAGE_MAX_TOKENS["application"] > 1200
    assert triz_pipeline.STAGE_MAX_TOKENS["critique"] > 1000
    assert triz_pipeline.STAGE_MAX_TOKENS["selection"] == 800


# --------------------------------------------------------------------- worker
def test_worker_one_card_expands_to_multiple_distinct_results_and_keeps_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cards_by_id = triz_catalog.cards_by_id(triz_catalog.build_cards())
    runner = AlternativesRunner([IDEA_MAGNETIC, IDEA_OPTICAL])
    edits = TaskContextEdits(
        values={"goal": "моя цель из правок"},
        suppressed=["object"],
    )
    _session, messages, result = _run_worker_with_answer(
        tmp_path,
        monkeypatch,
        runner,
        cards=triz_catalog.build_cards(),
        user_edits=edits,
    )
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert result is not None
    assert len(runner.expansion_prompts) == 1
    expansion_prompt = runner.expansion_prompts[0]
    assert "Дополнительные независимые идеи" in expansion_prompt
    assert TASK in expansion_prompt
    assert "не вскрывать трубу" in expansion_prompt
    assert "Труба стальная?: Да — пользователь подтвердил это условие" in expansion_prompt
    assert "Правки пользователя" in expansion_prompt
    assert "моя цель из правок" in expansion_prompt
    assert "object" in expansion_prompt
    assert cards_by_id[runner.initial_card_id]["name"] in expansion_prompt
    assert "не повторяй их" in expansion_prompt.lower()
    assert "не задавай уточняющих вопросов" in expansion_prompt.lower()
    assert "max_methods=4" in expansion_prompt
    assert '"ideas"' in expansion_prompt
    assert '"selected"' not in expansion_prompt
    assert '"name"' in expansion_prompt and '"verification"' in expansion_prompt
    # Прежнее решение сохранено первым, новые идеи получили уникальные ID.
    assert [method.id for method in result.methods] == [
        runner.initial_card_id,
        "IDEA-001",
        "IDEA-002",
    ]
    assert result.methods[0].name == cards_by_id[runner.initial_card_id]["name"]
    assert result.methods[1].origin == "model"
    assert result.methods[1].name == IDEA_MAGNETIC["name"]
    assert result.methods[2].origin == "model"
    assert result.methods[2].name == IDEA_OPTICAL["name"]
    assert result.alternatives_status == ""
    validate_catalog_references(result, cards_by_id)
    assert runner.application_ids == [
        [runner.initial_card_id, "IDEA-001"],
        ["IDEA-002"],
    ]
    assert runner.critique_ids == [
        [runner.initial_card_id, "IDEA-001"],
        ["IDEA-002"],
    ]
    clarifications = [
        m for m in messages if isinstance(m, ClarificationMessage)
    ]
    assert len(clarifications) == 1  # расширение не запускает новый раунд вопросов


def test_worker_expansion_deduplicates_names_descriptions_and_steps(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cards = triz_catalog.build_cards()
    cards_by_id = triz_catalog.cards_by_id(cards)
    runner = AlternativesRunner([])
    state: dict[str, Any] = {}

    def ideas_for(state_runner: AlternativesRunner) -> list[dict[str, Any]]:
        card = cards_by_id[state_runner.initial_card_id]
        record = card.get("record") if isinstance(card, dict) else {}
        record = record if isinstance(record, dict) else {}
        existing_dup = {
            "name": card["name"].upper().replace("ё", "Е"),
            "reason": str(card.get("summary") or "Дубликат существующего решения."),
            "essence": str(card.get("summary") or ""),
            "steps": list(record.get("steps") or ["Выполнить шаг."]),
            "hypotheses": ["Проверить."],
            "verification": ["Проверить."],
        }
        near_name_dup = {
            **IDEA_MAGNETIC,
            "name": "  магнитная   метка потока! ",
        }
        same_steps_dup = {
            "name": "Совершенно другое название",
            "reason": "Другое описание для проверки шагов.",
            "steps": ["установить магнитный датчик снаружи!", "Сравнить сигналы при движении?"],
            "hypotheses": ["Другая гипотеза."],
            "verification": ["Другая проверка."],
        }
        return [existing_dup, IDEA_MAGNETIC, near_name_dup, same_steps_dup, IDEA_OPTICAL]

    runner.expansion_ideas = ideas_for  # type: ignore[assignment]
    state["runner"] = runner
    _session, messages, result = _run_worker_with_answer(
        tmp_path, monkeypatch, runner, cards=cards
    )
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert result is not None
    # Дубликат существующего решения, близкое имя и те же шаги отфильтрованы.
    assert [method.id for method in result.methods] == [
        runner.initial_card_id,
        "IDEA-001",
        "IDEA-002",
    ]
    assert result.methods[1].name == IDEA_MAGNETIC["name"]
    assert result.methods[2].name == IDEA_OPTICAL["name"]
    assert result.alternatives_status == ""


def test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cards = triz_catalog.build_cards()
    cards_by_id = triz_catalog.cards_by_id(cards)

    # Нет предложенных альтернатив: основной результат сохраняется.
    runner = AlternativesRunner([])
    _session, messages, result = _run_worker_with_answer(
        tmp_path / "empty", monkeypatch, runner, cards=cards
    )
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert result is not None and len(result.methods) == 1
    assert result.methods[0].id == runner.initial_card_id
    assert "Недостаточно разных вариантов: 1 из ориентира 3" in result.alternatives_status
    assert len(runner.expansion_prompts) == 1

    # Ошибка необязательного расширения не роняет основной результат.
    failed_runner = AlternativesRunner(
        [], expansion_error=triz_pipeline.LLMError("сетевая ошибка расширения")
    )
    _session2, messages2, result2 = _run_worker_with_answer(
        tmp_path / "failed", monkeypatch, failed_runner, cards=cards
    )
    assert not any(isinstance(m, ErrorMessage) for m in messages2)
    assert result2 is not None and len(result2.methods) == 1
    assert result2.methods[0].id == failed_runner.initial_card_id
    assert "Недостаточно разных вариантов: 1 из ориентира 3" in result2.alternatives_status
    assert "не удался" in result2.alternatives_status
    assert "сетевая ошибка" not in result2.alternatives_status
    validate_catalog_references(result2, cards_by_id)


def test_worker_expansion_cancellation_is_not_swallowed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cards = triz_catalog.build_cards()
    runner = AlternativesRunner(
        [], expansion_error=triz_pipeline.PipelineCancelled("Отмена пользователем")
    )
    session, messages, result = _run_worker_with_answer(
        tmp_path, monkeypatch, runner, cards=cards
    )
    assert result is None
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert any(isinstance(m, CancelledMessage) for m in messages)
    assert len(runner.expansion_prompts) == 1
    assert session.finished.is_set()


def test_worker_expansion_respects_max_methods(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cards = triz_catalog.build_cards()

    # max_methods=2: одна карточка + не более одной новой идеи.
    runner = AlternativesRunner([IDEA_MAGNETIC, IDEA_OPTICAL])
    _session, messages, result = _run_worker_with_answer(
        tmp_path / "two", monkeypatch, runner, cards=cards, max_methods=2
    )
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert result is not None
    assert len(runner.expansion_prompts) == 1
    assert "до 1" in runner.expansion_prompts[0]
    assert "max_methods=2" in runner.expansion_prompts[0]
    assert [method.id for method in result.methods] == [
        runner.initial_card_id,
        "IDEA-001",
    ]
    assert result.methods[0].id == runner.initial_card_id
    assert result.alternatives_status == ""
    validate_catalog_references(result, triz_catalog.cards_by_id(cards))

    # max_methods=1: явный лимит пользователя, расширение не запрашивается.
    runner_one = AlternativesRunner([IDEA_MAGNETIC])
    _session2, messages2, result2 = _run_worker_with_answer(
        tmp_path / "one", monkeypatch, runner_one, cards=cards, max_methods=1
    )
    assert not any(isinstance(m, ErrorMessage) for m in messages2)
    assert result2 is not None and len(result2.methods) == 1
    assert runner_one.expansion_prompts == []
    assert result2.alternatives_status == ""


def test_alternatives_prompt_falls_back_to_analysis_facts() -> None:
    prompt = triz_pipeline.build_alternatives_recovery_prompt(
        "Исходная задача",
        {"facts": ["факт про среду"], "unknowns": ["свойства"], "task_card": {}},
        ["- решение A"],
        max_new=1,
        total_limit=4,
    )
    assert "Факты: факт про среду" in prompt
    assert "Неизвестно: свойства" in prompt
    assert "max_methods=4" in prompt


def test_merge_alternative_ideas_reserves_existing_idea_ids_and_appends_after() -> None:
    validated = triz_pipeline.validate_ideas_expansion({"ideas": [IDEA_OPTICAL]})["ideas"]
    existing_item = {
        "id": "IDEA-001",
        "origin": "model",
        "name": IDEA_MAGNETIC["name"],
        "kind": triz_pipeline.MODEL_IDEA_KIND,
        "source": triz_pipeline.MODEL_IDEA_SOURCE,
        "status": "model_idea",
        "reason": IDEA_MAGNETIC["reason"],
        "questions": [],
        "essence": IDEA_MAGNETIC["reason"],
        "steps": IDEA_MAGNETIC["steps"],
    }
    existing_card = {
        "id": "IDEA-001",
        "kind": triz_pipeline.MODEL_IDEA_KIND,
        "name": IDEA_MAGNETIC["name"],
        "summary": IDEA_MAGNETIC["reason"],
        "text": IDEA_MAGNETIC["reason"],
        "source": triz_pipeline.MODEL_IDEA_SOURCE,
        "status": "model_idea",
    }
    merged, cards, added = triz_pipeline.merge_alternative_ideas(
        {"selected": [existing_item]},
        [existing_card],
        validated,
        {},
        max_total=3,
    )
    assert added == 1
    assert [item["id"] for item in merged["selected"]] == ["IDEA-001", "IDEA-002"]
    assert merged["selected"][0] is existing_item
    assert merged["selected"][1]["name"] == IDEA_OPTICAL["name"]
    assert [card["id"] for card in cards] == ["IDEA-001", "IDEA-002"]
    # При достигнутом лимите прежние решения не удаляются и не меняются местами.
    unchanged, unchanged_cards, added_none = triz_pipeline.merge_alternative_ideas(
        {"selected": [existing_item]},
        [existing_card],
        validated,
        {},
        max_total=1,
    )
    assert added_none == 0
    assert unchanged["selected"] == [existing_item]
    assert unchanged_cards == [existing_card]


def test_dedup_profiles_normalize_case_punctuation_and_near_descriptions() -> None:
    base = triz_pipeline.solution_dedup_profile(IDEA_MAGNETIC)
    same_name = triz_pipeline.solution_dedup_profile(
        {**IDEA_MAGNETIC, "name": "  МАГНИТНАЯ   МЕТКА ПОТОКА!!! "}
    )
    same_steps = triz_pipeline.solution_dedup_profile(
        {
            "name": "Другой принцип",
            "reason": "Другое описание.",
            "steps": ["установить магнитный датчик снаружи!", "Сравнить сигналы при движении?"],
            "hypotheses": ["Иная гипотеза."],
            "verification": ["Иная проверка."],
        }
    )
    near_desc = triz_pipeline.solution_dedup_profile(
        {
            "name": "Совсем иной заголовок",
            "reason": "регистрирует движение среды по внешнему полю",
            "steps": ["Другой шаг один", "Другой шаг два"],
            "hypotheses": ["Иная гипотеза."],
            "verification": ["Иная проверка."],
        }
    )
    other = triz_pipeline.solution_dedup_profile(IDEA_OPTICAL)
    assert triz_pipeline.is_duplicate_solution(base, same_name)
    assert triz_pipeline.is_duplicate_solution(base, same_steps)
    assert triz_pipeline.is_duplicate_solution(base, near_desc)
    assert not triz_pipeline.is_duplicate_solution(base, other)


def test_result_ui_shows_honest_alternatives_status(qtbot: Any) -> None:
    from local_ai_helpers import make_result
    from test_local_ai_gui import FakeBackend

    from triz_dss.ui.local_ai import LocalAITab

    holder = {"text": TASK}
    backend = FakeBackend()
    backend.auto_clarify = False
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.start_analysis()
    request_id = backend.started[-1][0]
    result = make_result(task=TASK).model_copy(
        update={"alternatives_status": "Недостаточно разных вариантов: 1 из ориентира 3."}
    )
    backend.emit_result(request_id, result)
    qtbot.waitUntil(
        lambda: tab._current_result is not None and not tab._running, timeout=5000
    )
    assert "Варианты: Недостаточно разных вариантов: 1 из ориентира 3." in tab.analysis_label.text()
