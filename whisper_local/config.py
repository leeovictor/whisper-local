"""Configurações do usuário (config.json) e opções de execução (linha de comando)."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, fields
from pathlib import Path

log = logging.getLogger(__name__)


@dataclass
class Settings:
    """O que fica salvo em config.json."""

    hotkey: str = "ctrl+alt+space"
    cancel_hotkey: str = "esc"
    model: str = ""  # vazio = recomendado (turbo com GPU, small sem GPU)
    use_gpu: bool = True
    language: str = "pt"  # vazio = detectar o idioma
    restore_clipboard_delay: float = 1.5  # segundos até devolver o conteúdo anterior
    position: list[int] | None = None  # posição da bolinha na tela
    microphone: str = ""  # vazio = padrão do Windows
    show_bubble: bool = True  # False = só o ícone da bandeja


@dataclass(frozen=True)
class RuntimeOptions:
    """Opções da linha de comando que não são salvas."""

    force_cpu: bool = False
    fp16: bool = False
    trailing_space: bool = True
    autostart: bool = False  # aberto pelo login do Windows: não rouba o foco


class ConfigStore:
    """Lê e grava Settings em um arquivo JSON."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def exists(self) -> bool:
        return self.path.exists()

    def load(self) -> Settings:
        settings = Settings()
        if not self.path.exists():
            return settings
        try:
            data = json.loads(self.path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            log.warning("config.json inválido, usando padrões: %s", exc)
            return settings
        known = {f.name: f for f in fields(Settings)}
        for key, value in data.items():
            if key not in known:
                continue  # chave antiga ou desconhecida: ignora
            default = getattr(settings, key)
            if default is not None and value is not None and not isinstance(value, type(default)):
                if isinstance(default, float) and isinstance(value, int):
                    value = float(value)
                else:
                    log.warning("config.json: valor inválido para %s: %r", key, value)
                    continue
            setattr(settings, key, value)
        return settings

    def save(self, settings: Settings) -> None:
        self.path.write_text(json.dumps(asdict(settings), indent=2, ensure_ascii=False),
                             encoding="utf-8")
