from whisper_local.core.state import ALLOWED_TRANSITIONS, AppState, can_transition

S = AppState


def test_every_state_has_rules():
    assert set(ALLOWED_TRANSITIONS) == set(AppState)


def test_main_flow_is_allowed():
    flow = [S.LOADING, S.IDLE, S.RECORDING, S.TRANSCRIBING, S.IDLE]
    assert all(can_transition(a, b) for a, b in zip(flow, flow[1:]))


def test_cannot_skip_steps():
    assert not can_transition(S.IDLE, S.TRANSCRIBING)
    assert not can_transition(S.SETUP, S.RECORDING)
    assert not can_transition(S.RECORDING, S.LOADING)  # precisa cancelar antes
