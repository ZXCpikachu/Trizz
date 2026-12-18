"""Оценки конкретного решения. Значения затрат задаются до инверсии."""

import re
from collections.abc import Mapping
from math import isfinite
from typing import Any

from triz_dss.domain.models import ConstraintStatus, Rule, Truth
from triz_dss.engine.constraints import ConstraintCheck, Requirement, check_constraints
from triz_dss.engine.ranking import DEFAULT_WEIGHTS
from triz_dss.engine.rules import evaluate, leaves

DRAFT_SOURCE = "Предварительная оценка"

QUESTIONS = {
    "goal": "Насколько вариант соответствует цели?",
    "feasibility": "Насколько выполним вариант в имеющихся условиях?",
    "effectiveness": "Какую долю целевого эффекта ожидаете получить?",
    "resources": "Насколько велики затраты ресурсов?",
    "complexity": "Насколько сложна реализация?",
    "risks": "Насколько существенны риски?",
}


# Прямая шкала. Затраты, сложность и риск инвертируются только в rank().
ANSWER_OPTIONS = {
    "goal": {
        "Решает другую задачу": 0.0,
        "Помогает лишь косвенно": 0.25,
        "Решает часть задачи": 0.5,
        "Покрывает почти все требования к цели": 0.75,
        "Прямо решает поставленную задачу": 1.0,
    },
    "feasibility": {
        "Есть непреодолимое препятствие": 0.0,
        "Сначала нужно разработать новую технологию": 0.25,
        "Нужно существенно адаптировать решение": 0.5,
        "Достаточно небольшой доработки": 0.75,
        "Можно внедрить в текущих условиях": 1.0,
    },
    "effectiveness": {
        "Улучшения не ожидаю": 0.0,
        "Ожидаю около четверти нужного эффекта": 0.25,
        "Ожидаю около половины нужного эффекта": 0.5,
        "Ожидаю около трёх четвертей эффекта": 0.75,
        "Ожидаю достижения цели полностью": 1.0,
    },
    "resources": {
        "Дополнительных затрат не потребуется": 0.0,
        "Хватит небольшого резерва": 0.25,
        "Понадобятся отдельные компоненты или время команды": 0.5,
        "Нужны значительные закупки или дополнительная команда": 0.75,
        "Придётся заменить основную инфраструктуру": 1.0,
    },
    "complexity": {
        "Достаточно штатной операции": 0.0,
        "Нужна одна локальная доработка": 0.25,
        "Нужны связанные изменения и проверка": 0.5,
        "Нужно согласовать изменения нескольких подсистем": 0.75,
        "Нужно перепроектировать всю систему": 1.0,
    },
    "risks": {
        "Значимых последствий не выявлено при проверке": 0.0,
        "Мелкий сбой устраняется сразу": 0.25,
        "Потребуется восстановить отдельный участок": 0.5,
        "Возможна длительная остановка работы": 0.75,
        "Возможен необратимый ущерб": 1.0,
    },
}


def validate_scores(values: dict[str, float]) -> None:
    if set(values) - QUESTIONS.keys() or any(
        type(v) not in (int, float) or not isfinite(v) or not 0 <= v <= 1
        for v in values.values()
    ):
        raise ValueError("Укажите оценки от 0 до 1 только для доступных критериев.")


def _limit(text: str) -> str:
    text = " ".join(text.casefold().replace("ё", "е").split()).strip(" .")
    text = text.removeprefix("без ")
    return text.replace("увеличения уровня шума", "увеличения шума")


def verified_checks(requirements: tuple[Requirement, ...], local: dict[str, Any],
                    flow: dict[str, Any], facts: dict[str, Any]) -> tuple[ConstraintCheck, ...]:
    """Связать только идентичные требования. Отрицательная проверка важнее подтверждения."""
    checks = list(check_constraints(requirements, local))
    for key in flow.get("checks", []):
        prompt = flow["prompts"][key]
        fragment = re.search("ограничение «([^»]+)»", prompt, re.IGNORECASE)
        description = fragment.group(1) if fragment else prompt
        req = Requirement(key, description, {"fact": "xlsx_" + key, "operator": "equals", "value": True})
        extra = check_constraints((req,), facts)[0]
        for index, check in enumerate(checks):
            if (check.requirement.id.startswith("text_") and
                    _limit(description) == _limit(check.requirement.description)):
                if check.status is ConstraintStatus.UNKNOWN or extra.status is ConstraintStatus.VIOLATED:
                    checks[index] = extra
                break
        else:
            checks.append(extra)
    return tuple(checks)


def scores_for(rule: Rule, facts: dict[str, Any], principle: float | None,
               checks: tuple[ConstraintCheck, ...], expert: dict[str, float],
               answers: Mapping[str, float | str], flow: dict[str, Any],
               effect: tuple[float, float, float] | None,
               draft: dict[str, Any] | None = None,
               parent_scenario_confirmed: bool = False,
               ) -> tuple[dict[str, float | None], dict[str, str]]:
    validate_scores(expert)
    validate_scores({k: v for k, v in answers.items() if not isinstance(v, str)})
    scores: dict[str, float | None] = dict.fromkeys(DEFAULT_WEIGHTS)
    sources: dict[str, str] = {}

    def put(key: str, value: float, reason: str) -> None:
        scores[key] = value
        sources[key] = reason

    if draft:
        validate_scores(draft["scores"])
        for key, value in draft["scores"].items():
            put(key, value, f"{DRAFT_SOURCE}. {draft['reasons'][key]}")
    for key, value in expert.items():
        put(key, value, "Экспертная оценка шаблона")
    if principle is not None:
        put("principle", principle, "По сработавшему правилу с учётом доступных данных матрицы")
    conditions = list(leaves(rule.conditions))
    if any(c["fact"] == "goal" and c["operator"] in ("equals", "in")
           and evaluate(c, facts) is Truth.TRUE for c in conditions):
        put("goal", 1.0, "Цель совпала с условием правила")
    if parent_scenario_confirmed or any(
        c["fact"].startswith(("workbook_", "xlsx_scenario_"))
        and facts.get(c["fact"]) is True for c in conditions
    ):
        put("goal", 1.0, "Подтверждена цель сценария")
    if flow and all(facts.get("xlsx_" + flow[key]) is True for key in ("application", "resource")):
        put("feasibility", 1.0, "Подтверждены условие применимости и доступность ресурсов")
    preferred = [c for c in checks if not c.requirement.mandatory]
    considered = preferred or list(checks)
    if considered and all(c.status is not ConstraintStatus.UNKNOWN for c in considered):
        met = sum(c.status is ConstraintStatus.SATISFIED for c in considered)
        group = "желательных" if preferred else "обязательных"
        put("constraints", met / len(considered), f"Соблюдено {group} условий: {met} из {len(considered)}")
    for key, answer in answers.items():
        if isinstance(answer, str):
            if answer not in ANSWER_OPTIONS.get(key, {}):
                raise ValueError("Неизвестный ответ на вопрос оценки.")
            score = ANSWER_OPTIONS[key][answer]
            put(key, score, f"Ответ «{answer}» → {score:.2f} по шкале ответов")
        else:
            put(key, answer, "Ответ пользователя для этого варианта")
    if effect is not None:
        start, target, actual = effect
        if start == target or not all(isfinite(x) for x in effect):
            raise ValueError("Исходное значение и цель должны отличаться и быть конечными.")
        ratio = (actual - start) / (target - start)
        if not all(isfinite(v) for v in (ratio, actual - start, target - start)):
            raise ValueError("Проверьте диапазон измерений.")
        put("effectiveness", min(1.0, max(0.0, ratio)),
            f"Доля достигнутого изменения: ({actual:g} − {start:g}) / ({target:g} − {start:g})")
    return scores, sources
