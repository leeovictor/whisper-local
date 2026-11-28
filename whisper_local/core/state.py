"""Estados do app e as mudanças de estado permitidas."""

from __future__ import annotations

from enum import Enum


class AppState(Enum):
    LOADING = "loading"          # carregando o modelo (ou detectando a GPU)
    DOWNLOADING = "downloading"  # baixando o modelo
    SETUP = "setup"              # 1ª execução: esperando o usuário escolher o modelo
    ERROR = "error"              # falha ao baixar/carregar; clicar tenta de novo
    IDLE = "idle"                # pronto para gravar
    RECORDING = "recording"
    TRANSCRIBING = "transcribing"


S = AppState
ALLOWED_TRANSITIONS: dict[AppState, set[AppState]] = {
    S.LOADING: {S.DOWNLOADING, S.LOADING, S.IDLE, S.SETUP, S.ERROR},
    S.DOWNLOADING: {S.LOADING, S.ERROR},
    S.SETUP: {S.LOADING},
    S.ERROR: {S.LOADING},
    S.IDLE: {S.RECORDING, S.LOADING},
    S.RECORDING: {S.TRANSCRIBING, S.IDLE},
    S.TRANSCRIBING: {S.IDLE},
}

# estados em que gravar/transcrever está em andamento (o cancelamento faz sentido)
ACTIVE_STATES = frozenset({S.RECORDING, S.TRANSCRIBING})


def can_transition(old: AppState, new: AppState) -> bool:
    return new in ALLOWED_TRANSITIONS[old]
