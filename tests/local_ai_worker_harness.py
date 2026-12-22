#!/usr/bin/env python3
"""Тестовый harness worker-процесса: реальный triz_gui_worker и фиктивный LLM.

Запускается как отдельный subprocess с открытым stdin-pipe. Подменяется только
LLM-runner (фиктивные JSON-ответы стадий); каталог, поиск, e5-small ONNX,
проверка ресурсов, протокол и очистка tmp остаются реальными. Сеть и ключи не
используются. ``TRIZ_HARNESS_DUMP_AFTER`` (секунды, необязательно) включает
faulthandler для диагностики зависаний.
"""

from __future__ import annotations

import faulthandler
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
for _path in (str(TESTS), str(ROOT / "tools"), str(ROOT / "src"), str(ROOT / ".deps")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import triz_gui_worker
from local_ai_helpers import FakeProcedureRunner


def _fake_default_runner(
    self: triz_gui_worker.WorkerSession, tmp_dir: Path
) -> FakeProcedureRunner:
    return FakeProcedureRunner()


def main() -> int:
    triz_gui_worker.WorkerSession._default_runner = (  # type: ignore[method-assign]
        _fake_default_runner
    )
    dump_after = float(os.environ.get("TRIZ_HARNESS_DUMP_AFTER", "0") or 0)
    if dump_after > 0:
        faulthandler.dump_traceback_later(dump_after, repeat=False)
    return triz_gui_worker.main()


if __name__ == "__main__":
    raise SystemExit(main())
