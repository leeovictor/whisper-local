"""A bolinha flutuante: mostra o estado e emite eventos (clique, arrastar, botões)."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from typing import Callable

from PIL import ImageTk

from whisper_local.core.state import ACTIVE_STATES, AppState
from whisper_local.ui.bubble_art import bubble_frame, small_button
from whisper_local.ui.theme import KEY, MAIN, SIDE, SMALL
from whisper_local.ui.win32 import make_non_activating

SPIN_FRAMES = 24
PULSE_FRAMES = 20
DOWNLOAD_STEPS = 40
ANIMATION_MS = 50
HOVER_HIDE_MS = 700  # tempo para alcançar os botões laterais depois de sair da bolinha


@dataclass
class BubbleCallbacks:
    on_click: Callable[[], None]
    on_settings: Callable[[], None]
    on_close: Callable[[], None]
    on_cancel: Callable[[], None]
    on_moved: Callable[[int, int], None]


def _frames(state: AppState) -> list:
    if state == AppState.RECORDING:
        steps = [i / PULSE_FRAMES for i in range(PULSE_FRAMES)]
    elif state in (AppState.TRANSCRIBING, AppState.LOADING):
        steps = [i / SPIN_FRAMES for i in range(SPIN_FRAMES)]
    elif state == AppState.DOWNLOADING:
        steps = [i / DOWNLOAD_STEPS for i in range(DOWNLOAD_STEPS + 1)]
    else:
        steps = [0.0]
    return [ImageTk.PhotoImage(bubble_frame(state, t)) for t in steps]


class BubbleWindow:
    def __init__(self, root: tk.Tk, callbacks: BubbleCallbacks,
                 position: tuple[int, int] | None = None, visible: bool = True) -> None:
        self.root = root
        self._cb = callbacks
        self._visible = visible
        self._styled = False  # make_non_activating já foi aplicado?
        self._position: tuple[int, int] | None = None
        self._state = AppState.LOADING
        self._frame = 0
        self._download_fraction = 0.0
        self._hover = False
        self._hide_job: str | None = None
        self._drag: tuple[int, int, int, int, bool] | None = None

        root.title("Ditado")
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.configure(bg=KEY)
        root.attributes("-transparentcolor", KEY)

        # imagens pré-renderizadas (precisam existir depois de criar o Tk)
        self._images = {state: _frames(state) for state in AppState}
        self._small = {(kind, hover): ImageTk.PhotoImage(small_button(kind, hover))
                       for kind in ("gear", "close", "cancel") for hover in (False, True)}

        self.canvas = tk.Canvas(root, width=SIDE + MAIN, height=MAIN, bg=KEY,
                                highlightthickness=0, bd=0)
        self.canvas.pack()
        self._main = self.canvas.create_image(SIDE, 0, anchor="nw",
                                              image=self._images[self._state][0])
        cx = SIDE // 2 + 1
        gap = SMALL / 2 + 2
        self._buttons = {
            "gear": self.canvas.create_image(cx, MAIN / 2 - gap),
            "close": self.canvas.create_image(cx, MAIN / 2 + gap),
            "cancel": self.canvas.create_image(cx, MAIN / 2),
        }
        actions = {"gear": callbacks.on_settings, "close": callbacks.on_close,
                   "cancel": callbacks.on_cancel}
        for kind, item in self._buttons.items():
            self.canvas.itemconfigure(item, image=self._small[(kind, False)], state="hidden")
            self.canvas.tag_bind(item, "<Enter>", lambda e, k=kind: self._button_hover(k, True))
            self.canvas.tag_bind(item, "<Leave>", lambda e, k=kind: self._button_hover(k, False))
            self.canvas.tag_bind(item, "<ButtonRelease-1>", lambda e, a=actions[kind]: a())

        self.canvas.tag_bind(self._main, "<ButtonPress-1>", self._press)
        self.canvas.tag_bind(self._main, "<B1-Motion>", self._motion)
        self.canvas.tag_bind(self._main, "<ButtonRelease-1>", self._release)
        self.canvas.tag_bind(self._main, "<Button-3>", lambda e: callbacks.on_settings())
        root.bind("<Enter>", lambda e: self._set_hover(True))
        root.bind("<Leave>", lambda e: self._set_hover(False))

        if position is None:
            position = (root.winfo_screenwidth() - SIDE - MAIN - 24, 80)
        self._position = (int(position[0]), int(position[1]))
        root.geometry(f"+{self._position[0]}+{self._position[1]}")
        if visible:
            root.update_idletasks()
            self._apply_style()
        else:  # a janela externa do Tk só existe depois de mapeada: o estilo vem no 1º show
            root.withdraw()
        root.after(ANIMATION_MS, self._animate)

    def _apply_style(self) -> None:
        make_non_activating(self.root)
        self._styled = True

    # visibilidade -------------------------------------------------------------
    @property
    def visible(self) -> bool:
        return self._visible

    def set_visible(self, visible: bool) -> None:
        """Mostra ou esconde a bolinha (o app segue funcionando). Volta à mesma posição."""
        if visible == self._visible:
            return
        self._visible = visible
        if not visible:
            self._position = (self.root.winfo_x(), self.root.winfo_y())
            self.root.withdraw()
            return
        self.root.geometry(f"+{self._position[0]}+{self._position[1]}")
        self.root.deiconify()
        self.root.update_idletasks()
        if not self._styled:
            self._apply_style()
        self.root.attributes("-topmost", True)
        self._redraw()

    # estado -------------------------------------------------------------------
    def show(self, state: AppState) -> None:
        self._state = state
        if state == AppState.DOWNLOADING:
            self._download_fraction = 0.0
        self._redraw()
        self._update_buttons()

    def set_download_progress(self, fraction: float) -> None:
        self._download_fraction = max(0.0, min(1.0, fraction))
        if self._state == AppState.DOWNLOADING:
            self._redraw()

    def anchor(self) -> tuple[int, int] | None:
        """Posição da bolinha na tela (para posicionar outras janelas perto dela).
        None com a bolinha escondida."""
        if not self._visible:
            return None
        return self.root.winfo_x(), self.root.winfo_y()

    def _redraw(self) -> None:
        frames = self._images[self._state]
        if self._state == AppState.DOWNLOADING:
            image = frames[round(self._download_fraction * DOWNLOAD_STEPS)]
        else:
            image = frames[self._frame % len(frames)]
        self.canvas.itemconfigure(self._main, image=image)

    def _animate(self) -> None:
        if (self._visible and self._state != AppState.DOWNLOADING
                and len(self._images[self._state]) > 1):
            self._frame += 1
            self._redraw()
        self.root.after(ANIMATION_MS, self._animate)

    # botões laterais ----------------------------------------------------------
    def _update_buttons(self) -> None:
        active = self._state in ACTIVE_STATES
        show = {"cancel": active, "gear": self._hover and not active,
                "close": self._hover and not active}
        for kind, item in self._buttons.items():
            self.canvas.itemconfigure(item, state="normal" if show[kind] else "hidden")

    def _button_hover(self, kind: str, on: bool) -> None:
        self.canvas.itemconfigure(self._buttons[kind], image=self._small[(kind, on)])
        self.canvas.configure(cursor="hand2" if on else "")

    def _set_hover(self, on: bool) -> None:
        if self._hide_job:
            self.root.after_cancel(self._hide_job)
            self._hide_job = None
        if on:
            self._hover = True
            self._update_buttons()
        else:
            self._hide_job = self.root.after(HOVER_HIDE_MS, self._hide_hover)

    def _hide_hover(self) -> None:
        self._hide_job = None
        self._hover = False
        self._update_buttons()

    # clique e arrastar --------------------------------------------------------
    def _press(self, e) -> None:
        self._drag = (e.x_root, e.y_root, self.root.winfo_x(), self.root.winfo_y(), False)

    def _motion(self, e) -> None:
        if not self._drag:
            return
        x0, y0, wx, wy, moved = self._drag
        dx, dy = e.x_root - x0, e.y_root - y0
        if moved or abs(dx) + abs(dy) > 4:
            self._drag = (x0, y0, wx, wy, True)
            self.root.geometry(f"+{wx + dx}+{wy + dy}")

    def _release(self, e) -> None:
        drag, self._drag = self._drag, None
        if drag and drag[4]:
            self._position = (self.root.winfo_x(), self.root.winfo_y())
            self._cb.on_moved(*self._position)
        else:
            self._cb.on_click()
