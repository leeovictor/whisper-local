import numpy as np
import pytest

from whisper_local.core.state import AppState
from whisper_local.ui.bubble_art import bubble_frame, small_button
from whisper_local.ui.theme import KEY_RGB, MAIN, SMALL


@pytest.mark.parametrize("state", list(AppState))
def test_every_state_draws_a_round_bubble(state):
    im = bubble_frame(state, 0.5)
    assert im.size == (MAIN, MAIN)
    assert im.getpixel((0, 0)) == KEY_RGB  # canto transparente
    assert im.getpixel((MAIN // 2, MAIN // 2 - MAIN // 3)) != KEY_RGB  # dentro da bolinha


def test_recording_is_red_and_idle_is_not():
    point = (MAIN // 2 - MAIN // 4, MAIN // 2 + MAIN // 4)  # área da bolinha fora do microfone
    r, g, b = bubble_frame(AppState.RECORDING).getpixel(point)
    assert r > 200 and g < 120
    r, g, b = bubble_frame(AppState.IDLE).getpixel(point)
    assert r < 100


def test_download_ring_grows():
    def colored(im):
        px = np.asarray(im)
        return int(((px[..., 2] > 200) & (px[..., 0] < 150)).sum())  # azul do progresso
    assert colored(bubble_frame(AppState.DOWNLOADING, 0.8)) > colored(
        bubble_frame(AppState.DOWNLOADING, 0.2))


@pytest.mark.parametrize("kind", ["gear", "close", "cancel"])
def test_small_buttons(kind):
    assert small_button(kind).size == (SMALL, SMALL)
    assert small_button(kind, hover=True).size == (SMALL, SMALL)
