"""Iniciar com o Windows: um valor em HKCU\\...\\Run, sem precisar de administrador.

A fonte da verdade é o registro (nada disso vai para o config.json). O Gerenciador de
Tarefas desativa um item de inicialização gravando um valor em `StartupApproved\\Run`
(primeiro byte ímpar = desativado) sem apagar o valor do `Run`; por isso as duas chaves
são lidas.

O módulo do registro é injetável (`registry`) para os testes usarem um registro falso.
"""

from __future__ import annotations

import logging
import re
import sys
from pathlib import Path
from types import ModuleType

log = logging.getLogger(__name__)

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APPROVED_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
VALUE_NAME = "WhisperLocal"


def _default_registry() -> ModuleType:
    import winreg
    return winreg


class Autostart:
    def __init__(self, root: Path, python: Path | None = None,
                 registry: ModuleType | None = None) -> None:
        self._root = Path(root)
        self._python = python or Path(sys.executable).with_name("pythonw.exe")
        self._reg = registry or _default_registry()

    def command(self) -> str:
        """Linha gravada no registro: pythonw (sem console) + run.py + --autostart."""
        return f'"{self._python}" "{self._root / "run.py"}" --autostart'

    # leitura ------------------------------------------------------------------
    def _read(self, key_path: str, name: str):
        reg = self._reg
        try:
            with reg.OpenKey(reg.HKEY_CURRENT_USER, key_path, 0, reg.KEY_READ) as key:
                return reg.QueryValueEx(key, name)[0]
        except OSError:  # chave ou valor não existe
            return None

    def registered_command(self) -> str | None:
        value = self._read(RUN_KEY, VALUE_NAME)
        return value if isinstance(value, str) else None

    def is_enabled(self) -> bool:
        """Está registrado e o Windows não o desativou (Gerenciador de Tarefas)."""
        if self.registered_command() is None:
            return False
        approved = self._read(APPROVED_KEY, VALUE_NAME)
        if isinstance(approved, (bytes, bytearray)) and approved and approved[0] & 1:
            return False
        return True

    # escrita ------------------------------------------------------------------
    def _write_run(self) -> None:
        reg = self._reg
        with reg.CreateKey(reg.HKEY_CURRENT_USER, RUN_KEY) as key:
            reg.SetValueEx(key, VALUE_NAME, 0, reg.REG_SZ, self.command())

    def _delete(self, key_path: str) -> None:
        reg = self._reg
        try:
            with reg.OpenKey(reg.HKEY_CURRENT_USER, key_path, 0, reg.KEY_SET_VALUE) as key:
                reg.DeleteValue(key, VALUE_NAME)
        except OSError:
            pass  # já não existia

    def enable(self) -> None:
        self._write_run()
        self._delete(APPROVED_KEY)  # reativa um item desativado por fora

    def disable(self) -> None:
        self._delete(RUN_KEY)
        self._delete(APPROVED_KEY)

    def set_enabled(self, value: bool) -> None:
        self.enable() if value else self.disable()

    def repair(self) -> bool:
        """Se a pasta do app foi movida, aponta o registro para o local atual.

        Não mexe quando o run.py registrado ainda existe (pode ser outra instalação).
        """
        registered = self.registered_command()
        if registered is None:
            return False
        paths = re.findall(r'"([^"]*)"', registered)
        if len(paths) >= 2 and Path(paths[1]).exists():
            return False
        self._write_run()
        log.info("Iniciar com o Windows: caminho atualizado para %s", self._root)
        return True
