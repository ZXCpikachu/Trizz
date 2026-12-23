"""Уточнения: канонические параметры, лимиты циклов и менеджер контекста."""

from __future__ import annotations

import pytest

from triz_dss.application.clarification import (
    FIRST_ROUND_LIMIT,
    MAX_CLARIFICATION_ROUNDS,
    SECOND_ROUND_LIMIT,
    ClarificationState,
    is_design_detail,
    parameter_key,
    question_priority,
)
from triz_dss.application.context_manager import (
    BudgetConfig,
    ContextBudgetError,
    ContextManager,
    ContextOperation,
    compact_knowledge_card,
    compact_task_state,
)
from triz_dss.application.local_ai import MAX_AI_ROUNDS
from triz_dss.engine.task_model import build_task_model
from triz_dss.engine.text import analyze
from triz_dss.infrastructure import knowledge_catalog


def test_parameter_keys_deduplicate_paraphrases_but_not_different_objects() -> None:
    assert parameter_key("Из какого материала изготовлена труба?") == "pipe_material"
    assert parameter_key("Труба металлическая или пластиковая?") == "pipe_material"
    assert parameter_key("Какой материал трубопровода?") == "pipe_material"
    assert parameter_key("Материал изоляции известен?") == "material:изоляции"
    assert parameter_key("Есть ли доступ к наружной поверхности трубы?") == "external_access"
    assert parameter_key("Доступна ли наружная поверхность трубы?") == "external_access"
    assert parameter_key("Есть ли доступ к наружной поверхности насоса?") == "external_access:насос"
    assert parameter_key("Есть ли доступ к внутренней поверхности трубы?") == "internal_access"
    assert parameter_key("Допустимо ли локальное тепловое воздействие?") == "heat_allowed"
    assert is_design_detail("Каков диаметр трубы?")
    assert is_design_detail("Какова толщина стенки трубы?")
    assert is_design_detail("Какая марка стали?")
    assert not is_design_detail("Есть ли доступ к наружной поверхности трубы?")
    assert question_priority("Каков диаметр трубы?") == 2
    assert question_priority("Есть ли доступ к наружной поверхности трубы?") <= 1


def test_clarification_state_limits_rounds_and_never_reasks_unknown_or_skipped() -> None:
    assert MAX_AI_ROUNDS == MAX_CLARIFICATION_ROUNDS == 2
    assert FIRST_ROUND_LIMIT == 5 and SECOND_ROUND_LIMIT == 2
    state = ClarificationState(task_key="pipe")
    questions = [
        "Каков диаметр трубы?",
        "Есть ли доступ к наружной поверхности трубы?",
        "Из какого материала изготовлена труба?",
        "Допустимо ли локальное тепловое воздействие?",
        "Есть ли доступ к внутренней поверхности трубы?",
        "Какая марка стали?",
        "Есть ли доступ к наружной поверхности насоса?",
    ]
    first = state.filter_questions(questions, round_no=1)
    assert len(first) == 5
    assert "Каков диаметр трубы?" not in first
    assert "Какая марка стали?" not in first
    # Внешний доступ к трубе и насосу — разные параметры.
    assert "Есть ли доступ к наружной поверхности трубы?" in first
    assert "Есть ли доступ к наружной поверхности насоса?" in first
    for question in first:
        state.mark_asked(question, 1)
    state.apply_answer("Есть ли доступ к наружной поверхности трубы?", "Да")
    state.apply_answer("Из какого материала изготовлена труба?", "Труба стальная")
    state.apply_answer("Допустимо ли локальное тепловое воздействие?", "Неизвестно")
    state.apply_answer("Есть ли доступ к внутренней поверхности трубы?", "")
    assert state.known_facts()["external_access"] is True
    assert state.known_facts()["pipe_material"] == "стальная"
    assert "heat_allowed" not in state.known_facts()
    assert state.should_skip("Допустима ли возможность нагрева?")
    assert state.should_skip("Доступна ли наружная поверхность трубы?")
    assert state.should_skip("Есть ли доступ к внутренним частям трубы?")

    state.round_no = 1
    second = state.filter_questions([
        "Есть ли доступ к наружной поверхности насоса?",
        "Какая температура воды?",
        "Есть ли доступ к внутренней поверхности насоса?",
        "Каков расход?",
    ], round_no=2)
    assert len(second) == 2
    state.round_no = 2
    assert state.round_limit(3) == 0
    assert state.filter_questions(questions, round_no=3) == []

    # Программно извлечённые факты также не задаются повторно.
    state2 = ClarificationState()
    state2.record_extracted({"pipe_material": "стальная", "external_access": False})
    assert state2.should_skip("Из какого материала изготовлена труба?")
    assert state2.should_skip("Есть ли доступ к наружной поверхности?")


def test_context_manager_compacts_state_and_trims_knowledge_before_critical_data() -> None:
    manager = ContextManager(BudgetConfig(context_size=2048, rag_tokens=220, response_tokens=200))
    cards = [compact_knowledge_card(card) for card in knowledge_catalog.build_static_cards()[:80]]
    state = {
        "goal": "определить направление потока",
        "object": "труба",
        "constraints": ["без вскрытия трубы", "без остановки перекачки"],
        "unknowns": ["материал трубы"],
        "answers": {"external_access": "Да"},
        "history": ["q1", "a1", "q2", "a2"],
    }
    package = manager.build(
        ContextOperation.METHOD_MATCHING,
        system="Ты — инженерный помощник. Не выдумывай факты.",
        state=state,
        instructions="Выбери до трёх кандидатов.",
        knowledge=cards,
    )
    assert package.diagnostics.dropped_cards > 0
    assert package.diagnostics.included_cards < len(cards)
    assert package.diagnostics.fits
    assert package.diagnostics.estimated_input_tokens <= manager.budget.available_input() + 1
    assert package.state["constraints"] == ["без вскрытия трубы", "без остановки перекачки"]
    assert package.state["goal"] == "определить направление потока"
    assert package.knowledge and all("id" in item for item in package.knowledge)
    assert "Актуальное состояние задачи" in package.compact_text
    assert "history" not in package.state  # история не передаётся
    assert "q1" not in package.compact_text and "a1" not in package.compact_text

    tiny = ContextManager(BudgetConfig(context_size=64, response_tokens=20))
    with pytest.raises(ContextBudgetError):
        tiny.build(
            ContextOperation.CLARIFICATION,
            system="Системная инструкция должна быть длинной. " * 6,
            state={"goal": "цель", "constraints": ["критическое ограничение"]},
        )


def test_context_manager_bounds_long_history_for_10_20_50_edits() -> None:
    manager = ContextManager()
    task = "Необходимо определить направление течения воды в трубе без её вскрытия."
    model = build_task_model(task, analyze(task))
    sizes = []
    for count in (10, 20, 50):
        answers = [(f"Вопрос {index}", f"Ответ {index}") for index in range(count)]
        edits = {f"поле_{index}": "изменённое значение" for index in range(count)}
        text, diagnostics = manager.build_task_text(
            original_task=task,
            task_card={"goal": model.goal, "object": model.object, "constraints": list(model.constraints)},
            answers=answers,
            edits=edits,
            clarification_round=2,
            max_chars=1200,
        )
        assert "Актуальное состояние задачи" in text
        assert "полная история не передаётся" in text
        assert diagnostics.trimmed is True
        assert "вскрытия" in text
        assert text.count("Вопрос ") <= 8  # последние ответы, а не вся история
        sizes.append(len(text))
    # Размер не растёт пропорционально 10/20/50 изменениям.
    assert max(sizes) - min(sizes) < 800


def test_compact_state_excludes_internal_and_old_values() -> None:
    state = compact_task_state(
        task_text="Очень длинный исходный текст задачи. " * 50,
        task_card={"goal": "цель", "object": "труба", "constraints": ["без вскрытия"]},
        answers=[(f"q{i}", f"a{i}") for i in range(20)],
        edits={"goal": "новая цель"},
        clarification_round=2,
        max_task_chars=200,
    )
    assert len(state["task_text"]) <= 200
    assert state["goal"] == "цель"
    assert state["object"] == "труба"
    assert state["constraints"] == ["без вскрытия"]
    assert state["user_edits"] == {"goal": "новая цель"}
    assert state["clarification_round"] == 2
    assert len(state["answers"]) == 8


def test_one_answer_updates_multiple_facts_and_conflicts_are_not_confirmed() -> None:
    from triz_dss.engine.task_model import extract_explicit_facts

    facts = extract_explicit_facts(
        "Труба стальная, заполнена водой, доступ к наружной поверхности есть."
    )
    assert facts["pipe_material"] == "стальная"
    assert facts["external_access"] is True
    assert facts["medium"] == "вода"

    state = ClarificationState()
    state.apply_answer(
        "Каков диаметр трубы?",
        "Труба стальная, заполнена водой, доступ к наружной поверхности есть.",
    )
    assert state.known_facts() == {
        "pipe_material": "стальная",
        "external_access": True,
        "medium": "вода",
    }
    # Противоречивое уточнение не превращается в подтверждённый факт.
    state.apply_answer("Из какого материала изготовлена труба?", "Труба пластиковая")
    assert "pipe_material" not in state.known_facts()
    summary = state.summary()
    assert summary["conflicts"]["pipe_material"] == ["стальная", "пластиковая"]
    assert summary["by_status"]["conflicting"] == 1
    assert state.should_skip("Какой материал трубопровода?")


def test_selection_cards_stay_within_rag_budget_and_preserve_order() -> None:
    from triz_dss.application.context_manager import (
        ContextManager,
        ContextOperation,
        select_compact_cards,
    )

    cards = knowledge_catalog.build_static_cards()
    by_id = {card["id"]: card for card in cards}
    ordered = [by_id[card_id] for card_id in ("PH-001", "PH-002", "PH-003", "M-009")]
    manager = ContextManager(BudgetConfig(context_size=4096, rag_tokens=1100, response_tokens=200))
    prompts, diagnostics = select_compact_cards(
        ordered,
        operation=ContextOperation.METHOD_MATCHING,
        manager=manager,
        card_limit=240,
    )
    assert 1 <= len(prompts) <= len(ordered)
    assert diagnostics.included_cards == len(prompts)
    assert diagnostics.rag_tokens <= manager.budget.rag_tokens
    assert diagnostics.dropped_cards == len(ordered) - len(prompts)
    assert prompts[0].startswith("### ID: PH-001")
    assert "Условия:" in prompts[0]
    # При урезанном бюджете часть карточек отбрасывается, но порядок сохраняется.
    tiny, tiny_diag = select_compact_cards(
        ordered,
        operation=ContextOperation.METHOD_MATCHING,
        manager=manager,
        rag_budget=180,
        card_limit=240,
    )
    assert len(tiny) <= 1
    assert tiny_diag.dropped_cards >= 3
    if tiny:
        assert tiny[0].startswith("### ID: PH-001")
