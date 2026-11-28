"""Monta as peças do app e liga umas às outras (único lugar que cria objetos)."""

from __future__ import annotations

import argparse
import logging
import tkinter as tk
from dataclasses import replace

from whisper_local import __version__
from whisper_local.config import ConfigStore, RuntimeOptions, Settings
from whisper_local.core.controller import DictationController
from whisper_local.core.hotkeys import HotkeyManager
from whisper_local.core.models import ModelCatalog
from whisper_local.core.paste import paste_text
from whisper_local.core.recorder import Recorder
from whisper_local.core.state import ACTIVE_STATES, AppState
from whisper_local.core.transcriber import Transcriber
from whisper_local.logging_setup import setup_logging
from whisper_local.paths import AppPaths
from whisper_local.ui.bubble import BubbleCallbacks, BubbleWindow
from whisper_local.ui.dispatcher import UiDispatcher
from whisper_local.ui.settings_window import SettingsDeps, SettingsWindow

log = logging.getLogger(__name__)


class Application:
    """Coordena a bolinha, a janela de configurações, os atalhos e o controlador."""

    def __init__(self, paths: AppPaths, store: ConfigStore, settings: Settings,
                 options: RuntimeOptions, first_run: bool) -> None:
        self.store = store
        self.settings = settings
        self.first_run = first_run
        self.settings_window: SettingsWindow | None = None

        self.root = tk.Tk()
        self.root.report_callback_exception = self._on_tk_error
        try:  # ícone do microfone também nas janelas (configurações)
            self.root.iconbitmap(default=str(paths.icon))
        except tk.TclError:
            pass
        self.dispatcher = UiDispatcher(self.root)

        self.catalog = ModelCatalog(paths.models)
        self.controller = DictationController(
            settings=settings,
            options=options,
            recorder=Recorder(),
            transcriber=Transcriber(paths.models),
            catalog=self.catalog,
            paste=paste_text,
            dispatch=self.dispatcher.call_soon,
        )
        self.controller.add_listener(self)

        self.hotkeys = HotkeyManager(
            on_toggle=lambda: self.dispatcher.call_soon(self.primary_action),
            on_cancel=lambda: self.dispatcher.call_soon(self.controller.cancel),
        )
        self.hotkeys.configure(settings.hotkey, settings.cancel_hotkey)

        self.bubble = BubbleWindow(
            self.root,
            BubbleCallbacks(
                on_click=self.primary_action,
                on_settings=self.open_settings,
                on_close=self.quit,
                on_cancel=self.controller.cancel,
                on_moved=self._on_bubble_moved,
            ),
            position=tuple(settings.position) if settings.position else None,
        )
        self._sync_hotkeys()

    # eventos do controlador (ControllerListener) ------------------------------
    def state_changed(self, state: AppState) -> None:
        self.bubble.show(state)
        self._sync_hotkeys()
        if state == AppState.SETUP and self.settings_window is None:
            self.open_settings()  # 1ª execução: tela de boas-vindas

    def download_progress(self, fraction: float) -> None:
        self.bubble.set_download_progress(fraction)

    # ações --------------------------------------------------------------------
    def primary_action(self) -> None:
        """Clique na bolinha ou atalho de gravar/parar."""
        if self.settings_window is not None:
            return
        if self.controller.state == AppState.SETUP:
            self.open_settings()
        else:
            self.controller.toggle()

    def open_settings(self) -> None:
        if self.settings_window is not None:
            self.settings_window.lift()
            return
        self.controller.cancel()  # não faz nada se não estiver gravando/transcrevendo
        self.settings_window = SettingsWindow(
            self.root,
            self.settings,
            self.controller.gpu,
            SettingsDeps(self.catalog, self.hotkeys, self.dispatcher.call_soon),
            on_save=self._on_settings_saved,
            on_close=self._on_settings_closed,
            first_run=self.controller.state == AppState.SETUP,
            anchor=self.bubble.anchor(),
        )
        self._sync_hotkeys()

    def _on_settings_saved(self, new: Settings) -> None:
        self.settings = new
        self.store.save(new)
        self.hotkeys.configure(new.hotkey, new.cancel_hotkey)
        self.controller.apply_settings(new)

    def _on_settings_closed(self) -> None:
        self.settings_window = None
        self._sync_hotkeys()

    def _on_bubble_moved(self, x: int, y: int) -> None:
        self.settings = replace(self.settings, position=[x, y])
        self.store.save(self.settings)

    def _sync_hotkeys(self) -> None:
        """Atalhos ficam desligados com a janela de configurações aberta;
        o de cancelar só existe durante gravação/transcrição."""
        open_window = self.settings_window is not None
        self.hotkeys.update(
            toggle=not open_window,
            cancel=not open_window and self.controller.state in ACTIVE_STATES,
        )

    def _on_tk_error(self, exc_type, exc, tb) -> None:
        log.error("Erro na interface", exc_info=(exc_type, exc, tb))

    # ciclo de vida ------------------------------------------------------------
    def run(self) -> None:
        self.controller.start(first_run=self.first_run)
        self.root.mainloop()

    def quit(self) -> None:
        self.hotkeys.shutdown()
        self.root.destroy()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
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
    p.add_argument("--version", action="version", version=f"Whisper Local {__version__}")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    paths = AppPaths.default()
    log_file = setup_logging(paths.logs)
    log.info("Whisper Local %s iniciando (log: %s)", __version__, log_file)

    store = ConfigStore(paths.config)
    first_run = not store.exists()  # sem config.json: mostra a tela de boas-vindas
    settings = store.load()
    overrides = {key: getattr(args, key)
                 for key in ("model", "language", "hotkey", "cancel_hotkey")
                 if getattr(args, key) is not None}
    settings = replace(settings, **overrides)
    options = RuntimeOptions(force_cpu=args.cpu, fp16=args.fp16,
                             trailing_space=args.trailing_space)
    Application(paths, store, settings, options, first_run).run()
