from __future__ import annotations

from dataclasses import replace

from fastapi.testclient import TestClient

from backend.main import create_app

POSTER_PATH = "data/fixtures/posters/grease_fire_poster.png"


def _two_instances(tmp_path, settings):
    app_a = create_app(
        replace(
            settings,
            db_path=tmp_path / "a.db",
            cache_dir=tmp_path / "cache_a",
            uploads_dir=tmp_path / "uploads_a",
        )
    )
    app_b = create_app(
        replace(
            settings,
            db_path=tmp_path / "b.db",
            cache_dir=tmp_path / "cache_b",
            uploads_dir=tmp_path / "uploads_b",
        )
    )
    return app_a, app_b


def test_run_token_recovers_on_fresh_instance(tmp_path, offline_settings):
    app_a, app_b = _two_instances(tmp_path, offline_settings)
    with TestClient(app_a) as a, TestClient(app_b) as b:
        start = a.post("/api/drills/grease-fire/start", json={})
        assert start.status_code == 200
        data = start.json()
        assert data["run_token"]

        respond = b.post(
            f"/api/drills/{data['run_id']}/respond",
            json={
                "rule_hash": data["rule_hash"],
                "action_text": "Turn off the stove and cover the pan with a metal lid",
                "response_time_ms": 2100,
                "language_code": "en-IN",
                "run_token": data["run_token"],
            },
        )
        assert respond.status_code == 200
        assert respond.json()["verdict"] == "SAFE_CORRECT"

        start2 = a.post("/api/drills/grease-fire/start", json={})
        data2 = start2.json()
        timeout = b.post(
            f"/api/drills/{data2['run_id']}/timeout",
            json={"rule_hash": data2["rule_hash"], "run_token": data2["run_token"]},
        )
        assert timeout.status_code == 200
        assert timeout.json()["verdict"] == "TIMED_OUT"


def test_tampered_run_token_is_rejected(tmp_path, offline_settings):
    app_a, app_b = _two_instances(tmp_path, offline_settings)
    with TestClient(app_a) as a, TestClient(app_b) as b:
        data = a.post("/api/drills/grease-fire/start", json={}).json()
        tampered = data["run_token"][:-2] + ("aa" if not data["run_token"].endswith("aa") else "bb")
        respond = b.post(
            f"/api/drills/{data['run_id']}/respond",
            json={
                "rule_hash": data["rule_hash"],
                "action_text": "Turn off the stove and cover the pan with a metal lid",
                "response_time_ms": 1000,
                "language_code": "en-IN",
                "run_token": tampered,
            },
        )
        assert respond.status_code == 404


def test_poster_token_recovers_across_instances(tmp_path, offline_settings):
    app_a, app_b = _two_instances(tmp_path, offline_settings)
    with TestClient(app_a) as a, TestClient(app_b) as b:
        with open(POSTER_PATH, "rb") as handle:
            upload = a.post(
                "/api/posters/upload",
                files={"file": ("grease_fire_poster.png", handle, "image/png")},
                data={"language_code": "en-IN"},
            )
        assert upload.status_code == 200
        poster = upload.json()["poster"]
        poster_token = upload.json()["poster_token"]
        assert poster_token

        verify = b.post(
            f"/api/posters/{poster['id']}/verify",
            json={
                "hazards": poster["hazards"],
                "critical_dos": poster["critical_dos"],
                "critical_donts": poster["critical_donts"],
                "verified_by": "trainee",
                "confirmed": True,
                "poster_token": poster_token,
            },
        )
        assert verify.status_code == 200
        verified_token = verify.json()["poster_token"]
        assert verified_token

        start = a.post(
            f"/api/posters/{poster['id']}/start",
            json={"poster_token": verified_token},
        )
        assert start.status_code == 200
        run = start.json()
        assert run["run_token"]

        respond = b.post(
            f"/api/drills/{run['run_id']}/respond",
            json={
                "rule_hash": run["rule_hash"],
                "action_text": "Turn off the stove, cover the pan with a metal lid, switch off the kitchen exhaust fan, and evacuate everyone and call 112",
                "response_time_ms": 2400,
                "language_code": "en-IN",
                "run_token": run["run_token"],
                "poster_token": verified_token,
            },
        )
        assert respond.status_code == 200
        assert respond.json()["verdict"] == "SAFE_CORRECT"
