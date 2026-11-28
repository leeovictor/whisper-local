"""Whisper Local - ditado por voz para Windows usando openai/whisper.

Fluxo:
  1. Aperte o atalho global (padrão Ctrl+Alt+Espaço) ou clique no botão para gravar.
  2. Aperte/clique de novo para parar. O áudio é transcrito localmente pelo Whisper.
  3. O texto é colado onde estiver o foco do sistema (área de transferência + Ctrl+V).

Durante a gravação (ou transcrição), o atalho de cancelar (padrão Esc) ou o botão ✕
descarta tudo sem colar nada. Os atalhos podem ser trocados no ⚙ e ficam salvos em
config.json.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import queue
import sys
import threading
import time
import tkinter as tk
from pathlib import Path

import keyboard
import numpy as np
import pyperclip
import sounddevice as sd
from PIL import Image, ImageDraw, ImageFont, ImageTk

SAMPLE_RATE = 16000  # Whisper espera áudio mono de 16 kHz
CONFIG_PATH = Path(__file__).with_name("config.json")
MODELS_DIR = Path(__file__).with_name("models")
DEFAULT_CONFIG = {
    "hotkey": "ctrl+alt+space",
    "cancel_hotkey": "esc",
    "model": "turbo",
    "language": "pt",
    "restore_clipboard_delay": 1.5,  # segundos até devolver o conteúdo anterior
}

BG = "#111827"
FG = "#e5e7eb"
MUTED = "#9ca3af"


# --- Configuração ------------------------------------------------------------
def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_PATH.exists():
        try:
            cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig")))
        except Exception as exc:
            print(f"config.json inválido, usando padrões: {exc}", file=sys.stderr)
    return cfg


def save_config(cfg: dict) -> None:
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")


def fmt_secs(s: float) -> str:
    s = int(s)
    return f"{s // 60}:{s % 60:02d}"


def valid_hotkey(combo: str) -> bool:
    try:
        keyboard.parse_hotkey(combo)
        return bool(combo.strip())
    except Exception:
        return False


# --- Win32: janela que não recebe foco ---------------------------------------
GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
user32 = ctypes.windll.user32
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int]
user32.SetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
user32.GetParent.restype = ctypes.c_void_p
user32.GetParent.argtypes = [ctypes.c_void_p]


def make_non_activating(root: tk.Tk) -> None:
    hwnd = user32.GetParent(root.winfo_id()) or root.winfo_id()
    style = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
    style |= WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TOPMOST
    user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, style)


# --- Gravação ----------------------------------------------------------------
class Recorder:
    def __init__(self) -> None:
        self._chunks: list[np.ndarray] = []
        self._stream: sd.InputStream | None = None

    def _callback(self, indata, frames, time_info, status) -> None:
        self._chunks.append(indata[:, 0].copy())

    def start(self) -> None:
        self._chunks = []
        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE, channels=1, dtype="float32", callback=self._callback
        )
        self._stream.start()

    def stop(self) -> np.ndarray:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        chunks, self._chunks = self._chunks, []
        if not chunks:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(chunks)


# --- Inserção do texto no app com foco ---------------------------------------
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
        print("Não consegui escrever na área de transferência.", file=sys.stderr)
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

        threading.Thread(target=restore, daemon=True).start()
    return True


# --- Janela de configuração de atalhos ----------------------------------------
class SettingsWindow:
    FIELDS = (("hotkey", "Gravar / parar"), ("cancel_hotkey", "Cancelar"))

    def __init__(self, app: "App") -> None:
        self.app = app
        self.values = {k: app.cfg[k] for k, _ in self.FIELDS}
        self.capturing: str | None = None

        self.win = tk.Toplevel(app.root)
        self.win.title("Atalhos")
        self.win.configure(bg=BG, padx=14, pady=12)
        self.win.resizable(False, False)
        self.win.attributes("-topmost", True)
        self.win.protocol("WM_DELETE_WINDOW", self.close)

        self.labels: dict[str, tk.Label] = {}
        self.buttons: dict[str, tk.Button] = {}
        for row, (key, title) in enumerate(self.FIELDS):
            tk.Label(self.win, text=title, fg=FG, bg=BG, font=("Segoe UI", 9, "bold"),
                     anchor="w", width=14).grid(row=row, column=0, sticky="w", pady=4)
            lbl = tk.Label(self.win, text=self.values[key], fg="white", bg="#1f2937",
                           font=("Consolas", 10), width=20, anchor="w", padx=6, pady=3)
            lbl.grid(row=row, column=1, padx=6)
            btn = tk.Button(self.win, text="Alterar", width=9,
                            command=lambda k=key: self.capture(k))
            btn.grid(row=row, column=2)
            self.labels[key], self.buttons[key] = lbl, btn

        self.hint = tk.Label(self.win, text="Clique em Alterar e pressione a combinação.",
                             fg=MUTED, bg=BG, font=("Segoe UI", 8), anchor="w")
        self.hint.grid(row=2, column=0, columnspan=3, sticky="w", pady=(8, 6))

        bar = tk.Frame(self.win, bg=BG)
        bar.grid(row=3, column=0, columnspan=3, sticky="e")
        tk.Button(bar, text="Padrão", width=9, command=self.reset).pack(side="left", padx=4)
        tk.Button(bar, text="Cancelar", width=9, command=self.close).pack(side="left", padx=4)
        tk.Button(bar, text="Salvar", width=9, command=self.save).pack(side="left")

        self.win.update_idletasks()
        x = app.root.winfo_x() - self.win.winfo_width() + app.root.winfo_width()
        y = app.root.winfo_y() + app.root.winfo_height() + 8
        self.win.geometry(f"+{max(x, 0)}+{y}")
        self.win.focus_force()

    def capture(self, key: str) -> None:
        if self.capturing:
            return
        self.capturing = key
        self.app.unregister_hotkeys()  # para não disparar a gravação enquanto captura
        self.labels[key].configure(text="pressione…", fg="#fbbf24")
        for b in self.buttons.values():
            b.configure(state="disabled")

        def worker() -> None:
            combo = keyboard.read_hotkey(suppress=False)
            self.app.events.put(("captured", (self, key, combo)))

        threading.Thread(target=worker, daemon=True).start()

    def on_captured(self, key: str, combo: str) -> None:
        self.capturing = None
        if not self.win.winfo_exists():
            return
        for b in self.buttons.values():
            b.configure(state="normal")
        self.values[key] = combo
        self.labels[key].configure(text=combo, fg="white")
        self.hint.configure(text="Clique em Salvar para aplicar.", fg=MUTED)

    def reset(self) -> None:
        for key, _ in self.FIELDS:
            self.values[key] = DEFAULT_CONFIG[key]
            self.labels[key].configure(text=self.values[key], fg="white")

    def save(self) -> None:
        hk, cancel = self.values["hotkey"], self.values["cancel_hotkey"]
        if not (valid_hotkey(hk) and valid_hotkey(cancel)):
            self.hint.configure(text="Atalho inválido.", fg="#f87171")
            return
        if hk == cancel:
            self.hint.configure(text="Os dois atalhos precisam ser diferentes.", fg="#f87171")
            return
        self.app.cfg.update(self.values)
        save_config(self.app.cfg)
        self.close()

    def close(self) -> None:
        if self.capturing:
            return  # espera terminar a captura
        self.win.destroy()
        self.app.settings = None
        self.app.register_hotkeys()
        self.app.render()


# --- Desenho da bolinha (Pillow, com anti-aliasing) --------------------------
KEY = "#010203"          # cor "transparente" da janela
KEY_RGB = (1, 2, 3)
SS = 4                   # supersampling
D = 52                   # diâmetro da bolinha principal
PAD = 8                  # espaço em volta para o anel animado
MAIN = D + 2 * PAD       # lado da imagem principal
SIDE = 34                # faixa à esquerda para os botões pequenos
SMALL = 26               # diâmetro dos botões pequenos

PALETTE = {
    "loading": (75, 85, 99),
    "idle": (31, 41, 55),
    "recording": (239, 68, 68),
    "busy": (31, 41, 55),
}
ACCENT = {"loading": (156, 163, 175), "busy": (245, 158, 11), "recording": (252, 165, 165)}


def _canvas(size: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGB", (size * SS, size * SS), KEY_RGB)
    return im, ImageDraw.Draw(im)


def _finish(im: Image.Image, size: int) -> Image.Image:
    im = im.resize((size, size), Image.LANCZOS)
    # pixels quase iguais à cor-chave viram transparentes de verdade
    px = im.load()
    for y in range(size):
        for x in range(size):
            r, g, b = px[x, y]
            if r < 12 and g < 12 and b < 12:
                px[x, y] = KEY_RGB
    return im


def _mic(d: ImageDraw.ImageDraw, cx: float, cy: float, u: float, color) -> None:
    w = 2.6 * u
    d.rounded_rectangle([cx - 5.5 * u, cy - 13 * u, cx + 5.5 * u, cy + 3 * u],
                        radius=5.5 * u, fill=color)
    d.arc([cx - 10 * u, cy - 9 * u, cx + 10 * u, cy + 7.5 * u], 0, 180, fill=color,
          width=int(w))
    d.line([cx, cy + 7.5 * u, cx, cy + 12.5 * u], fill=color, width=int(w))
    d.rounded_rectangle([cx - 5.5 * u, cy + 11.3 * u, cx + 5.5 * u, cy + 13.9 * u],
                        radius=1.3 * u, fill=color)


def main_frame(state: str, t: float) -> Image.Image:
    """t em [0, 1): fase da animação."""
    im, d = _canvas(MAIN)
    c = MAIN * SS / 2
    r = D * SS / 2
    if state == "recording":  # anel pulsando
        grow = (0.5 - abs(t - 0.5)) * 2  # 0→1→0
        rr = r + (2 + 4 * grow) * SS
        d.ellipse([c - rr, c - rr, c + rr, c + rr], fill=ACCENT["recording"])
    d.ellipse([c - r, c - r, c + r, c + r], fill=PALETTE[state])
    if state in ("busy", "loading"):  # arco girando em volta
        rr = r + 4 * SS
        start = t * 360
        d.arc([c - rr, c - rr, c + rr, c + rr], start, start + 100,
              fill=ACCENT[state], width=3 * SS)
    mic_color = (255, 255, 255) if state != "loading" else (156, 163, 175)
    _mic(d, c, c, SS * D / 52, mic_color)
    return _finish(im, MAIN)


def small_button(kind: str, hover: bool = False) -> Image.Image:
    im, d = _canvas(SMALL)
    s = SMALL * SS
    fill = (55, 65, 81) if not hover else (75, 85, 99)
    if kind == "cancel" and hover:
        fill = (185, 28, 28)
    d.ellipse([0, 0, s - 1, s - 1], fill=fill)
    c, k = s / 2, s * 0.2
    white = (229, 231, 235)
    if kind in ("close", "cancel"):
        w = int(2.2 * SS)
        d.line([c - k, c - k, c + k, c + k], fill=white, width=w)
        d.line([c - k, c + k, c + k, c - k], fill=white, width=w)
    elif kind == "gear":
        font = ImageFont.truetype("seguisym.ttf", int(s * 0.62))
        d.text((c, c), "⚙", font=font, fill=white, anchor="mm")
    return _finish(im, SMALL)


# --- App ---------------------------------------------------------------------
class App:
    SPIN_FRAMES = 24
    PULSE_FRAMES = 20

    def __init__(self, cfg: dict, args: argparse.Namespace) -> None:
        self.cfg = cfg
        self.args = args
        self.model = None
        self.device = "cpu"
        self.recorder = Recorder()
        self.state = "loading"
        self.job = 0  # incrementado a cada gravação/cancelamento; descarta resultados velhos
        self.events: queue.Queue = queue.Queue()
        self.settings: SettingsWindow | None = None
        self._toggle_handle = None
        self._cancel_handle = None
        self._frame = 0
        self._hover = False
        self._hide_job = None
        self._drag = None

        self.root = tk.Tk()
        self.root.title("Ditado")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=KEY)
        self.root.attributes("-transparentcolor", KEY)

        # imagens pré-renderizadas
        def tkimg(im):
            return ImageTk.PhotoImage(im)
        self.img = {
            "idle": [tkimg(main_frame("idle", 0))],
            "recording": [tkimg(main_frame("recording", i / self.PULSE_FRAMES))
                          for i in range(self.PULSE_FRAMES)],
            "busy": [tkimg(main_frame("busy", i / self.SPIN_FRAMES))
                     for i in range(self.SPIN_FRAMES)],
            "loading": [tkimg(main_frame("loading", i / self.SPIN_FRAMES))
                        for i in range(self.SPIN_FRAMES)],
        }
        self.small = {(k, h): tkimg(small_button(k, h))
                      for k in ("gear", "close", "cancel") for h in (False, True)}

        self.canvas = tk.Canvas(self.root, width=SIDE + MAIN, height=MAIN, bg=KEY,
                                highlightthickness=0, bd=0)
        self.canvas.pack()
        self.main_item = self.canvas.create_image(SIDE, 0, anchor="nw",
                                                  image=self.img["loading"][0])
        cx = SIDE // 2 + 2
        self.buttons = {
            "gear": self.canvas.create_image(cx, MAIN / 2 - 15, image=self.small[("gear", False)]),
            "close": self.canvas.create_image(cx, MAIN / 2 + 15, image=self.small[("close", False)]),
            "cancel": self.canvas.create_image(cx, MAIN / 2, image=self.small[("cancel", False)]),
        }
        actions = {"gear": self.open_settings, "close": self.quit, "cancel": self.cancel}
        for kind, item in self.buttons.items():
            self.canvas.itemconfigure(item, state="hidden")
            self.canvas.tag_bind(item, "<Enter>", lambda e, k=kind: self._btn_hover(k, True))
            self.canvas.tag_bind(item, "<Leave>", lambda e, k=kind: self._btn_hover(k, False))
            self.canvas.tag_bind(item, "<ButtonRelease-1>", lambda e, a=actions[kind]: a())

        self.canvas.tag_bind(self.main_item, "<ButtonPress-1>", self._press)
        self.canvas.tag_bind(self.main_item, "<B1-Motion>", self._motion)
        self.canvas.tag_bind(self.main_item, "<ButtonRelease-1>", self._release)
        self.canvas.tag_bind(self.main_item, "<Button-3>", lambda e: self.open_settings())
        self.root.bind("<Enter>", lambda e: self._set_hover(True))
        self.root.bind("<Leave>", lambda e: self._set_hover(False))

        sw = self.root.winfo_screenwidth()
        x, y = cfg.get("position") or (sw - SIDE - MAIN - 24, 80)
        self.root.geometry(f"+{int(x)}+{int(y)}")
        self.root.update_idletasks()
        make_non_activating(self.root)
        self.register_hotkeys()
        self.render()

        threading.Thread(target=self._load_model, daemon=True).start()
        self.root.after(50, self._poll)

    # atalhos ----------------------------------------------------------------
    def register_hotkeys(self) -> None:
        self.unregister_hotkeys()
        try:
            self._toggle_handle = keyboard.add_hotkey(
                self.cfg["hotkey"], lambda: self.events.put("toggle"), suppress=True)
        except Exception as exc:
            print(f"Atalho inválido '{self.cfg['hotkey']}': {exc}", file=sys.stderr)
        self._sync_cancel_hotkey()

    def unregister_hotkeys(self) -> None:
        for name in ("_toggle_handle", "_cancel_handle"):
            handle = getattr(self, name)
            if handle is not None:
                try:
                    keyboard.remove_hotkey(handle)
                except (KeyError, ValueError):
                    pass
                setattr(self, name, None)

    def _sync_cancel_hotkey(self) -> None:
        """O atalho de cancelar só existe durante gravação/transcrição,
        para não roubar a tecla (ex.: Esc) dos outros programas."""
        want = self.state in ("recording", "busy") and self.settings is None
        if want and self._cancel_handle is None:
            try:
                self._cancel_handle = keyboard.add_hotkey(
                    self.cfg["cancel_hotkey"], lambda: self.events.put("cancel"),
                    suppress=True)
            except Exception as exc:
                print(f"Atalho de cancelar inválido: {exc}", file=sys.stderr)
        elif not want and self._cancel_handle is not None:
            try:
                keyboard.remove_hotkey(self._cancel_handle)
            except (KeyError, ValueError):
                pass
            self._cancel_handle = None

    # janela -----------------------------------------------------------------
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
            self.cfg["position"] = [self.root.winfo_x(), self.root.winfo_y()]
            save_config(self.cfg)
        else:
            self.toggle()

    def _set_hover(self, on: bool) -> None:
        if self._hide_job:
            self.root.after_cancel(self._hide_job)
            self._hide_job = None
        if on:
            self._hover = True
            self._update_buttons()
        else:  # pequeno atraso para dar tempo de alcançar os botões laterais
            self._hide_job = self.root.after(700, self._hide_hover)

    def _hide_hover(self) -> None:
        self._hide_job = None
        self._hover = False
        self._update_buttons()

    def _btn_hover(self, kind: str, on: bool) -> None:
        self.canvas.itemconfigure(self.buttons[kind], image=self.small[(kind, on)])
        self.canvas.configure(cursor="hand2" if on else "")

    def _update_buttons(self) -> None:
        active = self.state in ("recording", "busy")
        show = {"cancel": active, "gear": self._hover and not active,
                "close": self._hover and not active}
        for kind, item in self.buttons.items():
            self.canvas.itemconfigure(item, state="normal" if show[kind] else "hidden")

    def render(self, status: str | None = None) -> None:
        if status:
            print(status, flush=True)
        frames = self.img[self.state]
        self.canvas.itemconfigure(self.main_item, image=frames[self._frame % len(frames)])
        self._update_buttons()
        self._sync_cancel_hotkey()

    def _poll(self) -> None:
        try:
            while True:
                ev = self.events.get_nowait()
                if ev == "toggle":
                    self.toggle()
                elif ev == "cancel":
                    self.cancel()
                else:
                    kind, payload = ev
                    if kind == "state":
                        job, state, msg = payload
                        if job == self.job:
                            self.state = state
                            self.render(msg)
                    elif kind == "captured":
                        win, key, combo = payload
                        win.on_captured(key, combo)
        except queue.Empty:
            pass
        if len(self.img[self.state]) > 1:
            self._frame += 1
            frames = self.img[self.state]
            self.canvas.itemconfigure(self.main_item, image=frames[self._frame % len(frames)])
        self.root.after(50, self._poll)

    def open_settings(self) -> None:
        if self.settings is not None:
            self.settings.win.lift()
            return
        if self.state in ("recording", "busy"):
            self.cancel()
        self.settings = SettingsWindow(self)
        self._sync_cancel_hotkey()

    # lógica -----------------------------------------------------------------
    def _load_model(self) -> None:
        import torch
        import whisper

        self.device = "cuda" if torch.cuda.is_available() and not self.args.cpu else "cpu"
        model = self.cfg["model"]
        print(f"Carregando modelo '{model}' em {self.device}…", flush=True)
        self.model = whisper.load_model(model, device=self.device,
                                        download_root=str(MODELS_DIR))
        print("Modelo pronto.", flush=True)
        self.events.put(("state", (self.job, "idle", None)))

    def toggle(self) -> None:
        if self.settings is not None:
            return
        if self.state == "idle":
            try:
                self.recorder.start()
            except Exception as exc:
                print(f"Erro ao abrir microfone: {exc}", file=sys.stderr)
                return
            self.job += 1
            self.state = "recording"
            self.render()
        elif self.state == "recording":
            audio = self.recorder.stop()
            self.state = "busy"
            print(f"Áudio gravado: {audio.size / SAMPLE_RATE:.1f}s", flush=True)
            self.render()
            threading.Thread(target=self._transcribe, args=(audio, self.job),
                             daemon=True).start()

    def cancel(self) -> None:
        if self.state == "recording":
            self.recorder.stop()
        elif self.state != "busy":
            return
        self.job += 1  # a transcrição em andamento (se houver) será descartada
        self.state = "idle"
        self.render("Cancelado.")

    def _transcribe(self, audio: np.ndarray, job: int) -> None:
        def done(msg: str) -> None:
            self.events.put(("state", (job, "idle", msg)))

        if audio.size < SAMPLE_RATE * 0.3:
            done("Gravação muito curta")
            return
        try:
            t0 = time.time()
            result = self.model.transcribe(
                audio,
                language=self.cfg["language"] or None,
                fp16=self.device == "cuda" and self.args.fp16,
                condition_on_previous_text=False,
            )
            text = result["text"].strip()
        except Exception as exc:
            print(f"Erro na transcrição: {exc}", file=sys.stderr)
            done("Erro na transcrição")
            return
        if job != self.job:
            print(f"[descartado] {text}", flush=True)
            return
        print(f"[{time.time() - t0:.1f}s] {text}", flush=True)
        if text:
            if paste_text(text + (" " if self.args.trailing_space else ""),
                          float(self.cfg["restore_clipboard_delay"])):
                done(None)
            else:
                done("Erro ao colar (área de transferência)")
        else:
            done("Nada reconhecido")

    def quit(self) -> None:
        keyboard.unhook_all()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    p = argparse.ArgumentParser(
        description="Ditado local com Whisper. Opções passadas aqui sobrescrevem o config.json.")
    p.add_argument("--model", help="tiny, base, small, medium, large, turbo")
    p.add_argument("--language", help="código do idioma; vazio = detectar")
    p.add_argument("--hotkey", help="atalho global para gravar/parar")
    p.add_argument("--cancel-hotkey", help="atalho para cancelar a gravação")
    p.add_argument("--cpu", action="store_true", help="forçar CPU")
    p.add_argument("--fp16", action="store_true",
                   help="usar fp16 na GPU (mais rápido em RTX; desligado por padrão)")
    p.add_argument("--no-trailing-space", dest="trailing_space", action="store_false",
                   help="não adicionar espaço após o texto")
    args = p.parse_args()

    cfg = load_config()
    for key in ("model", "language", "hotkey", "cancel_hotkey"):
        value = getattr(args, key)
        if value is not None:
            cfg[key] = value
    if not CONFIG_PATH.exists():
        save_config(cfg)
    App(cfg, args).run()


if __name__ == "__main__":
    main()
