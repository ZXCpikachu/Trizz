"""Фоновое чтение XLSX, подтверждение в GUI и запись одной транзакцией."""

from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import QMessageBox, QPushButton, QWidget
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from triz_dss.infrastructure.xlsx_dictionary import (
    DictionaryPlan,
    apply_dictionary,
    preview_dictionary,
)


class DictionaryJob(QThread):
    def __init__(self, path: Path, engine: Engine, owner: QWidget) -> None:
        super().__init__(owner)
        self.path = path
        self.engine = engine
        self.plan: DictionaryPlan | None = None
        self.error = ""

    def run(self) -> None:
        try:
            with Session(self.engine) as db:
                self.plan = preview_dictionary(self.path, db)
        except Exception as exc:  # noqa: BLE001 - malformed workbooks can raise parser-specific errors
            self.error = str(exc) or "Не удалось прочитать книгу."


class DictionaryButton(QPushButton):
    imported = Signal()

    def __init__(self, engine: Engine | None) -> None:
        super().__init__("Импорт знаний из Excel")
        self.engine = engine
        self.setEnabled(engine is not None)
        self.clicked.connect(self.choose)

    def choose(self) -> None:
        from PySide6.QtWidgets import QFileDialog

        name, _ = QFileDialog.getOpenFileName(self, "Выберите книгу знаний", "", "Excel (*.xlsx)")
        if name and self.engine is not None:
            self.setEnabled(False)
            self.setText("Проверяем книгу…")
            self.job = DictionaryJob(Path(name), self.engine, self)
            self.job.finished.connect(self.confirm)
            self.job.start()

    def confirm(self) -> None:
        self.job.deleteLater()
        self.setEnabled(True)
        self.setText("Импорт знаний из Excel")
        plan = self.job.plan
        if plan is None:
            QMessageBox.warning(self, "Ошибка чтения", self.job.error)
            return
        if not (plan.aliases or plan.keywords or plan.pairs or plan.domains or plan.enrich):
            QMessageBox.information(self, "Нет новых терминов", plan.summary())
            return
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Добавить знания в базу?")
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText(plan.summary())
        dialog.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        dialog.setDefaultButton(QMessageBox.StandardButton.No)
        if dialog.exec() != QMessageBox.StandardButton.Yes:
            return
        from sqlalchemy.exc import SQLAlchemyError

        try:
            with Session(self.engine) as db, db.begin():
                apply_dictionary(plan, db)
        except (SQLAlchemyError, KeyError):
            QMessageBox.warning(self, "Импорт отменён", "Проверьте базу и повторите загрузку.")
            return
        self.imported.emit()
        QMessageBox.information(self, "База знаний обновлена", "Запустите анализ задачи заново.")
