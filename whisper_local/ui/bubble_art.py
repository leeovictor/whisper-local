"""Desenho da bolinha e dos botões com Pillow (funções puras, com anti-aliasing)."""

from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

from whisper_local.core.state import AppState
from whisper_local.ui.theme import D, KEY_RGB, MAIN, SMALL, SS, UI_SCALE

S = AppState
FILL = {
    S.LOADING: (75, 85, 99),
    S.DOWNLOADING: (75, 85, 99),
    S.SETUP: (75, 85, 99),
    S.ERROR: (75, 85, 99),
    S.IDLE: (31, 41, 55),
    S.RECORDING: (239, 68, 68),
    S.TRANSCRIBING: (31, 41, 55),
}
RING = {
    S.LOADING: (156, 163, 175),
    S.TRANSCRIBING: (245, 158, 11),
    S.RECORDING: (252, 165, 165),
    S.DOWNLOADING: (96, 165, 250),
    S.ERROR: (239, 68, 68),
}
TRACK = (55, 65, 81)
DIM_STATES = {S.LOADING, S.DOWNLOADING, S.SETUP, S.ERROR}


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


def draw_mic(d: ImageDraw.ImageDraw, cx: float, cy: float, u: float, color) -> None:
    w = 2.6 * u
    d.rounded_rectangle([cx - 5.5 * u, cy - 13 * u, cx + 5.5 * u, cy + 3 * u],
                        radius=5.5 * u, fill=color)
    d.arc([cx - 10 * u, cy - 9 * u, cx + 10 * u, cy + 7.5 * u], 0, 180, fill=color,
          width=int(w))
    d.line([cx, cy + 7.5 * u, cx, cy + 12.5 * u], fill=color, width=int(w))
    d.rounded_rectangle([cx - 5.5 * u, cy + 11.3 * u, cx + 5.5 * u, cy + 13.9 * u],
                        radius=1.3 * u, fill=color)


def bubble_frame(state: AppState, t: float = 0.0) -> Image.Image:
    """Imagem da bolinha. `t` em [0, 1]: fase da animação, ou fração baixada (DOWNLOADING)."""
    im, d = _canvas(MAIN)
    c = MAIN * SS / 2
    r = D * SS / 2
    if state == S.RECORDING:  # anel pulsando
        grow = (0.5 - abs(t - 0.5)) * 2  # 0→1→0
        rr = r + (2 + 4 * grow) * SS * UI_SCALE
        d.ellipse([c - rr, c - rr, c + rr, c + rr], fill=RING[state])
    d.ellipse([c - r, c - r, c + r, c + r], fill=FILL[state])
    rr = r + 4 * SS * UI_SCALE
    ring = [c - rr, c - rr, c + rr, c + rr]
    ring_w = round(3 * SS * UI_SCALE)
    if state in (S.TRANSCRIBING, S.LOADING):  # arco girando em volta
        start = t * 360
        d.arc(ring, start, start + 100, fill=RING[state], width=ring_w)
    elif state in (S.DOWNLOADING, S.SETUP):  # anel que vai se completando
        d.arc(ring, 0, 360, fill=TRACK, width=ring_w)
        if state == S.DOWNLOADING and t > 0:
            d.arc(ring, -90, -90 + 360 * t, fill=RING[state], width=ring_w)
    elif state == S.ERROR:
        d.arc(ring, 0, 360, fill=RING[state], width=ring_w)
    mic_color = (156, 163, 175) if state in DIM_STATES else (255, 255, 255)
    draw_mic(d, c, c, SS * D / 52, mic_color)
    return _finish(im, MAIN)


def small_button(kind: str, hover: bool = False) -> Image.Image:
    """Botões laterais: 'gear', 'close' ou 'cancel'."""
    im, d = _canvas(SMALL)
    s = SMALL * SS
    fill = (75, 85, 99) if hover else (55, 65, 81)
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
