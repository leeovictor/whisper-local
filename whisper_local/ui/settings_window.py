"""Janela de configurações (e tela de boas-vindas na primeira execução).

Recebe as configurações atuais e devolve as novas por `on_save`; não conhece o resto
do app. Quem decide o que fazer com elas (salvar, recarregar o modelo) é o app.
"""

from __future__ import annotations

import logging
import threading
import time
import tkinter as tk
from dataclasses import dataclass, replace
from typing import Callable

from whisper_local.config import Settings
from whisper_local.core.hotkeys import HotkeyManager, is_valid_hotkey
from whisper_local.core.models import ModelCatalog
from whisper_local.core.transcriber import GpuInfo
from whisper_local.ui import theme as t

log = logging.getLogger(__name__)

HOTKEY_FIELDS = (("hotkey", "Gravar / parar"), ("cancel_hotkey", "Cancelar"))
DEFAULT_MICROPHONE = "Padrão do Windows"


def microphone_options(saved: str, connected: list[str]) -> list[tuple[str, str]]:
    """Pares (texto mostrado, valor salvo). Um microfone salvo que não está conectado
    continua na lista, marcado como desconectado, para não se perder ao salvar."""
    options = [(DEFAULT_MICROPHONE, ""), *((name, name) for name in connected)]
    if saved and saved not in connected:
        options.append((f"{saved} (desconectado)", saved))
    return options


def format_size(mb: float) -> str:
    return f"{mb / 1000:.1f} GB" if mb >= 1000 else f"{mb:.0f} MB"


@dataclass
class SettingsDeps:
    catalog: ModelCatalog
    hotkeys: HotkeyManager
    dispatch: Callable[[Callable[[], None]], None]
    microphones: Callable[[], list[str]]


class SettingsWindow:
    def __init__(
        self,
        parent: tk.Misc,
        settings: Settings,
        gpu: GpuInfo | None,
        deps: SettingsDeps,
        on_save: Callable[[Settings, bool], None],
        on_close: Callable[[], None],
        first_run: bool = False,
        anchor: tuple[int, int] | None = None,
        autostart: bool = False,
        steal_focus: bool = True,
    ) -> None:
        self._settings = settings
        self._gpu = gpu
        self._catalog = deps.catalog
        self._hotkeys = deps.hotkeys
        self._dispatch = deps.dispatch
        self._on_save = on_save
        self._on_close = on_close
        self.first_run = first_run
        self._steal_focus = steal_focus  # False ao abrir sozinho no login
        self.values = {key: getattr(settings, key) for key, _ in HOTKEY_FIELDS}
        self.capturing: str | None = None
        self.downloading = False
        self._cancel_download = False

        self.win = tk.Toplevel(parent)
        self.win.title("Bem-vindo ao Whisper Local" if first_run else "Configurações")
        self.win.configure(bg=t.BG, padx=16, pady=14)
        self.win.resizable(False, False)
        self.win.attributes("-topmost", True)
        self.win.protocol("WM_DELETE_WINDOW", self.close)

        if first_run:
            self._build_welcome()
        self._build_hotkeys()
        self._build_microphone(deps.microphones)
        self._build_general(autostart)
        self._build_gpu()
        self._build_models()
        self._build_footer()
        self._refresh_models()
        self._place(anchor)

    # construção ---------------------------------------------------------------
    def _build_welcome(self) -> None:
        tk.Label(self.win, text="Bem-vindo!", fg="white", bg=t.BG,
                 font=(t.FONT, 14, "bold"), anchor="w").pack(fill="x")
        tk.Label(self.win, text="Antes de começar, escolha o modelo de transcrição. "
                                "O recomendado já está selecionado para o seu computador; "
                                "ele será baixado uma única vez. Você pode mudar isso depois "
                                "na engrenagem ⚙ da bolinha ou no ícone do Whisper Local perto do relógio "
                                "(clique duplo).",
                 fg=t.MUTED, bg=t.BG, font=(t.FONT, 9), anchor="w", justify="left",
                 wraplength=440).pack(fill="x", pady=(2, 6))

    def _build_hotkeys(self) -> None:
        box = self._section("Atalhos")
        self.labels: dict[str, tk.Label] = {}
        self.buttons: dict[str, tk.Button] = {}
        for row, (key, title) in enumerate(HOTKEY_FIELDS):
            tk.Label(box, text=title, fg=t.FG, bg=t.PANEL, font=(t.FONT, 9),
                     anchor="w", width=14).grid(row=row, column=0, sticky="w", pady=3)
            lbl = tk.Label(box, text=self.values[key], fg="white", bg=t.FIELD,
                           font=(t.MONO, 10), width=20, anchor="w", padx=6, pady=3)
            lbl.grid(row=row, column=1, padx=6)
            btn = self._button(box, "Alterar", lambda k=key: self.capture(k))
            btn.grid(row=row, column=2)
            self.labels[key], self.buttons[key] = lbl, btn

    def _build_microphone(self, list_microphones: Callable[[], list[str]]) -> None:
        box = self._section("Microfone")
        try:
            connected = list_microphones()
        except Exception:
            log.exception("Erro ao listar os microfones")
            connected = []
        self._mic_values = dict(microphone_options(self._settings.microphone, connected))
        current = next(label for label, value in self._mic_values.items()
                       if value == self._settings.microphone)
        self.mic_var = tk.StringVar(value=current)
        self.mic_menu = tk.OptionMenu(box, self.mic_var, *self._mic_values)
        self.mic_menu.configure(
            fg=t.FG, bg=t.FIELD, activebackground=t.BUTTON_ACTIVE, activeforeground="white",
            highlightthickness=0, relief="flat", bd=0, font=(t.FONT, 9), anchor="w",
            width=48, cursor="hand2")
        self.mic_menu["menu"].configure(
            fg=t.FG, bg=t.FIELD, activebackground=t.ACCENT, activeforeground="white",
            font=(t.FONT, 9), bd=0)
        self.mic_menu.pack(anchor="w")

    def _build_general(self, autostart: bool) -> None:
        box = self._section("Geral")
        self.bubble_var = tk.BooleanVar(value=self._settings.show_bubble)
        self.autostart_var = tk.BooleanVar(value=autostart)
        self._checks = []
        for text, var in (("Mostrar bolinha na tela", self.bubble_var),
                          ("Iniciar com o Windows", self.autostart_var)):
            check = tk.Checkbutton(
                box, text=text, variable=var, fg=t.FG, bg=t.PANEL, selectcolor=t.FIELD,
                activebackground=t.PANEL, activeforeground=t.FG, font=(t.FONT, 9),
                anchor="w")
            check.pack(anchor="w")
            self._checks.append(check)

    def set_show_bubble(self, value: bool) -> None:
        """O app avisa quando a opção muda pelo menu da bandeja."""
        self.bubble_var.set(value)

    def set_autostart(self, value: bool) -> None:
        self.autostart_var.set(value)

    def _build_gpu(self) -> None:
        box = self._section("Processamento")
        gpu_ok = bool(self._gpu and self._gpu.available)
        self.gpu_var = tk.BooleanVar(value=self._settings.use_gpu and gpu_ok)
        if self._gpu is None:
            text = "Usar GPU  (verificando… aguarde o modelo carregar)"
        elif gpu_ok:
            text = f"Usar GPU  ({self._gpu.name})"
        else:
            text = "Usar GPU  (nenhuma GPU NVIDIA compatível)"
        self.gpu_chk = tk.Checkbutton(
            box, text=text, variable=self.gpu_var, command=self._refresh_models,
            fg=t.FG, bg=t.PANEL, selectcolor=t.FIELD, activebackground=t.PANEL,
            activeforeground=t.FG, font=(t.FONT, 9), anchor="w",
            state="normal" if gpu_ok else "disabled", disabledforeground=t.DISABLED)
        self.gpu_chk.pack(anchor="w")

    def _build_models(self) -> None:
        box = self._section("Modelo de transcrição")
        current = self._settings.model or self._catalog.recommended(self.gpu_var.get())
        self.model_var = tk.StringVar(value=current)
        self.model_rows: dict[str, tuple[tk.Radiobutton, tk.Label, tk.Label]] = {}
        for row, info in enumerate(self._catalog.models):
            rb = tk.Radiobutton(
                box, text=info.name, value=info.name, variable=self.model_var,
                command=self._refresh_models, fg=t.FG, bg=t.PANEL, selectcolor=t.FIELD,
                activebackground=t.PANEL, activeforeground=t.FG,
                font=(t.FONT, 9, "bold"), anchor="w", width=8)
            rb.grid(row=row, column=0, sticky="w")
            tk.Label(box, text=info.description, fg=t.MUTED, bg=t.PANEL, font=(t.FONT, 9),
                     anchor="w", width=32).grid(row=row, column=1, sticky="w")
            tag = tk.Label(box, text="", fg=t.WARNING, bg=t.PANEL,
                           font=(t.FONT, 8, "bold"), anchor="w", width=13)
            tag.grid(row=row, column=2, sticky="w")
            status = tk.Label(box, text="", bg=t.PANEL, font=(t.FONT, 8), anchor="e", width=8)
            status.grid(row=row, column=3, sticky="e")
            self.model_rows[info.name] = (rb, tag, status)

    def _build_footer(self) -> None:
        self.progress = tk.Canvas(self.win, height=6, bg=t.PANEL, highlightthickness=0)
        self.progress_bar = self.progress.create_rectangle(0, 0, 0, 6, fill=t.ACCENT, width=0)
        self.hint = tk.Label(self.win, text="", fg=t.MUTED, bg=t.BG, font=(t.FONT, 8),
                             anchor="w", justify="left", wraplength=440)
        self.hint.pack(fill="x", pady=(10, 8))
        bar = tk.Frame(self.win, bg=t.BG)
        bar.pack(fill="x")
        self.reset_btn = self._button(bar, "Padrão", self.reset)
        self.reset_btn.pack(side="left")
        self.save_btn = self._button(bar, "Salvar", self.save, primary=True)
        self.save_btn.pack(side="right")
        self.cancel_btn = self._button(bar, "Cancelar", self.close)
        self.cancel_btn.pack(side="right", padx=6)

    def _place(self, anchor: tuple[int, int] | None) -> None:
        self.win.update_idletasks()
        w, h = self.win.winfo_width(), self.win.winfo_height()
        sw, sh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        if self.first_run or anchor is None:  # centralizado na tela
            x, y = (sw - w) // 2, (sh - h) // 3
        else:  # perto da bolinha
            x = min(anchor[0], sw - w - 10)
            y = anchor[1] - h - 40
            if y < 10:
                y = anchor[1] + t.MAIN + 10
        self.win.geometry(f"+{max(x, 10)}+{max(y, 10)}")
        if self._steal_focus:
            self.win.focus_force()

    def _section(self, title: str) -> tk.Frame:
        tk.Label(self.win, text=title, fg=t.FG, bg=t.BG, font=(t.FONT, 10, "bold"),
                 anchor="w").pack(fill="x", pady=(6, 4))
        frame = tk.Frame(self.win, bg=t.PANEL, padx=10, pady=8)
        frame.pack(fill="x")
        return frame

    @staticmethod
    def _button(parent, text, command, primary=False) -> tk.Button:
        return tk.Button(parent, text=text, command=command, width=9, fg="white",
                         bg=t.ACCENT if primary else t.BUTTON,
                         activebackground=t.ACCENT_ACTIVE if primary else t.BUTTON_ACTIVE,
                         activeforeground="white", relief="flat", bd=0, pady=3,
                         font=(t.FONT, 9), cursor="hand2")

    def lift(self) -> None:
        self.win.lift()
        self.win.focus_force()

    # modelos ------------------------------------------------------------------
    def _refresh_models(self) -> None:
        recommended = self._catalog.recommended(self.gpu_var.get())
        for name, (rb, tag, status) in self.model_rows.items():
            downloaded = self._catalog.is_downloaded(name)
            tag.configure(text="★ recomendado" if name == recommended else "")
            size = format_size(self._catalog.info(name).size_mb)
            status.configure(text="baixado" if downloaded else size,
                             fg=t.SUCCESS if downloaded else t.MUTED)
            rb.configure(fg=t.WARNING if name == recommended else t.FG)
        selected = self.model_var.get()
        selected_ok = self._catalog.is_downloaded(selected)
        if self.first_run:
            save_text = "Começar" if selected_ok else "Baixar e começar"
        else:
            save_text = "Salvar"
        self.save_btn.configure(text=save_text, width=max(9, len(save_text) + 2))
        if not self.downloading:
            if selected_ok:
                self.hint.configure(text="", fg=t.MUTED)
            else:
                size = format_size(self._catalog.info(selected).size_mb)
                self.hint.configure(
                    text=f"O modelo '{selected}' ainda não foi baixado ({size}). "
                         f"Ele será baixado ao clicar em {save_text}.", fg=t.MUTED)

    # atalhos ------------------------------------------------------------------
    def capture(self, key: str) -> None:
        if self.capturing or self.downloading:
            return
        self.capturing = key
        self.labels[key].configure(text="pressione…", fg=t.WARNING)
        for b in self.buttons.values():
            b.configure(state="disabled")
        self._hotkeys.capture(
            lambda combo: self._dispatch(lambda: self._on_captured(key, combo)))

    def _on_captured(self, key: str, combo: str) -> None:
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
        defaults = Settings()
        for key, _ in HOTKEY_FIELDS:
            self.values[key] = getattr(defaults, key)
            self.labels[key].configure(text=self.values[key], fg="white")
        self.mic_var.set(DEFAULT_MICROPHONE)
        self.bubble_var.set(defaults.show_bubble)
        self.autostart_var.set(False)
        self.gpu_var.set(bool(self._gpu and self._gpu.available))
        self.model_var.set(self._catalog.recommended(self.gpu_var.get()))
        self._refresh_models()

    # salvar -------------------------------------------------------------------
    def save(self) -> None:
        if self.downloading or self.capturing:
            return
        toggle, cancel = self.values["hotkey"], self.values["cancel_hotkey"]
        if not (is_valid_hotkey(toggle) and is_valid_hotkey(cancel)):
            self.hint.configure(text="Atalho inválido.", fg=t.DANGER)
            return
        if toggle == cancel:
            self.hint.configure(text="Os dois atalhos precisam ser diferentes.", fg=t.DANGER)
            return
        model = self.model_var.get()
        if not self._catalog.is_downloaded(model):
            self._start_download(model)
            return
        self._apply()

    def _result(self) -> Settings:
        use_gpu = self._settings.use_gpu
        if self._gpu is not None:  # só muda a GPU se já sabemos se ela existe
            use_gpu = bool(self.gpu_var.get())
        return replace(self._settings, hotkey=self.values["hotkey"],
                       cancel_hotkey=self.values["cancel_hotkey"],
                       model=self.model_var.get(), use_gpu=use_gpu,
                       microphone=self._mic_values[self.mic_var.get()],
                       show_bubble=bool(self.bubble_var.get()))

    def _apply(self) -> None:
        result = self._result()
        autostart = bool(self.autostart_var.get())
        self._destroy()
        self._on_save(result, autostart)

    # download -----------------------------------------------------------------
    def _set_busy(self, busy: bool) -> None:
        self.downloading = busy
        state = "disabled" if busy else "normal"
        widgets = [*self.buttons.values(), self.save_btn, self.reset_btn, self.gpu_chk,
                   self.mic_menu, *self._checks,
                   *(row[0] for row in self.model_rows.values())]
        for widget in widgets:
            widget.configure(state=state)
        if not busy and not (self._gpu and self._gpu.available):
            self.gpu_chk.configure(state="disabled")
        self.cancel_btn.configure(text="Parar" if busy else "Cancelar")

    def _start_download(self, model: str) -> None:
        self._cancel_download = False
        self._set_busy(True)
        self.progress.pack(fill="x", before=self.hint, pady=(10, 0))
        self.hint.configure(text=f"Baixando '{model}'…", fg=t.MUTED)
        total_mb = self._catalog.info(model).size_mb
        last = [0.0]

        def progress(done: int, total: int) -> None:
            now = time.time()
            if now - last[0] < 0.1 and done != total:
                return
            last[0] = now
            fraction = done / total if total else 0
            text = (f"Baixando '{model}'…  {done / 1e6:.0f} de "
                    f"{(total / 1e6) if total else total_mb:.0f} MB  ({fraction:.0%})")
            self._dispatch(lambda: self._show_progress(fraction, text))

        def worker() -> None:
            try:
                ok = self._catalog.download(model, progress, lambda: self._cancel_download)
                error = None
            except Exception as exc:
                ok, error = False, exc
            self._dispatch(lambda: self._download_done(ok, error))

        threading.Thread(target=worker, daemon=True, name="model-download").start()

    def _show_progress(self, fraction: float, text: str) -> None:
        if not self.win.winfo_exists():
            return
        width = self.progress.winfo_width()
        self.progress.coords(self.progress_bar, 0, 0, width * fraction, 6)
        self.hint.configure(text=text)

    def _download_done(self, ok: bool, error: Exception | None) -> None:
        if not self.win.winfo_exists():
            return
        self._set_busy(False)
        self.progress.pack_forget()
        self._refresh_models()
        if ok:
            self._apply()
        elif error:
            log.error("Erro ao baixar modelo: %s", error)
            self.hint.configure(text=f"Erro ao baixar: {error}", fg=t.DANGER)
        else:
            self.hint.configure(text="Download interrompido.", fg=t.MUTED)

    # fechar -------------------------------------------------------------------
    def close(self) -> None:
        if self.capturing:
            return  # espera terminar a captura
        if self.downloading:
            self._cancel_download = True  # o botão vira "Parar" durante o download
            return
        self._destroy()

    def _destroy(self) -> None:
        self.win.destroy()
        self._on_close()
