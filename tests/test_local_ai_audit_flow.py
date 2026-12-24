"""Worker: аудит ограничений, целевой допоиск после отбраковки, отмена и ошибка."""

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
from local_ai_helpers import TASK
from test_triz_feasibility_audit import _raw_audit_for_context

from triz_dss.application.feasibility import (
    FeasibilityContext,
    FeasibilityStatus,
)
from triz_dss.application.local_ai import (
    AnalyzeRequest,
    AnswerGroup,
    AnswerItem,
    CancelledMessage,
    ClarificationMessage,
    ErrorMessage,
    ResultMessage,
)

QUESTION = "Датчик устанавливается на наружной поверхности?"
HYPOTHESIS = "Датчик устанавливается на наружной поверхности"
NEW_IDEA = {
    "name": "Наружный корреляционный датчик",
    "reason": "Регистрирует сигнал снаружи без вскрытия.",
    "steps": ["Установить датчик на наружной поверхности."],
    "hypotheses": [HYPOTHESIS],
    "verification": ["Проверить на стенде."],
}
ANALYSIS = {
    "facts": ["в трубе движется среда", "трубу нельзя вскрывать"],
    "unknowns": ["свойства среды"],
    "goal": "определить направление потока без вскрытия",
    "search_queries": ["направление потока в трубе"],
    "task_card": {
        "domain": "",
        "object": "труба",
        "goal": "определить направление потока без вскрытия",
        "conditions": [],
        "constraints": ["Не вскрывать трубу"],
        "resources": [],
        "technical_contradiction": "",
        "physical_contradiction": "",
        "ideal_result": "",
        "unknowns": [],
    },
}


def _app_item(card_id: str, *, steps: list[str], hypotheses: list[str]) -> dict[str, Any]:
    return {
        "id": card_id,
        "essence": "Суть применения.",
        "steps": steps,
        "confirmed": [],
        "hypotheses": hypotheses,
        "data_gaps": ["Не хватает данных."],
        "resources": [],
        "calculations": [],
        "pros": [],
        "cons": [],
        "risks": [],
        "limitations": [],
        "preliminary_estimates": {},
    }


def _prompt_ids(prompt: str, stage: str) -> list[str]:
    pattern = (
        r"Для каждой карточки из списка \(([^)]+)\)"
        if stage == "application"
        else r"Для каждого ID из списка \(([^)]+)\)"
    )
    match = re.search(pattern, prompt)
    assert match is not None
    return [part.strip() for part in match.group(1).split(",") if part.strip()]


def _contexts_from_prompt(prompt: str) -> dict[str, FeasibilityContext]:
    lines = prompt.splitlines()
    marker_index = next(
        (
            index
            for index, line in enumerate(lines)
            if line.startswith("Проверка жёстких ограничений (JSON):")
        ),
        None,
    )
    assert marker_index is not None and marker_index + 1 < len(lines), prompt[:1000]
    payload = json.loads(lines[marker_index + 1])
    contexts: dict[str, FeasibilityContext] = {}
    for raw in payload:
        context = FeasibilityContext.model_validate(raw)
        contexts[context.method_id] = context
    return contexts


class WorkerAuditRunner:
    def __init__(
        self,
        *,
        expansion_mode: str = "new_idea",
    ) -> None:
        self.expansion_mode = expansion_mode
        self.prompts: list[tuple[str, int, str]] = []
        self.stage_calls: Counter[str] = Counter()
        self.expansion_calls: list[tuple[str, str]] = []
        self.catalog_id = ""
        self.audit_contexts_seen = 0

    def cancel(self) -> None:
        pass

    def prompts_for(self, stage: str) -> list[str]:
        return [prompt for name, _attempt, prompt in self.prompts if name == stage]

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        if "Дополнительные независимые идеи" in prompt:
            if (
                "Причины отбраковки после аудита ограничений (не повторяй эти механизмы и их нарушения):\n- нет"
                in prompt
            ):
                self.expansion_calls.append(("initial", prompt))
                return json.dumps({"ideas": []}, ensure_ascii=False)
            self.expansion_calls.append(("audit", prompt))
            if self.expansion_mode == "cancel":
                raise triz_pipeline.PipelineCancelled("Отмена допоиска")
            if self.expansion_mode == "error":
                raise triz_pipeline.LLMError("HTTP 429")
            if self.expansion_mode == "empty":
                return json.dumps({"ideas": []}, ensure_ascii=False)
            return json.dumps({"ideas": [NEW_IDEA]}, ensure_ascii=False)
        self.prompts.append((stage, attempt, prompt))
        self.stage_calls[stage] += 1
        if stage == "initial_questions":
            return json.dumps({"questions": ["Возможна установка датчиков?", "Допустима остановка потока?"]})
        if stage == "analysis":
            return json.dumps(ANALYSIS, ensure_ascii=False)
        if stage == "selection":
            match = re.search(r"Допустимые ID: ([^\n]+)", prompt)
            assert match is not None
            allowed = [part.strip() for part in match.group(1).split(",") if part.strip()]
            assert allowed
            self.catalog_id = allowed[0]
            return json.dumps(
                {
                    "selected": [
                        {
                            "id": self.catalog_id,
                            "reason": "Подходит по ограничениям.",
                            "questions": [QUESTION],
                        }
                    ]
                },
                ensure_ascii=False,
            )
        ids = _prompt_ids(prompt, stage)
        if stage == "application":
            items = []
            for card_id in ids:
                if card_id.startswith("IDEA-"):
                    items.append(
                        _app_item(
                            card_id,
                            steps=["Установить датчик на наружной поверхности."],
                            hypotheses=[HYPOTHESIS],
                        )
                    )
                else:
                    items.append(
                        _app_item(
                            card_id,
                            steps=["Вскрыть трубу."],
                            hypotheses=["Проверить доступ."],
                        )
                    )
            return json.dumps({"applications": items}, ensure_ascii=False)
        if stage != "critique":
            raise AssertionError(f"неожиданная стадия: {stage}")
        contexts = _contexts_from_prompt(prompt)
        self.audit_contexts_seen += len(contexts)
        critiques = []
        for card_id in ids:
            context = contexts[card_id]
            raw_audit = _raw_audit_for_context(context, verdict="supported")
            critiques.append(
                {
                    "id": card_id,
                    "verdict": "supported",
                    "conditions_met": ["Проверено моделью"],
                    "conditions_unclear": [],
                    "contraindications_triggered": [],
                    "critique": "Модель считает решение применимым.",
                    "verification": ["Проверить на стенде."],
                    "feasibility": raw_audit,
                }
            )
        return json.dumps({"critiques": critiques}, ensure_ascii=False)


def _run_worker(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    runner: WorkerAuditRunner,
    *,
    max_methods: int = 4,
) -> tuple[list[Any], Any]:
    messages: list[Any] = []
    lock = threading.Lock()

    def capture(message: Any) -> None:
        with lock:
            messages.append(message)

    monkeypatch.setattr(triz_gui_worker, "emit_model", capture)
    tmp_root = tmp_path / "tmp"
    request = AnalyzeRequest(
        id="req-audit-flow",
        task=TASK,
        retrieval_mode="lexical",
        max_cards=5,
        max_methods=max_methods,
        tmp_dir=str(tmp_root / "job"),
    )
    session = triz_gui_worker.WorkerSession(
        request,
        runner_factory=lambda _tmp: runner,
        cards=triz_catalog.build_cards(),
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
            assert session.provide_answers(
                [
                    AnswerGroup(
                        id=method.id,
                        answers=[
                            AnswerItem(question=item, answer="Да")
                            for item in method.questions
                        ],
                    )
                ],
                round_no=current.round,
            )
        time.sleep(0.02)
    thread.join(timeout=20)
    assert not thread.is_alive()
    result_messages = [m for m in messages if isinstance(m, ResultMessage)]
    result = result_messages[0].result if result_messages else None
    return messages, result


def test_worker_audit_rejects_initial_then_targeted_alternative_passes_same_pipeline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = WorkerAuditRunner()
    messages, result = _run_worker(tmp_path, monkeypatch, runner)
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert result is not None
    assert [kind for kind, _prompt in runner.expansion_calls] == ["initial", "audit"]
    audit_prompt = runner.expansion_calls[1][1]
    assert "Причины отбраковки после аудита ограничений" in audit_prompt
    assert "Нарушен запрет" in audit_prompt or "Сработало противопоказание" in audit_prompt
    assert "Жёсткие запреты и противопоказания после аудита" in audit_prompt
    assert any(
        "не вскрыв" in line.casefold() or "не вскрывать" in line.casefold()
        for line in audit_prompt.splitlines()
    )
    # Оба решения прошли application/critique; красное осталось отклонённым,
    # новая идея прошла те же стадии и аудит.
    assert [method.id for method in result.methods] == [runner.catalog_id, "IDEA-001"]
    old_method, new_method = result.methods
    assert old_method.feasibility is not None
    assert old_method.feasibility.status is FeasibilityStatus.not_applicable
    assert new_method.feasibility is not None
    assert new_method.feasibility.status is FeasibilityStatus.applicable
    assert result.selected_total == 2
    assert result.application_dropped == 0
    assert result.critique_dropped == 0
    assert "После аудита допустимых вариантов: 1 из ориентира 3" in result.alternatives_status
    # Допоиск прошёл через те же пакетные стадии; метаданные агрегированы.
    assert runner.stage_calls["application"] == 2
    assert runner.stage_calls["critique"] == 2
    assert runner.audit_contexts_seen >= 2
    app_meta = result.stage_meta["application"]
    assert app_meta.total_attempts == 2
    assert app_meta.batches == 2
    assert app_meta.items_total == 2
    assert app_meta.items_passed == 2
    crit_meta = result.stage_meta["critique"]
    assert crit_meta.total_attempts == 2
    assert crit_meta.batches == 2
    assert crit_meta.items_total == 2
    assert crit_meta.items_passed == 2


def test_worker_audit_targeted_search_respects_max_methods(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = WorkerAuditRunner()
    messages, result = _run_worker(
        tmp_path, monkeypatch, runner, max_methods=1
    )
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert result is not None
    assert runner.expansion_calls == []
    assert [method.id for method in result.methods] == [runner.catalog_id]
    assert result.methods[0].feasibility is not None
    assert result.methods[0].feasibility.status is FeasibilityStatus.not_applicable
    assert "лимит max_methods=1" in result.alternatives_status


def test_worker_audit_targeted_search_empty_keeps_partial_honest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = WorkerAuditRunner(expansion_mode="empty")
    messages, result = _run_worker(tmp_path, monkeypatch, runner)
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert result is not None
    assert [method.id for method in result.methods] == [runner.catalog_id]
    assert "не добавил" in result.alternatives_status
    assert "допустимых вариантов: 0 из ориентира 3" in result.alternatives_status


def test_worker_audit_targeted_search_cancellation_and_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cancelled = WorkerAuditRunner(expansion_mode="cancel")
    messages, result = _run_worker(tmp_path / "cancel", monkeypatch, cancelled)
    assert result is None
    assert any(isinstance(m, CancelledMessage) for m in messages)
    assert not any(isinstance(m, ErrorMessage) for m in messages)
    assert [kind for kind, _prompt in cancelled.expansion_calls] == ["initial", "audit"]

    failed = WorkerAuditRunner(expansion_mode="error")
    messages2, result2 = _run_worker(tmp_path / "error", monkeypatch, failed)
    assert not any(isinstance(m, ErrorMessage) for m in messages2)
    assert result2 is not None
    assert [method.id for method in result2.methods] == [failed.catalog_id]
    assert "не удался" in result2.alternatives_status
    assert "ранее прошедшие решения сохранены" in result2.alternatives_status
