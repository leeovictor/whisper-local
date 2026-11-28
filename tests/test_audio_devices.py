import pytest

from whisper_local.core.audio_devices import (
    WASAPI, DeviceChoice, InputDevice, NoMicrophoneError, choose_device, list_microphones)

DEVICES = [
    InputDevice(1, "Microfone (Headset H371 Stere", "MME"),  # nome cortado pela MME
    InputDevice(2, "Microfone (Webcam)", "MME"),
    InputDevice(5, "Microfone (Headset H371 Stereo)", "DirectSound"),
    InputDevice(9, "Microfone (Headset H371 Stereo)", WASAPI),
    InputDevice(10, "Microfone (Webcam)", WASAPI),
    InputDevice(11, "Microfone (Webcam)", WASAPI),  # repetido
    InputDevice(14, "Microfone (Headset H371 Stereo)", "Windows WDM-KS"),
]


def test_list_has_only_wasapi_without_duplicates_in_order():
    assert list_microphones(DEVICES) == ["Microfone (Headset H371 Stereo)", "Microfone (Webcam)"]


def test_list_is_empty_without_devices():
    assert list_microphones([]) == []


def test_empty_choice_uses_windows_default():
    assert choose_device(DEVICES, "") == DeviceChoice(None, False)


def test_known_microphone_uses_its_wasapi_index():
    assert choose_device(DEVICES, "Microfone (Webcam)") == DeviceChoice(10, False)


def test_missing_microphone_falls_back_to_default():
    assert choose_device(DEVICES, "Microfone (USB)") == DeviceChoice(None, True)


def test_name_only_on_other_apis_is_not_found():
    assert choose_device(DEVICES, "Microfone (Headset H371 Stere") == DeviceChoice(None, True)


@pytest.mark.parametrize("wanted", ["", "Microfone (Webcam)"])
def test_no_input_device_raises(wanted):
    with pytest.raises(NoMicrophoneError):
        choose_device([], wanted)
