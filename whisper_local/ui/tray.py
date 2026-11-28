"""Ícone na área de notificação do Windows (ctypes, sem dependências).

Roda numa thread própria, com uma janela oculta e um loop de mensagens. O Tk nunca
chama a API do Windows da bandeja direto: ele guarda o que quer mostrar e posta uma
mensagem para esta thread aplicar. Os comandos do menu voltam por `on_command`, que é
chamado na thread da bandeja (quem usa deve despachar para a thread do Tk).
"""

from __future__ import annotations

import atexit
import ctypes
import io
import logging
import os
import struct
import threading
from ctypes import wintypes
from pathlib import Path
from typing import Callable

from whisper_local.single_instance import WINDOW_CLASS, WM_APP, WM_SECOND_INSTANCE
from whisper_local.ui.tray_art import tray_image
from whisper_local.ui.tray_model import QUIT, SEPARATOR, SETTINGS, MenuItem

log = logging.getLogger(__name__)

WM_NULL = 0x0000
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_TIMER = 0x0113
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
WM_TRAY = WM_APP + 1  # mensagem de retorno do ícone (mouse)
WM_UPDATE = WM_APP + 3  # o Tk deixou um novo ícone/dica
WM_BALLOON = WM_APP + 4  # o Tk pediu uma notificação

NIM_ADD, NIM_MODIFY, NIM_DELETE = 0, 1, 2
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO = 0x1, 0x2, 0x4, 0x10
NIIF_WARNING, NIIF_INFO = 0x2, 0x1
ICON_ID = 1
RETRY_TIMER = 1
RETRY_MS = 2000

MF_GRAYED, MF_CHECKED, MF_SEPARATOR = 0x1, 0x8, 0x800
TPM_RIGHTBUTTON, TPM_NONOTIFY, TPM_RETURNCMD = 0x2, 0x80, 0x100
SM_CXSMICON = 49
EVENT_SYSTEM_FOREGROUND = 3
WINEVENT_OUTOFCONTEXT = 0

# janelas da barra de tarefas: nunca são o destino de uma colagem
_SHELL_CLASSES = {"Shell_TrayWnd", "Shell_SecondaryTrayWnd", "NotifyIconOverflowWindow",
                  "TopLevelWindowForOverflowXamlIsland"}

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
                             wintypes.LPARAM)
WINEVENTPROC = ctypes.WINFUNCTYPE(None, wintypes.HANDLE, wintypes.DWORD, wintypes.HWND,
                                  wintypes.LONG, wintypes.LONG, wintypes.DWORD,
                                  wintypes.DWORD)


class _GUID(ctypes.Structure):
    _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uVersion", wintypes.UINT),
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", _GUID),
        ("hBalloonIcon", wintypes.HICON),
    ]


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
    ]


def _load_apis():
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    H, U, W, L = wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM

    def sig(fn, restype, *argtypes):
        fn.restype, fn.argtypes = restype, list(argtypes)

    sig(kernel32.GetModuleHandleW, wintypes.HMODULE, wintypes.LPCWSTR)
    sig(user32.RegisterClassW, wintypes.ATOM, ctypes.POINTER(WNDCLASSW))
    sig(user32.CreateWindowExW, H, wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR,
        wintypes.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, H,
        wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p)
    sig(user32.DefWindowProcW, LRESULT, H, U, W, L)
    sig(user32.DestroyWindow, wintypes.BOOL, H)
    sig(user32.PostMessageW, wintypes.BOOL, H, U, W, L)
    sig(user32.PostQuitMessage, None, ctypes.c_int)
    sig(user32.GetMessageW, wintypes.BOOL, ctypes.POINTER(wintypes.MSG), H, U, U)
    sig(user32.TranslateMessage, wintypes.BOOL, ctypes.POINTER(wintypes.MSG))
    sig(user32.DispatchMessageW, LRESULT, ctypes.POINTER(wintypes.MSG))
    sig(user32.RegisterWindowMessageW, wintypes.UINT, wintypes.LPCWSTR)
    sig(user32.SetTimer, ctypes.c_size_t, H, ctypes.c_size_t, U, ctypes.c_void_p)
    sig(user32.KillTimer, wintypes.BOOL, H, ctypes.c_size_t)
    sig(user32.CreatePopupMenu, wintypes.HMENU)
    sig(user32.AppendMenuW, wintypes.BOOL, wintypes.HMENU, U, ctypes.c_size_t,
        wintypes.LPCWSTR)
    sig(user32.TrackPopupMenu, wintypes.BOOL, wintypes.HMENU, U, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, H, ctypes.c_void_p)
    sig(user32.DestroyMenu, wintypes.BOOL, wintypes.HMENU)
    sig(user32.GetCursorPos, wintypes.BOOL, ctypes.POINTER(wintypes.POINT))
    sig(user32.SetForegroundWindow, wintypes.BOOL, H)
    sig(user32.GetForegroundWindow, H)
    sig(user32.IsWindow, wintypes.BOOL, H)
    sig(user32.GetWindowThreadProcessId, wintypes.DWORD, H, ctypes.POINTER(wintypes.DWORD))
    sig(user32.GetClassNameW, ctypes.c_int, H, wintypes.LPWSTR, ctypes.c_int)
    sig(user32.GetSystemMetrics, ctypes.c_int, ctypes.c_int)
    sig(user32.CreateIconFromResourceEx, wintypes.HICON, ctypes.c_void_p, wintypes.DWORD,
        wintypes.BOOL, wintypes.DWORD, ctypes.c_int, ctypes.c_int, wintypes.UINT)
    sig(user32.DestroyIcon, wintypes.BOOL, wintypes.HICON)
    sig(user32.SetWinEventHook, wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD,
        wintypes.HMODULE, WINEVENTPROC, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD)
    sig(user32.UnhookWinEvent, wintypes.BOOL, wintypes.HANDLE)
    sig(shell32.Shell_NotifyIconW, wintypes.BOOL, wintypes.DWORD,
        ctypes.POINTER(NOTIFYICONDATAW))
    return user32, shell32, kernel32


class TrayIcon:
    """O ícone da bandeja. `start()` abre a thread; `stop()` remove o ícone na hora."""

    def __init__(self, icon_path: Path, tooltip: str,
                 menu_provider: Callable[[], list[MenuItem]],
                 on_command: Callable[[str], None],
                 on_second_instance: Callable[[], None]) -> None:
        self._icon_path = icon_path
        self._menu_provider = menu_provider
        self._on_command = on_command
        self._on_second_instance = on_second_instance
        self._lock = threading.Lock()
        self._want = (tooltip, "normal")  # (dica, tipo de ícone) pedidos pelo Tk
        self._shown: tuple[str, str] | None = None  # o que está na bandeja agora
        self._balloons: list[tuple[str, str, bool]] = []
        self._thread: threading.Thread | None = None
        self._ready = threading.Event()
        self._hwnd = None
        self._added = False
        self._icons: dict[str, int] = {}  # tipo -> HICON
        self._icon_size = 16
        self._target = None  # última janela em primeiro plano que não é nossa
        self._taskbar_created = 0
        # referências que precisam viver tanto quanto a thread (o ctypes não as guarda)
        self._wndproc = WNDPROC(self._on_message)
        self._winevent_proc = WINEVENTPROC(self._on_foreground)
        self._api = None

    # uso pelo Tk --------------------------------------------------------------
    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True, name="tray")
        self._thread.start()
        self._ready.wait(5)
        atexit.register(self.stop)

    def update(self, tooltip: str, icon_kind: str) -> None:
        with self._lock:
            self._want = (tooltip, icon_kind)
        self._post(WM_UPDATE)

    def notify(self, title: str, message: str, warning: bool = True) -> None:
        """Balão do Windows ligado ao ícone da bandeja."""
        with self._lock:
            self._balloons.append((title, message, warning))
        self._post(WM_BALLOON)

    def stop(self) -> None:
        """Remove o ícone e encerra a thread (pode ser chamado mais de uma vez)."""
        thread, self._thread = self._thread, None
        if thread is None:
            return
        self._post(WM_CLOSE)
        thread.join(2)

    def _post(self, msg: int) -> None:
        if self._api and self._hwnd:
            self._api[0].PostMessageW(self._hwnd, msg, 0, 0)

    # thread da bandeja --------------------------------------------------------
    def _run(self) -> None:
        try:
            self._api = user32, shell32, kernel32 = _load_apis()
            hinst = kernel32.GetModuleHandleW(None)
            cls = WNDCLASSW()
            cls.lpfnWndProc = self._wndproc
            cls.hInstance = hinst
            cls.lpszClassName = WINDOW_CLASS
            user32.RegisterClassW(ctypes.byref(cls))
            self._hwnd = user32.CreateWindowExW(
                0, WINDOW_CLASS, "Whisper Local", 0, 0, 0, 0, 0, None, None, hinst, None)
            if not self._hwnd:
                log.error("Não foi possível criar a janela da bandeja (erro %d)",
                          ctypes.get_last_error())
                return
            self._taskbar_created = user32.RegisterWindowMessageW("TaskbarCreated")
            self._icon_size = user32.GetSystemMetrics(SM_CXSMICON) or 16
            self._remember_foreground(user32.GetForegroundWindow())
            hook = user32.SetWinEventHook(EVENT_SYSTEM_FOREGROUND, EVENT_SYSTEM_FOREGROUND,
                                          None, self._winevent_proc, 0, 0,
                                          WINEVENT_OUTOFCONTEXT)
            self._add_icon()
        except Exception:
            log.exception("Erro ao iniciar a bandeja")
            return
        finally:
            self._ready.set()
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        if hook:
            user32.UnhookWinEvent(hook)
        for hicon in self._icons.values():
            user32.DestroyIcon(hicon)
        self._icons.clear()

    def _on_message(self, hwnd, msg, wparam, lparam) -> int:
        user32 = self._api[0]
        try:
            if msg == WM_TRAY:
                mouse = lparam & 0xFFFF
                if mouse == WM_LBUTTONDBLCLK:
                    user32.SetForegroundWindow(hwnd)  # deixa a janela de configurações focar
                    self._on_command(SETTINGS)
                elif mouse == WM_RBUTTONUP:
                    self._show_menu(hwnd)
                return 0
            if msg == WM_UPDATE:
                self._apply_update()
                return 0
            if msg == WM_BALLOON:
                self._show_balloons()
                return 0
            if msg == WM_SECOND_INSTANCE:
                self._on_second_instance()
                return 0
            if msg == WM_TIMER and wparam == RETRY_TIMER:
                self._add_icon()
                return 0
            if msg == self._taskbar_created:  # o Explorer reiniciou: o ícone sumiu
                self._added = False
                self._shown = None
                self._add_icon()
                return 0
            if msg == WM_CLOSE:
                self._delete_icon()
                user32.DestroyWindow(hwnd)
                return 0
            if msg == WM_DESTROY:
                user32.PostQuitMessage(0)
                return 0
        except Exception:
            log.exception("Erro na bandeja")
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    # ícone --------------------------------------------------------------------
    def _hicon(self, kind: str) -> int:
        if kind not in self._icons:
            self._icons[kind] = self._make_hicon(kind)
        return self._icons[kind]

    def _make_hicon(self, kind: str) -> int:
        n = self._icon_size
        image = tray_image(kind, n, self._icon_path)
        buf = io.BytesIO()
        image.save(buf, format="ICO", sizes=[(n, n)], bitmap_format="bmp")
        data = buf.getvalue()
        offset = struct.unpack_from("<I", data, 18)[0]  # início da imagem no 1º item do .ico
        bits = data[offset:]
        raw = (ctypes.c_ubyte * len(bits)).from_buffer_copy(bits)
        hicon = self._api[0].CreateIconFromResourceEx(raw, len(bits), True, 0x00030000,
                                                      n, n, 0)
        if not hicon:
            raise OSError(f"CreateIconFromResourceEx falhou (erro {ctypes.get_last_error()})")
        return hicon

    def _data(self, flags: int) -> NOTIFYICONDATAW:
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self._hwnd
        nid.uID = ICON_ID
        nid.uFlags = flags
        return nid

    def _notify_icon(self, action: int, nid: NOTIFYICONDATAW) -> bool:
        return bool(self._api[1].Shell_NotifyIconW(action, ctypes.byref(nid)))

    def _add_icon(self) -> None:
        with self._lock:
            tooltip, kind = self._want
        nid = self._data(NIF_MESSAGE | NIF_ICON | NIF_TIP)
        nid.uCallbackMessage = WM_TRAY
        nid.hIcon = self._hicon(kind)
        nid.szTip = tooltip[:127]
        if self._notify_icon(NIM_ADD, nid):
            self._added = True
            self._shown = (tooltip, kind)
            self._api[0].KillTimer(self._hwnd, RETRY_TIMER)
        else:  # o Explorer pode ainda não ter aberto a bandeja (login): tenta de novo
            log.warning("Shell_NotifyIcon(NIM_ADD) falhou; tentando de novo")
            self._api[0].SetTimer(self._hwnd, RETRY_TIMER, RETRY_MS, None)

    def _apply_update(self) -> None:
        with self._lock:
            want = self._want
        if not self._added or want == self._shown:
            return
        nid = self._data(NIF_ICON | NIF_TIP)
        nid.hIcon = self._hicon(want[1])
        nid.szTip = want[0][:127]
        if self._notify_icon(NIM_MODIFY, nid):
            self._shown = want

    def _show_balloons(self) -> None:
        with self._lock:
            balloons, self._balloons = self._balloons, []
        if not self._added:
            return
        for title, message, warning in balloons:
            nid = self._data(NIF_INFO)
            nid.szInfoTitle = title[:63]
            nid.szInfo = message[:255]
            nid.dwInfoFlags = NIIF_WARNING if warning else NIIF_INFO
            self._notify_icon(NIM_MODIFY, nid)

    def _delete_icon(self) -> None:
        if self._added:
            self._notify_icon(NIM_DELETE, self._data(0))
            self._added = False

    # foco ---------------------------------------------------------------------
    def _remember_foreground(self, hwnd) -> None:
        """Guarda a janela em primeiro plano, se não for nossa nem da barra de tarefas."""
        if not hwnd:
            return
        user32 = self._api[0]
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == os.getpid():
            return
        name = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(hwnd, name, 128)
        if name.value in _SHELL_CLASSES:
            return
        self._target = hwnd

    def _on_foreground(self, hook, event, hwnd, id_object, id_child, thread, time) -> None:
        try:
            self._remember_foreground(hwnd)
        except Exception:
            log.exception("Erro ao registrar a janela em primeiro plano")

    # menu ---------------------------------------------------------------------
    def _show_menu(self, hwnd) -> None:
        user32 = self._api[0]
        items = [item for item in self._menu_provider()]
        menu = user32.CreatePopupMenu()
        for number, item in enumerate(items, start=1):
            if item.id == SEPARATOR:
                user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
                continue
            flags = (0 if item.enabled else MF_GRAYED) | (MF_CHECKED if item.checked else 0)
            user32.AppendMenuW(menu, flags, number, item.label)
        point = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(point))
        user32.SetForegroundWindow(hwnd)  # sem isso o menu não fecha ao clicar fora
        chosen = user32.TrackPopupMenu(
            menu, TPM_RETURNCMD | TPM_NONOTIFY | TPM_RIGHTBUTTON, point.x, point.y, 0, hwnd,
            None)
        user32.PostMessageW(hwnd, WM_NULL, 0, 0)
        user32.DestroyMenu(menu)
        if not chosen:
            return
        command = items[chosen - 1].id
        target = self._target
        if command not in (SETTINGS, QUIT) and target and user32.IsWindow(target):
            user32.SetForegroundWindow(target)  # o Ctrl+V cai no campo de onde veio o foco
        self._on_command(command)
