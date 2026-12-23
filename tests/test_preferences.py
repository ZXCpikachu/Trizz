"""Тесты локальных prefer-настроек (режим анализа и ручной CPU-режим)."""

from __future__ import annotations

import os
import stat
from pathlib import Path

from triz_dss.infrastructure.preferences import (
    Preferences,
    load_preferences,
    save_analysis_mode,
    save_local_cpu_mode,
    save_preferences,
)


def test_preferences_roundtrip_and_permissions(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "preferences.json"
    assert load_preferences(path) == Preferences()
    save_preferences(Preferences("ai", True), path)
    assert load_preferences(path) == Preferences("ai", True)
    if os.name != "nt":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    save_analysis_mode("no_ai", path)
    assert load_preferences(path) == Preferences("no_ai", True)
    save_local_cpu_mode(False, path)
    assert load_preferences(path) == Preferences("no_ai", False)


def test_preferences_tolerate_bad_files_and_values(tmp_path: Path) -> None:
    path = tmp_path / "preferences.json"
    path.write_text("not json", encoding="utf-8")
    assert load_preferences(path) == Preferences()
    path.write_text('{"analysis_mode": "unknown", "local_cpu_mode": 1}', encoding="utf-8")
    assert load_preferences(path) == Preferences(None, True)
    save_analysis_mode("broken", path)
    assert load_preferences(path).analysis_mode is None
