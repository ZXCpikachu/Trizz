"""Общие тестовые данные для контракта и GUI локального ИИ (без сети и модели)."""

from __future__ import annotations

import json
import re
from typing import Any

from triz_dss.application.local_ai import (
    AnalysisPayload,
    ClarificationMessage,
    ClarificationMethod,
    LocalAIResult,
    MethodResult,
    ResultMessage,
    RetrievalItem,
    RetrievalPayload,
    StageMeta,
    task_digest,
)

TASK = "Как определить направление воды в трубе, не вскрывая её?"
PH1_NAME = "Направленное время прохождения ультразвука (времяпролётный метод)"
PH1_SOURCE = "tools/data/triz_supplement.json#PH-001"
PH2_NAME = "Тепловая метка (импульсный тепловой трассер)"
PH2_SOURCE = "tools/data/triz_supplement.json#PH-002"


def make_analysis(
    *, facts: list[str] | None = None, goal: str = "определить направление потока воды в трубе без вскрытия"
) -> AnalysisPayload:
    return AnalysisPayload(
        facts=facts or ["в трубе течёт вода", "трубу нельзя вскрывать"],
        unknowns=["материал и диаметр трубы", "доступ к наружной поверхности"],
        goal=goal,
        search_queries=["направление потока воды в трубе", "неразрушающее определение направления потока"],
    )


def make_methods(
    *,
    verdict1: str = "conditional",
    verdict2: str = "not_applicable",
) -> list[MethodResult]:
    return [
        MethodResult(
            id="PH-001",
            name=PH1_NAME,
            kind="mechanism",
            source=PH1_SOURCE,
            status="verified",
            reason="Модель считает, что метод подходит для измерения направления потока.",
            questions=["Труба стальная?", "Есть ли доступ к наружной поверхности?"],
            steps=[
                "Установить два датчика на наружной поверхности трубы.",
                "Сравнить время прохождения импульсов по потоку и против потока.",
            ],
            confirmed=["Труба заполнена жидкостью."],
            hypotheses=["Акустический контакт с поверхностью достижим."],
            data_gaps=["Скорость звука в среде."],
            verdict=verdict1,  # type: ignore[arg-type]
            conditions_met=["Модель считает, что труба стальная."],
            conditions_unclear=["Скорость потока выше порога чувствительности."],
            contraindications_triggered=[],
            critique="Нужно проверить акустический контакт и материал стенки.",
            verification=["Проверить повторяемость знака разности времён."],
            card_conditions=["Труба заполнена жидкостью, известна скорость звука в среде."],
            card_contraindications=["Газовые пробки и кавитация искажают сигнал."],
            card_steps=["Выбрать доступный участок трубы и схему установки датчиков."],
            card_checks=["Знак разности времён воспроизводится при повторных измерениях."],
        ),
        MethodResult(
            id="PH-002",
            name=PH2_NAME,
            kind="mechanism",
            source=PH2_SOURCE,
            status="verified",
            reason="Модель считает тепловую метку условно возможной.",
            questions=["Допустим ли локальный нагрев?"],
            steps=["Создать локальный тепловой импульс.", "Измерить температуру в двух точках."],
            confirmed=["Нагрев среды допустим."],
            hypotheses=["Тепловая метка регистрируется на двух датчиках."],
            data_gaps=["Тепловой режим трубы."],
            verdict=verdict2,  # type: ignore[arg-type]
            conditions_met=[],
            conditions_unclear=["Высокая теплопроводность стенки маскирует метку."],
            contraindications_triggered=["Нагрев недопустим для среды или безопасности."],
            critique="Модель считает метод неприменимым из-за риска нагрева.",
            verification=["Оценить допустимость нагрева и теплопроводность стенки."],
            card_conditions=["Есть возможность создать локальный тепловой импульс."],
            card_contraindications=["Нагрев недопустим для среды или безопасности."],
            card_steps=["Создать локальный тепловой импульс."],
            card_checks=["Результат согласуется с независимой проверкой."],
        ),
    ]


def make_result(
    *,
    task: str = TASK,
    answers_used: bool = False,
    verdict1: str = "conditional",
    verdict2: str = "not_applicable",
    facts: list[str] | None = None,
    selection_fallback: bool = False,
) -> LocalAIResult:
    stage = StageMeta(attempts=1, retries=0, elapsed_seconds=1.5)
    return LocalAIResult(
        task_sha256=task_digest(task),
        offline=True,
        answers_used=answers_used,
        analysis=make_analysis(facts=facts),
        retrieval=RetrievalPayload(
            mode="lexical",
            queries=["направление потока воды в трубе"],
            issued_ids=["PH-001", "PH-002"],
            top=[
                RetrievalItem(rank=1, id="PH-001", kind="mechanism", name=PH1_NAME),
                RetrievalItem(rank=2, id="PH-002", kind="mechanism", name=PH2_NAME),
            ],
        ),
        methods=make_methods(verdict1=verdict1, verdict2=verdict2),
        stage_meta={
            "analysis": stage,
            "selection": stage,
            "application": stage,
            "critique": stage,
        },
        elapsed_seconds=10.0,
        selection_fallback=selection_fallback,
    )


def make_clarification(request_id: str = "req-1") -> ClarificationMessage:
    return ClarificationMessage(
        id=request_id,
        goal="определить направление потока воды в трубе без вскрытия",
        analysis=make_analysis(),
        methods=[
            ClarificationMethod(
                id="PH-001",
                name=PH1_NAME,
                kind="mechanism",
                source=PH1_SOURCE,
                status="verified",
                reason="Модель считает, что метод подходит для измерения направления потока.",
                questions=["Труба стальная?", "Есть ли доступ к наружной поверхности?"],
            ),
            ClarificationMethod(
                id="PH-002",
                name=PH2_NAME,
                kind="mechanism",
                source=PH2_SOURCE,
                status="verified",
                reason="Модель считает тепловую метку условно возможной.",
                questions=["Допустим ли локальный нагрев?"],
            ),
        ],
    )


def make_result_message(request_id: str = "req-1", **kwargs: Any) -> ResultMessage:
    return ResultMessage(id=request_id, result=make_result(**kwargs))


class FakeProcedureRunner:
    """Фейковый runner стадий triz_pipeline для тестов worker-сессии."""

    def __init__(self) -> None:
        self.stages: list[str] = []
        self.prompts: list[tuple[str, str]] = []

    def __call__(self, prompt: str, stage: str, attempt: int) -> str:
        if "Дополнительные независимые идеи" in prompt:
            return json.dumps({"ideas": []}, ensure_ascii=False)
        self.stages.append(stage)
        self.prompts.append((stage, prompt))
        if stage == "analysis":
            facts = ["в трубе течёт вода", "трубу нельзя вскрывать"]
            if "Уточнения пользователя" in prompt:
                facts.append("пользователь сообщил: труба стальная, доступ снаружи есть")
            return json.dumps(
                {
                    "facts": facts,
                    "unknowns": ["скорость звука в среде"],
                    "goal": "определить направление потока воды в трубе без вскрытия",
                    "search_queries": ["направление потока воды в трубе"],
                },
                ensure_ascii=False,
            )
        if stage == "selection":
            match = re.search(r"Допустимые ID: ([^\n]+)", prompt)
            assert match is not None
            ids = [part.strip() for part in match.group(1).split(",") if part.strip()]
            selected = [
                {
                    "id": ids[0],
                    "reason": "Карточка про определение направления потока.",
                    "questions": ["Есть ли доступ к наружной поверхности?", "Материал стенки известен?"],
                }
            ]
            return json.dumps({"selected": selected}, ensure_ascii=False)
        if stage == "application":
            match = re.search(r"Для каждой карточки из списка \(([^)]+)\)", prompt)
            assert match is not None
            ids = [part.strip() for part in match.group(1).split(",") if part.strip()]
            return json.dumps(
                {
                    "applications": [
                        {
                            "id": card_id,
                            "steps": ["Шаг применения из фейковой модели."],
                            "confirmed": ["Труба не вскрывается."],
                            "hypotheses": ["Датчики можно установить снаружи."],
                            "data_gaps": ["Материал стенки."],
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
                            "critique": "Нужны данные о трубе.",
                            "verification": ["Проверить материал и доступ."],
                        }
                        for card_id in ids
                    ]
                },
                ensure_ascii=False,
            )
        raise AssertionError(f"unexpected stage: {stage}")
