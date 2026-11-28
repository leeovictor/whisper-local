"""Catálogo de modelos do Whisper e download com verificação de integridade.

É o único lugar que usa a API interna do whisper (`whisper._MODELS`).
"""

from __future__ import annotations

import hashlib
import logging
import os
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

log = logging.getLogger(__name__)

ProgressFn = Callable[[int, int], None]  # (bytes baixados, total)
CancelledFn = Callable[[], bool]


@dataclass(frozen=True)
class ModelInfo:
    name: str
    size_mb: int  # tamanho aproximado do download
    description: str


MODELS: tuple[ModelInfo, ...] = (
    ModelInfo("tiny", 75, "Muito rápido · menos preciso"),
    ModelInfo("base", 142, "Rápido · precisão básica"),
    ModelInfo("small", 466, "Equilibrado · bom sem GPU"),
    ModelInfo("medium", 1500, "Preciso · lento sem GPU"),
    ModelInfo("turbo", 1600, "Quase tão bom quanto o large, rápido"),
    ModelInfo("large", 2900, "Máxima precisão · pesado"),
)


def _default_url_lookup(name: str) -> str:
    import whisper  # importado aqui: carregar o torch é lento
    return whisper._MODELS[name]


class ModelCatalog:
    def __init__(self, models_dir: Path,
                 url_lookup: Callable[[str], str] = _default_url_lookup,
                 opener: Callable = urllib.request.urlopen) -> None:
        self.models_dir = models_dir
        self._url = url_lookup
        self._open = opener
        self.models = MODELS

    def info(self, name: str) -> ModelInfo:
        return next(m for m in self.models if m.name == name)

    @staticmethod
    def recommended(gpu: bool) -> str:
        return "turbo" if gpu else "small"

    def path(self, name: str) -> Path:
        return self.models_dir / os.path.basename(self._url(name))

    def is_downloaded(self, name: str) -> bool:
        return self.path(name).exists()

    def download(self, name: str, progress: ProgressFn, cancelled: CancelledFn) -> bool:
        """Baixa o modelo conferindo o SHA-256 (que faz parte da URL, como no whisper).

        Retorna False se foi interrompido por cancelled(); levanta exceção em erro.
        Nunca deixa arquivo parcial para trás.
        """
        url = self._url(name)
        expected = url.split("/")[-2]
        dest = self.path(name)
        tmp = dest.with_name(dest.name + ".part")
        self.models_dir.mkdir(parents=True, exist_ok=True)
        sha = hashlib.sha256()
        ok = False
        try:
            with self._open(url, timeout=30) as resp, open(tmp, "wb") as f:
                total = int(resp.headers.get("Content-Length") or 0)
                done = 0
                while chunk := resp.read(1 << 20):
                    if cancelled():
                        log.info("Download de '%s' interrompido.", name)
                        return False
                    f.write(chunk)
                    sha.update(chunk)
                    done += len(chunk)
                    progress(done, total)
            if sha.hexdigest() != expected:
                raise RuntimeError("arquivo baixado está corrompido (SHA-256 não confere)")
            tmp.replace(dest)
            ok = True
            log.info("Modelo '%s' baixado.", name)
            return True
        finally:
            if not ok and tmp.exists():
                tmp.unlink()
