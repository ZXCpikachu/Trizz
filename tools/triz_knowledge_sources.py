#!/usr/bin/env python3
"""Проверка офлайн-архива внешних источников знаний TRIZ DSS."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from triz_dss.infrastructure.knowledge_sources import (
    load_manifest,
    verify_manifest,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Проверка архива внешних источников")
    parser.add_argument("--json", action="store_true", help="Полный JSON манифеста и проверки")
    args = parser.parse_args(argv)
    verification = verify_manifest()
    if args.json:
        print(
            json.dumps(
                {"verification": verification, "manifest": load_manifest()},
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        status = "OK" if verification["ok"] else "ОШИБКА"
        print(
            f"Архив источников: {status}; файлов проверено {verification['checked_files']}, "
            f"источников {verification['sources']}, дата сбора {verification['collected_at']}"
        )
        for mismatch in verification["mismatches"]:
            print(f"  - {mismatch.get('path')}: {mismatch.get('reason')}")
    return 0 if verification["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
