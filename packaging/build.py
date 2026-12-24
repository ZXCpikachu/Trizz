"""Assemble the two portable folders from pre-fetched runtimes and wheels."""

import shutil
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build/portable"
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".lock", "*.sqlite*", "*.db")
TOOLS = ("api_runner", "catalog", "context", "context_budget", "gui_worker",
         "pipeline", "search", "strategy")


def assemble(platform: str) -> None:
    windows = platform == "win"
    name = "TRIZ-DSS-" + ("Windows" if windows else "Linux") + "-x64"
    out = ROOT / "dist" / name
    out.mkdir(parents=True, exist_ok=False)
    runtime = out / ".local-ai/rag/venv"
    launcher = "TRIZ-DSS.exe" if windows else "TRIZ-DSS"
    shutil.copy2(BUILD / launcher, out)
    shutil.copy2(ROOT / "packaging/run.py", out)
    shutil.copytree(ROOT / "src/triz_dss", out / "src/triz_dss", ignore=IGNORE)
    shutil.copytree(ROOT / "tools/data", out / "tools/data", ignore=IGNORE)
    for tool in TOOLS:
        shutil.copy2(ROOT / f"tools/triz_{tool}.py", out / "tools")
    deps = out / ".deps"
    shutil.copytree(BUILD / f"site-{platform}", deps,
                    ignore=shutil.ignore_patterns("bin", "*.pyc", "__pycache__", ".lock"))
    if windows:
        scripts = runtime / "Scripts"
        with ZipFile(BUILD / "python-win.zip") as archive:
            archive.extractall(scripts)
        (scripts / "python312._pth").write_text(
            "python312.zip\n.\n../../../../.deps\n", encoding="ascii"
        )
    else:
        python = next((BUILD / "python").glob("cpython-3.12.*-linux-x86_64-gnu"))
        shutil.copytree(python, runtime, symlinks=True, ignore=IGNORE)
        cursor = BUILD / "cursor-files/usr"
        shutil.copy2(cursor / "lib/x86_64-linux-gnu/libxcb-cursor.so.0",
                     deps / "PySide6/Qt/lib")
        shutil.copy2(cursor / "share/doc/libxcb-cursor0/copyright", deps / "LICENSE-xcb-cursor")
    (out / "README.txt").write_text(
        f"Распакуйте архив целиком. Запуск — {launcher}.\n"
        "Для переноса копируйте всю папку, включая .deps и .local-ai.\n"
        "Python и Qt включены. Для автономного расчёта выберите «Без ИИ».\n"
        "Для облачного ИИ нужен ключ. Локальная модель Qwen и llama.cpp не включены.\n"
        "Пользовательская база и настройки хранятся в профиле пользователя.\n",
        encoding="utf-8-sig",
    )


if __name__ == "__main__":
    for target in sys.argv[1:] or ["linux", "win"]:
        if target not in {"linux", "win"}:
            raise SystemExit("Expected linux or win")
        assemble(target)
