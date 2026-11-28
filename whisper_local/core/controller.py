"""Máquina de estados do ditado: gravar → transcrever → colar, com cancelamento.

Não depende de interface gráfica. Todas as dependências chegam pelo construtor,
o que permite testar o fluxo com versões falsas (ver tests/test_controller.py).

Regras de thread:
  - os métodos públicos (toggle, cancel, reload, ...) são chamados na thread da interface;
  - o trabalho pesado roda via `run_in_background`;
  - resultados voltam para a thread da interface via `dispatch`.
Cada gravação/carregamento recebe um número de "job"; resultados de um job que já foi
cancelado ou substituído são descartados.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import replace
from typing import Callable, Protocol

import numpy as np

from whisper_local.config import RuntimeOptions, Settings
from whisper_local.core.audio_devices import DeviceChoice, NoMicrophoneError
from whisper_local.core.recorder import SAMPLE_RATE
from whisper_local.core.state import ACTIVE_STATES, AppState, can_transition
from whisper_local.core.transcriber import GpuInfo

log = logging.getLogger(__name__)

MIN_AUDIO_SECONDS = 0.3


class RecorderLike(Protocol):
    def start(self, microphone: str) -> DeviceChoice: ...
    def stop(self) -> np.ndarray: ...


class TranscriberLike(Protocol):
    loaded: bool
    def detect_gpu(self) -> GpuInfo: ...
    def load(self, name: str, use_gpu: bool) -> None: ...
    def transcribe(self, audio: np.ndarray, language: str, fp16: bool = False) -> str: ...


class CatalogLike(Protocol):
    def recommended(self, gpu: bool) -> str: ...
    def is_downloaded(self, name: str) -> bool: ...
    def download(self, name: str, progress, cancelled) -> bool: ...


class ControllerListener(Protocol):
    def state_changed(self, state: AppState) -> None: ...
    def download_progress(self, fraction: float) -> None: ...
    def warning(self, message: str) -> None: ...


def _run_in_thread(fn: Callable[[], None]) -> None:
    threading.Thread(target=fn, daemon=True).start()


class DictationController:
    def __init__(
        self,
        settings: Settings,
        options: RuntimeOptions,
        recorder: RecorderLike,
        transcriber: TranscriberLike,
        catalog: CatalogLike,
        paste: Callable[[str, float], bool],
        dispatch: Callable[[Callable[[], None]], None],
        run_in_background: Callable[[Callable[[], None]], None] = _run_in_thread,
    ) -> None:
        self.settings = settings
        self.options = options
        self._recorder = recorder
        self._transcriber = transcriber
        self._catalog = catalog
        self._paste = paste
        self._dispatch = dispatch
        self._background = run_in_background
        self._listeners: list[ControllerListener] = []
        self._job = 0
        self.state = AppState.LOADING
        self.gpu: GpuInfo | None = None
        self.download_fraction = 0.0

    # observadores -------------------------------------------------------------
    def add_listener(self, listener: ControllerListener) -> None:
        self._listeners.append(listener)

    def _set_state(self, new: AppState) -> None:
        if new == self.state:
            return
        if not can_transition(self.state, new):
            raise ValueError(f"transição inválida: {self.state.name} -> {new.name}")
        self.state = new
        for listener in self._listeners:
            listener.state_changed(new)

    def _post(self, job: int, fn: Callable[[], None]) -> None:
        """Executa fn na thread da interface, se o job ainda for o atual."""
        def run() -> None:
            if job == self._job:
                fn()
        self._dispatch(run)

    def _new_job(self) -> int:
        self._job += 1
        return self._job

    # início e modelo ----------------------------------------------------------
    def start(self, first_run: bool) -> None:
        """Na 1ª execução só detecta a GPU e espera a escolha do modelo (SETUP)."""
        if not first_run:
            self.reload()
            return
        job = self._new_job()

        def detect() -> None:
            gpu = self._transcriber.detect_gpu()

            def done() -> None:
                self.gpu = gpu
                self._set_state(AppState.SETUP)
            self._post(job, done)

        self._background(detect)

    def apply_settings(self, new: Settings) -> None:
        """Aplica configurações salvas; recarrega o modelo se modelo/GPU mudaram."""
        old = self.settings
        self.settings = replace(new)
        model_changed = (old.model, old.use_gpu) != (new.model, new.use_gpu)
        if model_changed or not self._transcriber.loaded:
            self.reload()

    def reload(self) -> None:
        if self.state in ACTIVE_STATES:
            self.cancel()
        job = self._new_job()
        self._set_state(AppState.LOADING)
        self._background(lambda: self._load(job))

    def _load(self, job: int) -> None:
        try:
            gpu = self._transcriber.detect_gpu()
            self._dispatch(lambda: setattr(self, "gpu", gpu))
            use_gpu = gpu.available and self.settings.use_gpu and not self.options.force_cpu
            model = self.settings.model or self._catalog.recommended(use_gpu)
            if not self._catalog.is_downloaded(model):
                self._post(job, lambda: self._set_state(AppState.DOWNLOADING))

                def progress(done: int, total: int) -> None:
                    if total:
                        fraction = done / total
                        self._post(job, lambda: self._notify_progress(fraction))

                if not self._catalog.download(model, progress, lambda: job != self._job):
                    return  # substituído por outro carregamento
                self._post(job, lambda: self._set_state(AppState.LOADING))
            self._transcriber.load(model, use_gpu)
        except Exception:
            log.exception("Erro ao carregar o modelo")
            self._post(job, lambda: self._set_state(AppState.ERROR))
            return
        self._post(job, lambda: self._set_state(AppState.IDLE))

    def _warn(self, message: str) -> None:
        for listener in self._listeners:
            listener.warning(message)

    def _notify_progress(self, fraction: float) -> None:
        self.download_fraction = fraction
        for listener in self._listeners:
            listener.download_progress(fraction)

    # ditado -------------------------------------------------------------------
    def toggle(self) -> None:
        """Ação principal (clique na bolinha ou atalho)."""
        if self.state == AppState.ERROR:  # tenta de novo (ex.: estava sem internet)
            self.reload()
        elif self.state == AppState.IDLE:
            try:
                choice = self._recorder.start(self.settings.microphone)
            except NoMicrophoneError:
                log.warning("Nenhum microfone encontrado")
                self._warn("Nenhum microfone encontrado. Conecte um microfone e tente de novo.")
                return
            except Exception:
                log.exception("Erro ao abrir o microfone")
                self._warn("Não foi possível abrir o microfone.")
                return
            if choice.fell_back:
                log.warning("Microfone '%s' não encontrado; usando o padrão",
                            self.settings.microphone)
                self._warn(f"Microfone '{self.settings.microphone}' não encontrado. "
                           "Usando o padrão do Windows.")
            self._new_job()
            self._set_state(AppState.RECORDING)
        elif self.state == AppState.RECORDING:
            audio = self._recorder.stop()
            log.info("Áudio gravado: %.1fs", audio.size / SAMPLE_RATE)
            self._set_state(AppState.TRANSCRIBING)
            job = self._job
            self._background(lambda: self._transcribe(audio, job))

    def cancel(self) -> None:
        if self.state == AppState.RECORDING:
            self._recorder.stop()
        elif self.state != AppState.TRANSCRIBING:
            return
        self._new_job()  # a transcrição em andamento (se houver) será descartada
        self._set_state(AppState.IDLE)
        log.info("Cancelado.")

    def _transcribe(self, audio: np.ndarray, job: int) -> None:
        def finish(msg: str | None = None) -> None:
            if msg:
                log.info(msg)
            self._post(job, lambda: self._set_state(AppState.IDLE))

        if audio.size < SAMPLE_RATE * MIN_AUDIO_SECONDS:
            finish("Gravação muito curta")
            return
        try:
            t0 = time.time()
            text = self._transcriber.transcribe(audio, self.settings.language, self.options.fp16)
        except Exception:
            log.exception("Erro na transcrição")
            finish()
            return
        if job != self._job:
            log.info("[descartado] %s", text)
            return
        log.info("[%.1fs] %s", time.time() - t0, text)
        if not text:
            finish("Nada reconhecido")
            return
        suffix = " " if self.options.trailing_space else ""
        if not self._paste(text + suffix, self.settings.restore_clipboard_delay):
            finish("Erro ao colar (área de transferência)")
            return
        finish()
