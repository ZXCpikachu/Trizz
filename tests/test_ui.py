from sqlalchemy.orm import Session

from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.seed import (
    seed_parameters,
    seed_principles,
    seed_verified_matrix_cells,
)
from triz_dss.main import MainWindow


def test_analysis_window(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера без увеличения энергопотребления")
    window.run_analysis()
    assert "сервер" in window.output.toPlainText()
    assert "потенциальное техническое" in window.output.toPlainText()


def test_conditional_recommendation_requires_answer(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера без увеличения энергопотребления")
    window.run_solutions()
    assert "Недостаточно" in window.output.toPlainText()
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    assert "Кеширование" in window.output.toPlainText()
    assert "условно применимо" in window.output.toPlainText()


def test_selected_matrix_cell_used(qtbot, tmp_path):
    engine = create_database_engine(tmp_path / "kb.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_parameters(session)
        seed_verified_matrix_cells(session)
        session.commit()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера")
    window.improving.setCurrentIndex(1)
    window.worsening.setCurrentIndex(3)
    window.run_solutions()
    assert "Использована выбранная ячейка" in window.output.toPlainText()


def test_new_task_clears_previous_answers(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.improving.setCurrentIndex(1)
    window.worsening.setCurrentIndex(3)
    window.run_solutions()
    window.reset_task()
    assert not window.input.toPlainText()
    assert not window.output.toPlainText()
    assert window.answers["repeated_operations"].currentData() is None
    assert window.improving.currentData() is None
    assert window.worsening.currentData() is None
