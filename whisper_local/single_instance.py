"""Uma instância só: a segunda cópia avisa a primeira e sai."""

from __future__ import annotations

import ctypes
import logging
import time
from ctypes import wintypes

log = logging.getLogger(__name__)

MUTEX_NAME = "Local\\WhisperLocal"
WINDOW_CLASS = "WhisperLocalTray"  # janela oculta da bandeja (ui/tray.py)
WM_APP = 0x8000
WM_SECOND_INSTANCE = WM_APP + 2  # "alguém tentou abrir de novo": mostra a bolinha
ERROR_ALREADY_EXISTS = 183
WAIT_SECONDS = 3.0  # a primeira cópia pode ainda estar abrindo

_mutex_handle = None  # precisa viver até o fim do processo


def _load():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
                                    wintypes.LPARAM]
    user32.PostMessageW.restype = wintypes.BOOL
    return kernel32, user32


def acquire() -> bool:
    """True se esta é a primeira instância. Senão avisa a que já está aberta e devolve False."""
    global _mutex_handle
    kernel32, user32 = _load()
    ctypes.set_last_error(0)
    handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if not handle:  # não deu para criar o mutex: melhor abrir do que travar o app
        log.warning("CreateMutexW falhou (erro %d); seguindo sem instância única",
                    ctypes.get_last_error())
        return True
    if ctypes.get_last_error() != ERROR_ALREADY_EXISTS:
        _mutex_handle = handle
        return True
    kernel32.CloseHandle(handle)
    deadline = time.monotonic() + WAIT_SECONDS
    while True:
        hwnd = user32.FindWindowW(WINDOW_CLASS, None)
        if hwnd:
            user32.PostMessageW(hwnd, WM_SECOND_INSTANCE, 0, 0)
            return False
        if time.monotonic() >= deadline:
            return False  # a outra cópia não respondeu; não abre uma segunda mesmo assim
        time.sleep(0.1)
