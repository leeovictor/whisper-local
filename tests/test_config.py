import json

from whisper_local.config import ConfigStore, Settings


def test_missing_file_returns_defaults(tmp_path):
    store = ConfigStore(tmp_path / "config.json")
    assert not store.exists()
    assert store.load() == Settings()


def test_roundtrip(tmp_path):
    store = ConfigStore(tmp_path / "config.json")
    original = Settings(hotkey="ctrl+alt+m", model="small", use_gpu=False, position=[10, 20])
    store.save(original)
    assert store.exists()
    assert store.load() == original


def test_invalid_json_returns_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("{ isto não é json", encoding="utf-8")
    assert ConfigStore(path).load() == Settings()


def test_unknown_keys_and_wrong_types_are_ignored(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"hotkey": "f9", "antiga": 1, "use_gpu": "sim",
                                "restore_clipboard_delay": 2}), encoding="utf-8")
    s = ConfigStore(path).load()
    assert s.hotkey == "f9"
    assert s.use_gpu is True  # valor inválido: mantém o padrão
    assert s.restore_clipboard_delay == 2.0 and isinstance(s.restore_clipboard_delay, float)


def test_reads_file_with_bom(tmp_path):
    # o setup.ps1 (Windows PowerShell) pode gravar com BOM
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"model": "base"}), encoding="utf-8-sig")
    assert ConfigStore(path).load().model == "base"
