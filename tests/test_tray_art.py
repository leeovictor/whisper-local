import numpy as np
import pytest

from whisper_local.paths import AppPaths
from whisper_local.ui.tray_art import tray_image

ICON = AppPaths.default().icon
KINDS = ["normal", "recording", "transcribing"]


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("size", [16, 20, 24, 32])
def test_images_are_rgba_squares(kind, size):
    im = tray_image(kind, size, ICON)
    assert im.mode == "RGBA" and im.size == (size, size)


def test_recording_differs_from_normal_and_is_red():
    normal = np.asarray(tray_image("normal", 32, ICON)).astype(int)
    rec = np.asarray(tray_image("recording", 32, ICON)).astype(int)
    assert np.abs(normal - rec).sum() > 0
    r, g, b, a = rec[6, 16]  # dentro do disco, fora do microfone
    assert r > 200 and g < 120 and a == 255


def test_transcribing_differs_from_normal_with_amber_dot():
    normal = np.asarray(tray_image("normal", 32, ICON)).astype(int)
    busy = np.asarray(tray_image("transcribing", 32, ICON)).astype(int)
    assert np.abs(normal - busy).sum() > 0
    r, g, b, a = busy[25, 25]
    assert r > 200 and 120 < g < 200 and b < 80
