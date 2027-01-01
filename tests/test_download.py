"""Tests for download helpers that do not hit the network."""

from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DOWNLOAD_SCRIPT = REPO_ROOT / "data" / "download_owid.py"


def _load_download_module():
    spec = importlib.util.spec_from_file_location("download_owid", DOWNLOAD_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_sha256_file(tmp_path: Path):
    download = _load_download_module()
    path = tmp_path / "sample.txt"
    payload = b"owid-covid-snapshot"
    path.write_bytes(payload)
    assert download.sha256_file(path) == hashlib.sha256(payload).hexdigest()
