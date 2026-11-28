"""Fluxo do ditado com dependências falsas (sem microfone, sem Whisper, sem Tk)."""

import numpy as np
import pytest

from whisper_local.config import RuntimeOptions, Settings
from whisper_local.core.audio_devices import DeviceChoice, NoMicrophoneError
from whisper_local.core.controller import DictationController
from whisper_local.core.recorder import SAMPLE_RATE
from whisper_local.core.state import AppState
from whisper_local.core.transcriber import GpuInfo

S = AppState
ONE_SECOND = np.zeros(SAMPLE_RATE, dtype=np.float32)


class FakeRecorder:
    def __init__(self, audio=ONE_SECOND, fail=False, choice=DeviceChoice(None)):
        self.audio, self.fail, self.choice, self.recording = audio, fail, choice, False
        self.requested = []  # microfones pedidos a cada start()

    def start(self, microphone=""):
        self.requested.append(microphone)
        if self.fail is True:
            raise OSError("não abriu")
        if self.fail:  # uma exceção específica
            raise self.fail
        self.recording = True
        return self.choice

    def stop(self):
        self.recording = False
        return self.audio


class FakeTranscriber:
    def __init__(self, text="olá mundo", gpu=True, fail_load=False):
        self.text, self.gpu, self.fail_load = text, gpu, fail_load
        self.loaded = False
        self.loads = []

    def detect_gpu(self):
        return GpuInfo(self.gpu, "GPU Falsa" if self.gpu else "")

    def load(self, name, use_gpu):
        if self.fail_load:
            raise RuntimeError("falhou")
        self.loads.append((name, use_gpu))
        self.loaded = True

    def transcribe(self, audio, language, fp16=False):
        return self.text


class FakeCatalog:
    def __init__(self, downloaded=("turbo", "small", "tiny")):
        self.downloaded = set(downloaded)

    @staticmethod
    def recommended(gpu):
        return "turbo" if gpu else "small"

    def is_downloaded(self, name):
        return name in self.downloaded

    def download(self, name, progress, cancelled):
        progress(50, 100)
        progress(100, 100)
        self.downloaded.add(name)
        return True


class Listener:
    def __init__(self):
        self.states, self.progress, self.warnings = [], [], []

    def state_changed(self, state):
        self.states.append(state)

    def download_progress(self, fraction):
        self.progress.append(fraction)

    def warning(self, message):
        self.warnings.append(message)


class Harness:
    """Controlador com execução em segundo plano controlada pelo teste."""

    def __init__(self, settings=None, options=None, recorder=None, transcriber=None,
                 catalog=None, paste_ok=True, auto_run=True):
        self.pasted = []
        self.pending = []
        self.auto_run = auto_run
        self.recorder = recorder or FakeRecorder()
        self.transcriber = transcriber or FakeTranscriber()
        self.catalog = catalog or FakeCatalog()

        def paste(text, delay):
            self.pasted.append(text)
            return paste_ok

        self.ctrl = DictationController(
            settings=settings or Settings(),
            options=options or RuntimeOptions(),
            recorder=self.recorder,
            transcriber=self.transcriber,
            catalog=self.catalog,
            paste=paste,
            dispatch=lambda fn: fn(),  # thread da interface = a do teste
            run_in_background=self._background,
        )
        self.listener = Listener()
        self.ctrl.add_listener(self.listener)

    def _background(self, fn):
        if self.auto_run:
            fn()
        else:
            self.pending.append(fn)

    def run_pending(self):
        while self.pending:
            self.pending.pop(0)()


def ready(**kwargs):
    h = Harness(**kwargs)
    h.ctrl.start(first_run=False)
    assert h.ctrl.state == S.IDLE
    return h


# --- carregamento ---------------------------------------------------------------
def test_start_loads_recommended_model_on_gpu():
    h = ready()
    assert h.transcriber.loads == [("turbo", True)]
    assert h.ctrl.gpu == GpuInfo(True, "GPU Falsa")


def test_force_cpu_uses_cpu_recommendation():
    h = ready(options=RuntimeOptions(force_cpu=True))
    assert h.transcriber.loads == [("small", False)]


def test_missing_model_is_downloaded_with_progress():
    h = Harness(settings=Settings(model="base"))
    h.ctrl.start(first_run=False)
    assert h.listener.states == [S.DOWNLOADING, S.LOADING, S.IDLE]
    assert h.listener.progress == [0.5, 1.0]
    assert h.transcriber.loads == [("base", True)]


def test_load_failure_goes_to_error_and_click_retries():
    transcriber = FakeTranscriber(fail_load=True)
    h = Harness(transcriber=transcriber)
    h.ctrl.start(first_run=False)
    assert h.ctrl.state == S.ERROR
    transcriber.fail_load = False
    h.ctrl.toggle()
    assert h.ctrl.state == S.IDLE


def test_first_run_waits_for_setup_without_loading():
    h = Harness()
    h.ctrl.start(first_run=True)
    assert h.ctrl.state == S.SETUP
    assert h.ctrl.gpu.available
    assert h.transcriber.loads == []
    h.ctrl.toggle()  # na tela inicial o clique é tratado pela interface
    assert h.ctrl.state == S.SETUP
    h.ctrl.apply_settings(Settings(model="tiny"))
    assert h.ctrl.state == S.IDLE
    assert h.transcriber.loads == [("tiny", True)]


def test_apply_settings_reloads_only_when_model_or_gpu_change():
    h = ready()
    h.ctrl.apply_settings(Settings(hotkey="f9"))
    assert len(h.transcriber.loads) == 1
    h.ctrl.apply_settings(Settings(hotkey="f9", use_gpu=False))
    assert h.transcriber.loads[-1] == ("small", False)


# --- ditado ---------------------------------------------------------------------
def test_record_transcribe_and_paste():
    h = ready()
    h.ctrl.toggle()
    assert h.ctrl.state == S.RECORDING and h.recorder.recording
    h.ctrl.toggle()
    assert h.ctrl.state == S.IDLE
    assert h.pasted == ["olá mundo "]
    assert h.listener.states[-3:] == [S.RECORDING, S.TRANSCRIBING, S.IDLE]


def test_no_trailing_space_option():
    h = ready(options=RuntimeOptions(trailing_space=False))
    h.ctrl.toggle()
    h.ctrl.toggle()
    assert h.pasted == ["olá mundo"]


def test_short_recording_is_not_transcribed():
    h = ready(recorder=FakeRecorder(audio=np.zeros(100, dtype=np.float32)))
    h.ctrl.toggle()
    h.ctrl.toggle()
    assert h.ctrl.state == S.IDLE
    assert h.pasted == []


def test_empty_text_is_not_pasted():
    h = ready(transcriber=FakeTranscriber(text=""))
    h.ctrl.toggle()
    h.ctrl.toggle()
    assert h.pasted == []


def test_microphone_error_keeps_idle():
    h = ready(recorder=FakeRecorder(fail=True))
    h.ctrl.toggle()
    assert h.ctrl.state == S.IDLE
    assert h.listener.warnings == ["Não foi possível abrir o microfone."]


def test_no_microphone_warns_and_keeps_idle():
    h = ready(recorder=FakeRecorder(fail=NoMicrophoneError()))
    h.ctrl.toggle()
    assert h.ctrl.state == S.IDLE
    assert h.listener.warnings == [
        "Nenhum microfone encontrado. Conecte um microfone e tente de novo."]
    h.recorder.fail = False  # conectou um microfone: grava normalmente
    h.ctrl.toggle()
    assert h.ctrl.state == S.RECORDING


def test_recording_uses_the_chosen_microphone():
    h = ready(settings=Settings(microphone="Headset"))
    h.ctrl.toggle()
    assert h.recorder.requested == ["Headset"]
    assert h.listener.warnings == []


def test_missing_microphone_falls_back_with_warning():
    h = ready(settings=Settings(microphone="Headset"),
              recorder=FakeRecorder(choice=DeviceChoice(None, fell_back=True)))
    h.ctrl.toggle()
    assert h.ctrl.state == S.RECORDING
    assert h.listener.warnings == [
        "Microfone 'Headset' não encontrado. Usando o padrão do Windows."]
    assert h.ctrl.settings.microphone == "Headset"  # a escolha continua salva


def test_changing_only_the_microphone_does_not_reload_the_model():
    h = ready()
    h.ctrl.apply_settings(Settings(microphone="Headset"))
    assert len(h.transcriber.loads) == 1
    h.ctrl.toggle()
    assert h.recorder.requested == ["Headset"]


def test_cancel_while_recording():
    h = ready()
    h.ctrl.toggle()
    h.ctrl.cancel()
    assert h.ctrl.state == S.IDLE
    assert not h.recorder.recording
    assert h.pasted == []


def test_cancel_during_transcription_discards_result():
    h = ready()
    h.auto_run = False
    h.ctrl.toggle()
    h.ctrl.toggle()
    assert h.ctrl.state == S.TRANSCRIBING
    h.ctrl.cancel()
    assert h.ctrl.state == S.IDLE
    h.run_pending()  # a transcrição termina depois do cancelamento
    assert h.pasted == []
    assert h.ctrl.state == S.IDLE


def test_new_recording_after_cancel_is_not_affected_by_old_job():
    h = ready()
    h.auto_run = False
    h.ctrl.toggle()
    h.ctrl.toggle()
    h.ctrl.cancel()
    h.ctrl.toggle()  # nova gravação
    h.run_pending()  # resultado antigo chega agora
    assert h.ctrl.state == S.RECORDING
    assert h.pasted == []


def test_cancel_when_idle_does_nothing():
    h = ready()
    before = list(h.listener.states)
    h.ctrl.cancel()
    assert h.listener.states == before


def test_reload_while_recording_cancels_first():
    h = ready()
    h.ctrl.toggle()
    h.ctrl.reload()
    assert not h.recorder.recording
    assert h.ctrl.state == S.IDLE
    assert len(h.transcriber.loads) == 2


def test_invalid_transition_raises():
    h = ready()
    with pytest.raises(ValueError):
        h.ctrl._set_state(S.TRANSCRIBING)
