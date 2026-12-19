from decimal import Decimal

import pytest
from PySide6.QtCore import Qt
from sqlalchemy.orm import Session

from triz_dss.answer_widget import Skip, TypedAnswer
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.domain_repository import seed_domains
from triz_dss.infrastructure.rule_editor import create_rule
from triz_dss.infrastructure.seed import seed_principles
from triz_dss.infrastructure.template_editor import create_template
from triz_dss.main import MainWindow


def test_typed_rules_and_shared_answers(qtbot, tmp_path):
    engine = create_database_engine(tmp_path / "typed.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_domains(db)
        seed_principles(db)
        for key, kind, expected in (("A", "text", "щель"), ("B", "number", "2,5"),
                                    ("C", "single", "пол"), ("D", "multiple", "пол"),
                                    ("E", "multiple", "окно"), ("F", "multiple", "дверь")):
            create_rule(db, key, "custom_condition", True, object_name="дом", question=kind,
                        kind=kind, options="пол; окно; дверь", expected=expected)
            create_template(db, key, "Решение " + key, 1, key, "Тест " + key, "Риск")
        db.commit()
    w = MainWindow(engine)
    qtbot.addWidget(w)
    w.input.setPlainText("Необходимо улучшить дом")
    w.overrides["domain"].setText("информационные технологии")
    w.overrides["object"].setText("дом")
    w.run_analysis()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    for key in "ABCD":
        assert w.current_question == "custom_rule_" + key
        answer = w.custom_answers[w.current_question]
        assert isinstance(answer, TypedAnswer)
        if key == "A":
            answer.entry.setText("есть щель")
        if key == "B":
            answer.entry.setText("nan")
            w.next_button.click()
            qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
            assert w.current_question == "custom_rule_B"
            answer.entry.setText("2,5")
        if key == "C":
            answer.mode.setCurrentIndex(2)
        if key == "D":
            for i in (0, 1):
                answer.items.item(i).setCheckState(Qt.CheckState.Checked)
        w.next_button.click()
        qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert w.current_question is None
    assert set(w.last_result.fired_rules) == set("ABCDE")
    w.details_button.click()
    assert "пол, окно" in w.output.toPlainText()
    w.back_button.click()
    w.custom_answers[w.current_question].mode.setCurrentIndex(1)
    w.next_button.click()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert set(w.last_result.fired_rules) == set("ABC")
    assert "Не применимо" in w.output.toPlainText()
    engine.dispose()


def test_limits_priority_and_unknown(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    w.input.setPlainText("Повысить производительность сервера. Бюджет ограничен. Есть срок и приоритеты.")
    w.run_analysis()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    w.custom_answers["session_priorities"].items.item(0).setCheckState(Qt.CheckState.Checked)
    w.custom_answers["limit_cost_rub"].entry.setText("50")
    w.custom_answers["limit_duration_s"].entry.setText("0")
    w.answers["repeated_operations"].setCurrentIndex(1)
    w.answers["independent_operations"].setCurrentIndex(3)
    w.run_solutions()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert w.answers["independent_operations"].currentData() is Skip.NA
    assert w._session_weights()["goal"] == 2 * w._weights()["goal"]
    assert {r.condition["fact"] for r in w.numeric_requirements} == {"cost_rub", "duration_s"}
    assert "cache" in w.solution_choices
    w.solution_measurements["cache"] = {"cost_rub": Decimal(51)}
    w.run_solutions()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert "cache" in w.last_result.exclusions
    w.input.setPlainText("Повысить производительность сервера. Бюджет не более 100 руб.")
    w.run_analysis()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert w._weights() == w._session_weights()
    assert "limit_cost_rub" not in w.custom_answers
    assert w.requirements[0].condition["value"] == 100


@pytest.mark.parametrize("kind,target", [("number", "nan"), ("single", "нет"), ("multiple", "")])
def test_invalid_condition(tmp_path, kind, target):
    engine = create_database_engine(tmp_path / "invalid.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_domains(db)
        with pytest.raises(ValueError):
            create_rule(db, "X", "custom_condition", True, question="Выбор", kind=kind,
                        options="a;b", expected=target)
    engine.dispose()


def test_missing_context_unlocks_and_closes_branch(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    w.input.setPlainText("Нужна помощь с задачей")
    w.run_analysis()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert w.current_question == "basic_domain"
    mode = w.custom_answers[w.current_question].mode
    mode.setCurrentIndex(mode.findText("информационные технологии"))
    w.next_button.click()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert w.current_question == "basic_object"
    w.custom_answers[w.current_question].entry.setText("Сервер")
    w.next_button.click()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert w.current_question == "basic_goal"
    w.custom_answers[w.current_question].entry.setText("Повысить производительность")
    w.next_button.click()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert w.current_question == "repeated_operations"
    w.answers[w.current_question].setCurrentIndex(1)
    w.run_solutions()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert "cache" in w.solution_choices
    w.back_button.click()
    w.back_button.click()
    w.custom_answers["basic_object"].entry.setText("Стол")
    w.run_solutions()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert not w.solution_choices
    assert w.answers["repeated_operations"].currentData() is None


def test_basic_clarification_clears_solution_scores(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Нужна помощь с задачей")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.current_question == "basic_domain"
    window.scores["cache"] = {"goal": 1.0}
    window.effects["cache"] = (1, 2, 3)
    window.confirmations["cache"] = {"constraint_text_1": True}
    window.solution_measurements["cache"] = {"power_w": Decimal(1)}
    window.custom_answers["basic_domain"].mode.setCurrentIndex(2)
    assert not window.scores
    assert not window.effects
    assert not window.confirmations
    assert not window.solution_measurements


def test_only_enabled_conditions_are_asked(qtbot, tmp_path):
    engine = create_database_engine(tmp_path / "active.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_domains(db)
        seed_principles(db)
        create_rule(db, "LOAD", "variable_load", True)
        create_template(db, "LOAD", "Вариант", 1, "LOAD", "Проверка", "Риск")
        db.commit()
    w = MainWindow(engine)
    qtbot.addWidget(w)
    w.input.setPlainText("Повысить производительность сервера")
    w.run_analysis()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert w.current_question == "variable_load"
    w.answers["variable_load"].setCurrentIndex(1)
    w.next_button.click()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert w.current_question is None
    assert "LOAD" in w.solution_choices
    engine.dispose()


def test_standard_fact_on_non_server_rule(qtbot, tmp_path):
    engine = create_database_engine(tmp_path / "custom_fact.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_domains(db)
        seed_principles(db)
        create_rule(db, "OPS", "independent_operations", True, object_name="алгоритм")
        create_template(db, "OPS", "Вариант", 1, "OPS", "Проверка", "Риск")
        db.commit()
    w = MainWindow(engine)
    qtbot.addWidget(w)
    w.input.setPlainText("Ускорить алгоритм")
    w.overrides["domain"].setText("информационные технологии")
    w.overrides["object"].setText("алгоритм")
    w.run_analysis()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert w.current_question == "independent_operations"
    w.answers[w.current_question].setCurrentIndex(1)
    w.next_button.click()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert "OPS" in w.solution_choices
    engine.dispose()


@pytest.mark.parametrize("detail,expected", [
    ("Бюджет не ограничен.", set()),
    ("Срок службы оборудования 5 лет.", set()),
    ("Срок годности 10 дней. Бюджет ограничен.", {"limit_cost_rub"}),
    ("Бюджет неограничен. Срок службы 5 лет. Есть срок поставки.", {"limit_duration_s"}),
    ("Бюджет и сроки ограничены.", {"limit_cost_rub", "limit_duration_s"}),
])
def test_limit_question_context(qtbot, detail, expected):
    w = MainWindow()
    qtbot.addWidget(w)
    w.input.setPlainText("Повысить производительность сервера. " + detail)
    w.run_analysis()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert {key for key in w.custom_answers if key.startswith("limit_")} == expected


def test_skipped_context_is_not_answered(qtbot):
    w = MainWindow()
    qtbot.addWidget(w)
    w.input.setPlainText("Нужна помощь с задачей")
    w.run_analysis()
    qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    for key in ("basic_domain", "basic_object", "basic_goal"):
        assert w.current_question == key
        w.next_button.click()
        qtbot.waitUntil(lambda: not w.background.busy, timeout=10000)
    assert w.question_header.text() == "Опрос завершён. Без ответа: 3"
    assert w.unknown_context == ["Область", "Объект", "Цель"]
    assert not w.solution_choices
