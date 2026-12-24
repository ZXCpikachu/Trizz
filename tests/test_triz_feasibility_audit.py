"""Регрессии универсальной проверки ограничений и консервативной свёртки."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for _path in (TESTS, ROOT / "tools", ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import triz_catalog
import triz_pipeline
from local_ai_helpers import make_result

from triz_dss.application.feasibility import (
    AnswerPolarity,
    EvidenceRecord,
    EvidenceSource,
    FeasibilityAudit,
    FeasibilityContext,
    FeasibilityStatus,
    HardRequirement,
    RequirementKind,
    RequirementOrigin,
    RequirementStatus,
    SolutionStep,
    build_feasibility_context,
    conservative_aggregate,
    evidence_relevant,
    resolve_feasibility_audit,
)
from triz_dss.application.local_ai import (
    ConstraintStatus,
    MethodResult,
    RecommendationStatus,
    build_method_ratings,
    determine_winner,
    evaluate_recommendation,
)


def _cards() -> dict[str, dict[str, Any]]:
    return triz_catalog.cards_by_id(triz_catalog.build_cards())


def _catalog_selection_item(card: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": card["id"],
        "origin": "catalog",
        "name": card["name"],
        "kind": card["kind"],
        "source": card["source"],
        "status": card["status"],
        "reason": "Подходит по ограничениям.",
        "questions": [],
    }


def _application_for_steps(steps: list[str], **extra: Any) -> dict[str, Any]:
    item = {
        "id": "",
        "essence": "Проверяемое применение.",
        "steps": steps,
        "confirmed": [],
        "hypotheses": ["Требуется проверка условий."],
        "data_gaps": ["Не хватает данных."],
        "resources": [],
        "calculations": [],
        "pros": [],
        "cons": [],
        "risks": [],
        "limitations": [],
        "preliminary_estimates": {},
    }
    item.update(extra)
    return item


def _raw_audit_for_context(
    context: FeasibilityContext,
    *,
    verdict: str = "supported",
    override: dict[str, dict[str, Any]] | None = None,
    skip_requirements: set[str] | None = None,
    skip_steps: set[str] | None = None,
) -> dict[str, Any]:
    overrides = override or {}
    skip_req = skip_requirements or set()
    skip_step = skip_steps or set()
    req_checks: list[dict[str, Any]] = []
    first_task_evidence = next(
        (
            item.id
            for item in context.evidence
            if item.source is EvidenceSource.source_task and item.authoritative
        ),
        context.evidence[0].id if context.evidence else "",
    )
    for req in context.requirements:
        if req.id in skip_req:
            continue
        if req.id in overrides:
            check = {
                "requirement_id": req.id,
                "status": "met",
                "explanation": "Проверено по свидетельствам.",
                "evidence_ids": [],
                "step_ids": [],
            }
            check.update(overrides[req.id])
            req_checks.append(check)
            continue
        if req.kind is RequirementKind.prohibition:
            check = {
                "requirement_id": req.id,
                "status": "met",
                "explanation": "Шаги не нарушают запрет.",
                "evidence_ids": [],
                "step_ids": [step.id for step in context.steps[:2]],
            }
        else:
            relevant = [
                item.id
                for item in context.evidence
                if item.authoritative
                and item.polarity is not AnswerPolarity.denies
                and evidence_relevant(req.text, item.text)
            ]
            check = {
                "requirement_id": req.id,
                "status": "met" if relevant else "unknown",
                "explanation": "Проверено по свидетельствам." if relevant else "Нет подтверждения.",
                "evidence_ids": relevant[:2],
                "step_ids": [],
            }
        req_checks.append(check)
    step_checks: list[dict[str, Any]] = []
    for step in context.steps:
        if step.id in skip_step:
            continue
        step_checks.append(
            {
                "step_id": step.id,
                "status": "met",
                "explanation": "Шаг не противоречит ограничениям.",
                "requirement_ids": [req.id for req in context.requirements[:1]],
                "evidence_ids": [first_task_evidence] if first_task_evidence else [],
            }
        )
    return {
        "requirement_checks": req_checks,
        "step_checks": step_checks,
        "rationale": {
            "contradiction_resolved": "Разрешается противоречие доступа и измерения.",
            "mechanism": "Внешний датчик регистрирует физический сигнал без вскрытия.",
            "resources": ["внешний датчик"],
            "additional_resources": [],
            "new_contradiction": "Не выявлено.",
            "physical_feasibility": "Требует проверки на стенде.",
            "ideal_result_closeness": "Приближает к ИКР без вскрытия.",
        },
        "verdict": verdict,
    }


# ------------------------------------------------------------------ registry
def test_registry_uses_full_catalog_conditions_and_contraindications() -> None:
    cards = _cards()
    for card_id in ("PH-007", "PH-003"):
        card = cards[card_id]
        record = card["record"]
        context = build_feasibility_context(
            method_id=card_id,
            selection_item=_catalog_selection_item(card),
            application=_application_for_steps(list(record["steps"])),
            catalog_card=card,
            task_text="Определить направление потока, не вскрывая трубу.",
            task_card={},
        )
        req_by_text = {req.text: req for req in context.requirements}
        for text in record["conditions"]:
            assert text in req_by_text
            assert req_by_text[text].kind is RequirementKind.condition
            assert req_by_text[text].origin is RequirementOrigin.catalog_condition
        for text in record["contraindications"]:
            assert text in req_by_text
            assert req_by_text[text].kind is RequirementKind.prohibition
            assert req_by_text[text].origin is RequirementOrigin.catalog_contraindication
        # Полные строки каталога не обрезаны промптом.
        assert max(len(item) for item in record["conditions"]) <= max(
            len(req.text) for req in context.requirements
        )
        assert any(
            req.origin is RequirementOrigin.source_task
            and req.kind is RequirementKind.prohibition
            and "не вскрыв" in req.text.casefold()
            for req in context.requirements
        )


def test_registry_prioritizes_edits_suppression_answers_and_marks_model_assumptions() -> None:
    card = {
        "conditions": ["Модельное условие"],
        "constraints": ["Модельное ограничение"],
        "resources": ["Модельный ресурс"],
        "unknowns": ["Модельное неизвестное"],
    }
    edits = {
        "values": {
            "constraints": "Пользовательское ограничение\nВторое пользовательское условие",
            "resources": "Ресурс пользователя",
        },
        "suppressed": ["Модельное условие"],
    }
    context = build_feasibility_context(
        method_id="IDEA-001",
        selection_item={
            "id": "IDEA-001",
            "origin": "model",
            "kind": "idea",
            "source": "Идея модели",
            "hypotheses": ["Датчик доступен снаружи"],
        },
        application=_application_for_steps(
            ["Установить датчик снаружи"],
            confirmed=["Модельное подтверждение"],
        ),
        catalog_card=None,
        task_text="Измерить параметр без вскрытия.",
        task_card=card,
        edits=edits,
        answer_pairs=[
            ("Датчик доступен снаружи?", "Да"),
            ("Есть ли доступ к среде?", ""),
        ],
    )
    texts = [req.text for req in context.requirements]
    assert "Пользовательское ограничение" in texts
    assert "Второе пользовательское условие" in texts
    assert "Модельное ограничение" not in texts
    assert "Модельное условие" not in texts
    edited_req = next(
        req for req in context.requirements if req.text == "Пользовательское ограничение"
    )
    assert edited_req.origin is RequirementOrigin.user_edit
    assert "Ресурс пользователя" in context.resources
    assert "Модельный ресурс" not in context.resources
    user_edit_evidence = [
        ev
        for ev in context.evidence
        if ev.source is EvidenceSource.user_edit and ev.text == "Ресурс пользователя"
    ]
    assert user_edit_evidence and user_edit_evidence[0].authoritative
    answer_evidence = [
        ev for ev in context.evidence if ev.source is EvidenceSource.user_answer
    ]
    assert len(answer_evidence) == 2
    assert answer_evidence[0].authoritative and answer_evidence[0].polarity is AnswerPolarity.supports
    assert not answer_evidence[1].authoritative and answer_evidence[1].polarity is AnswerPolarity.neutral
    assumption_evidence = [
        ev
        for ev in context.evidence
        if ev.source is EvidenceSource.application_assumption
        and ev.text == "Модельное подтверждение"
    ]
    assert assumption_evidence and not assumption_evidence[0].authoritative
    # Модельная предпосылка идеи является требованием, а не пользовательским фактом.
    prerequisite = next(
        req for req in context.requirements if req.text == "Датчик доступен снаружи"
    )
    assert prerequisite.origin is RequirementOrigin.model_prerequisite
    assert prerequisite.kind is RequirementKind.condition


# ------------------------------------------------------------------ PH-007/PH-003
def test_ph007_external_access_does_not_confirm_tracer_injection() -> None:
    cards = _cards()
    card = cards["PH-007"]
    context = build_feasibility_context(
        method_id="PH-007",
        selection_item=_catalog_selection_item(card),
        application=_application_for_steps(list(card["record"]["steps"])),
        catalog_card=card,
        task_text="Определить направление потока в закрытой трубе, не вскрывая её.",
        task_card={},
        answer_pairs=[("Есть доступ к наружной поверхности?", "Да")],
    )
    injection_req = next(
        req
        for req in context.requirements
        if "ввод" in req.text.casefold() and "трассер" in req.text.casefold()
    )
    answer_ev = next(
        ev for ev in context.evidence if ev.source is EvidenceSource.user_answer
    )
    raw = _raw_audit_for_context(
        context,
        verdict="supported",
        override={
            injection_req.id: {
                "status": "met",
                "explanation": "Наружный доступ принят за доступ для ввода.",
                "evidence_ids": [answer_ev.id],
                "step_ids": [],
            }
        },
    )
    audit = resolve_feasibility_audit(
        context,
        raw,
        verdict="supported",
    )
    check = next(
        item for item in audit.requirements if item.requirement_id == injection_req.id
    )
    assert check.status is RequirementStatus.unknown
    assert audit.status is not FeasibilityStatus.applicable
    assert audit.status is FeasibilityStatus.conditional
    # Даже общая ручная отметка «соблюдены» не делает такое решение применимым.
    status, _text = evaluate_recommendation(
        "supported", ConstraintStatus.satisfied, audit
    )
    assert status is RecommendationStatus.conditional


def test_ph007_explicit_injection_prohibition_excludes_optimistic_audit() -> None:
    cards = _cards()
    card = cards["PH-007"]
    context = build_feasibility_context(
        method_id="PH-007",
        selection_item=_catalog_selection_item(card),
        application=_application_for_steps(list(card["record"]["steps"])),
        catalog_card=card,
        task_text=(
            "Определить направление потока в закрытой трубе, не вскрывая её "
            "и не вводя трассер."
        ),
        task_card={"constraints": ["Не вводить трассер в закрытую трубу."]},
    )
    prohibition = next(
        req
        for req in context.requirements
        if req.origin is RequirementOrigin.source_task
        and req.kind is RequirementKind.prohibition
        and "трассер" in req.text.casefold()
    )
    raw = _raw_audit_for_context(context, verdict="supported")
    # Даже если модель вернула оптимистичный met для запрета, шаг ввода трассера
    # имеет приоритет и переводит решение в «неприменимо».
    for check in raw["requirement_checks"]:
        if check["requirement_id"] == prohibition.id:
            check["status"] = "met"
            check["explanation"] = "Ошибочно признано безопасным."
            check["step_ids"] = []
            check["evidence_ids"] = [
                ev.id
                for ev in context.evidence
                if ev.source is EvidenceSource.source_task
            ][:1]
    audit = resolve_feasibility_audit(context, raw, verdict="supported")
    check = next(
        item for item in audit.requirements if item.requirement_id == prohibition.id
    )
    assert check.status is RequirementStatus.violated
    assert audit.status is FeasibilityStatus.not_applicable
    assert "запрет" in audit.main_reason.casefold()
    agg_status, _reason = conservative_aggregate(
        audit, verdict="supported", manual_constraint="satisfied"
    )
    assert agg_status is FeasibilityStatus.not_applicable
    status, _text = evaluate_recommendation(
        "supported", ConstraintStatus.satisfied, audit
    )
    assert status is RecommendationStatus.excluded


def test_ph003_external_access_does_not_confirm_electrical_contact() -> None:
    cards = _cards()
    card = cards["PH-003"]
    context = build_feasibility_context(
        method_id="PH-003",
        selection_item=_catalog_selection_item(card),
        application=_application_for_steps(list(card["record"]["steps"])),
        catalog_card=card,
        task_text="Определить направление потока, не вскрывая трубу.",
        task_card={},
        answer_pairs=[("Есть доступ к наружной поверхности?", "Да")],
    )
    contact_req = next(
        req
        for req in context.requirements
        if "контакт" in req.text.casefold() and "жидкост" in req.text.casefold()
    )
    answer_ev = next(
        ev for ev in context.evidence if ev.source is EvidenceSource.user_answer
    )
    raw = _raw_audit_for_context(
        context,
        verdict="supported",
        override={
            contact_req.id: {
                "status": "met",
                "explanation": "Наружный доступ принят за электрический контакт.",
                "evidence_ids": [answer_ev.id],
                "step_ids": [],
            }
        },
    )
    audit = resolve_feasibility_audit(context, raw, verdict="supported")
    check = next(
        item for item in audit.requirements if item.requirement_id == contact_req.id
    )
    assert check.status is RequirementStatus.unknown
    assert audit.status is FeasibilityStatus.conditional


# ------------------------------------------------------------------ independent
def test_independent_industry_fully_admissible_variant_and_rationale() -> None:
    hypothesis = "Датчик устанавливается на наружной поверхности"
    task_card = {
        "conditions": ["Резервуар закрыт"],
        "constraints": ["Не вскрывать резервуар"],
        "resources": ["Наружный ультразвуковой датчик"],
        "unknowns": [],
    }
    edits = {
        "values": {"resources": "Наружный ультразвуковой датчик"},
        "suppressed": [],
    }
    context = build_feasibility_context(
        method_id="IDEA-001",
        selection_item={
            "id": "IDEA-001",
            "origin": "model",
            "kind": "idea",
            "source": "Идея модели",
            "hypotheses": [hypothesis],
            "limitations": [],
        },
        application=_application_for_steps(
            ["Установить датчик на наружной поверхности резервуара", "Измерить отражённый сигнал"],
            hypotheses=[hypothesis],
        ),
        catalog_card=None,
        task_text=(
            "Определить уровень жидкости в закрытом резервуаре без вскрытия, "
            "используя наружный ультразвуковой датчик."
        ),
        task_card=task_card,
        edits=edits,
        answer_pairs=[(f"{hypothesis}?", "Да")],
    )
    raw = _raw_audit_for_context(context, verdict="supported")
    audit = resolve_feasibility_audit(context, raw, verdict="supported")
    assert audit.status is FeasibilityStatus.applicable
    assert audit.coverage_complete is True
    assert all(
        check.status is RequirementStatus.met for check in audit.requirements
    )
    assert all(check.status is RequirementStatus.met for check in audit.steps)
    assert audit.rationale.mechanism
    status, text = evaluate_recommendation(
        "supported", ConstraintStatus.satisfied, audit
    )
    assert status is RecommendationStatus.recommended
    assert "применимо" in text.casefold()
    # Независимая идея сравнивается с каталогом без бонуса за источник.
    assert audit.rationale.contradiction_resolved


# ------------------------------------------------------------------ evidence/aggregation
def _simple_context() -> FeasibilityContext:
    return FeasibilityContext(
        method_id="PH-001",
        requirements=[
            HardRequirement(
                id="REQ-001",
                text="Датчик установлен снаружи",
                kind=RequirementKind.condition,
                origin=RequirementOrigin.task_card,
                source_ref="task_card:conditions_1",
            ),
            HardRequirement(
                id="REQ-002",
                text="Не вскрывать корпус",
                kind=RequirementKind.prohibition,
                origin=RequirementOrigin.source_task,
                source_ref="task_text:clause_1",
            ),
        ],
        evidence=[
            EvidenceRecord(
                id="EV-001",
                source=EvidenceSource.user_answer,
                text="Вопрос: Датчик установлен снаружи?; ответ: Да",
                authoritative=True,
                polarity=AnswerPolarity.supports,
                ref="answer_1",
            ),
            EvidenceRecord(
                id="EV-002",
                source=EvidenceSource.application_assumption,
                text="Датчик установлен снаружи",
                authoritative=False,
                ref="application:confirmed_1",
            ),
        ],
        steps=[SolutionStep(id="STEP-001", text="Закрепить датчик снаружи корпуса")],
        resources=["внешний датчик"],
    )


def _all_met_raw(
    context: FeasibilityContext, overrides: dict[str, dict[str, Any]] | None = None
) -> dict[str, Any]:
    checks = [
        {
            "requirement_id": "REQ-001",
            "status": "met",
            "explanation": "Подтверждено ответом пользователя.",
            "evidence_ids": ["EV-001"],
            "step_ids": ["STEP-001"],
        },
        {
            "requirement_id": "REQ-002",
            "status": "met",
            "explanation": "Шаг не вскрывает корпус.",
            "evidence_ids": [],
            "step_ids": ["STEP-001"],
        },
    ]
    step_checks = [
        {
            "step_id": "STEP-001",
            "status": "met",
            "explanation": "Шаг проверен.",
            "requirement_ids": ["REQ-001", "REQ-002"],
            "evidence_ids": ["EV-001"],
        }
    ]
    for req_id, update in (overrides or {}).items():
        target = next(c for c in checks if c["requirement_id"] == req_id)
        target.update(update)
    return {"requirement_checks": checks, "step_checks": step_checks, "rationale": {}}


def test_catalog_risk_denial_is_evidence_only_for_the_exact_risk() -> None:
    context = _simple_context()
    context.requirements[1] = context.requirements[1].model_copy(update={
        "origin": RequirementOrigin.catalog_contraindication,
        "text": "Газовые пробки искажают сигнал.",
    })
    denial = EvidenceRecord(
        id="EV-003", source=EvidenceSource.user_answer, authoritative=True,
        text="Вопрос: Газовые пробки искажают сигнал?; ответ: Нет",
        polarity=AnswerPolarity.denies, ref="answer_2",
    )
    context.evidence.append(denial)
    raw = _all_met_raw(context, {"REQ-002": {"evidence_ids": ["EV-003"]}})
    assert resolve_feasibility_audit(context, raw, verdict="supported").status is FeasibilityStatus.applicable
    for question in ("Газовые пробки не искажают сигнал?", "Есть помехи от насоса?"):
        context.evidence[-1] = denial.model_copy(update={"text": f"Вопрос: {question}; ответ: Нет"})
        audit = resolve_feasibility_audit(context, raw, verdict="supported")
        assert audit.status is FeasibilityStatus.conditional
    context.evidence[-1] = denial
    context.evidence.append(denial.model_copy(update={
        "id": "EV-004", "polarity": AnswerPolarity.supports,
        "text": "Вопрос: Газовые пробки искажают сигнал?; ответ: Да",
    }))
    assert resolve_feasibility_audit(context, raw, verdict="supported").status is not FeasibilityStatus.applicable


def test_false_missing_evidence_and_incomplete_audit_become_unknown() -> None:
    context = _simple_context()
    cases: list[dict[str, Any]] = []
    # Несуществующий ID свидетельства.
    cases.append(_all_met_raw(context, {"REQ-001": {"evidence_ids": ["EV-999"]}}))
    # Модельное подтверждение не является фактом пользователя.
    cases.append(_all_met_raw(context, {"REQ-001": {"evidence_ids": ["EV-002"]}}))
    # Пустое обоснование.
    cases.append(_all_met_raw(context, {"REQ-001": {"explanation": ""}}))
    # Пропущенное требование.
    missing_req = _all_met_raw(context)
    missing_req["requirement_checks"] = [
        c for c in missing_req["requirement_checks"] if c["requirement_id"] != "REQ-001"
    ]
    cases.append(missing_req)
    # Пропущенный шаг.
    missing_step = _all_met_raw(context)
    missing_step["step_checks"] = []
    cases.append(missing_step)
    # Дублирующийся ID требования.
    duplicate = _all_met_raw(context)
    duplicate["requirement_checks"].append(
        {"requirement_id": "REQ-001", "status": "met", "explanation": "Дубль.", "evidence_ids": ["EV-001"], "step_ids": []}
    )
    cases.append(duplicate)
    for index, raw in enumerate(cases):
        audit = resolve_feasibility_audit(context, raw, verdict="supported")
        assert audit.status is FeasibilityStatus.conditional
        check = next(c for c in audit.requirements if c.requirement_id == "REQ-001")
        if index != 4:  # в случае пропущенного шага требование может быть подтверждено
            assert check.status is RequirementStatus.unknown
        if index == 4:
            assert audit.steps[0].status is RequirementStatus.unknown
            assert audit.coverage_complete is False


def test_contradictory_verdict_and_step_violation_priority() -> None:
    context = _simple_context()
    good = resolve_feasibility_audit(context, _all_met_raw(context), verdict="supported")
    assert good.status is FeasibilityStatus.applicable
    # Отрицательный verdict важнее оптимистичного аудита.
    negative = resolve_feasibility_audit(context, _all_met_raw(context), verdict="not_applicable")
    assert negative.status is FeasibilityStatus.not_applicable
    conditional = resolve_feasibility_audit(context, _all_met_raw(context), verdict="conditional")
    assert conditional.status is FeasibilityStatus.conditional
    unclear = resolve_feasibility_audit(
        context,
        _all_met_raw(context),
        verdict="supported",
        conditions_unclear=["Неизвестно свойство среды."],
    )
    assert unclear.status is FeasibilityStatus.conditional
    contraindication = resolve_feasibility_audit(
        context,
        _all_met_raw(context),
        verdict="supported",
        contraindications=["Сработало противопоказание."],
    )
    assert contraindication.status is FeasibilityStatus.not_applicable
    # Нарушение шага важнее optimistic met требования и verdict supported.
    raw = _all_met_raw(
        context, {"REQ-001": {"status": "met", "evidence_ids": ["EV-001"]}}
    )
    raw["step_checks"][0]["status"] = "violated"
    raw["step_checks"][0]["explanation"] = "Шаг нарушает условие."
    violated = resolve_feasibility_audit(context, raw, verdict="supported")
    assert violated.status is FeasibilityStatus.not_applicable
    assert "шаг" in violated.main_reason.casefold()
    # Явное нарушение запрета из аудита с реальной ссылкой сохраняет красный статус.
    raw2 = _all_met_raw(
        context,
        {
            "REQ-002": {
                "status": "violated",
                "explanation": "Шаг вскрывает корпус.",
                "evidence_ids": [],
                "step_ids": ["STEP-001"],
            }
        },
    )
    violated_req = resolve_feasibility_audit(context, raw2, verdict="supported")
    assert violated_req.status is FeasibilityStatus.not_applicable
    assert "запрет" in violated_req.main_reason.casefold()
    # Нарушение без ссылки/объяснения не засчитывается как подтверждённое.
    raw3 = _all_met_raw(
        context,
        {
            "REQ-002": {
                "status": "violated",
                "explanation": "",
                "evidence_ids": [],
                "step_ids": [],
            }
        },
    )
    unresolved = resolve_feasibility_audit(context, raw3, verdict="supported")
    assert unresolved.status is FeasibilityStatus.conditional


def test_missing_audit_is_unknown_and_manual_satisfied_does_not_upgrade() -> None:
    context = _simple_context()
    missing = resolve_feasibility_audit(context, None, verdict="supported")
    assert missing.status is FeasibilityStatus.conditional
    assert missing.coverage_complete is False
    assert all(c.status is RequirementStatus.unknown for c in missing.requirements)
    assert all(s.status is RequirementStatus.unknown for s in missing.steps)
    status, text = evaluate_recommendation(
        "supported", ConstraintStatus.satisfied, missing
    )
    assert status is RecommendationStatus.conditional
    assert "условно" in text.casefold()
    good = resolve_feasibility_audit(context, _all_met_raw(context), verdict="supported")
    status2, _ = evaluate_recommendation(
        "supported", ConstraintStatus.violated, good
    )
    assert status2 is RecommendationStatus.excluded
    _status3, _text3 = evaluate_recommendation(
        "supported", ConstraintStatus.satisfied, good
    )
    assert _status3 is RecommendationStatus.recommended
    # Ручная отметка «соблюдены» не снимает unknown.
    assert (
        conservative_aggregate(
            missing, verdict="supported", manual_constraint="satisfied"
        )[0]
        is FeasibilityStatus.conditional
    )


# ------------------------------------------------------------------ rating/winner
def _audit(method_id: str, status: FeasibilityStatus, reason: str) -> FeasibilityAudit:
    return FeasibilityAudit(
        method_id=method_id,
        status=status,
        main_reason=reason,
        coverage_complete=True,
        rationale={},
    )


def _methods_for_rating() -> list[MethodResult]:
    base = make_result().methods
    green = base[0].model_copy(
        update={
            "id": "PH-001",
            "verdict": "supported",
            "feasibility": _audit(
                "PH-001", FeasibilityStatus.applicable, "Все условия подтверждены."
            ),
        }
    )
    green_idea = base[1].model_copy(
        update={
            "id": "IDEA-001",
            "origin": "model",
            "kind": "idea",
            "source": "Идея модели",
            "name": "Независимая идея",
            "verdict": "supported",
            "feasibility": _audit(
                "IDEA-001", FeasibilityStatus.applicable, "Все условия подтверждены."
            ),
        }
    )
    yellow = base[1].model_copy(
        update={
            "id": "PH-002",
            "verdict": "supported",
            "feasibility": _audit(
                "PH-002", FeasibilityStatus.conditional, "Неизвестно обязательное условие."
            ),
        }
    )
    return [green, green_idea, yellow]


def _full_scores(ids: list[str], value: float) -> dict[str, dict[str, float]]:
    from triz_dss.application.local_ai import CRITERIA

    return {method_id: {criterion: value for criterion in CRITERIA} for method_id in ids}


def test_score_threshold_is_inclusive_and_never_overrides_exclusions() -> None:
    method = _methods_for_rating()[-1]
    scores = _full_scores([method.id], 0.75)
    scores[method.id].update(resources=0.25, complexity=0.25, risks=0.25)
    for goal, promoted in [(0.74, False), (0.75, True), (0.76, True)]:
        scores[method.id]["goal"] = goal
        row = build_method_ratings([method], {}, scores)[0]
        assert row.applicable_by_score is promoted
        expected = FeasibilityStatus.applicable if promoted else FeasibilityStatus.conditional
        assert row.feasibility_status is expected
        assert determine_winner([row])[0] is None
    assert method.feasibility.status is FeasibilityStatus.conditional
    denied = build_method_ratings([method], {method.id: ConstraintStatus.violated}, scores)[0]
    assert denied.status is RecommendationStatus.excluded and not denied.applicable_by_score
    red = method.model_copy(update={"verdict": "not_applicable"})
    assert build_method_ratings([red], {}, scores)[0].status is RecommendationStatus.excluded


def test_rating_puts_red_out_yellow_separate_and_winner_only_green() -> None:
    methods = _methods_for_rating()
    red = methods[0].model_copy(
        update={
            "id": "PH-003",
            "verdict": "supported",
            "feasibility": _audit(
                "PH-003", FeasibilityStatus.not_applicable, "Нарушен запрет."
            ),
        }
    )
    methods.append(red)
    constraints = {
        "PH-001": ConstraintStatus.satisfied,
        "IDEA-001": ConstraintStatus.satisfied,
        "PH-002": ConstraintStatus.satisfied,
        "PH-003": ConstraintStatus.satisfied,
    }
    scores = _full_scores([method.id for method in methods], 0.7)
    rows = build_method_ratings(methods, constraints, scores)
    by_id = {row.method_id: row for row in rows}
    assert by_id["PH-001"].status is RecommendationStatus.recommended
    assert by_id["IDEA-001"].status is RecommendationStatus.recommended
    assert by_id["PH-002"].status is RecommendationStatus.conditional
    assert by_id["PH-003"].status is RecommendationStatus.excluded
    # Зелёные в основном рейтинге, жёлтые отдельной группой, красные в конце.
    assert rows[0].method_id in {"PH-001", "IDEA-001"}
    assert rows[1].method_id in {"PH-001", "IDEA-001"}
    assert rows[2].method_id == "PH-002"
    assert rows[-1].method_id == "PH-003"
    # При равных баллах победитель не определяется из-за равенства.
    winner, winner_text = determine_winner(rows)
    assert winner is None and "равные баллы" in winner_text
    # Максимальная оценка каждого поля даёт 85 баллов с учётом затрат.
    scores["PH-002"] = {key: 1.0 for key in scores["PH-002"]}
    scores["PH-003"] = {key: 1.0 for key in scores["PH-003"]}
    scores["IDEA-001"] = {key: 0.9 for key in scores["IDEA-001"]}
    rows2 = build_method_ratings(methods, constraints, scores)
    winner2, text2 = determine_winner(rows2)
    assert winner2 == "IDEA-001"
    assert "Независимая идея" in text2
    # Общая ручная отметка «соблюдены» не повышает жёлтый статус.
    status, text = evaluate_recommendation(
        "supported",
        ConstraintStatus.satisfied,
        by_id["PH-002"].feasibility_status,
    )
    assert status is RecommendationStatus.conditional
    assert "условно" in text.casefold()


def test_user_answer_no_contradicts_condition_even_with_optimistic_audit() -> None:
    context = FeasibilityContext(
        method_id="PH-001",
        requirements=[
            HardRequirement(
                id="REQ-001",
                text="Датчик установлен снаружи",
                kind=RequirementKind.condition,
                origin=RequirementOrigin.task_card,
                source_ref="task_card:conditions_1",
            )
        ],
        evidence=[
            EvidenceRecord(
                id="EV-001",
                source=EvidenceSource.user_answer,
                text="Вопрос: Датчик установлен снаружи?; ответ: Нет",
                authoritative=True,
                polarity=AnswerPolarity.denies,
                ref="answer_1",
            )
        ],
        steps=[SolutionStep(id="STEP-001", text="Установить датчик внутри")],
    )
    raw = {
        "requirement_checks": [
            {
                "requirement_id": "REQ-001",
                "status": "met",
                "explanation": "Ошибочно подтверждено.",
                "evidence_ids": ["EV-001"],
                "step_ids": [],
            }
        ],
        "step_checks": [
            {
                "step_id": "STEP-001",
                "status": "met",
                "explanation": "Шаг проверен.",
                "requirement_ids": ["REQ-001"],
                "evidence_ids": ["EV-001"],
            }
        ],
    }
    audit = resolve_feasibility_audit(context, raw, verdict="supported")
    assert audit.status is FeasibilityStatus.not_applicable
    assert audit.requirements[0].status is RequirementStatus.violated
    assert "нет" in audit.requirements[0].explanation.casefold()


def test_contract_conditional_status_serialization_and_legacy_compatibility() -> None:
    assert RecommendationStatus.conditional.value == "conditional"
    old_status, _ = evaluate_recommendation("conditional", ConstraintStatus.satisfied)
    assert old_status is RecommendationStatus.recommended
    methods = _methods_for_rating()
    rows = build_method_ratings(
        methods,
        {"PH-001": ConstraintStatus.unchecked, "IDEA-001": ConstraintStatus.satisfied, "PH-002": ConstraintStatus.satisfied},
        _full_scores(["PH-001", "IDEA-001", "PH-002"], 0.7),
    )
    by_id = {row.method_id: row for row in rows}
    assert by_id["PH-001"].status is RecommendationStatus.not_recommended
    assert by_id["PH-001"].feasibility_status is FeasibilityStatus.applicable


# ------------------------------------------------------------------ pipeline audit
def test_pipeline_critique_attaches_unknown_audit_and_keeps_solution(
    tmp_path: Path,
) -> None:
    cards = _cards()
    card = cards["PH-007"]
    selection = {"selected": [_catalog_selection_item(card)]}
    selected_cards = [card]
    application = _application_for_steps(list(card["record"]["steps"]))
    application["id"] = "PH-007"
    applications = {"applications": [application]}
    calls: list[str] = []

    def fake_runner(prompt: str, stage: str, attempt: int) -> str:
        calls.append(stage)
        assert "Проверка жёстких ограничений (JSON)" in prompt
        return json.dumps(
            {
                "critiques": [
                    {
                        "id": "PH-007",
                        "verdict": "conditional",
                        "conditions_met": [],
                        "conditions_unclear": ["нужна проверка"],
                        "contraindications_triggered": [],
                        "critique": "Нужна проверка условий.",
                        "verification": ["Проверить доступ."],
                    }
                ]
            },
            ensure_ascii=False,
        )

    critiques, meta = triz_pipeline.run_critique_stage(
        "Определить направление потока, не вскрывая трубу.",
        {"facts": [], "unknowns": [], "goal": "цель", "search_queries": []},
        selected_cards,
        selection,
        applications,
        {**cards, card["id"]: card},
        fake_runner,
        tmp_path,
        allow_partial=True,
        original_task="Определить направление потока, не вскрывая трубу.",
        answers=[("Есть ли доступ к внутренним частям?", "")],
    )
    assert calls == ["critique"]
    assert meta["items_passed"] == 1
    assert len(critiques["critiques"]) == 1
    audit = critiques["critiques"][0]["feasibility"]
    assert audit is not None
    assert audit["status"] == "conditional"
    assert audit["coverage_complete"] is False
    assert all(check["status"] == "unknown" for check in audit["requirements"])


def test_pipeline_critique_optimistic_audit_cannot_confirm_external_access_for_ph007(
    tmp_path: Path,
) -> None:
    cards = _cards()
    card = cards["PH-007"]
    selection = {"selected": [_catalog_selection_item(card)]}
    selected_cards = [card]
    application = _application_for_steps(list(card["record"]["steps"]))
    application["id"] = "PH-007"
    applications = {"applications": [application]}
    task_text = "Определить направление потока в закрытой трубе, не вскрывая её."
    context = triz_pipeline._build_feasibility_contexts(
        effective_task=task_text,
        analysis={"facts": [], "unknowns": [], "goal": "цель", "search_queries": [], "task_card": {}},
        selection=selection,
        applications=applications,
        cards_by_id={**cards, "PH-007": card},
        original_task=task_text,
        task_card={},
        edits={},
        answers=[("Есть доступ к наружной поверхности?", "Да")],
        answers_text="",
    )["PH-007"]
    injection_req = next(
        req
        for req in context.requirements
        if "ввод" in req.text.casefold() and "трассер" in req.text.casefold()
    )
    answer_ev = next(
        ev for ev in context.evidence if ev.source is EvidenceSource.user_answer
    )
    raw_audit = _raw_audit_for_context(
        context,
        override={
            injection_req.id: {
                "status": "met",
                "explanation": "Наружный доступ принят за ввод.",
                "evidence_ids": [answer_ev.id],
                "step_ids": [],
            }
        },
    )

    def fake_runner(prompt: str, stage: str, attempt: int) -> str:
        assert "Проверка жёстких ограничений (JSON)" in prompt
        return json.dumps(
            {
                "critiques": [
                    {
                        "id": "PH-007",
                        "verdict": "supported",
                        "conditions_met": ["Доступ снаружи"],
                        "conditions_unclear": [],
                        "contraindications_triggered": [],
                        "critique": "Условия подтверждены.",
                        "verification": ["Проверить на стенде."],
                        "feasibility": raw_audit,
                    }
                ]
            },
            ensure_ascii=False,
        )

    critiques, _meta = triz_pipeline.run_critique_stage(
        task_text,
        {"facts": [], "unknowns": [], "goal": "цель", "search_queries": [], "task_card": {}},
        selected_cards,
        selection,
        applications,
        {**cards, "PH-007": card},
        fake_runner,
        tmp_path,
        allow_partial=True,
        original_task=task_text,
        answers=[("Есть доступ к наружной поверхности?", "Да")],
    )
    audit = critiques["critiques"][0]["feasibility"]
    assert audit["status"] == "conditional"
    check = next(
        item for item in audit["requirements"] if item["requirement_id"] == injection_req.id
    )
    assert check["status"] == "unknown"


def test_selection_prompt_prioritizes_blocking_unknowns_questions() -> None:
    cards = triz_catalog.build_cards()
    prompt = triz_pipeline.build_selection_prompt(
        "Инженерная задача",
        {"facts": [], "unknowns": ["доступ"], "goal": "цель", "search_queries": []},
        cards[:2],
        4,
    )
    assert "блокируют соблюдение жёстких ограничений" in prompt
    assert "доступ" in prompt
