#!/usr/bin/env bash
# Запуск TRIZ DSS на Linux из корня проекта.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ -x "$SCRIPT_DIR/.venv/bin/python" ]]; then
    PYTHON="$SCRIPT_DIR/.venv/bin/python"
elif [[ -x "$SCRIPT_DIR/.local-ai/rag/venv/bin/python" ]]; then
    PYTHON="$SCRIPT_DIR/.local-ai/rag/venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON="$(command -v python3)"
else
    echo "Ошибка: не найден Python 3. Установите python3 или создайте окружение в .venv." >&2
    exit 1
fi

if ! "$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)'; then
    echo "Ошибка: требуется Python 3.12 или новее, найден: $("$PYTHON" --version 2>&1)." >&2
    exit 1
fi

if ! "$PYTHON" -c 'import PySide6, sqlalchemy, alembic, pymorphy3, rapidfuzz, pydantic, openpyxl, defusedxml' 2>/dev/null; then
    echo "Ошибка: не найдены зависимости приложения для $PYTHON." >&2
    echo "Установите их: $PYTHON -m pip install -e \".[dev]\"" >&2
    exit 1
fi

export PYTHONPATH="$SCRIPT_DIR/src:$SCRIPT_DIR/.deps${PYTHONPATH:+:$PYTHONPATH}"

exec "$PYTHON" -m triz_dss.main "$@"
