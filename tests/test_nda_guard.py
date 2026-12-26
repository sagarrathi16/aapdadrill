from __future__ import annotations

import subprocess
from pathlib import Path

from scripts import nda_guard

ROOT = Path(__file__).resolve().parent.parent


def _clear_secret_env(monkeypatch):
    monkeypatch.delenv("SARVAM_TTS_MODEL", raising=False)
    monkeypatch.delenv("SARVAM_PREVIEW_DOCS_HOST", raising=False)


def test_clean_workspace_passes(tmp_path, monkeypatch):
    _clear_secret_env(monkeypatch)
    (tmp_path / "README.md").write_text("AapdaDrill public readme", encoding="utf-8")
    violations, stats = nda_guard.run_guard(tmp_path, check_git=False)
    assert violations == []
    assert stats["violations"] == 0


def _fake_env_text() -> str:
    return (
        "SARVAM_TTS_MODEL" + "=" + "super-secret-model-123\n"
        "SARVAM_PREVIEW_DOCS_HOST" + "=" + "https://preview-secret.example.test/docs\n"
    )


def test_secret_in_source_fails(tmp_path, monkeypatch):
    _clear_secret_env(monkeypatch)
    (tmp_path / ".env").write_text(_fake_env_text(), encoding="utf-8")
    (tmp_path / "app.py").write_text("MODEL = 'super-secret-model-123'\n", encoding="utf-8")
    violations, _ = nda_guard.run_guard(tmp_path, check_git=False)
    assert any(v.key == "SARVAM_TTS_MODEL" for v in violations)


def test_dist_leak_fails(tmp_path, monkeypatch):
    _clear_secret_env(monkeypatch)
    (tmp_path / ".env").write_text(_fake_env_text(), encoding="utf-8")
    dist = tmp_path / "frontend" / "dist" / "assets"
    dist.mkdir(parents=True)
    (dist / "app.js").write_text("const host = 'preview-secret.example.test';", encoding="utf-8")
    violations, _ = nda_guard.run_guard(tmp_path, check_git=False)
    assert any(v.key == "SARVAM_PREVIEW_DOCS_HOST" for v in violations)


def test_tracked_env_fails(tmp_path, monkeypatch):
    _clear_secret_env(monkeypatch)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".env").write_text("SARVAM_TTS_MODEL" + "=" + "super-secret-model-123\n", encoding="utf-8")
    subprocess.run(["git", "add", "-f", ".env"], cwd=tmp_path, check=True)
    violations, _ = nda_guard.run_guard(tmp_path, check_git=True)
    assert any(v.key == "tracked-env" for v in violations)


def test_real_workspace_passes_nda_guard():
    violations, stats = nda_guard.run_guard(ROOT, check_git=False)
    assert violations == []
    assert stats["files_scanned"] > 10
