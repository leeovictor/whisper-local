"""Onde ficam os arquivos do app (uma única origem para todos os caminhos)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppPaths:
    """Pastas e arquivos do app, relativos à pasta raiz (a que contém o pacote)."""

    root: Path

    @classmethod
    def default(cls) -> "AppPaths":
        return cls(Path(__file__).resolve().parent.parent)

    @property
    def config(self) -> Path:
        return self.root / "config.json"

    @property
    def models(self) -> Path:
        return self.root / "models"

    @property
    def logs(self) -> Path:
        return self.root / "logs"

    @property
    def icon(self) -> Path:
        return self.root / "icon.ico"
