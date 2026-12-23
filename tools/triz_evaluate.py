#!/usr/bin/env python3
"""Офлайн-оценка детерминированного ядра на независимом контрольном наборе."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from triz_dss.application.evaluation import evaluate_tasks
from triz_dss.infrastructure import (
    knowledge_audit,
    knowledge_catalog,
    knowledge_sources,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--knowledge-db", type=Path, default=None)
    parser.add_argument("--tasks", type=Path, default=None)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--json", type=Path, default=None)
    parser.add_argument("--no-rows", action="store_true")
    args = parser.parse_args(argv)
    tasks = knowledge_audit.load_independent_eval_tasks(args.tasks)
    cards = knowledge_catalog.build_cards(db_path=args.knowledge_db)
    # Проверка архива не требуется для оценки; сохраняем единый формат вывода.
    report: dict[str, Any] = {
        "eval_version": tasks.get("version", ""),
        "notice": tasks.get("notice", ""),
        "snapshot_source": "sqlite" if args.knowledge_db else "static",
        "source_archive_ok": knowledge_sources.verify_manifest()["ok"],
        **evaluate_tasks(tasks["tasks"], cards, limit=args.limit),
    }
    if args.no_rows:
        report = {key: value for key, value in report.items() if key != "rows"}
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json is not None:
        args.json.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
