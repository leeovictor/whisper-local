"""O que a bandeja mostra em cada estado: dica, ícone e menu (lógica pura, sem Windows)."""

from __future__ import annotations

from dataclasses import dataclass

from whisper_local.core.state import ACTIVE_STATES, AppState

S = AppState

# ids dos itens do menu
TOGGLE, CANCEL, BUBBLE, SETTINGS, AUTOSTART, QUIT = (
    "toggle", "cancel", "bubble", "settings", "autostart", "quit")
SEPARATOR = "-"

_TOOLTIP = {
    S.LOADING: "Carregando modelo",
    S.SETUP: "Escolha um modelo",
    S.ERROR: "Erro ao carregar o modelo",
    S.IDLE: "Pronto",
    S.RECORDING: "Gravando",
    S.TRANSCRIBING: "Transcrevendo",
}

# estados em que Gravar / Parar faz algo (nos outros o modelo está ocupado)
_CAN_TOGGLE = {S.IDLE, S.RECORDING, S.SETUP, S.ERROR}


@dataclass(frozen=True)
class MenuItem:
    id: str
    label: str = ""
    enabled: bool = True
    checked: bool = False


def tray_tooltip(state: AppState, fraction: float = 0.0) -> str:
    if state == S.DOWNLOADING:
        text = f"Baixando modelo ({round(fraction * 100)}%)"
    else:
        text = _TOOLTIP[state]
    return f"Whisper Local: {text}"


def tray_icon_kind(state: AppState) -> str:
    """'normal', 'recording' ou 'transcribing'."""
    if state == S.RECORDING:
        return "recording"
    if state == S.TRANSCRIBING:
        return "transcribing"
    return "normal"


def tray_menu(state: AppState, settings_open: bool, bubble_visible: bool,
              autostart: bool) -> list[MenuItem]:
    return [
        MenuItem(TOGGLE, "Parar" if state == S.RECORDING else "Gravar",
                 enabled=state in _CAN_TOGGLE and not settings_open),
        MenuItem(CANCEL, "Cancelar", enabled=state in ACTIVE_STATES),
        MenuItem(SEPARATOR),
        MenuItem(BUBBLE, "Mostrar bolinha", checked=bubble_visible),
        MenuItem(SETTINGS, "Configurações…"),
        MenuItem(AUTOSTART, "Iniciar com o Windows", checked=autostart),
        MenuItem(SEPARATOR),
        MenuItem(QUIT, "Sair"),
    ]
