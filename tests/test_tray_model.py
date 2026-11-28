import pytest

from whisper_local.core.state import AppState
from whisper_local.ui.tray_model import (
    AUTOSTART, BUBBLE, CANCEL, QUIT, SEPARATOR, SETTINGS, TOGGLE, tray_icon_kind, tray_menu,
    tray_tooltip)

S = AppState


@pytest.mark.parametrize("state, text", [
    (S.LOADING, "Whisper Local: Carregando modelo"),
    (S.IDLE, "Whisper Local: Pronto"),
    (S.RECORDING, "Whisper Local: Gravando"),
    (S.TRANSCRIBING, "Whisper Local: Transcrevendo"),
    (S.SETUP, "Whisper Local: Escolha um modelo"),
    (S.ERROR, "Whisper Local: Erro ao carregar o modelo"),
])
def test_tooltip_per_state(state, text):
    assert tray_tooltip(state) == text


def test_tooltip_shows_download_percentage():
    assert tray_tooltip(S.DOWNLOADING, 0.426) == "Whisper Local: Baixando modelo (43%)"


def test_every_state_has_a_tooltip():
    for state in S:
        assert tray_tooltip(state).startswith("Whisper Local: ")


def test_icon_kind_per_state():
    assert tray_icon_kind(S.RECORDING) == "recording"
    assert tray_icon_kind(S.TRANSCRIBING) == "transcribing"
    for state in (S.IDLE, S.LOADING, S.DOWNLOADING, S.SETUP, S.ERROR):
        assert tray_icon_kind(state) == "normal"


def menu(state, settings_open=False, bubble=True, autostart=False):
    return {item.id: item for item in tray_menu(state, settings_open, bubble, autostart)}


def test_menu_has_all_items_in_order():
    ids = [i.id for i in tray_menu(S.IDLE, False, True, False) if i.id != SEPARATOR]
    assert ids == [TOGGLE, CANCEL, BUBBLE, SETTINGS, AUTOSTART, QUIT]


def test_toggle_label_and_enabled_per_state():
    assert menu(S.IDLE)[TOGGLE].label == "Gravar" and menu(S.IDLE)[TOGGLE].enabled
    assert menu(S.RECORDING)[TOGGLE].label == "Parar" and menu(S.RECORDING)[TOGGLE].enabled
    for state in (S.LOADING, S.DOWNLOADING, S.TRANSCRIBING):
        assert not menu(state)[TOGGLE].enabled
    for state in (S.SETUP, S.ERROR):  # faz o mesmo que clicar na bolinha
        assert menu(state)[TOGGLE].enabled


def test_toggle_disabled_with_settings_open():
    for state in (S.IDLE, S.RECORDING, S.SETUP, S.ERROR):
        assert not menu(state, settings_open=True)[TOGGLE].enabled


def test_cancel_is_always_listed_but_only_enabled_when_active():
    for state in S:
        assert menu(state)[CANCEL].enabled == (state in (S.RECORDING, S.TRANSCRIBING))


def test_checkable_items_reflect_values():
    m = menu(S.IDLE, bubble=False, autostart=True)
    assert not m[BUBBLE].checked and m[AUTOSTART].checked
    m = menu(S.IDLE, bubble=True, autostart=False)
    assert m[BUBBLE].checked and not m[AUTOSTART].checked


def test_settings_and_quit_are_always_enabled():
    for state in S:
        m = menu(state, settings_open=True)
        assert m[SETTINGS].enabled and m[QUIT].enabled
