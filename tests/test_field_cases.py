"""Сквозные проверки адаптированных производственных задач на временной базе."""

import pytest
from sqlalchemy.orm import Session

from triz_dss.infrastructure.database import create_database_engine
from triz_dss.infrastructure.models import SolutionTemplate
from triz_dss.main import MainWindow, initialize_knowledge


@pytest.fixture(scope="module")
def field_engine(tmp_path_factory):
    engine = create_database_engine(tmp_path_factory.mktemp("field") / "field.sqlite")
    initialize_knowledge(engine)
    yield engine
    engine.dispose()


CASES = (
    "На складе не хватает места для паллет. Нужно увеличить вместимость склада без расширения площади.",
    "На заводе нужно снизить расход сжатого воздуха. Подозреваем утечки в пневмосети.",
    "Снизить расход тепла на нагрев приточного воздуха за счёт тепла вытяжного воздуха без смешения потоков.",
    "На заводе нужно снизить расход газа в котельной. Можно использовать тепло дымовых газов для подогрева воды.",
    "Нужно уменьшить утечки воды в водопроводной сети. Можно измерять расход воды по участкам.",
    "Нужно снизить расход тепла на отопление здания. Вытяжного воздуха для рекуперации нет.",
    "Склад переполнен. Нужно увеличить вместимость склада. Нельзя увеличивать высоту хранения.",
)


def run(qtbot, window, action):
    action()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=15000)


@pytest.mark.parametrize("index,rule", [
    (1, "AIR_LEAK"), (3, "BOILER_HEAT"), (4, "WATER_LEAK"), (6, "PALLET_DENSITY"),
])
def test_field_conditions(qtbot, field_engine, index, rule):
    w = MainWindow(field_engine)
    qtbot.addWidget(w)
    w.input.setPlainText(CASES[index])
    run(qtbot, w, w.run_analysis)
    key = "custom_rule_" + rule
    assert list(w.custom_answers) == [key]
    for answer in (0, 2, 1, 2):
        w.custom_answers[key].setCurrentIndex(answer)
        run(qtbot, w, w.run_solutions)
        expected = {"hypothesis_" + rule} if answer == 1 else set()
        assert set(w.solution_choices) == expected
        assert all(r.conditional for r in w.last_result.recommendations)


@pytest.mark.parametrize("index,number", [(0, "081"), (2, "106")])
def test_field_variant_requires_extra_confirmation(qtbot, field_engine, index, number):
    w = MainWindow(field_engine)
    qtbot.addWidget(w)
    w.input.setPlainText(CASES[index])
    run(qtbot, w, w.run_analysis)
    first = "workbook_G-" + number
    key = "custom_rule_WB_R-" + number
    base = "WB_S-" + number
    assert w.current_question == first
    assert "custom_rule_WAREHOUSE_SLOT" not in w.custom_answers
    assert "workbook_G-020" not in w.custom_answers
    w.custom_answers[first].setCurrentIndex(1)
    run(qtbot, w, w.next_button.click)
    assert key in w.custom_answers
    w.custom_answers[key].setCurrentIndex(1)
    run(qtbot, w, w.run_solutions)
    assert set(w.solution_choices) == {base}
    for answer in (2, 1, 0):
        w.custom_answers[key + "_ALT"].setCurrentIndex(answer)
        run(qtbot, w, w.run_solutions)
        assert set(w.solution_choices) == ({base, base + "_ALT"} if answer == 1 else {base})
    w.custom_answers[first].setCurrentIndex(2)
    run(qtbot, w, w.run_solutions)
    assert not w.solution_choices


def test_no_exhaust(qtbot, field_engine):
    w = MainWindow(field_engine)
    qtbot.addWidget(w)
    w.input.setPlainText(CASES[5])
    w.overrides["domain"].setText("энергетика")
    run(qtbot, w, w.run_analysis)
    assert "workbook_G-106" not in w.custom_answers


def test_upgrade_variant_rules(tmp_path):
    engine = create_database_engine(tmp_path / "old.sqlite")
    initialize_knowledge(engine)
    with Session(engine) as db:
        for number in ("081", "106"):
            variant = db.get(SolutionTemplate, "WB_S-" + number + "_ALT")
            assert variant
            variant.rule_id = "WB_R-" + number
        db.commit()
    initialize_knowledge(engine)
    with Session(engine) as db:
        for number in ("081", "106"):
            variant = db.get(SolutionTemplate, "WB_S-" + number + "_ALT")
            assert variant and variant.rule_id == "WB_R-" + number + "_ALT"
    engine.dispose()


@pytest.mark.parametrize("text,excluded", [
    ("Нужно снизить расход воды на заводе. Утечек в водопроводе нет.", "custom_rule_WATER_LEAK"),
    ("Увеличить вместимость склада. Паллет нет, склад для мелких товаров.", "custom_rule_PALLET_DENSITY"),
    ("Потери сжатого воздуха отсутствуют. Не нужно снижать расход сжатого воздуха.", "custom_rule_AIR_LEAK"),
    ("Нужно повысить производительность склада с паллетами.", "workbook_G-081"),
])
def test_unrelated_questions(qtbot, field_engine, text, excluded):
    w = MainWindow(field_engine)
    qtbot.addWidget(w)
    w.input.setPlainText(text)
    run(qtbot, w, w.run_analysis)
    assert excluded not in w.custom_answers
