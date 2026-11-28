"""Captura de áudio do microfone."""

from __future__ import annotations

import logging

import numpy as np
import sounddevice as sd

from whisper_local.core.audio_devices import (
    DeviceChoice, InputDevice, choose_device, list_microphones)

log = logging.getLogger(__name__)

SAMPLE_RATE = 16000  # Whisper espera áudio mono de 16 kHz


class Recorder:
    def __init__(self) -> None:
        self._chunks: list[np.ndarray] = []
        self._stream: sd.InputStream | None = None

    def _callback(self, indata, frames, time_info, status) -> None:
        self._chunks.append(indata[:, 0].copy())

    def refresh(self) -> list[InputDevice]:
        """Relê os dispositivos do Windows (o PortAudio guarda a lista de quando abriu).

        Só reinicia o PortAudio se não houver gravação aberta.
        """
        if self._stream is None:
            try:
                sd._terminate()
                sd._initialize()
            except Exception:
                log.exception("Erro ao atualizar a lista de microfones")
        apis = [api["name"] for api in sd.query_hostapis()]
        return [InputDevice(i, d["name"], apis[d["hostapi"]])
                for i, d in enumerate(sd.query_devices()) if d["max_input_channels"] > 0]

    def microphones(self) -> list[str]:
        return list_microphones(self.refresh())

    def _open(self, device: int | None) -> None:
        extra = sd.WasapiSettings(auto_convert=True) if device is not None else None
        stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                                device=device, extra_settings=extra, callback=self._callback)
        try:
            stream.start()
        except Exception:
            stream.close()
            raise
        self._stream = stream

    def start(self, microphone: str = "") -> DeviceChoice:
        """Começa a gravar. Devolve o dispositivo usado (com `fell_back` se caiu no padrão)."""
        choice = choose_device(self.refresh(), microphone)
        self._chunks = []
        if choice.index is not None:
            try:
                self._open(choice.index)
                return choice
            except Exception:
                log.exception("Erro ao abrir o microfone '%s'; usando o padrão", microphone)
                choice = DeviceChoice(None, fell_back=True)
        self._open(None)
        return choice

    def stop(self) -> np.ndarray:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        chunks, self._chunks = self._chunks, []
        if not chunks:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(chunks)
