from __future__ import annotations

import numpy as np

from backend import audio_dsp
from backend.config import get_settings

POSTER_PATH = "data/fixtures/posters/grease_fire_poster.png"


def _upload(client, filename: str = "grease_fire_poster.png"):
    with open(POSTER_PATH, "rb") as handle:
        response = client.post(
            "/api/posters/upload",
            files={"file": (filename, handle, "image/png")},
            data={"language_code": "en-IN"},
        )
    assert response.status_code == 200, response.text
    return response.json()["poster"]


def _verify(client, poster_id: str):
    poster = client.get(f"/api/posters/{poster_id}").json()["poster"]
    response = client.post(
        f"/api/posters/{poster_id}/verify",
        json={
            "hazards": poster["hazards"],
            "critical_dos": poster["critical_dos"],
            "critical_donts": poster["critical_donts"],
            "verified_by": "trainee",
            "confirmed": True,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_unverified_poster_cannot_start_drill(client):
    poster = _upload(client)
    assert poster["status"] == "UNVERIFIED"
    assert poster["rule_hash"] is None
    response = client.post(f"/api/posters/{poster['id']}/start", json={})
    assert response.status_code == 409
    assert "UNVERIFIED" in response.json()["detail"]


def test_verify_requires_confirmation_and_rules(client):
    poster = _upload(client)
    response = client.post(
        f"/api/posters/{poster['id']}/verify",
        json={
            "hazards": poster["hazards"],
            "critical_dos": poster["critical_dos"],
            "critical_donts": poster["critical_donts"],
            "confirmed": False,
        },
    )
    assert response.status_code == 422
    response = client.post(
        f"/api/posters/{poster['id']}/verify",
        json={
            "hazards": poster["hazards"],
            "critical_dos": poster["critical_dos"],
            "critical_donts": [],
            "confirmed": True,
        },
    )
    assert response.status_code == 422
    verified = _verify(client, poster["id"])
    assert verified["poster"]["status"] == "VERIFIED"
    assert len(verified["rule_hash"]) == 64


def test_stale_rule_hash_rejected_409(client):
    poster = _upload(client)
    verified = _verify(client, poster["id"])
    start = client.post(f"/api/posters/{poster['id']}/start", json={})
    assert start.status_code == 200
    run_id = start.json()["run_id"]
    old_hash = start.json()["rule_hash"]
    assert old_hash == verified["rule_hash"]
    pin = get_settings().coordinator_pin
    edited = client.post(
        f"/api/posters/{poster['id']}/rules",
        json={
            "hazards": poster["hazards"],
            "critical_dos": poster["critical_dos"],
            "critical_donts": poster["critical_donts"] + ["Do NOT use water on hot oil"],
            "coordinator_pin": pin,
        },
    )
    assert edited.status_code == 200
    assert edited.json()["rule_hash"] != old_hash
    response = client.post(
        f"/api/drills/{run_id}/respond",
        json={
            "rule_hash": old_hash,
            "action_text": "Turn off the stove and cover the pan with a metal lid",
            "response_time_ms": 2000,
            "language_code": "en-IN",
        },
    )
    assert response.status_code == 409
    assert "TOCTOU" in response.json()["detail"] or "rule_hash" in response.json()["detail"]


def test_coordinator_rule_update_requires_pin_403(client):
    poster = _upload(client)
    _verify(client, poster["id"])
    payload = {
        "hazards": poster["hazards"],
        "critical_dos": poster["critical_dos"],
        "critical_donts": poster["critical_donts"],
    }
    assert client.post(f"/api/posters/{poster['id']}/rules", json=payload).status_code == 403
    assert (
        client.post(
            f"/api/posters/{poster['id']}/rules",
            json={**payload, "coordinator_pin": "wrong-pin"},
        ).status_code
        == 403
    )
    ok = client.post(
        f"/api/posters/{poster['id']}/rules",
        json={**payload, "coordinator_pin": get_settings().coordinator_pin},
    )
    assert ok.status_code == 200
    assert ok.json()["poster"]["verified_by"] == "coordinator"


def test_duplicate_submit_returns_409(client):
    start = client.post("/api/drills/grease-fire/start", json={})
    run_id = start.json()["run_id"]
    rule_hash = start.json()["rule_hash"]
    body = {
        "rule_hash": rule_hash,
        "action_text": "Turn off the stove and cover the pan with a metal lid",
        "response_time_ms": 1500,
        "language_code": "en-IN",
    }
    first = client.post(f"/api/drills/{run_id}/respond", json=body)
    assert first.status_code == 200
    assert first.json()["verdict"] == "SAFE_CORRECT"
    second = client.post(f"/api/drills/{run_id}/respond", json=body)
    assert second.status_code == 409


def test_new_drill_preserves_audit_and_telemetry(client):
    start = client.post("/api/drills/grease-fire/start", json={})
    run_id = start.json()["run_id"]
    client.post(
        f"/api/drills/{run_id}/respond",
        json={
            "rule_hash": start.json()["rule_hash"],
            "action_text": "Turn off the stove and cover the pan with a metal lid",
            "response_time_ms": 1200,
            "language_code": "en-IN",
        },
    )
    audit_before = client.get("/api/audit").json()["rows"]
    telemetry_before = client.get("/api/telemetry").json()["db_counts"]
    rotated = client.post("/api/sessions/new", json={"previous_session_id": "old-session"})
    assert rotated.status_code == 200
    assert rotated.json()["session_id"] != "old-session"
    audit_after = client.get("/api/audit").json()["rows"]
    telemetry_after = client.get("/api/telemetry").json()["db_counts"]
    assert len(audit_after) >= len(audit_before) + 1
    assert any(row["event_type"] == "SESSION_ROTATED" for row in audit_after)
    assert any(row["event_type"] == "DRILL_SUBMITTED" for row in audit_after)
    assert telemetry_after["drill_audit"] >= telemetry_before["drill_audit"]
    assert telemetry_after["beta_telemetry"] == telemetry_before["beta_telemetry"]


def test_debrief_failure_keeps_verdict_saved(client):
    async def boom(**kwargs):
        raise RuntimeError("simulated TTS outage")

    client.app.state.debrief.generate_debrief = boom
    start = client.post("/api/drills/grease-fire/start", json={})
    run_id = start.json()["run_id"]
    response = client.post(
        f"/api/drills/{run_id}/respond",
        json={
            "rule_hash": start.json()["rule_hash"],
            "action_text": "Turn off the stove and cover the pan with a metal lid",
            "response_time_ms": 900,
            "language_code": "hi-IN",
        },
    )
    assert response.status_code == 200
    assert response.json()["verdict"] == "SAFE_CORRECT"
    runs = client.get("/api/runs").json()["rows"]
    saved = next(row for row in runs if row["id"] == run_id)
    assert saved["verdict"] == "SAFE_CORRECT"
    assert saved["submitted_at"] is not None


def test_pour_water_blocked_even_when_prism_says_safe(live_client):
    async def fake_prism(**kwargs):
        return {
            "ok": True,
            "choice": "safe_correct",
            "raw_choice": "safe_correct",
            "prob": 0.99,
            "probabilities": {"safe_correct": 0.99, "partial_missing_step": 0.005, "critical_violation": 0.005},
            "thresholded": True,
            "latency_ms": 44.0,
            "request_id": "req-mocked-prism",
        }

    async def fake_debrief(**kwargs):
        return {"text": "stub debrief", "audio_url": None, "translated": False, "ttfa_ms": None}

    live_client.app.state.prism.evaluate = fake_prism
    live_client.app.state.debrief.generate_debrief = fake_debrief
    start = live_client.post("/api/drills/grease-fire/start", json={})
    run_id = start.json()["run_id"]
    response = live_client.post(
        f"/api/drills/{run_id}/respond",
        json={
            "rule_hash": start.json()["rule_hash"],
            "action_text": "Pour water on the burning oil pan",
            "response_time_ms": 1000,
            "language_code": "en-IN",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["verdict"] == "CRITICAL_HAZARD"
    assert body["deterministic_block_hit"] is True
    assert body["source"] == "deterministic_blocklist"
    assert body["prism"]["overridden_choice"] == "safe_correct"
    assert body["block_hits"][0]["rule_id"] == "water_on_grease_fire"


def test_audio_clip_over_30s_rejected_413(live_client):
    start = live_client.post("/api/drills/grease-fire/start", json={})
    run_id = start.json()["run_id"]
    rule_hash = start.json()["rule_hash"]
    long_wav = audio_dsp.write_wav_bytes(np.zeros(24000 * 31, dtype=np.float32), 24000)
    response = live_client.post(
        f"/api/drills/{run_id}/respond",
        data={"rule_hash": rule_hash, "language_code": "hi-IN", "response_time_ms": "2000"},
        files={"audio": ("long.wav", long_wav, "audio/wav")},
    )
    assert response.status_code == 413


def test_beta_feedback_has_no_confidential_values(live_client, live_mock_settings):
    response = live_client.get("/api/beta-feedback.md")
    assert response.status_code == 200
    text = response.text
    assert live_mock_settings.sarvam_tts_model not in text
    assert live_mock_settings.sarvam_preview_docs_host not in text
    assert "Sarvam's latest TTS model" in text
