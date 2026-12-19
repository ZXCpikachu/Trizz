"""Выполнять шаги расчёта в пуле, продолжая сценарий в потоке окна."""

from collections.abc import Callable, Generator
from typing import Any

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

Steps = Generator[Callable[[], Any], Any, None]


class _Signals(QObject):
    finished = Signal(object, object)


class _Job(QRunnable):
    def __init__(self, work: Callable[[], Any]) -> None:
        super().__init__()
        self.work = work
        self.signals = _Signals()

    def run(self) -> None:
        try:
            value = self.work()
        except Exception as exc:  # noqa: BLE001 — граница Qt, исключение передаётся в окно
            self.signals.finished.emit(None, exc)
        else:
            self.signals.finished.emit(value, None)


class Background(QObject):
    """Одновременно выполняется один шаг. В очереди остаётся только последний запрос."""

    failed = Signal(str)

    def __init__(self, parent: QObject) -> None:
        super().__init__(parent)
        self._steps: Steps | None = None
        self._running = False
        self._pending: Steps | None = None

    @property
    def busy(self) -> bool:
        return self._steps is not None or self._pending is not None

    def cancel(self) -> None:
        self._steps = self._pending = None

    def start(self, steps: Steps) -> None:
        self.cancel()
        if self._running:
            self._pending = steps
        else:
            self._advance(steps)

    @Slot(object, object)
    def _finished(self, value: Any, error: Exception | None) -> None:
        self._running = False
        steps, self._steps = self._steps, None
        if self._pending is not None:
            pending, self._pending = self._pending, None
            self._advance(pending)
        elif steps is not None:
            self._advance(steps, value, error)

    def _advance(self, steps: Steps, value: Any = None, error: Exception | None = None) -> None:
        # Во время обновления виджетов их сигналы могут сбрасывать старую выдачу.
        try:
            work = steps.throw(error) if error is not None else steps.send(value)
        except StopIteration:
            return
        except Exception as exc:  # noqa: BLE001 — граница Qt, исключение передаётся в окно
            self.failed.emit(str(exc))
            return
        self._steps = steps
        self._running = True
        job = _Job(work)
        job.signals.finished.connect(self._finished)
        QThreadPool.globalInstance().start(job)
