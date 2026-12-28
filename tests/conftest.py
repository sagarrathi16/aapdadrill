from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from backend.config import get_settings  # noqa: E402
from backend.main import create_app  # noqa: E402


@pytest.fixture()
def offline_settings(tmp_path):
    base = get_settings()
    return replace(
        base,
        db_path=tmp_path / "test.db",
        cache_dir=tmp_path / "cache",
        uploads_dir=tmp_path / "uploads",
        frontend_dist=tmp_path / "dist",
        fixtures_dir=ROOT / "data" / "fixtures",
        force_offline=True,
        offline_fallback=True,
        rate_limit_per_minute=1000,
        upload_limit_per_10min=1000,
    )


@pytest.fixture()
def live_mock_settings(tmp_path):
    base = get_settings()
    return replace(
        base,
        db_path=tmp_path / "live_test.db",
        cache_dir=tmp_path / "cache",
        uploads_dir=tmp_path / "uploads",
        frontend_dist=tmp_path / "dist",
        fixtures_dir=ROOT / "data" / "fixtures",
        sarvam_api_key="test-key-123",
        sarvam_tts_model="test-model-secret-xyz",
        sarvam_preview_docs_host="https://preview-secret-host.example.test/docs",
        force_offline=False,
        offline_fallback=True,
        rate_limit_per_minute=1000,
        upload_limit_per_10min=1000,
    )


@pytest.fixture()
def client(offline_settings):
    app = create_app(offline_settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def live_client(live_mock_settings):
    app = create_app(live_mock_settings)
    with TestClient(app) as test_client:
        yield test_client
