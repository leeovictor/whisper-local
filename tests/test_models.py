import hashlib
import io

import pytest

from whisper_local.core.models import ModelCatalog

DATA = b"modelo-falso" * 100_000  # ~1,2 MB: mais de um bloco de 1 MB
SHA = hashlib.sha256(DATA).hexdigest()


class FakeResponse(io.BytesIO):
    def __init__(self, data: bytes) -> None:
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data))}


def make_catalog(tmp_path, data=DATA, sha=SHA):
    url = f"https://exemplo/models/{sha}/tiny.pt"
    return ModelCatalog(tmp_path / "models", url_lookup=lambda name: url,
                        opener=lambda u, timeout: FakeResponse(data))


def test_recommended():
    assert ModelCatalog.recommended(gpu=True) == "turbo"
    assert ModelCatalog.recommended(gpu=False) == "small"


def test_info_lists_all_models(tmp_path):
    catalog = make_catalog(tmp_path)
    names = [m.name for m in catalog.models]
    assert names == ["tiny", "base", "small", "medium", "turbo", "large"]
    assert catalog.info("turbo").size_mb > catalog.info("tiny").size_mb


def test_download_ok_reports_progress(tmp_path):
    catalog = make_catalog(tmp_path)
    progress = []
    assert not catalog.is_downloaded("tiny")
    assert catalog.download("tiny", lambda d, t: progress.append((d, t)), lambda: False)
    assert catalog.is_downloaded("tiny")
    assert catalog.path("tiny").read_bytes() == DATA
    assert progress[-1] == (len(DATA), len(DATA))
    assert len(progress) >= 2


def test_download_with_wrong_checksum_fails_and_cleans_up(tmp_path):
    catalog = make_catalog(tmp_path, sha="0" * 64)
    with pytest.raises(RuntimeError, match="SHA-256"):
        catalog.download("tiny", lambda d, t: None, lambda: False)
    assert not catalog.is_downloaded("tiny")
    assert list((tmp_path / "models").iterdir()) == []


def test_cancelled_download_leaves_nothing(tmp_path):
    catalog = make_catalog(tmp_path)
    assert catalog.download("tiny", lambda d, t: None, lambda: True) is False
    assert list((tmp_path / "models").iterdir()) == []
