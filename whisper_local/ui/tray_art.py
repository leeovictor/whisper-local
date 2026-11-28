"""Imagens do ícone da bandeja com Pillow (funções puras)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from whisper_local.ui.bubble_art import FILL, RING, draw_mic
from whisper_local.core.state import AppState
from whisper_local.ui.theme import SS

RECORDING_RED = FILL[AppState.RECORDING]
AMBER = RING[AppState.TRANSCRIBING]
OUTLINE = FILL[AppState.IDLE]


def _base_icon(icon_path: Path, size: int) -> Image.Image:
    """O ícone do app no tamanho pedido (usa o menor tamanho do .ico que for >= size)."""
    ico = Image.open(icon_path)
    sizes = sorted(s[0] for s in ico.ico.sizes() if s[0] == s[1])
    chosen = next((s for s in sizes if s >= size), sizes[-1])
    ico.size = (chosen, chosen)
    im = ico.convert("RGBA")
    if chosen != size:
        im = im.resize((size, size), Image.LANCZOS)
    return im


def _recording_icon(size: int) -> Image.Image:
    big = size * SS
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, big - 1, big - 1], fill=RECORDING_RED + (255,))
    draw_mic(d, big / 2, big / 2, big * 0.022, (255, 255, 255, 255))
    return im.resize((size, size), Image.LANCZOS)


def _transcribing_icon(icon_path: Path, size: int) -> Image.Image:
    big = size * SS
    im = _base_icon(icon_path, size).resize((big, big), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    r = big * 0.24
    cx = cy = big - r - big * 0.02
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=AMBER + (255,),
              outline=OUTLINE + (255,), width=max(1, round(big * 0.04)))
    return im.resize((size, size), Image.LANCZOS)


def tray_image(kind: str, size: int, icon_path: Path) -> Image.Image:
    """Imagem RGBA do ícone da bandeja: 'normal', 'recording' ou 'transcribing'."""
    if kind == "recording":
        return _recording_icon(size)
    if kind == "transcribing":
        return _transcribing_icon(icon_path, size)
    return _base_icon(icon_path, size)
