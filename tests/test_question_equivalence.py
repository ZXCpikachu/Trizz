"""Консервативная эквивалентность русских вопросов без LLM."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _path in (ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from triz_dss.application.local_ai import question_key
from triz_dss.application.question_equivalence import questions_equivalent


def test_question_equivalence_merges_example_paraphrase() -> None:
    assert questions_equivalent(
        "Есть ли доступ к наружной поверхности трубы?",
        "Доступна ли наружная поверхность трубы?",
    )
    assert question_key("Есть ли доступ к наружной поверхности трубы?") == question_key(
        "Доступна ли наружная поверхность трубы?"
    )


def test_question_equivalence_normalizes_case_yo_punctuation_intro_and_order() -> None:
    assert question_key("Есть ли ёмкость для воды?") == question_key(
        "Ёмкость для воды есть?"
    )
    assert question_key("Скажите, пожалуйста: доступ к трубе есть?") == question_key(
        "Есть ли доступ к трубе?"
    )
    assert question_key("Труба стальная?!") == question_key("  труба   стальная ? ")
    assert question_key("Имеется ли доступ к наружной поверхности?") == question_key(
        "Доступ к наружной поверхности есть?"
    )
    assert question_key("Является ли труба стальной?") == question_key(
        "Труба стальная?"
    )
    assert question_key("Имеет ли труба доступ к наружной поверхности?") == question_key(
        "Есть ли доступ к наружной поверхности трубы?"
    )
    assert question_key("Как вы думаете, труба стальная?") == question_key(
        "Труба стальная?"
    )


def test_question_equivalence_keeps_different_conditions_distinct() -> None:
    pairs = [
        (
            "Есть ли доступ к наружной поверхности трубы?",
            "Есть ли доступ к внутренней поверхности трубы?",
        ),
        (
            "Есть ли доступ к наружной поверхности трубы?",
            "Есть ли доступ к наружной поверхности насоса?",
        ),
        ("Есть ли 1 датчик?", "Есть ли 2 датчика?"),
        ("Есть ли доступ к поверхности?", "Есть ли разрешение на нагрев?"),
        ("Можно ли вводить трассер?", "Можно ли выводить трассер?"),
        ("Можно ли вводить трассер?", "Можно ли не вводить трассер?"),
        ("Есть ли доступ?", "Нет ли доступа?"),
        ("Труба стальная?", "Труба не стальная?"),
    ]
    for left, right in pairs:
        assert not questions_equivalent(left, right), (left, right)
        assert question_key(left) != question_key(right), (left, right)
    assert question_key("   ?! ") == ""


def test_external_instrument_installation_in_current_task() -> None:
    task = "Как определить направление потока воды внутри трубы, не вскрывая её?"
    original = "Можно ли поставить внешние датчики?"
    key = question_key(original, task=task)
    for question in (
        "Допустим ли монтаж наружных датчиков?",
        "Можно ли закрепить сенсоры снаружи трубы?",
        "Разрешается ли установить датчики на внешнюю поверхность трубы?",
        "Допускается ли установка датчиков на трубе?",
        "Можно ли разместить датчики на поверхности трубы?",
    ):
        assert question_key(question, task=task) == key, question
    for question in (
        "Можно ли поставить внешние датчики на насос?",
        "Можно ли установить датчики на внутренней поверхности трубы?",
        "Есть ли доступ к наружной поверхности трубы?",
        "Есть ли внешние датчики?",
        "Можно ли установить два наружных датчика?",
        "Можно ли установить наружные датчики с нагревом?",
        "Можно ли установить ультразвуковые датчики на трубе?",
        "Есть ли техническая возможность установить внешние датчики?",
    ):
        assert question_key(question, task=task) != key, question
    other = "Как сравнить давление в трубе и на насосе?"
    assert question_key(original, task=other) != question_key(
        "Можно ли поставить внешние датчики на трубу?", task=other
    )
