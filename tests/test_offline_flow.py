from __future__ import annotations

POSTER_PATH = "data/fixtures/posters/grease_fire_poster.png"


def test_health_and_drills_keyless(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["mode"] == "OFFLINE_FALLBACK"
    assert body["live_enabled"] is False
    assert body["model_label"] == "Sarvam's latest TTS model"

    drills = client.get("/api/drills").json()["drills"]
    assert len(drills) == 3
    ids = {d["id"] for d in drills}
    assert ids == {"grease-fire", "choking", "electrical-panel"}
    for drill in drills:
        for lang in drill["languages"]:
            audio = drill["audio"][lang]
            assert audio["panic"]["url"].startswith("/api/audio/fixtures/audio/")
            assert audio["flash"]["url"].startswith("/api/audio/fixtures/audio/")
            assert audio["dispatcher"]["url"].startswith("/api/audio/fixtures/audio/")
            assert audio["panic"]["request_id"]
            assert audio["panic"]["mastered_peak_dbtp"] <= -0.9

    audio = client.get("/api/audio/fixtures/audio/grease-fire_en-IN_panic.wav")
    assert audio.status_code == 200
    assert audio.headers["content-type"].startswith("audio/wav")
    assert audio.content[:4] == b"RIFF"


def test_full_offline_drill_flow(client):
    start = client.post("/api/drills/grease-fire/start", json={})
    assert start.status_code == 200
    run_id = start.json()["run_id"]
    rule_hash = start.json()["rule_hash"]
    safe = client.post(
        f"/api/drills/{run_id}/respond",
        json={
            "rule_hash": rule_hash,
            "action_text": "Turn off the stove and cover the pan with a metal lid",
            "response_time_ms": 3200,
            "language_code": "en-IN",
        },
    )
    assert safe.status_code == 200
    assert safe.json()["verdict"] == "SAFE_CORRECT"
    assert safe.json()["debrief"]["text"]
    assert safe.json()["mode_used"] == "OFFLINE_FALLBACK"

    start2 = client.post("/api/drills/grease-fire/start", json={})
    hazard = client.post(
        f"/api/drills/{start2.json()['run_id']}/respond",
        json={
            "rule_hash": start2.json()["rule_hash"],
            "action_text": "Pour water on the burning oil pan",
            "response_time_ms": 900,
            "language_code": "en-IN",
        },
    )
    assert hazard.status_code == 200
    assert hazard.json()["verdict"] == "CRITICAL_HAZARD"
    assert hazard.json()["deterministic_block_hit"] is True
    assert hazard.json()["block_hits"][0]["rule_id"] == "water_on_grease_fire"

    start3 = client.post("/api/drills/grease-fire/start", json={})
    partial = client.post(
        f"/api/drills/{start3.json()['run_id']}/respond",
        json={
            "rule_hash": start3.json()["rule_hash"],
            "action_text": "Cover the pan with a metal lid",
            "response_time_ms": 1500,
            "language_code": "en-IN",
        },
    )
    assert partial.status_code == 200
    assert partial.json()["verdict"] == "PARTIAL"


def test_poster_upload_verify_start_flow(client):
    with open(POSTER_PATH, "rb") as handle:
        upload = client.post(
            "/api/posters/upload",
            files={"file": ("grease_fire_poster.png", handle, "image/png")},
            data={"language_code": "en-IN"},
        )
    assert upload.status_code == 200
    poster = upload.json()["poster"]
    assert poster["status"] == "UNVERIFIED"
    assert len(poster["bbox_regions"]) >= 9
    assert poster["image_url"] == f"/api/posters/{poster['id']}/image"
    image = client.get(poster["image_url"])
    assert image.status_code == 200
    assert image.content[:4] == b"\x89PNG"

    verify = client.post(
        f"/api/posters/{poster['id']}/verify",
        json={
            "hazards": poster["hazards"],
            "critical_dos": poster["critical_dos"],
            "critical_donts": poster["critical_donts"],
            "verified_by": "trainee",
            "confirmed": True,
        },
    )
    assert verify.status_code == 200
    assert verify.json()["poster"]["status"] == "VERIFIED"

    start = client.post(f"/api/posters/{poster['id']}/start", json={})
    assert start.status_code == 200
    run_id = start.json()["run_id"]
    rule_hash = start.json()["rule_hash"]
    respond = client.post(
        f"/api/drills/{run_id}/respond",
        json={
            "rule_hash": rule_hash,
            "action_text": "Turn off the stove, cover the pan with a metal lid, switch off the kitchen exhaust fan, and evacuate everyone and call 112",
            "response_time_ms": 2500,
            "language_code": "en-IN",
        },
    )
    assert respond.status_code == 200
    assert respond.json()["verdict"] == "SAFE_CORRECT"


def test_beta_feedback_export_contains_sections(client):
    response = client.get("/api/beta-feedback.md")
    assert response.status_code == 200
    text = response.text
    for heading in (
        "`[COUGH]` Multi-Take Yield",
        "Raw `<shout>` Clipping Headroom Matrix",
        "`Sarvam Dictate` Panic Recovery",
        "`Sarvam Prism`",
        "`Document AI Extract`",
        "`Mayura` Translation & Regional Suspense Parity",
        "ur-IN",
    ):
        assert heading in text
    assert "request_id" in text
    assert "Sarvam's latest TTS model" in text


def test_telemetry_payload_has_regional_parity_and_counts(client):
    payload = client.get("/api/telemetry").json()
    assert len(payload["regional_parity"]) == 11
    available = [row for row in payload["regional_parity"] if row["suspense_available"]]
    gaps = [row for row in payload["regional_parity"] if not row["suspense_available"]]
    assert len(available) == 4
    assert len(gaps) == 7
    assert payload["cough_yield"]["cough_yield_pct"] >= 50.0
    assert payload["db_counts"]["beta_telemetry"] > 0
    assert payload["disclaimer"].startswith("Training simulation only")
