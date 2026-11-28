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
import hashlib
import json
import os
import queue
import sys
import threading
import time
import tkinter as tk
import urllib.request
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
    "model": "",        # vazio = recomendado (turbo com GPU, small sem GPU)
    "use_gpu": True,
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


# --- Modelos -----------------------------------------------------------------
# nome: (tamanho aproximado em MB, descrição)
MODEL_INFO = {
    "tiny": (75, "Muito rápido · menos preciso"),
    "base": (142, "Rápido · precisão básica"),
    "small": (466, "Equilibrado · bom sem GPU"),
    "medium": (1500, "Preciso · lento sem GPU"),
    "turbo": (1600, "Quase tão bom quanto o large, rápido"),
    "large": (2900, "Máxima precisão · pesado"),
}


def recommended_model(gpu: bool) -> str:
    return "turbo" if gpu else "small"


def _model_url(name: str) -> str:
    import whisper  # importado aqui: carregar o torch é lento
    return whisper._MODELS[name]


def model_path(name: str) -> Path:
    return MODELS_DIR / os.path.basename(_model_url(name))


def is_downloaded(name: str) -> bool:
    return model_path(name).exists()


def fmt_size(mb: float) -> str:
    return f"{mb / 1000:.1f} GB" if mb >= 1000 else f"{mb:.0f} MB"


def download_model(name: str, progress, cancelled) -> bool:
    """Baixa o modelo para models/ conferindo o SHA-256 (como o whisper faz).
    progress(baixado, total) é chamado a cada bloco; cancelled() interrompe."""
    url = _model_url(name)
    expected = url.split("/")[-2]
    dest = model_path(name)
    tmp = dest.with_name(dest.name + ".part")
    MODELS_DIR.mkdir(exist_ok=True)
    sha = hashlib.sha256()
    ok = False
    try:
        with urllib.request.urlopen(url, timeout=30) as resp, open(tmp, "wb") as f:
            total = int(resp.headers.get("Content-Length") or 0)
            done = 0
            while chunk := resp.read(1 << 20):
                if cancelled():
                    return False
                f.write(chunk)
                sha.update(chunk)
                done += len(chunk)
                progress(done, total)
        if sha.hexdigest() != expected:
            raise RuntimeError("arquivo baixado está corrompido (SHA-256 não confere)")
        tmp.replace(dest)
        ok = True
        return True
    finally:
        if not ok and tmp.exists():
            tmp.unlink()


# --- Janela de configurações ---------------------------------------------------
class SettingsWindow:
    FIELDS = (("hotkey", "Gravar / parar"), ("cancel_hotkey", "Cancelar"))
    PANEL = "#1f2937"
    ACCENT = "#3b82f6"

    def __init__(self, app: "App", first_run: bool = False) -> None:
        self.app = app
        self.first_run = first_run
        self.values = {k: app.cfg[k] for k, _ in self.FIELDS}
        self.capturing: str | None = None
        self.downloading = False
        self._cancel_download = False

        self.win = tk.Toplevel(app.root)
        self.win.title("Bem-vindo ao Whisper Local" if first_run else "Configurações")
        self.win.configure(bg=BG, padx=16, pady=14)
        self.win.resizable(False, False)
        self.win.attributes("-topmost", True)
        self.win.protocol("WM_DELETE_WINDOW", self.close)

        if first_run:
            tk.Label(self.win, text="Bem-vindo!", fg="white", bg=BG,
                     font=("Segoe UI", 14, "bold"), anchor="w").pack(fill="x")
            tk.Label(self.win, text="Antes de começar, escolha o modelo de transcrição. "
                                    "O recomendado já está selecionado para o seu computador; "
                                    "ele será baixado uma única vez. Você pode mudar isso depois "
                                    "na engrenagem ⚙ da bolinha.",
                     fg=MUTED, bg=BG, font=("Segoe UI", 9), anchor="w", justify="left",
                     wraplength=440).pack(fill="x", pady=(2, 6))

        # --- atalhos ---
        self._section("Atalhos")
        box = self._panel()
        self.labels: dict[str, tk.Label] = {}
        self.buttons: dict[str, tk.Button] = {}
        for row, (key, title) in enumerate(self.FIELDS):
            tk.Label(box, text=title, fg=FG, bg=self.PANEL, font=("Segoe UI", 9),
                     anchor="w", width=14).grid(row=row, column=0, sticky="w", pady=3)
            lbl = tk.Label(box, text=self.values[key], fg="white", bg="#111827",
                           font=("Consolas", 10), width=20, anchor="w", padx=6, pady=3)
            lbl.grid(row=row, column=1, padx=6)
            btn = self._button(box, "Alterar", lambda k=key: self.capture(k))
            btn.grid(row=row, column=2)
            self.labels[key], self.buttons[key] = lbl, btn

        # --- processamento ---
        self._section("Processamento")
        box = self._panel()
        self.gpu_var = tk.BooleanVar(value=bool(app.cfg.get("use_gpu", True)) and app.cuda_ok)
        gpu_text = f"Usar GPU  ({app.gpu_name})" if app.cuda_ok else "Usar GPU  (nenhuma GPU NVIDIA compatível)"
        self.gpu_chk = tk.Checkbutton(
            box, text=gpu_text, variable=self.gpu_var, command=self._refresh_models,
            fg=FG, bg=self.PANEL, selectcolor="#111827", activebackground=self.PANEL,
            activeforeground=FG, font=("Segoe UI", 9), anchor="w",
            state="normal" if app.cuda_ok else "disabled", disabledforeground="#6b7280")
        self.gpu_chk.pack(anchor="w")
        if app.cuda_ok is None:
            self.gpu_chk.configure(text="Usar GPU  (verificando… aguarde o modelo carregar)")

        # --- modelo ---
        self._section("Modelo de transcrição")
        box = self._panel()
        current = app.cfg.get("model") or recommended_model(self.gpu_var.get())
        self.model_var = tk.StringVar(value=current)
        self.model_rows: dict[str, tuple[tk.Radiobutton, tk.Label, tk.Label]] = {}
        for row, (name, (mb, desc)) in enumerate(MODEL_INFO.items()):
            rb = tk.Radiobutton(
                box, text=name, value=name, variable=self.model_var,
                command=self._refresh_models, fg=FG, bg=self.PANEL, selectcolor="#111827",
                activebackground=self.PANEL, activeforeground=FG,
                font=("Segoe UI", 9, "bold"), anchor="w", width=8)
            rb.grid(row=row, column=0, sticky="w")
            tk.Label(box, text=desc, fg=MUTED, bg=self.PANEL, font=("Segoe UI", 9),
                     anchor="w", width=32).grid(row=row, column=1, sticky="w")
            tag = tk.Label(box, text="", fg="#fbbf24", bg=self.PANEL,
                           font=("Segoe UI", 8, "bold"), anchor="w", width=13)
            tag.grid(row=row, column=2, sticky="w")
            status = tk.Label(box, text="", bg=self.PANEL, font=("Segoe UI", 8),
                              anchor="e", width=8)
            status.grid(row=row, column=3, sticky="e")
            self.model_rows[name] = (rb, tag, status)

        # barra de progresso do download
        self.progress = tk.Canvas(self.win, height=6, bg=self.PANEL, highlightthickness=0)
        self.progress_bar = self.progress.create_rectangle(0, 0, 0, 6, fill=self.ACCENT, width=0)

        self.hint = tk.Label(self.win, text="", fg=MUTED, bg=BG, font=("Segoe UI", 8),
                             anchor="w", justify="left", wraplength=440)
        self.hint.pack(fill="x", pady=(10, 8))

        bar = tk.Frame(self.win, bg=BG)
        bar.pack(fill="x")
        self.reset_btn = self._button(bar, "Padrão", self.reset)
        self.reset_btn.pack(side="left")
        self.save_btn = self._button(bar, "Salvar", self.save, primary=True)
        self.save_btn.pack(side="right")
        self.cancel_btn = self._button(bar, "Cancelar", self.close)
        self.cancel_btn.pack(side="right", padx=6)

        self._refresh_models()
        self.win.update_idletasks()
        w, h = self.win.winfo_width(), self.win.winfo_height()
        if first_run:  # centralizado na tela
            sw, sh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
            self.win.geometry(f"+{(sw - w) // 2}+{(sh - h) // 3}")
            self.win.focus_force()
            return
        x = min(app.root.winfo_x(), self.win.winfo_screenwidth() - w - 10)
        y = app.root.winfo_y() - h - 40
        if y < 10:
            y = app.root.winfo_y() + MAIN + 10
        self.win.geometry(f"+{max(x, 10)}+{max(y, 10)}")
        self.win.focus_force()

    # widgets ------------------------------------------------------------------
    def _section(self, title: str) -> None:
        tk.Label(self.win, text=title, fg=FG, bg=BG, font=("Segoe UI", 10, "bold"),
                 anchor="w").pack(fill="x", pady=(6, 4))

    def _panel(self) -> tk.Frame:
        f = tk.Frame(self.win, bg=self.PANEL, padx=10, pady=8)
        f.pack(fill="x")
        return f

    def _button(self, parent, text, command, primary=False) -> tk.Button:
        bg = self.ACCENT if primary else "#374151"
        return tk.Button(parent, text=text, command=command, width=9, fg="white", bg=bg,
                         activebackground="#2563eb" if primary else "#4b5563",
                         activeforeground="white", relief="flat", bd=0, pady=3,
                         font=("Segoe UI", 9), cursor="hand2")

    # modelos ------------------------------------------------------------------
    def _refresh_models(self) -> None:
        rec = recommended_model(self.gpu_var.get())
        for name, (rb, tag, status) in self.model_rows.items():
            downloaded = is_downloaded(name)
            tag.configure(text="★ recomendado" if name == rec else "")
            status.configure(text="baixado" if downloaded else fmt_size(MODEL_INFO[name][0]),
                             fg="#34d399" if downloaded else MUTED)
            rb.configure(fg="#fbbf24" if name == rec else FG)
        sel = self.model_var.get()
        if self.first_run:
            save_text = "Começar" if is_downloaded(sel) else "Baixar e começar"
        else:
            save_text = "Salvar"
        self.save_btn.configure(text=save_text, width=max(9, len(save_text) + 2))
        if not self.downloading:
            if is_downloaded(sel):
                self.hint.configure(text="", fg=MUTED)
            else:
                self.hint.configure(
                    text=f"O modelo '{sel}' ainda não foi baixado ({fmt_size(MODEL_INFO[sel][0])}). "
                         f"Ele será baixado ao clicar em {save_text}.", fg=MUTED)

    # atalhos ------------------------------------------------------------------
    def capture(self, key: str) -> None:
        if self.capturing or self.downloading:
            return
        self.capturing = key
        self.app.unregister_hotkeys()  # para não disparar a gravação enquanto captura
        self.labels[key].configure(text="pressione…", fg="#fbbf24")
        for b in self.buttons.values():
            b.configure(state="disabled")

        def worker() -> None:
            combo = keyboard.read_hotkey(suppress=False)
            self.app.call_soon(lambda: self.on_captured(key, combo))

        threading.Thread(target=worker, daemon=True).start()

    def on_captured(self, key: str, combo: str) -> None:
        self.capturing = None
        if not self.win.winfo_exists():
            return
        for b in self.buttons.values():
            b.configure(state="normal")
        self.values[key] = combo
        self.labels[key].configure(text=combo, fg="white")

    def reset(self) -> None:
        if self.downloading:
            return
        for key, _ in self.FIELDS:
            self.values[key] = DEFAULT_CONFIG[key]
            self.labels[key].configure(text=self.values[key], fg="white")
        self.gpu_var.set(bool(self.app.cuda_ok))
        self.model_var.set(recommended_model(self.gpu_var.get()))
        self._refresh_models()

    # salvar -------------------------------------------------------------------
    def save(self) -> None:
        if self.downloading or self.capturing:
            return
        hk, cancel = self.values["hotkey"], self.values["cancel_hotkey"]
        if not (valid_hotkey(hk) and valid_hotkey(cancel)):
            self.hint.configure(text="Atalho inválido.", fg="#f87171")
            return
        if hk == cancel:
            self.hint.configure(text="Os dois atalhos precisam ser diferentes.", fg="#f87171")
            return
        model = self.model_var.get()
        if not is_downloaded(model):
            self._start_download(model)
            return
        self._apply()

    def _apply(self) -> None:
        cfg = self.app.cfg
        old = (cfg.get("model"), bool(cfg.get("use_gpu", True)))
        cfg.update(self.values)
        cfg["model"] = self.model_var.get()
        if self.app.cuda_ok is not None:  # só muda a GPU se já sabemos se ela existe
            cfg["use_gpu"] = bool(self.gpu_var.get())
        save_config(cfg)
        changed = self.app.model is None or old != (cfg["model"], bool(cfg.get("use_gpu", True)))
        self.close()
        if changed:
            self.app.reload_model()

    # download -----------------------------------------------------------------
    def _set_busy(self, busy: bool) -> None:
        self.downloading = busy
        state = "disabled" if busy else "normal"
        for w in [*self.buttons.values(), self.save_btn, self.reset_btn, self.gpu_chk,
                  *(row[0] for row in self.model_rows.values())]:
            w.configure(state=state)
        if not busy and not self.app.cuda_ok:
            self.gpu_chk.configure(state="disabled")
        self.cancel_btn.configure(text="Parar" if busy else "Cancelar")

    def _start_download(self, model: str) -> None:
        self._cancel_download = False
        self._set_busy(True)
        self.progress.pack(fill="x", before=self.hint, pady=(10, 0))
        self.hint.configure(text=f"Baixando '{model}'…", fg=MUTED)
        total_mb = MODEL_INFO[model][0]
        last = [0.0]

        def progress(done: int, total: int) -> None:
            now = time.time()
            if now - last[0] < 0.1 and done != total:
                return
            last[0] = now
            frac = done / total if total else 0
            text = (f"Baixando '{model}'…  {done / 1e6:.0f} de "
                    f"{(total / 1e6) if total else total_mb:.0f} MB  ({frac:.0%})")
            self.app.call_soon(lambda: self._show_progress(frac, text))

        def worker() -> None:
            try:
                ok = download_model(model, progress, lambda: self._cancel_download)
                err = None
            except Exception as exc:
                ok, err = False, exc
            self.app.call_soon(lambda: self._download_done(model, ok, err))

        threading.Thread(target=worker, daemon=True).start()

    def _show_progress(self, frac: float, text: str) -> None:
        if not self.win.winfo_exists():
            return
        width = self.progress.winfo_width()
        self.progress.coords(self.progress_bar, 0, 0, width * frac, 6)
        self.hint.configure(text=text)

    def _download_done(self, model: str, ok: bool, err: Exception | None) -> None:
        if not self.win.winfo_exists():
            return
        self._set_busy(False)
        self.progress.pack_forget()
        self._refresh_models()
        if ok:
            print(f"Modelo '{model}' baixado.", flush=True)
            self._apply()
        elif err:
            print(f"Erro ao baixar modelo: {err}", file=sys.stderr)
            self.hint.configure(text=f"Erro ao baixar: {err}", fg="#f87171")
        else:
            self.hint.configure(text="Download interrompido.", fg=MUTED)

    def close(self) -> None:
        if self.capturing:
            return  # espera terminar a captura
        if self.downloading:
            self._cancel_download = True  # o botão vira "Parar" durante o download
            return
        self.win.destroy()
        self.app.on_settings_closed()


# --- Desenho da bolinha (Pillow, com anti-aliasing) --------------------------
KEY = "#010203"          # cor "transparente" da janela
KEY_RGB = (1, 2, 3)
SS = 4                   # supersampling
UI_SCALE = 2 / 3         # tamanho da bolinha (1 = 52 px)
D = round(52 * UI_SCALE)  # diâmetro da bolinha principal
PAD = round(8 * UI_SCALE)  # espaço em volta para o anel animado
MAIN = D + 2 * PAD       # lado da imagem principal
SIDE = round(34 * UI_SCALE)  # faixa à esquerda para os botões pequenos
SMALL = round(26 * UI_SCALE)  # diâmetro dos botões pequenos

PALETTE = {
    "loading": (75, 85, 99),
    "idle": (31, 41, 55),
    "recording": (239, 68, 68),
    "busy": (31, 41, 55),
    "downloading": (75, 85, 99),
    "error": (75, 85, 99),
}
ACCENT = {"loading": (156, 163, 175), "busy": (245, 158, 11), "recording": (252, 165, 165),
          "downloading": (96, 165, 250), "error": (239, 68, 68)}
DOWNLOAD_STEPS = 40  # quadros do anel de progresso do download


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
        rr = r + (2 + 4 * grow) * SS * UI_SCALE
        d.ellipse([c - rr, c - rr, c + rr, c + rr], fill=ACCENT["recording"])
    d.ellipse([c - r, c - r, c + r, c + r], fill=PALETTE[state])
    rr = r + 4 * SS * UI_SCALE
    ring = [c - rr, c - rr, c + rr, c + rr]
    ring_w = round(3 * SS * UI_SCALE)
    if state in ("busy", "loading"):  # arco girando em volta
        start = t * 360
        d.arc(ring, start, start + 100, fill=ACCENT[state], width=ring_w)
    elif state == "downloading":  # anel que vai se completando (t = fração baixada)
        d.arc(ring, 0, 360, fill=(55, 65, 81), width=ring_w)
        if t > 0:
            d.arc(ring, -90, -90 + 360 * t, fill=ACCENT[state], width=ring_w)
    elif state == "error":
        d.arc(ring, 0, 360, fill=ACCENT[state], width=ring_w)
    dim = state in ("loading", "downloading", "error")
    mic_color = (156, 163, 175) if dim else (255, 255, 255)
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
        w = round(2.2 * SS * UI_SCALE)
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

    def __init__(self, cfg: dict, args: argparse.Namespace, first_run: bool = False) -> None:
        self.first_run = first_run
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
        self.cuda_ok: bool | None = None  # None = ainda não verificado
        self.gpu_name = ""

        self.root = tk.Tk()
        self.root.title("Ditado")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=KEY)
        self.root.attributes("-transparentcolor", KEY)
        try:  # ícone do microfone também nas janelas (configurações)
            self.root.iconbitmap(default=str(Path(__file__).with_name("icon.ico")))
        except tk.TclError:
            pass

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
            "downloading": [tkimg(main_frame("downloading", i / DOWNLOAD_STEPS))
                            for i in range(DOWNLOAD_STEPS + 1)],
            "error": [tkimg(main_frame("error", 0))],
            "setup": [tkimg(main_frame("downloading", 0))],
        }
        self.download_frac = 0.0
        self.small = {(k, h): tkimg(small_button(k, h))
                      for k in ("gear", "close", "cancel") for h in (False, True)}

        self.canvas = tk.Canvas(self.root, width=SIDE + MAIN, height=MAIN, bg=KEY,
                                highlightthickness=0, bd=0)
        self.canvas.pack()
        self.main_item = self.canvas.create_image(SIDE, 0, anchor="nw",
                                                  image=self.img["loading"][0])
        cx = SIDE // 2 + 1
        gap = SMALL / 2 + 2
        self.buttons = {
            "gear": self.canvas.create_image(cx, MAIN / 2 - gap, image=self.small[("gear", False)]),
            "close": self.canvas.create_image(cx, MAIN / 2 + gap, image=self.small[("close", False)]),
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

        if self.first_run:
            # 1ª execução: descobre se há GPU e mostra a tela de boas-vindas/escolha do modelo
            def detect() -> None:
                self._detect_gpu()

                def show() -> None:
                    self.state = "setup"  # bolinha "esperando escolha"; clique reabre a tela
                    self.render()
                    self.open_settings(first_run=True)
                self.call_soon(show)
            threading.Thread(target=detect, daemon=True).start()
        else:
            threading.Thread(target=self._load_model, args=(self.job,), daemon=True).start()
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
        if self.state == "downloading":
            img = frames[round(self.download_frac * DOWNLOAD_STEPS)]
        else:
            img = frames[self._frame % len(frames)]
        self.canvas.itemconfigure(self.main_item, image=img)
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
                    elif kind == "call":
                        payload()
        except queue.Empty:
            pass
        if len(self.img[self.state]) > 1 and self.state != "downloading":
            self._frame += 1
            frames = self.img[self.state]
            self.canvas.itemconfigure(self.main_item, image=frames[self._frame % len(frames)])
        self.root.after(50, self._poll)

    def open_settings(self, first_run: bool = False) -> None:
        if self.settings is not None:
            self.settings.win.lift()
            return
        if self.state in ("recording", "busy"):
            self.cancel()
        self.settings = SettingsWindow(self, first_run=first_run)
        self._sync_cancel_hotkey()

    def on_settings_closed(self) -> None:
        self.settings = None
        if self.model is None and self.state not in ("loading", "downloading", "error"):
            self.state = "setup"  # fechou a tela inicial sem escolher: clique reabre
        self.register_hotkeys()
        self.render()

    # lógica -----------------------------------------------------------------
    def call_soon(self, fn) -> None:
        """Executa fn na thread da interface (seguro chamar de outras threads)."""
        self.events.put(("call", fn))

    def _detect_gpu(self) -> None:
        if self.cuda_ok is None:
            import torch
            self.cuda_ok = torch.cuda.is_available()
            self.gpu_name = torch.cuda.get_device_name(0) if self.cuda_ok else ""

    def _load_model(self, job: int) -> None:
        import whisper

        self._detect_gpu()
        use_gpu = self.cuda_ok and self.cfg.get("use_gpu", True) and not self.args.cpu
        self.device = "cuda" if use_gpu else "cpu"
        model = self.cfg.get("model") or recommended_model(use_gpu)
        try:
            if not is_downloaded(model):  # 1ª execução: baixa mostrando o progresso
                print(f"Baixando modelo '{model}'…", flush=True)
                self.download_frac = 0.0
                self.events.put(("state", (job, "downloading", None)))

                def progress(done: int, total: int) -> None:
                    if total:
                        self.download_frac = done / total
                        self.call_soon(lambda: self.state == "downloading" and self.render())

                if not download_model(model, progress, lambda: job != self.job):
                    return  # cancelado (outro carregamento começou)
                self.events.put(("state", (job, "loading", None)))
            print(f"Carregando modelo '{model}' em {self.device}…", flush=True)
            self.model = whisper.load_model(model, device=self.device,
                                            download_root=str(MODELS_DIR))
        except Exception as exc:
            print(f"Erro ao carregar o modelo: {exc}", file=sys.stderr)
            self.events.put(("state", (job, "error", None)))
            return
        print("Modelo pronto.", flush=True)
        self.events.put(("state", (job, "idle", None)))

    def reload_model(self) -> None:
        if self.state in ("recording", "busy"):
            self.cancel()
        self.job += 1
        self.state = "loading"
        self.model = None
        self.render()

        def worker(job: int) -> None:
            import gc
            import torch
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            self._load_model(job)

        threading.Thread(target=worker, args=(self.job,), daemon=True).start()

    def toggle(self) -> None:
        if self.settings is not None:
            return
        if self.state == "error":  # clicar tenta de novo (ex.: estava sem internet)
            self.reload_model()
            return
        if self.state == "setup":
            self.open_settings(first_run=True)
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
    # sem config.json = primeira execução: o app mostra a tela de escolha do modelo
    App(cfg, args, first_run=not CONFIG_PATH.exists()).run()


if __name__ == "__main__":
    main()
