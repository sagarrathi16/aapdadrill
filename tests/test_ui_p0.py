from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from backend import audio_dsp, db
from backend.config import get_settings
from backend.drills import DRILLS
from backend.sop_engine import check_critical_donts, deterministic_score

ROOT = Path(__file__).resolve().parent.parent
FIXTURE_POSTER = ROOT / "data" / "fixtures" / "posters" / "grease_fire_poster.png"
OTHER_IMAGE = ROOT / "docs" / "assets" / "hero.png"


def _upload(client, path: Path, filename: str):
    with open(path, "rb") as handle:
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


def test_drill_public_payload_splits_safe_and_unsafe_actions(client):
    drills = client.get("/api/drills").json()["drills"]
    assert len(drills) == 3
    for payload in drills:
        drill = next(d for d in DRILLS if d.id == payload["id"])
        safe = payload["safe_actions"]
        unsafe = payload["unsafe_actions"]
        assert safe and unsafe
        assert sorted(safe + unsafe) == sorted(payload["actions"])
        assert not set(safe) & set(unsafe)
        for action in safe:
            assert check_critical_donts(action, drill.hazard_tags) == []
            assert deterministic_score(action, drill.rules, drill.hazard_tags)["choice"] != "critical_violation"
        for action in unsafe:
            assert deterministic_score(action, drill.rules, drill.hazard_tags)["choice"] == "critical_violation"


def test_offline_upload_keeps_user_image_and_hides_mismatched_bboxes(client):
    uploaded = OTHER_IMAGE.read_bytes()
    poster = _upload(client, OTHER_IMAGE, "my_office_poster.png")
    assert poster["extract_meta"]["source"] == "offline_fixture"
    assert poster["extract_meta"]["image_matches_fixture"] is False
    assert poster["bbox_regions"] == []
    assert poster["hazards"] and poster["critical_dos"] and poster["critical_donts"]

    served = client.get(poster["image_url"])
    assert served.status_code == 200
    assert hashlib.sha256(served.content).hexdigest() == hashlib.sha256(uploaded).hexdigest()


def test_offline_upload_matching_fixture_keeps_bboxes(client):
    poster = _upload(client, FIXTURE_POSTER, "grease_fire_poster.png")
    assert poster["extract_meta"]["image_matches_fixture"] is True
    assert len(poster["bbox_regions"]) >= 9
    served = client.get(poster["image_url"])
    assert served.content == FIXTURE_POSTER.read_bytes()


def test_coordinator_rule_edit_refreshes_custom_audio_text(client):
    poster = _upload(client, FIXTURE_POSTER, "grease_fire_poster.png")
    verified = _verify(client, poster["id"])
    old_hash = verified["rule_hash"]
    edited = client.post(
        f"/api/posters/{poster['id']}/rules",
        json={
            "hazards": ["New kitchen hazard"],
            "critical_dos": ["New do one", "New do two"],
            "critical_donts": ["Do NOT pour water on the pan"],
            "coordinator_pin": get_settings().coordinator_pin,
        },
    )
    assert edited.status_code == 200, edited.text
    body = edited.json()
    new_hash = body["rule_hash"]
    assert new_hash != old_hash
    assert body["audio"]["rule_hash"] == new_hash
    assert "New kitchen hazard" in body["audio"]["panic_text"]
    assert "New do one" in body["audio"]["dispatcher_text"]
    assert body["poster"]["audio"]["rule_hash"] == new_hash

    start = client.post(f"/api/posters/{poster['id']}/start", json={})
    assert start.status_code == 200, start.text
    started = start.json()
    assert started["rule_hash"] == new_hash
    assert "New kitchen hazard" in started["panic_text"]
    assert "New do one" in started["dispatcher_text"]
    assert started["audio"]["rule_hash"] == new_hash


def test_start_poster_drill_ignores_stale_audio(client):
    poster = _upload(client, FIXTURE_POSTER, "grease_fire_poster.png")
    verified = _verify(client, poster["id"])
    settings = client.app.state.settings
    conn = db.connect(settings.db_path)
    try:
        db.update_poster(
            conn,
            poster["id"],
            audio={
                "panic_text": "OLD STALE PANIC TEXT",
                "dispatcher_text": "OLD STALE DISPATCHER TEXT",
                "panic_url": "/api/audio/cache/custom/stale_panic.wav",
                "dispatcher_url": "/api/audio/cache/custom/stale_dispatcher.wav",
                "source": "latest_tts",
                "rule_hash": "0" * 64,
            },
        )
    finally:
        conn.close()

    start = client.post(f"/api/posters/{poster['id']}/start", json={})
    assert start.status_code == 200, start.text
    body = start.json()
    assert body["rule_hash"] == verified["rule_hash"]
    assert "OLD STALE" not in body["panic_text"]
    assert "OLD STALE" not in body["dispatcher_text"]
    assert body["audio"] == {}
    assert body["poster"]["audio"] == {}


def test_respond_returns_dictate_metadata_and_diff(live_client):
    async def fake_dictate(*args, **kwargs):
        return {
            "transcript": "paani daalo nahi wait metal lid se dhak do",
            "text": "metal lid se dhak do",
            "degraded": None,
            "fallback_used": None,
            "request_id": "req-dictate-ui",
            "corrections": [{"heard": "metal lead", "wrote": "metal lid", "source": "vocabulary"}],
            "language_code": "hi-IN",
            "latency_ms": 874.0,
            "backtrack_diff": {
                "raw_transcript": "paani daalo nahi wait metal lid se dhak do",
                "cleaned_text": "metal lid se dhak do",
                "ops": [
                    {"type": "delete", "raw": ["paani", "daalo", "nahi", "wait"], "cleaned": []},
                    {"type": "equal", "raw": ["metal", "lid", "se", "dhak", "do"], "cleaned": ["metal", "lid", "se", "dhak", "do"]},
                ],
                "removed_words": ["paani", "daalo", "nahi", "wait"],
                "added_words": [],
                "removed_count": 4,
                "added_count": 0,
                "changed": True,
                "summary": "Removed: paani daalo nahi wait",
            },
        }

    async def fake_prism(**kwargs):
        return {
            "ok": True,
            "choice": "safe_correct",
            "raw_choice": "safe_correct",
            "prob": 0.94,
            "probabilities": {"safe_correct": 0.94, "partial_missing_step": 0.03, "critical_violation": 0.03},
            "thresholded": True,
            "latency_ms": 44.0,
            "request_id": "req-mocked-prism",
        }

    async def fake_debrief(**kwargs):
        return {"text": "stub debrief", "audio_url": None, "translated": False, "ttfa_ms": None}

    import backend.main as main_module

    original_dictate = main_module.dictate_audio
    main_module.dictate_audio = fake_dictate
    live_client.app.state.prism.evaluate = fake_prism
    live_client.app.state.debrief.generate_debrief = fake_debrief
    try:
        start = live_client.post("/api/drills/grease-fire/start", json={})
        run_id = start.json()["run_id"]
        rule_hash = start.json()["rule_hash"]
        wav = audio_dsp.write_wav_bytes(np.zeros(24000, dtype=np.float32), 24000)
        response = live_client.post(
            f"/api/drills/{run_id}/respond",
            data={
                "rule_hash": rule_hash,
                "language_code": "hi-IN",
                "response_time_ms": "2400",
                "duration_ms": "1000",
            },
            files={"audio": ("call.wav", wav, "audio/wav")},
        )
    finally:
        main_module.dictate_audio = original_dictate

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["verdict"] == "SAFE_CORRECT"
    assert body["raw_transcript"] == "paani daalo nahi wait metal lid se dhak do"
    assert body["cleaned_text"] == "metal lid se dhak do"
    assert body["backtrack_diff"]["changed"] is True
    assert body["backtrack_diff"]["removed_words"] == ["paani", "daalo", "nahi", "wait"]
    assert body["dictate"]["request_id"] == "req-dictate-ui"
    assert body["dictate"]["latency_ms"] == 874.0
    assert body["dictate"]["corrections"][0]["heard"] == "metal lead"
    assert body["dictate"]["degraded"] is None
