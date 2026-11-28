from pathlib import Path

from whisper_local.core.autostart import APPROVED_KEY, RUN_KEY, VALUE_NAME, Autostart


class FakeKey:
    def __init__(self, values):
        self.values = values

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeWinreg:
    """Registro em memória com a parte do winreg que o Autostart usa."""

    HKEY_CURRENT_USER = "HKCU"
    KEY_READ = 1
    KEY_SET_VALUE = 2
    REG_SZ = 1

    def __init__(self):
        self.keys: dict[str, dict] = {}

    def OpenKey(self, root, path, reserved, access):
        if path not in self.keys:
            raise FileNotFoundError(path)
        return FakeKey(self.keys[path])

    def CreateKey(self, root, path):
        return FakeKey(self.keys.setdefault(path, {}))

    def QueryValueEx(self, key, name):
        if name not in key.values:
            raise FileNotFoundError(name)
        return key.values[name], self.REG_SZ

    def SetValueEx(self, key, name, reserved, kind, value):
        key.values[name] = value

    def DeleteValue(self, key, name):
        if name not in key.values:
            raise FileNotFoundError(name)
        del key.values[name]


def make(tmp_path, folder="app"):
    root = tmp_path / folder
    root.mkdir(exist_ok=True)
    (root / "run.py").write_text("", encoding="utf-8")
    reg = FakeWinreg()
    python = Path("C:/py/pythonw.exe")
    return Autostart(root, python=python, registry=reg), reg, root


def test_command_uses_pythonw_run_py_and_flag(tmp_path):
    auto, _, root = make(tmp_path)
    assert auto.command() == f'"{Path("C:/py/pythonw.exe")}" "{root / "run.py"}" --autostart'


def test_disabled_by_default(tmp_path):
    auto, _, _ = make(tmp_path)
    assert not auto.is_enabled()


def test_enable_then_disable(tmp_path):
    auto, reg, _ = make(tmp_path)
    auto.enable()
    assert auto.is_enabled()
    assert reg.keys[RUN_KEY][VALUE_NAME] == auto.command()
    auto.disable()
    assert not auto.is_enabled()
    assert VALUE_NAME not in reg.keys[RUN_KEY]


def test_disable_without_anything_registered_is_harmless(tmp_path):
    auto, _, _ = make(tmp_path)
    auto.disable()
    assert not auto.is_enabled()


def test_disabled_in_task_manager_shows_as_off(tmp_path):
    auto, reg, _ = make(tmp_path)
    auto.enable()
    reg.keys[APPROVED_KEY] = {VALUE_NAME: bytes([3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])}
    assert not auto.is_enabled()
    assert VALUE_NAME in reg.keys[RUN_KEY]  # o valor continua lá


def test_approved_by_task_manager_is_enabled(tmp_path):
    auto, reg, _ = make(tmp_path)
    auto.enable()
    reg.keys[APPROVED_KEY] = {VALUE_NAME: bytes([2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])}
    assert auto.is_enabled()


def test_enable_again_clears_the_disabled_mark(tmp_path):
    auto, reg, _ = make(tmp_path)
    auto.enable()
    reg.keys[APPROVED_KEY] = {VALUE_NAME: bytes([3] + [0] * 11)}
    auto.enable()
    assert auto.is_enabled()


def test_repair_points_to_new_folder_when_old_one_is_gone(tmp_path):
    old, reg, old_root = make(tmp_path, "old")
    old.enable()
    (old_root / "run.py").unlink()  # a pasta foi movida
    new_root = tmp_path / "new"
    new_root.mkdir()
    (new_root / "run.py").write_text("", encoding="utf-8")
    moved = Autostart(new_root, python=Path("C:/py/pythonw.exe"), registry=reg)
    assert moved.repair()
    assert reg.keys[RUN_KEY][VALUE_NAME] == moved.command()


def test_repair_keeps_registered_path_that_still_exists(tmp_path):
    first, reg, _ = make(tmp_path, "first")
    first.enable()
    second_root = tmp_path / "second"
    second_root.mkdir()
    second = Autostart(second_root, python=Path("C:/py/pythonw.exe"), registry=reg)
    assert not second.repair()
    assert reg.keys[RUN_KEY][VALUE_NAME] == first.command()


def test_repair_does_nothing_when_not_registered(tmp_path):
    auto, reg, _ = make(tmp_path)
    assert not auto.repair()
    assert RUN_KEY not in reg.keys
