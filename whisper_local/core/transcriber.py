"""Tudo que envolve PyTorch e o modelo do Whisper: GPU, carregar e transcrever."""

from __future__ import annotations

import gc
import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class GpuInfo:
    available: bool
    name: str = ""


class Transcriber:
    def __init__(self, models_dir: Path) -> None:
        self.models_dir = models_dir
        self._model = None
        self._gpu: GpuInfo | None = None
        self.device = "cpu"
        self.model_name = ""

    @property
    def loaded(self) -> bool:
        return self._model is not None

    def detect_gpu(self) -> GpuInfo:
        """Detecta GPU NVIDIA com CUDA (resultado guardado; importar o torch é lento)."""
        if self._gpu is None:
            import torch
            ok = torch.cuda.is_available()
            self._gpu = GpuInfo(ok, torch.cuda.get_device_name(0) if ok else "")
        return self._gpu

    def load(self, name: str, use_gpu: bool) -> None:
        import whisper

        self.unload()
        self.device = "cuda" if use_gpu and self.detect_gpu().available else "cpu"
        log.info("Carregando modelo '%s' em %s…", name, self.device)
        self._model = whisper.load_model(name, device=self.device,
                                         download_root=str(self.models_dir))
        self.model_name = name
        log.info("Modelo pronto.")

    def unload(self) -> None:
        if self._model is None:
            return
        self._model = None
        gc.collect()
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def transcribe(self, audio: np.ndarray, language: str, fp16: bool = False) -> str:
        if self._model is None:
            raise RuntimeError("nenhum modelo carregado")
        result = self._model.transcribe(
            audio,
            language=language or None,
            fp16=self.device == "cuda" and fp16,
            condition_on_previous_text=False,
        )
        return result["text"].strip()
