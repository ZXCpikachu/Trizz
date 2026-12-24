"""UI проверки ограничений: статусы, доказательства, отклонённые и ручная отметка."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for _path in (TESTS, ROOT / "tools", ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from local_ai_helpers import TASK, make_result

from triz_dss.application.feasibility import (
    EvidenceRecord,
    EvidenceSource,
    FeasibilityAudit,
    FeasibilityRationale,
    FeasibilityStatus,
    RequirementCheck,
    RequirementKind,
    RequirementOrigin,
    RequirementStatus,
    StepCheck,
)
from triz_dss.application.local_ai import CRITERIA


def _audit(method_id: str, status: FeasibilityStatus) -> FeasibilityAudit:
    req_status = {
        FeasibilityStatus.applicable: RequirementStatus.met,
        FeasibilityStatus.conditional: RequirementStatus.unknown,
        FeasibilityStatus.not_applicable: RequirementStatus.violated,
    }[status]
    step_status = (
        RequirementStatus.violated
        if status is FeasibilityStatus.not_applicable
        else RequirementStatus.met
        if status is FeasibilityStatus.applicable
        else RequirementStatus.unknown
    )
    reason = {
        FeasibilityStatus.applicable: "Все обязательные условия подтверждены.",
        FeasibilityStatus.conditional: "Не подтверждено обязательное условие доступа.",
        FeasibilityStatus.not_applicable: "Нарушен запрет в IDEA-001.",
    }[status]
    return FeasibilityAudit(
        method_id=method_id,
        status=status,
        main_reason=reason,
        requirements=[
            RequirementCheck(
                requirement_id="REQ-001",
                text="Проверяемое обязательное условие",
                kind=RequirementKind.condition,
                origin=RequirementOrigin.source_task,
                status=req_status,
                explanation="Объяснение проверки (IDEA-001)",
                evidence_ids=["EV-001"],
                step_ids=["STEP-001"],
            )
        ],
        steps=[
            StepCheck(
                step_id="STEP-001",
                text="Проверяемый шаг применения",
                status=step_status,
                explanation="Шаг проверен по свидетельству.",
                requirement_ids=["REQ-001"],
                evidence_ids=["EV-001"],
            )
        ],
        rationale=FeasibilityRationale(
            contradiction_resolved="Разрешается противоречие доступа",
            mechanism="Физический механизм измерения",
            resources=["Доступный ресурс A"],
            additional_resources=["Дополнительный ресурс B"],
            new_contradiction="Новых противоречий нет",
            physical_feasibility="Требует стендовой проверки",
            ideal_result_closeness="Приближает к ИКР",
        ),
        evidence=[
            EvidenceRecord(
                id="EV-001",
                source=EvidenceSource.user_answer,
                text="Ответ пользователя: подтверждено",
                authoritative=True,
            )
        ],
        clarifications=(
            ["Уточнить условие доступа"] if status is FeasibilityStatus.conditional else []
        ),
        coverage_complete=True,
    )


def _result_with_three_statuses() -> Any:
    base = make_result(task=TASK)
    green = base.methods[0].model_copy(
        update={"verdict": "supported", "feasibility": _audit("PH-001", FeasibilityStatus.applicable)}
    )
    yellow = base.methods[1].model_copy(
        update={"verdict": "supported", "feasibility": _audit("PH-002", FeasibilityStatus.conditional)}
    )
    red = base.methods[1].model_copy(
        update={
            "id": "IDEA-001",
            "origin": "model",
            "kind": "idea",
            "source": "Идея модели",
            "name": "Независимая идея",
            "verdict": "not_applicable",
            "feasibility": _audit("IDEA-001", FeasibilityStatus.not_applicable),
        }
    )
    return base.model_copy(
        update={
            "methods": [green, yellow, red],
            "selected_total": 3,
            "application_dropped": 0,
            "critique_dropped": 0,
        }
    )


def _card_text(tab: Any, method_id: str) -> str:
    from PySide6.QtWidgets import QGroupBox, QLabel

    card = tab._method_cards[method_id]
    labels = [label.text() for label in card.findChildren(QLabel)]
    titles = [box.title() for box in card.findChildren(QGroupBox)]
    return "\n".join([*labels, *titles])


def test_initial_score_promotes_conditional_card_and_tracks_edits(qtbot: Any) -> None:
    from test_local_ai_gui import FakeBackend

    from triz_dss.application.local_ai import PreliminaryEstimate
    from triz_dss.ui.local_ai import LocalAITab

    result = _result_with_three_statuses()
    values = {k: 0.75 for k in CRITERIA}
    values.update(resources=0.25, complexity=0.25, risks=0.25)
    result.methods[1] = result.methods[1].model_copy(update={
        "preliminary_scores": {k: PreliminaryEstimate(value=v) for k, v in values.items()}
    })
    backend = FakeBackend()
    backend.auto_clarify = False
    tab = LocalAITab(lambda: TASK, backend=backend)
    qtbot.addWidget(tab)
    tab.start_analysis()
    backend.emit_result(backend.started[-1][0], result)
    assert tab._status_badges["PH-002"].property("state") == "green"
    assert tab._feasibility_headers["PH-002"].text() == "Применимо"
    assert "по баллу" in tab._feasibility_reasons["PH-002"].text()
    assert tab.summary_values["applicable"].text() == "2"
    assert tab.summary_values["conditional"].text() == "0"
    tab._criteria_spins["PH-002"]["goal"].setValue(0.74)
    assert tab._status_badges["PH-002"].property("state") == "yellow"
    assert tab.summary_values["conditional"].text() == "1"
    tab._criteria_spins["PH-002"]["goal"].setValue(0.75)
    tab._constraint_combos["PH-002"].setCurrentIndex(2)
    assert tab._feasibility_headers["PH-002"].text() == "Неприменимо"


def test_ui_headers_colors_evidence_rejected_and_manual_override(qtbot: Any) -> None:
    from test_local_ai_gui import FakeBackend

    from triz_dss.ui.local_ai import LocalAITab

    holder = {"text": TASK}
    backend = FakeBackend()
    backend.auto_clarify = False
    tab = LocalAITab(lambda: holder["text"], backend=backend)
    qtbot.addWidget(tab)
    tab.start_analysis()
    request_id = backend.started[-1][0]
    backend.emit_result(request_id, _result_with_three_statuses())
    qtbot.waitUntil(
        lambda: tab._current_result is not None and not tab._running, timeout=5000
    )
    summary = tab.answer_summary.text()
    assert "Первый шаг" in summary and "Проверка —" in summary
    assert "Независимая идея" not in summary
    assert "Всего решений — 3" in tab.solution_count.text()
    assert "Отклонено — 1" in tab.solution_count.text()
    assert "Другие варианты" in summary
    assert "Сначала подтвердите" in summary
    headers = tab._feasibility_headers
    assert headers["PH-001"].text() == "Применимо"
    assert "#1b5e20" in headers["PH-001"].styleSheet()
    assert headers["PH-002"].text() == "Условно применимо"
    assert "#8a5a00" in headers["PH-002"].styleSheet()
    assert headers["IDEA-001"].text() == "Неприменимо"
    assert "#b00020" in headers["IDEA-001"].styleSheet()
    for method_id in ("PH-001", "PH-002", "IDEA-001"):
        text = _card_text(tab, method_id)
        assert "Главная причина:" in text
        assert "Проверка ограничений по шагам и свидетельствам" in text
        assert "Проверяемое обязательное условие" in text
        assert "Ответ пользователя: подтверждено" in text
        assert "Что уточнить:" in text
        assert "ТРИЗ-обоснование:" in text
        assert "Физический механизм измерения" in text
        assert "Дополнительный ресурс B" in text
        assert "IDEA-001" not in text
        assert "REQ-001" not in text
        assert "EV-001" not in text
        assert "STEP-001" not in text
    assert "не подтверждает применимость" in _card_text(tab, "PH-001")

    # Красное решение — в отдельной свёрнутой группе, не в основном рейтинге.
    assert tab.methods_layout.indexOf(tab._method_cards["IDEA-001"]) == -1
    assert tab.rejected_layout.indexOf(tab._method_cards["IDEA-001"]) >= 0
    assert tab.methods_layout.indexOf(tab._method_cards["PH-001"]) >= 0
    assert not tab.rejected_toggle.isHidden()
    assert "Отклонённые решения (1)" in tab.rejected_toggle.text()
    assert tab.rejected_widget.isHidden()
    tab.rejected_toggle.setChecked(True)
    assert not tab.rejected_widget.isHidden()
    assert "скрыть" in tab.rejected_toggle.text()
    summary = tab.rating_summary.text()
    assert "Основной рейтинг применимых решений" in summary
    assert "Условно применимые решения" in summary
    assert "Отклонённые решения: 1" in summary
    assert "Независимая идея" not in summary
    assert "IDEA-001" not in summary
    assert "IDEA-001" not in tab.analysis_label.text()
    assert "IDEA-001" not in tab.result_warning.text()

    # Оценки заданы, чтобы проверить победителя и отсутствие победы у жёлтого.
    for method_id, value in (("PH-001", 0.9), ("PH-002", 0.7), ("IDEA-001", 1.0)):
        for criterion in CRITERIA:
            tab._criteria_spins[method_id][criterion].setValue(value)
    tab._constraint_combos["PH-001"].setCurrentIndex(1)  # соблюдены
    tab._constraint_combos["PH-002"].setCurrentIndex(1)  # общая галка «соблюдены»
    tab._constraint_combos["IDEA-001"].setCurrentIndex(1)
    tab.confirm_review_button.setChecked(True)
    summary2 = tab.rating_summary.text()
    assert "Победитель: " + tab._current_result.methods[0].name in summary2
    assert "Условно применимо" in tab._recommendation_labels["PH-002"].text()
    assert headers["PH-002"].text() == "Условно применимо"
    assert headers["IDEA-001"].text() == "Неприменимо"
    # Ручное «соблюдены» не снимает unknown жёлтого.
    assert "Независимая идея" not in summary2

    # Ручное нарушение переводит зелёное в неприменимое и в отклонённые.
    tab._constraint_combos["PH-001"].setCurrentIndex(2)  # нарушены
    assert "Уточнить условие доступа" in tab.answer_summary.text()
    assert "Первый шаг" not in tab.answer_summary.text()
    assert headers["PH-001"].text() == "Неприменимо"
    assert "#b00020" in headers["PH-001"].styleSheet()
    assert tab.methods_layout.indexOf(tab._method_cards["PH-001"]) == -1
    assert tab.rejected_layout.indexOf(tab._method_cards["PH-001"]) >= 0
    assert "Применимых решений нет." in tab.rating_summary.text()
    assert "Отклонённые решения (2)" in tab.rejected_toggle.text()
    # Возврат ручного статуса возвращает зелёное в основной рейтинг.
    tab._constraint_combos["PH-001"].setCurrentIndex(0)
    assert headers["PH-001"].text() == "Применимо"
    assert tab.methods_layout.indexOf(tab._method_cards["PH-001"]) >= 0


def test_ui_honest_state_when_all_solutions_rejected(qtbot: Any) -> None:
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
    base = make_result(task=TASK)
    red_method = base.methods[0].model_copy(
        update={
            "verdict": "not_applicable",
            "feasibility": _audit("PH-001", FeasibilityStatus.not_applicable),
        }
    )
    result = base.model_copy(
        update={
            "methods": [red_method],
            "selected_total": 1,
            "application_dropped": 0,
            "critique_dropped": 0,
        }
    )
    backend.emit_result(request_id, result)
    qtbot.waitUntil(
        lambda: tab._current_result is not None and not tab._running, timeout=5000
    )
    assert "применимых решений не найдено" in tab.stage_label.text().lower()
    assert "Применимых решений нет." in tab.rating_summary.text()
    assert "Все представленные варианты отклонены" in tab.answer_summary.text()
    assert "Нарушен запрет" in tab.answer_summary.text()
    assert "Первый шаг" not in tab.answer_summary.text()
    assert "Отклонённые решения: 1" in tab.rating_summary.text()
    assert tab.methods_layout.indexOf(tab._method_cards["PH-001"]) == -1
    assert tab.rejected_layout.indexOf(tab._method_cards["PH-001"]) >= 0
    assert not tab.rejected_toggle.isHidden()


def test_summary_resolves_only_local_references_and_preserves_no_audit() -> None:
    from triz_dss.application.local_ai import build_answer_summary, build_method_ratings

    method = _result_with_three_statuses().methods[1]
    method.feasibility.main_reason = "Проверьте REQ-001 и STEP-001."
    method.feasibility.clarifications = ["Доступ разрешён?", "Материал известен?"]
    rows = build_method_ratings([method], {}, {})
    summary = build_answer_summary({method.id: method}, rows, {})
    assert "Проверяемое обязательное условие" in summary
    assert "Проверяемый шаг применения" in summary
    assert "Доступ разрешён?" in summary and "Материал известен?" not in summary
    assert "REQ-" not in summary and "Первый шаг" not in summary
    method.feasibility = None
    rows = build_method_ratings([method], {}, {})
    assert "не завершена" in build_answer_summary({method.id: method}, rows, {})
