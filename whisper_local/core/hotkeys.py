"""Atalhos globais de teclado (biblioteca keyboard)."""

from __future__ import annotations

import logging
import threading
from typing import Callable

import keyboard as _keyboard

log = logging.getLogger(__name__)


def is_valid_hotkey(combo: str, kb=_keyboard) -> bool:
    if not combo.strip():
        return False
    try:
        kb.parse_hotkey(combo)
        return True
    except Exception:
        return False


class HotkeyManager:
    """Registra os atalhos de gravar/parar e de cancelar.

    Os callbacks são chamados na thread do hook de teclado; quem cria o gerenciador
    deve repassá-los para a thread da interface.

    O atalho de cancelar só fica ativo durante gravação/transcrição, para não roubar a
    tecla (ex.: Esc) dos outros programas.
    """

    def __init__(self, on_toggle: Callable[[], None], on_cancel: Callable[[], None],
                 kb=_keyboard) -> None:
        self._kb = kb
        self._on_toggle = on_toggle
        self._on_cancel = on_cancel
        self._combos = {"toggle": "", "cancel": ""}
        self._handles: dict[str, object] = {}
        self._wanted = {"toggle": False, "cancel": False}

    def configure(self, toggle: str, cancel: str) -> None:
        """Troca as combinações, mantendo o que estava ativo."""
        wanted = dict(self._wanted)
        self.update(toggle=False, cancel=False)
        self._combos = {"toggle": toggle, "cancel": cancel}
        self.update(**wanted)

    def update(self, toggle: bool, cancel: bool) -> None:
        """Liga/desliga cada atalho (idempotente)."""
        for name, want in (("toggle", toggle), ("cancel", cancel)):
            self._wanted[name] = want
            active = name in self._handles
            if want and not active:
                callback = self._on_toggle if name == "toggle" else self._on_cancel
                try:
                    self._handles[name] = self._kb.add_hotkey(
                        self._combos[name], callback, suppress=True)
                except Exception as exc:
                    log.error("Atalho inválido '%s': %s", self._combos[name], exc)
            elif not want and active:
                try:
                    self._kb.remove_hotkey(self._handles.pop(name))
                except (KeyError, ValueError):
                    pass

    def capture(self, callback: Callable[[str], None]) -> None:
        """Lê a próxima combinação pressionada (em outra thread) e chama callback(combo)."""
        def worker() -> None:
            callback(self._kb.read_hotkey(suppress=False))

        threading.Thread(target=worker, daemon=True, name="hotkey-capture").start()

    def shutdown(self) -> None:
        self._kb.unhook_all()
        self._handles.clear()
