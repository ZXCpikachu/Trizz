#!/usr/bin/env python3
"""Предпросмотр и транзакционный импорт пакета знаний TRIZ DSS."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from sqlalchemy.orm import Session

from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.knowledge_import import (
    apply_package,
    preview_package,
)
from triz_dss.infrastructure.knowledge_pack import load_package


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Выборочный импорт пакета знаний TRIZ DSS")
    parser.add_argument("--package", required=True, help="Путь к JSON-пакету")
    parser.add_argument("--db", required=True, help="Путь к SQLite базе знаний")
    parser.add_argument("--apply", action="store_true", help="Применить импорт (по умолчанию только предпросмотр)")
    parser.add_argument("--backup-dir", default=None)
    args = parser.parse_args(argv)
    package = load_package(Path(args.package))
    engine = create_database_engine(Path(args.db))
    if args.apply:
        migrate(engine)
    with Session(engine) as session:
        plan = preview_package(package, session)
        if args.apply:
            summary = apply_package(
                package,
                session,
                origin="imported",
                backup_db_path=Path(args.db),
                backup_dir=Path(args.backup_dir) if args.backup_dir else None,
                preview=plan,
            )
            session.commit()
            print(json.dumps({"applied": True, "summary": summary}, ensure_ascii=False, indent=2))
        else:
            print(json.dumps({"applied": False, **plan.to_dict()}, ensure_ascii=False, indent=2))
    engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
