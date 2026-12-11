"""Автономное чтение лексики из пользовательской книги."""

import json
from functools import lru_cache
from importlib.resources import files
from typing import Any, cast


@lru_cache(maxsize=1)
def load_workbook_lexicon() -> list[dict[str, Any]]:
    resource = files("triz_dss.infrastructure").joinpath("data", "workbook_lexicon.json")
    return cast(list[dict[str, Any]], json.loads(resource.read_text(encoding="utf-8")))
