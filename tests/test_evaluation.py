from decimal import Decimal

import pytest
from PySide6.QtWidgets import QInputDialog
from sqlalchemy.orm import Session

from triz_dss.domain.models import Rule
from triz_dss.engine.assessment import QUESTIONS
from triz_dss.engine.constraints import textual_requirements
from triz_dss.engine.measurements import task_requirements
from triz_dss.engine.ranking import DEFAULT_WEIGHTS
from triz_dss.engine.text import analyze
from triz_dss.engine.workflow import Template, reweight, solve
from triz_dss.evaluation_dialog import EvaluationDialog
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.expert_knowledge import load_expert_knowledge, seed_expert_knowledge
from triz_dss.infrastructure.seed import seed_principles
from triz_dss.main import MainWindow
from triz_dss.template_dialog import TemplateDialog

SERVER = {"domain": "информационные технологии", "object": "сервер",
          "goal": "повысить производительность", "repeated_operations": True}


def test_details_clear_removes_text_fields(qtbot):
    dialog = EvaluationDialog(None, "Проверка", {}, details={"steps": "Измерить",
                                                            "rationale": "Причина"})
    qtbot.addWidget(dialog)
    dialog.clear()
    assert not any(field.text() for field in dialog.texts.values())


def test_eight_scores_are_local_and_reweightable():
    result = solve(
        {**SERVER, "variable_load": True},
        requirements=textual_requirements(("без увеличения шума",)),
        solution_facts={"cache": {"constraint_text_1": True}},
        answers={"cache": {"feasibility": 1, "resources": .6, "complexity": .5, "risks": .4}},
        effects={"cache": (90, 70, 75)},
    )
    by_id = {r.template.id: r for r in result.recommendations}
    item = by_id["cache"]
    assert item.rating.completeness == item.rating.coverage == 1
    assert item.rating.score == pytest.approx(90)
    assert item.rating.normalized["effectiveness"] == .75
    assert item.rating.normalized["resources"] == .4
    assert by_id["distribute"].rating.completeness == .25
    assert by_id["distribute"].rating.coverage == .40
    custom = reweight(result, {k: float(k == "risks") for k in DEFAULT_WEIGHTS})
    assert custom.recommendations[0].rating.score == pytest.approx(60)
    assert custom.recommendations[1].rating.score is None
    assert custom.recommendations[1].rating.completeness == .25


@pytest.mark.parametrize(("actual", "expected"), [(10, 0), (15, .5), (23, 1)])
def test_measured_effect_has_priority(actual, expected):
    result = solve(SERVER, effects={"cache": (10, 20, actual)},
                   answers={"cache": {"effectiveness": .9}})
    assert result.recommendations[0].rating.normalized["effectiveness"] == expected


def test_bad_inputs_and_unscored_options():
    for invalid in (-.1, 1.01, float("nan"), True):
        with pytest.raises(ValueError):
            solve(SERVER, answers={"cache": {"risks": invalid}})
    with pytest.raises(ValueError):
        solve(SERVER, effects={"cache": (10, 10, 20)})
    with pytest.raises(ValueError):
        solve({}, weights=dict.fromkeys(DEFAULT_WEIGHTS, 0.0))
    with pytest.raises(ValueError):
        solve(SERVER, answers={"cache": {"principle": 1}})


def test_trace_only_contains_producers_and_used_facts():
    rules = (
        Rule("A", {"fact": "confirmed", "operator": "equals", "value": True}, {"ready": True}),
        Rule("B", {"fact": "ready", "operator": "equals", "value": True}, {"match": True}),
        Rule("C", {"fact": "unused", "operator": "exists"}, {"ignored": True}),
    )
    template = Template("demo", "Пример", 1, "B", "Разделить", "Шум")
    result = solve({"confirmed": True, "unused": "секрет"}, rules=rules, templates=(template,))
    trace = result.recommendations[0].explanation
    assert "A (confirmed = да) → B (ready = да)" in trace
    assert "секрет" not in trace


def test_hard_soft_and_numeric_requirements():
    session = analyze("Улучшить охлаждение. Уровень шума не более 35 дБ. Желательно без замены корпуса.")
    reqs = task_requirements(session, "Желательно температура не выше 70 °C")
    assert len(reqs) == 3
    assert [r.mandatory for r in reqs] == [False, True, False]
    local = {"noise_db": Decimal(35), "temperature_c": Decimal(68), "constraint_text_1": False}
    good = solve(SERVER, requirements=reqs, solution_facts={"cache": local})
    assert good.recommendations[0].rating.normalized["constraints"] == .5
    local["noise_db"] = Decimal("35.1")
    bad = solve(SERVER, requirements=reqs, solution_facts={"cache": local})
    assert not bad.recommendations
    assert "35 дБ" in bad.exclusions["cache"]


def test_expert_persistence_and_session_priority(qtbot, tmp_path, monkeypatch):
    engine = create_database_engine(tmp_path / "test.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_principles(db)
        seed_expert_knowledge(db)
        db.commit()
    editor = TemplateDialog(engine)
    qtbot.addWidget(editor)
    editor.selector.setCurrentIndex(editor.selector.findData("cache"))

    def edit(dialog):
        dialog.fields["complexity"].setValue(80)
        dialog.texts["steps"].setText("Проверить срок хранения")
        return 1

    monkeypatch.setattr(EvaluationDialog, "exec", edit)
    editor.edit_evaluation()
    with Session(engine) as db:
        rules, templates = load_expert_knowledge(db)
    item = solve(SERVER, rules=rules, templates=templates).recommendations[0]
    assert item.template.details["steps"] == "Проверить срок хранения"
    assert item.rating.normalized["complexity"] == pytest.approx(.2)
    item = solve(SERVER, rules=rules, templates=templates,
                 answers={"cache": {"complexity": .4}}).recommendations[0]
    assert item.rating.normalized["complexity"] == pytest.approx(.6)
    engine.dispose()


def test_dialog_filters_then_restores_and_resets(qtbot, monkeypatch):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Повысить производительность сервера без роста затрат")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    monkeypatch.setattr(QInputDialog, "getItem", lambda *args: (args[3][0], True))
    choices = iter([2, 1])

    def edit(dialog):
        for key in QUESTIONS:
            dialog.choices[key].setCurrentIndex(dialog.choices[key].findData("manual"))
            dialog.fields[key].setValue(50)
        dialog.checks["constraint_text_1"].setCurrentIndex(next(choices))
        dialog.use_effect.setChecked(True)
        for field, value in zip(dialog.measures, ("90", "70", "75"), strict=True):
            field.setText(value)
        dialog.accept()
        return 1

    monkeypatch.setattr(EvaluationDialog, "exec", edit)
    window.evaluate_button.click()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Исключено: Кеширование" in window.output.toPlainText()
    window.evaluate_button.click()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "8 из 8" in window.output.toPlainText()
    assert window.last_result.recommendations[0].rating.normalized["effectiveness"] == .75
    window.answers["variable_load"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.effects["cache"] == (90, 70, 75)
    window.reset_task()
    assert not (window.effects or window.scores or window.confirmations)


def test_draft_scores_are_fallbacks_for_unchanged_templates(tmp_path):
    from triz_dss.infrastructure.models import SolutionTemplate

    engine = create_database_engine(tmp_path / "draft.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_principles(db)
        seed_expert_knowledge(db)
        rules, templates = load_expert_knowledge(db)
        drafts = {t.id: t.draft for t in templates if t.draft}
        assert len(drafts) == len(templates) == 421
        assert sum(bool(d["scores"]) for d in drafts.values()) == 414
        assert sum(len(d["scores"]) for d in drafts.values()) == 970
        for draft in drafts.values():
            assert draft["status"] == "draft"
            assert "effectiveness" in draft["unknown"]
            assert all(type(v) in (float, int) and v in (0, .25, .5, .75, 1)
                       for v in draft["scores"].values())
            assert all(text.strip() for text in (*draft["reasons"].values(),
                                                  *draft["unknown"].values()))
            assert draft["scores"].keys() == draft["reasons"].keys()
            assert draft["scores"].keys().isdisjoint(draft["unknown"])
            assert draft["scores"].keys() | draft["unknown"].keys() == QUESTIONS.keys() - {"goal"}
        facts = {"domain": "информационные технологии", "workbook_G-001": True,
                 "custom_rule_WB_R-001": True}
        result = solve(facts, rules=rules, templates=templates)
        base = "WB_S-001"
        by_id = {r.template.id: r for r in result.recommendations}
        assert by_id[base].rating.normalized["complexity"] == 0.25
        assert by_id[base].rating.normalized["effectiveness"] is None
        assert by_id[base].rating.score < by_id[base + "_ALT"].rating.score
        db.get(SolutionTemplate, base).evaluation = {"scores": {"complexity": 0.25}}
        db.get(SolutionTemplate, base + "_ALT").risks = "Изменены условия эксплуатации"
        rules, templates = load_expert_knowledge(db)
        result = solve(facts, rules=rules, templates=templates, answers={base: {"feasibility": 1}})
        by_id = {r.template.id: r for r in result.recommendations}
        assert by_id[base].rating.normalized["complexity"] == 0.75
        assert by_id[base].rating.normalized["feasibility"] == 1
        assert not by_id[base + "_ALT"].template.draft


def test_server_risk_questions_and_priority(qtbot, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QLabel

    from triz_dss.infrastructure.domain_repository import seed_domains

    engine = create_database_engine(tmp_path / "server.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_principles(db)
        seed_domains(db)
        seed_expert_knowledge(db)
        db.commit()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    window.input.setPlainText("Повысить производительность сервера без увеличения энергопотребления")
    for key in ("repeated_operations", "independent_operations", "precomputation_possible"):
        window.answers[key].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    result = window.last_result
    assert [r.template.id for r in result.recommendations] == ["cache", "precompute", "parallel"]
    assert len({r.rating.score for r in result.recommendations}) == 1
    assert reweight(result, DEFAULT_WEIGHTS).recommendations[-1].template.id == "parallel"
    assert window.output.toPlainText().count("Возможный конфликт с условием") == 1
    assert "Какой ущерб вызовет выдача" in window.output.toPlainText()

    def confirm(dialog):
        assert any("конкуренция за общий ввод-вывод" in label.text()
                   for label in dialog.findChildren(QLabel))
        dialog.checks["constraint_text_1"].setCurrentIndex(1)
        dialog.choices["risks"].setCurrentText("Возможен необратимый ущерб")
        return 1

    monkeypatch.setattr(EvaluationDialog, "exec", confirm)
    window.evaluate_solution("parallel")
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    first = window.last_result.recommendations[0]
    assert first.template.id == "parallel"
    assert first.rating.normalized["risks"] == 0
    assert first.rating.normalized["constraints"] == 1
    assert not first.conflicts
    assert "Возможный конфликт с условием" not in window.output.toPlainText()
    assert "конкуренция за общий ввод-вывод" not in window.output.toPlainText()
    window.confirmations["parallel"]["constraint_text_1"] = False
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "parallel" in window.last_result.exclusions


def test_word_answers_are_local_explained_and_overridden_by_measurements():
    from triz_dss.engine.assessment import ANSWER_OPTIONS

    assert ANSWER_OPTIONS.keys() == QUESTIONS.keys()
    for key, options in ANSWER_OPTIONS.items():
        assert set(options.values()) == {0, .25, .5, .75, 1}
        for answer, score in options.items():
            item = solve(SERVER, answers={"cache": {key: answer}}).recommendations[0]
            assert answer in item.sources[key]
            expected = 1 - score if key in {"resources", "risks", "complexity"} else score
            assert item.rating.normalized[key] == expected
    with pytest.raises(ValueError, match="Неизвестный ответ"):
        solve(SERVER, answers={"cache": {"goal": "Хватит небольшого резерва"}})
    item = solve(SERVER, answers={"cache": {"effectiveness": "Улучшения не ожидаю"}},
                 effects={"cache": (100, 50, 75)}).recommendations[0]
    assert item.rating.normalized["effectiveness"] == .5
    assert "Улучшения не ожидаю" not in item.sources["effectiveness"]


def test_answer_without_numbers_recalculates_and_can_be_cleared(qtbot, monkeypatch):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Повысить производительность сервера")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.answers["independent_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    before = window.last_result
    answer = "Возможна длительная остановка работы"

    def respond(dialog):
        assert not dialog.answers()
        assert all(field.isHidden() for field in dialog.fields.values())
        dialog.choices["risks"].setCurrentText(answer)
        dialog.choices["resources"].setCurrentText("Хватит небольшого резерва")
        return 1

    monkeypatch.setattr(EvaluationDialog, "exec", respond)
    window.evaluate_solution("cache")
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    other, cache = window.last_result.recommendations
    assert other.template.id == "parallel" and other.rating.normalized["risks"] is None
    assert cache.template.id == "cache" and cache.rating.normalized["risks"] == .25
    assert cache.rating.normalized["resources"] == .75
    assert cache.rating.score < other.rating.score
    window.details_button.click()
    assert answer in window.output.toPlainText()

    def clear(dialog):
        assert dialog.choices["risks"].currentText() == answer
        dialog.clear()
        assert not dialog.answers()
        return 1

    monkeypatch.setattr(EvaluationDialog, "exec", clear)
    window.evaluate_solution("cache")
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.last_result.recommendations == before.recommendations
