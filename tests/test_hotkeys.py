from whisper_local.core.hotkeys import HotkeyManager, is_valid_hotkey


class FakeKeyboard:
    def __init__(self):
        self.active = {}  # handle -> combo
        self._next = 0

    def add_hotkey(self, combo, callback, suppress=False):
        if combo == "invalido":
            raise ValueError("combinação inválida")
        self._next += 1
        self.active[self._next] = combo
        return self._next

    def remove_hotkey(self, handle):
        del self.active[handle]

    def parse_hotkey(self, combo):
        if combo == "invalido":
            raise ValueError
        return combo

    def unhook_all(self):
        self.active.clear()


def make():
    kb = FakeKeyboard()
    manager = HotkeyManager(lambda: None, lambda: None, kb=kb)
    manager.configure("ctrl+alt+space", "esc")
    return manager, kb


def test_update_is_idempotent():
    manager, kb = make()
    manager.update(toggle=True, cancel=False)
    manager.update(toggle=True, cancel=False)
    assert sorted(kb.active.values()) == ["ctrl+alt+space"]


def test_cancel_only_when_requested():
    manager, kb = make()
    manager.update(toggle=True, cancel=True)
    assert sorted(kb.active.values()) == ["ctrl+alt+space", "esc"]
    manager.update(toggle=True, cancel=False)
    assert sorted(kb.active.values()) == ["ctrl+alt+space"]
    manager.update(toggle=False, cancel=False)
    assert kb.active == {}


def test_configure_keeps_active_state_with_new_combos():
    manager, kb = make()
    manager.update(toggle=True, cancel=False)
    manager.configure("ctrl+alt+m", "f8")
    assert sorted(kb.active.values()) == ["ctrl+alt+m"]


def test_invalid_combo_does_not_crash():
    kb = FakeKeyboard()
    manager = HotkeyManager(lambda: None, lambda: None, kb=kb)
    manager.configure("invalido", "esc")
    manager.update(toggle=True, cancel=True)
    assert sorted(kb.active.values()) == ["esc"]


def test_is_valid_hotkey():
    kb = FakeKeyboard()
    assert is_valid_hotkey("ctrl+alt+m", kb=kb)
    assert not is_valid_hotkey("   ", kb=kb)
    assert not is_valid_hotkey("invalido", kb=kb)
