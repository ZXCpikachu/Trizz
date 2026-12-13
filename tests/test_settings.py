import math

import pytest
from sqlalchemy.orm import Session

from triz_dss.engine.matching import DEFAULT_FUZZY_THRESHOLD
from triz_dss.engine.ranking import DEFAULT_WEIGHTS
from triz_dss.engine.selection import DEFAULT_THRESHOLD
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.models import ApplicationSetting
from triz_dss.infrastructure.settings import (
    FUZZY_KEY,
    THRESHOLD_KEY,
    WEIGHTS_KEY,
    load_fuzzy_threshold,
    load_threshold,
    load_weights,
    save_fuzzy_threshold,
    save_threshold,
    save_weights,
    validate_fuzzy_threshold,
    validate_threshold,
    validate_weights,
)


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), -1, 101, True, "5"])
def test_invalid_weights_are_rejected(invalid):
    weights = dict(DEFAULT_WEIGHTS)
    weights["goal"] = invalid
    with pytest.raises((ValueError, TypeError)):
        validate_weights(weights)


def test_storage_is_validated_and_preserves_previous_values(tmp_path):
    engine = create_database_engine(tmp_path / "settings.sqlite")
    migrate(engine)
    with Session(engine) as session:
        assert load_weights(session) == DEFAULT_WEIGHTS
        weights = dict(DEFAULT_WEIGHTS)
        weights["goal"] = 42.0
        save_weights(session, weights)
        session.commit()
        with pytest.raises(ValueError):
            save_weights(session, dict.fromkeys(DEFAULT_WEIGHTS, 0.0))
        assert load_weights(session)["goal"] == 42.0
        item = session.get(ApplicationSetting, WEIGHTS_KEY)
        assert item is not None
        assert math.isfinite(item.value["goal"])


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), -0.1, 1.1, True, "0.5"])
def test_invalid_threshold_rejected(invalid):
    with pytest.raises((ValueError, TypeError)):
        validate_threshold(invalid)


def test_threshold_storage_is_validated(tmp_path):
    engine = create_database_engine(tmp_path / "threshold.sqlite")
    migrate(engine)
    with Session(engine) as session:
        assert load_threshold(session) == DEFAULT_THRESHOLD
        save_threshold(session, 0.7)
        session.commit()
        assert load_threshold(session) == pytest.approx(0.7)
        with pytest.raises(ValueError):
            save_threshold(session, 1.2)
        assert load_threshold(session) == pytest.approx(0.7)
        assert session.get(ApplicationSetting, THRESHOLD_KEY) is not None


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), 0.4, 1.1, True, "0.8"])
def test_invalid_fuzzy_threshold_rejected(invalid):
    with pytest.raises((ValueError, TypeError)):
        validate_fuzzy_threshold(invalid)


def test_fuzzy_threshold_storage_is_validated(tmp_path):
    engine = create_database_engine(tmp_path / "fuzzy.sqlite")
    migrate(engine)
    with Session(engine) as session:
        assert load_fuzzy_threshold(session) == DEFAULT_FUZZY_THRESHOLD
        save_fuzzy_threshold(session, 0.9)
        session.commit()
        assert load_fuzzy_threshold(session) == pytest.approx(0.9)
        with pytest.raises(ValueError):
            save_fuzzy_threshold(session, 1.2)
        assert load_fuzzy_threshold(session) == pytest.approx(0.9)
        assert session.get(ApplicationSetting, FUZZY_KEY) is not None


def test_gui_fuzzy_threshold_survives_reopening(qtbot, tmp_path):
    from triz_dss.main import MainWindow

    engine = create_database_engine(tmp_path / "fuzzy-gui.sqlite")
    migrate(engine)
    first = MainWindow(engine)
    qtbot.addWidget(first)
    first.fuzzy_threshold_field.setValue(0.9)
    first.save_fuzzy_threshold()
    assert first.weights_status.text() == "Порог сопоставления сохранён"
    second = MainWindow(engine)
    qtbot.addWidget(second)
    assert second.fuzzy_threshold_field.value() == pytest.approx(0.9)
    engine.dispose()


def test_gui_threshold_survives_reopening(qtbot, tmp_path):
    from triz_dss.main import MainWindow

    engine = create_database_engine(tmp_path / "threshold-gui.sqlite")
    migrate(engine)
    first = MainWindow(engine)
    qtbot.addWidget(first)
    first.threshold_field.setValue(0.8)
    first.save_threshold()
    assert first.weights_status.text() == "Порог сохранён"
    second = MainWindow(engine)
    qtbot.addWidget(second)
    assert second.threshold_field.value() == pytest.approx(0.8)
    engine.dispose()


def test_gui_weights_survive_reopening(qtbot, tmp_path):
    from triz_dss.main import MainWindow

    engine = create_database_engine(tmp_path / "settings-gui.sqlite")
    migrate(engine)
    first = MainWindow(engine)
    qtbot.addWidget(first)
    first.weight_fields["goal"].setValue(43)
    first.save_weights()
    assert first.weights_status.text() == "Веса сохранены"
    second = MainWindow(engine)
    qtbot.addWidget(second)
    assert second.weight_fields["goal"].value() == 43
    for field in second.weight_fields.values():
        field.setValue(0)
    second.save_weights()
    assert "Не удалось сохранить" in second.weights_status.text()
    third = MainWindow(engine)
    qtbot.addWidget(third)
    assert third.weight_fields["goal"].value() == 43


def test_corrupt_saved_weights_fall_back_without_overwrite(qtbot, tmp_path):
    from triz_dss.main import MainWindow

    engine = create_database_engine(tmp_path / "corrupt.sqlite")
    migrate(engine)
    with Session(engine) as session:
        session.add(ApplicationSetting(key=WEIGHTS_KEY, value={"goal": "bad"}))
        session.commit()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    assert window.weight_fields["goal"].value() == DEFAULT_WEIGHTS["goal"]
    assert "Не удалось загрузить" in window.weights_status.text()
    with Session(engine) as session:
        assert session.get(ApplicationSetting, WEIGHTS_KEY).value == {"goal": "bad"}
