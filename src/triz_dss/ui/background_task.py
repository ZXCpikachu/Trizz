"""Небольшая асинхронная задача Qt для неблокирующих проверок (оборудование и т. п.)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal


class _Signals(QObject):
    finished = Signal(object, object)


class _Runnable(QRunnable):
    def __init__(self, work: Callable[[], Any]) -> None:
        super().__init__()
        self.work = work
        self.signals = _Signals()

    def run(self) -> None:
        value: Any = None
        error: Exception | None = None
        try:
            value = self.work()
        except Exception as exc:  # noqa: BLE001 — граница потока, ошибка передаётся в GUI
            error = exc
        try:
            self.signals.finished.emit(value, error)
        except RuntimeError:
            # Окно/диалог закрыт и QObject-приёмник уже удалён: результат
            # фоновой проверки больше не нужен, а поток не должен падать.
            pass


class BackgroundTask(QObject):
    """Запустить функцию в QThreadPool и вернуть результат сигналом в GUI-поток."""

    succeeded = Signal(object)
    failed = Signal(str)
    finished = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._runnable: _Runnable | None = None
        self._generation = 0

    @property
    def busy(self) -> bool:
        return self._runnable is not None

    def start(self, work: Callable[[], Any]) -> None:
        self._generation += 1
        generation = self._generation
        runnable = _Runnable(work)
        self._runnable = runnable

        def done(value: Any, error: Exception | None) -> None:
            if generation != self._generation:
                return
            self._runnable = None
            if error is not None:
                self.failed.emit(str(error))
            else:
                self.succeeded.emit(value)
            self.finished.emit()

        runnable.signals.finished.connect(done)
        QThreadPool.globalInstance().start(runnable)

    def cancel(self) -> None:
        self._generation += 1
        self._runnable = None
