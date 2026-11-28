"""Leva chamadas de outras threads para a thread do Tk (o Tk não é thread-safe)."""

from __future__ import annotations

import logging
import queue
import tkinter as tk
from typing import Callable

log = logging.getLogger(__name__)


class UiDispatcher:
    def __init__(self, root: tk.Misc, interval_ms: int = 30) -> None:
        self._root = root
        self._interval = interval_ms
        self._queue: queue.Queue[Callable[[], None]] = queue.Queue()
        self._root.after(self._interval, self._drain)

    def call_soon(self, fn: Callable[[], None]) -> None:
        """Agenda fn na thread da interface. Pode ser chamado de qualquer thread."""
        self._queue.put(fn)

    def _drain(self) -> None:
        while True:
            try:
                fn = self._queue.get_nowait()
            except queue.Empty:
                break
            try:
                fn()
            except Exception:
                log.exception("Erro ao executar chamada na interface")
        self._root.after(self._interval, self._drain)
