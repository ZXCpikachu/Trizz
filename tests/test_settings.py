import math

import pytest
from sqlalchemy.orm import Session

from triz_dss.engine.ranking import DEFAULT_WEIGHTS
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.models import ApplicationSetting
from triz_dss.infrastructure.settings import (
    WEIGHTS_KEY,
    load_weights,
    save_weights,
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
