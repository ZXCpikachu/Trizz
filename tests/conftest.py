"""Общая изоляция тестов от пользовательского файла сохранённых ключей."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _isolate_credentials(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from triz_dss.infrastructure import credentials

    monkeypatch.setattr(
        credentials,
        "credentials_path",
        lambda: tmp_path / "credentials.json",
    )
