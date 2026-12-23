#!/usr/bin/env python3
"""CLI аудита базы знаний TRIZ DSS: состав, дубликаты, функции, пакеты, eval."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from triz_dss.infrastructure.knowledge_audit import audit_knowledge, render_audit_markdown


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Аудит базы знаний TRIZ DSS")
    parser.add_argument("--db", default=None, help="Путь к пользовательской SQLite для проверки актуального снимка")
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args(argv)
    audit = audit_knowledge(Path(args.db) if args.db else None)
    if args.markdown:
        print(render_audit_markdown(audit), end="")
    else:
        print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
