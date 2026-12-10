import pytest

from triz_dss.engine.facts import apply_overrides


def test_user_overrides_are_isolated_and_take_priority():
    original = {"object": "сервер", "domain": "информационные технологии"}
    updated = apply_overrides(original, {"object": " насос ", "domain": " "})
    assert updated["object"] == "насос"
    assert updated["domain"] == original["domain"]
    assert original["object"] == "сервер"


def test_unknown_override_rejected():
    with pytest.raises(ValueError):
        apply_overrides({}, {"unknown": "значение"})
