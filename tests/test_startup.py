"""Проверка настоящего запуска с отдельной временной базой."""

import os
import subprocess
import sys

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from triz_dss.infrastructure.matrix import lookup_matrix
from triz_dss.infrastructure.models import PrincipleReference, ProductionRule, SolutionTemplate


def test_full_startup_initializes_isolated_database(tmp_path):
    code = """
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from triz_dss.main import main
original_exec = QApplication.exec
def controlled_exec(self):
    QTimer.singleShot(100, QApplication.quit)
    return original_exec()
QApplication.exec = controlled_exec
raise SystemExit(main())
"""
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"
    if sys.platform == "win32":
        env["LOCALAPPDATA"] = str(tmp_path)
    else:
        env["XDG_DATA_HOME"] = str(tmp_path)
    result = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True,
                            text=True, timeout=30, check=False)
    assert result.returncode == 0, result.stderr
    database = tmp_path / "triz-dss" / "knowledge.sqlite3"
    assert database.is_file()
    engine = create_engine(f"sqlite:///{database.as_posix()}")
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(PrincipleReference)) == 40
        assert session.scalar(select(func.count()).select_from(ProductionRule)) == 219
        assert session.scalar(select(func.count()).select_from(SolutionTemplate)) == 219
        assert lookup_matrix(session, 39, 34) == (1, 10, 25, 32)
        assert lookup_matrix(session, 4, 16) == (1, 35, 40)
        assert lookup_matrix(session, 1, 4) == ()
        assert lookup_matrix(session, 26, 28) is None
