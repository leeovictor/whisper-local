"""Monta as peças do app e liga umas às outras (único lugar que cria objetos)."""

from __future__ import annotations

import argparse
import logging
import tkinter as tk
from dataclasses import replace

from whisper_local import __version__, single_instance
from whisper_local.config import ConfigStore, RuntimeOptions, Settings
from whisper_local.core.autostart import Autostart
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
from whisper_local.ui.tray import TrayIcon
from whisper_local.ui.tray_model import (
    AUTOSTART, BUBBLE, CANCEL, QUIT, SETTINGS, TOGGLE, MenuItem, tray_icon_kind, tray_menu,
    tray_tooltip)

log = logging.getLogger(__name__)


class Application:
    """Coordena a bolinha, a janela de configurações, os atalhos e o controlador."""

    def __init__(self, paths: AppPaths, store: ConfigStore, settings: Settings,
                 options: RuntimeOptions, first_run: bool) -> None:
        self.store = store
        self.settings = settings
        self.options = options
        self.first_run = first_run
        self._quitting = False
        self.settings_window: SettingsWindow | None = None
        self.autostart = Autostart(paths.root)
        try:  # pasta movida com "Iniciar com o Windows" ligado: aponta para o local atual
            self.autostart.repair()
        except OSError:
            log.exception("Erro ao conferir o início automático")

        self.root = tk.Tk()
        self.root.report_callback_exception = self._on_tk_error
        try:  # ícone do microfone também nas janelas (configurações)
            self.root.iconbitmap(default=str(paths.icon))
        except tk.TclError:
            pass
        self.dispatcher = UiDispatcher(self.root)

        self.catalog = ModelCatalog(paths.models)
        self.recorder = Recorder()
        self.controller = DictationController(
            settings=settings,
            options=options,
            recorder=self.recorder,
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
            visible=settings.show_bubble,
        )
        self._sync_hotkeys()

        self.tray = TrayIcon(
            paths.icon,
            tray_tooltip(self.controller.state),
            menu_provider=self._tray_menu,
            on_command=lambda cmd: self.dispatcher.call_soon(lambda: self._on_tray_command(cmd)),
            on_second_instance=lambda: self.dispatcher.call_soon(self._on_second_instance),
        )
        self.tray.start()

    # eventos do controlador (ControllerListener) ------------------------------
    def state_changed(self, state: AppState) -> None:
        self.bubble.show(state)
        self._update_tray()
        self._sync_hotkeys()
        if state == AppState.SETUP and self.settings_window is None:
            # 1ª execução: tela de boas-vindas (sem roubar o foco se abriu pelo login)
            self.open_settings(steal_focus=not self.options.autostart)

    def download_progress(self, fraction: float) -> None:
        self.bubble.set_download_progress(fraction)
        self._update_tray()

    def warning(self, message: str) -> None:
        log.warning(message)
        self.tray.notify("Whisper Local", message)

    # bandeja ------------------------------------------------------------------
    def _update_tray(self) -> None:
        state = self.controller.state
        self.tray.update(tray_tooltip(state, self.controller.download_fraction),
                         tray_icon_kind(state))

    def _tray_menu(self) -> list[MenuItem]:
        """Chamado na thread da bandeja ao abrir o menu (só lê o estado)."""
        return tray_menu(self.controller.state, self.settings_window is not None,
                         self.bubble.visible, self.autostart.is_enabled())

    def _on_tray_command(self, command: str) -> None:
        if command == TOGGLE:
            self.primary_action()
        elif command == CANCEL:
            self.controller.cancel()
        elif command == BUBBLE:
            self.set_bubble_visible(not self.bubble.visible)
        elif command == SETTINGS:
            self.open_settings()
        elif command == AUTOSTART:
            self.set_autostart(not self.autostart.is_enabled())
        elif command == QUIT:
            self.quit()

    def _on_second_instance(self) -> None:
        """Alguém tentou abrir o app de novo: mostra a bolinha."""
        self.set_bubble_visible(True)

    # ações --------------------------------------------------------------------
    def primary_action(self) -> None:
        """Clique na bolinha ou atalho de gravar/parar."""
        if self.settings_window is not None:
            return
        if self.controller.state == AppState.SETUP:
            self.open_settings()
        else:
            self.controller.toggle()

    def set_bubble_visible(self, visible: bool) -> None:
        self.bubble.set_visible(visible)
        if self.settings.show_bubble != visible:
            self.settings = replace(self.settings, show_bubble=visible)
            self.store.save(self.settings)
        if self.settings_window is not None:
            self.settings_window.set_show_bubble(visible)

    def set_autostart(self, enabled: bool) -> None:
        try:
            self.autostart.set_enabled(enabled)
        except OSError:
            log.exception("Erro ao mudar o início automático")
            self.tray.notify("Whisper Local",
                             "Não foi possível mudar \"Iniciar com o Windows\".")
        if self.settings_window is not None:
            self.settings_window.set_autostart(self.autostart.is_enabled())

    def open_settings(self, steal_focus: bool = True) -> None:
        if self.settings_window is not None:
            self.settings_window.lift()
            return
        self.controller.cancel()  # não faz nada se não estiver gravando/transcrevendo
        self.settings_window = SettingsWindow(
            self.root,
            self.settings,
            self.controller.gpu,
            SettingsDeps(self.catalog, self.hotkeys, self.dispatcher.call_soon,
                         self.recorder.microphones),
            on_save=self._on_settings_saved,
            on_close=self._on_settings_closed,
            first_run=self.controller.state == AppState.SETUP,
            anchor=self.bubble.anchor(),
            autostart=self.autostart.is_enabled(),
            steal_focus=steal_focus,
        )
        self._sync_hotkeys()

    def _on_settings_saved(self, new: Settings, start_with_windows: bool) -> None:
        new = replace(new, position=self.settings.position)  # a bolinha pode ter sido movida
        self.settings = new
        self.store.save(new)
        self.hotkeys.configure(new.hotkey, new.cancel_hotkey)
        self.bubble.set_visible(new.show_bubble)
        if start_with_windows != self.autostart.is_enabled():
            self.set_autostart(start_with_windows)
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
        """Fecha o app por completo (descarta uma gravação em andamento)."""
        if self._quitting:
            return
        self._quitting = True
        self.controller.cancel()
        self.tray.stop()  # o ícone some na hora, sem ficar "fantasma"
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
    p.add_argument("--autostart", action="store_true", help=argparse.SUPPRESS)  # uso do login
    p.add_argument("--version", action="version", version=f"Whisper Local {__version__}")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    if not single_instance.acquire():
        return  # já há uma cópia aberta; ela foi avisada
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
                             trailing_space=args.trailing_space, autostart=args.autostart)
    Application(paths, store, settings, options, first_run).run()
