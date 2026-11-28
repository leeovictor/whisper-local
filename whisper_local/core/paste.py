"""Insere texto no app que tem o foco (área de transferência + Ctrl+V)."""

from __future__ import annotations

import logging
import threading
import time

import keyboard
import pyperclip

log = logging.getLogger(__name__)

MODIFIERS = ("ctrl", "alt", "shift", "left windows", "right windows")


def _set_clipboard(text: str, attempts: int = 10) -> bool:
    """Copia e confirma (a área de transferência pode estar ocupada por outro app)."""
    for _ in range(attempts):
        try:
            pyperclip.copy(text)
            if pyperclip.paste() == text:
                return True
        except Exception:
            pass
        time.sleep(0.05)
    return False


def paste_text(text: str, restore_delay: float) -> bool:
    try:
        previous = pyperclip.paste()
    except Exception:
        previous = None
    if not _set_clipboard(text):
        log.error("Não consegui escrever na área de transferência.")
        return False

    # espera o usuário soltar as teclas do atalho (senão vira Ctrl+Alt+V etc.)
    deadline = time.time() + 2
    while time.time() < deadline and any(keyboard.is_pressed(m) for m in MODIFIERS):
        time.sleep(0.02)
    keyboard.send("ctrl+v")

    # Muitos apps (navegadores, Electron, Word) leem a área de transferência de forma
    # assíncrona; com textos longos isso demora. Restaurar cedo demais fazia o app colar
    # o conteúdo antigo. Por isso esperamos mais e só restauramos se ninguém mexeu nela.
    if previous is not None and previous != text:
        def restore() -> None:
            time.sleep(restore_delay + len(text) / 2000)
            try:
                if pyperclip.paste() == text:
                    pyperclip.copy(previous)
            except Exception:
                pass

        threading.Thread(target=restore, daemon=True, name="clipboard-restore").start()
    return True
