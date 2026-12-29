from __future__ import annotations

import asyncio
import base64
import json
import logging
from dataclasses import replace
from pathlib import Path

import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend import audio_dsp
from backend.config import get_settings
from backend.main import create_app
from backend.rate_limit import RateLimiter
from backend.sarvam_debrief import SarvamDebrief
from backend.sarvam_extract import SarvamExtract
from backend.sarvam_prism import SarvamPrism
from backend.sarvam_tts import SarvamTTS

ROOT = Path(__file__).resolve().parent.parent
POSTER_PATH = ROOT / "data" / "fixtures" / "posters" / "grease_fire_poster.png"


def _wav_bytes(seconds: float = 0.2) -> bytes:
    samples = np.zeros(int(24000 * seconds), dtype=np.float32)
    return audio_dsp.write_wav_bytes(samples, 24000)


def _live_settings():
    return replace(
        get_settings(),
        sarvam_api_key="test-key",
        sarvam_tts_model="test-model-secret-xyz",
        force_offline=False,
        rate_limit_per_minute=1000,
        upload_limit_per_10min=1000,
    )


def _fake_tts_result(request_id: str, speaker: str, **kwargs):
    return {
        "ok": True,
        "request_id": request_id,
        "warnings": [],
        "mastered_wav": _wav_bytes(),
        "analysis": {
            "raw_clipped_samples": 2,
            "raw_clipped_runs": 1,
            "max_clipped_run": 2,
            "raw_peak_dbfs": 0.0,
            "true_peak_dbtp": 0.0,
            "cough_detected": True,
        },
        "master_info": {"mastered_peak_dbtp": -1.0, "mastered_lufs": -16.0},
        "tags_used": ["<shout>", "</shout>", "[COUGH]", "<fear>", "</fear>"],
        "ttfa_ms": 321.0,
        "shield": {"ok": True},
        "speaker": speaker,
    }


def _upload(client, filename: str = "grease_fire_poster.png"):
    with open(POSTER_PATH, "rb") as handle:
        response = client.post(
            "/api/posters/upload",
            files={"file": (filename, handle, "image/png")},
            data={"language_code": "en-IN"},
        )
    assert response.status_code == 200, response.text
    return response.json()


def _verify(client, poster: dict, token: str | None = None):
    response = client.post(
        f"/api/posters/{poster['id']}/verify",
        json={
            "hazards": poster["hazards"],
            "critical_dos": poster["critical_dos"],
            "critical_donts": poster["critical_donts"],
            "verified_by": "trainee",
            "confirmed": True,
            "poster_token": token,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def _telemetry_rows(client) -> list[dict]:
    payload = client.get("/api/telemetry").json()
    return payload["db_telemetry"]


def test_vercel_custom_audio_and_poster_thumbnail_survive_fresh_instance(tmp_path, live_mock_settings):
    settings = replace(
        live_mock_settings,
        is_vercel=True,
        db_path=tmp_path / "a.db",
        cache_dir=tmp_path / "cache_a",
        uploads_dir=tmp_path / "uploads_a",
    )
    app_a = create_app(settings)
    app_b = create_app(
        replace(
            settings,
            db_path=tmp_path / "b.db",
            cache_dir=tmp_path / "cache_b",
            uploads_dir=tmp_path / "uploads_b",
        )
    )

    async def fake_extract(*args, **kwargs):
        raise RuntimeError("offline fixture fallback for test")

    async def fake_tts(**kwargs):
        speaker = kwargs["speaker"]
        return _fake_tts_result(f"req-{speaker}", speaker)

    with TestClient(app_a) as a, TestClient(app_b) as b:
        a.app.state.extract.extract = fake_extract
        a.app.state.tts.synthesize = fake_tts

        uploaded = _upload(a)
        poster = uploaded["poster"]
        assert poster["image_data_url"].startswith("data:image/jpeg;base64,")
        assert uploaded["poster_token"]

        verified = _verify(a, poster, uploaded["poster_token"])
        audio = verified["audio"]
        assert audio["panic_url"].startswith("/api/audio/cache/custom/")
        assert audio["dispatcher_url"].startswith("/api/audio/cache/custom/")
        assert audio["panic_data_url"].startswith("data:audio/wav;base64,")
        assert audio["dispatcher_data_url"].startswith("data:audio/wav;base64,")

        # Fresh instance has no upload/cache files, but the signed token carries them.
        assert b.get(f"/api/posters/{poster['id']}/image").status_code == 404
        started = b.post(
            f"/api/posters/{poster['id']}/start",
            json={"poster_token": verified["poster_token"]},
        )
        assert started.status_code == 200, started.text
        body = started.json()
        assert body["poster"]["image_data_url"].startswith("data:image/jpeg;base64,")
        assert body["audio"]["panic_data_url"].startswith("data:audio/wav;base64,")
        assert body["audio"]["dispatcher_data_url"].startswith("data:audio/wav;base64,")

        rows = _telemetry_rows(a)
        custom_rows = [
            row
            for row in rows
            if row["model_slot"] == "latest_tts" and (row.get("extra") or {}).get("clip") in {"panic", "dispatcher"}
        ]
        assert {row["request_id"] for row in custom_rows} == {"req-varun_en_suspense", "req-aparna_en_edtech"}
        assert all(row["row_source"] == "live" for row in custom_rows)
        assert all(row["raw_clipped_samples"] == 2 for row in custom_rows)


def test_local_custom_audio_keeps_url_fallback_without_data_urls(tmp_path, live_mock_settings):
    settings = replace(
        live_mock_settings,
        is_vercel=False,
        db_path=tmp_path / "local.db",
        cache_dir=tmp_path / "cache",
        uploads_dir=tmp_path / "uploads",
    )
    app = create_app(settings)

    async def fake_extract(*args, **kwargs):
        raise RuntimeError("offline fixture fallback for test")

    async def fake_tts(**kwargs):
        return _fake_tts_result(f"req-{kwargs['speaker']}", kwargs["speaker"])

    with TestClient(app) as client:
        client.app.state.extract.extract = fake_extract
        client.app.state.tts.synthesize = fake_tts
        uploaded = _upload(client)
        verified = _verify(client, uploaded["poster"], uploaded["poster_token"])
        audio = verified["audio"]
        assert audio["panic_url"].startswith("/api/audio/cache/custom/")
        assert audio["panic_data_url"] is None
        assert audio["dispatcher_data_url"] is None


def test_live_prism_debrief_and_mayura_telemetry_rows(live_client):
    async def fake_prism(**kwargs):
        return {
            "ok": True,
            "choice": "safe_correct",
            "raw_choice": "safe_correct",
            "prob": 0.93,
            "probabilities": {"safe_correct": 0.93, "partial_missing_step": 0.05, "critical_violation": 0.02},
            "thresholded": True,
            "latency_ms": 321.0,
            "request_id": "req-prism-live",
        }

    async def fake_debrief(**kwargs):
        return {
            "text": "अनुवादित debrief",
            "audio_url": None,
            "audio_data_url": None,
            "translated": True,
            "ttfa_ms": 2401.5,
            "language_code": kwargs["language_code"],
            "speaker": "sanchita_hi_edtech",
            "text_hash": "hash-abc",
            "translate_attempted": True,
            "translate_request_id": "req-mayura-live",
            "translate_latency_ms": 180.0,
            "tts_attempted": True,
            "tts_request_id": "req-tts-debrief",
            "tts_warnings": [],
            "tts_analysis": {
                "raw_clipped_samples": 0,
                "raw_clipped_runs": 0,
                "max_clipped_run": 0,
                "raw_peak_dbfs": -3.0,
                "true_peak_dbtp": -1.0,
            },
            "tts_master_info": {"mastered_peak_dbtp": -1.0, "mastered_lufs": -16.0},
            "translate_error": None,
            "tts_error": None,
        }

    live_client.app.state.prism.evaluate = fake_prism
    live_client.app.state.debrief.generate_debrief = fake_debrief
    start = live_client.post("/api/drills/grease-fire/start", json={})
    assert start.status_code == 200
    response = live_client.post(
        f"/api/drills/{start.json()['run_id']}/respond",
        json={
            "rule_hash": start.json()["rule_hash"],
            "action_text": "Turn off the stove and cover the pan with a metal lid",
            "response_time_ms": 2100,
            "language_code": "hi-IN",
        },
    )
    assert response.status_code == 200, response.text
    rows = _telemetry_rows(live_client)
    by_slot = {}
    for row in rows:
        by_slot.setdefault(row["model_slot"], []).append(row)

    prism_row = next(row for row in by_slot["sarvam_prism"] if row["request_id"] == "req-prism-live")
    assert prism_row["ttfa_ms"] == 321.0
    assert prism_row["row_source"] == "live"
    assert prism_row["extra"]["choice"] == "safe_correct"
    assert prism_row["extra"]["prob"] == 0.93
    assert prism_row["extra"]["source_kind"] == "live"

    mayura_row = next(row for row in by_slot["mayura_translate"] if row["request_id"] == "req-mayura-live")
    assert mayura_row["ttfa_ms"] == 180.0
    assert mayura_row["row_source"] == "live"
    assert mayura_row["extra"]["target"] == "hi-IN"

    tts_row = next(row for row in by_slot["bulbul_v4_flash"] if row["request_id"] == "req-tts-debrief")
    assert tts_row["speaker_id"] == "sanchita_hi_edtech"
    assert tts_row["ttfa_ms"] == 2401.5
    assert tts_row["row_source"] == "live"
    assert tts_row["extra"]["text_hash"] == "hash-abc"

    seeded = [row for row in rows if row["row_source"] == "seeded_fixture"]
    assert seeded, "seeded spike fixtures should remain labeled separately"


def test_timeout_debrief_telemetry_rows(live_client):
    async def fake_debrief(**kwargs):
        return {
            "text": "timeout debrief",
            "audio_url": None,
            "audio_data_url": None,
            "translated": False,
            "ttfa_ms": 900.0,
            "language_code": kwargs["language_code"],
            "speaker": "aparna_en_edtech",
            "text_hash": "hash-timeout",
            "translate_attempted": False,
            "translate_request_id": None,
            "translate_latency_ms": None,
            "tts_attempted": True,
            "tts_request_id": "req-tts-timeout",
            "tts_warnings": [],
            "tts_analysis": {},
            "tts_master_info": {},
            "translate_error": None,
            "tts_error": None,
        }

    live_client.app.state.debrief.generate_debrief = fake_debrief
    start = live_client.post("/api/drills/grease-fire/start", json={})
    response = live_client.post(
        f"/api/drills/{start.json()['run_id']}/timeout",
        json={"rule_hash": start.json()["rule_hash"], "language_code": "en-IN"},
    )
    assert response.status_code == 200, response.text
    rows = _telemetry_rows(live_client)
    row = next(row for row in rows if row["request_id"] == "req-tts-timeout")
    assert row["model_slot"] == "bulbul_v4_flash"
    assert row["row_source"] == "live"
    assert row["extra"]["text_hash"] == "hash-timeout"


def test_live_extract_telemetry_row(live_client):
    async def fake_extract(data, filename, language):
        return {
            "ok": True,
            "job_id": "job-live-1",
            "request_id": "req-extract-1",
            "status": "completed",
            "elapsed_s": 6.9,
            "polls": 2,
            "title": "GREASE FIRE",
            "hazards": ["Burning oil"],
            "critical_dos": ["Turn off the stove", "Cover with metal lid"],
            "critical_donts": ["Do NOT pour water on grease fire"],
            "bbox_regions": [
                {"field": "hazards", "text": "Burning oil", "bbox_norm": [0.1, 0.1, 0.2, 0.2]}
            ],
            "negation_warnings": [],
            "extract_meta": {
                "source": "document_ai_extract",
                "model": "sarvam-vision-v1",
                "job_id": "job-live-1",
                "request_id": "req-extract-1",
                "status": "completed",
                "elapsed_s": 6.9,
            },
        }

    live_client.app.state.extract.extract = fake_extract
    uploaded = _upload(live_client)
    assert uploaded["poster"]["status"] == "UNVERIFIED"
    rows = _telemetry_rows(live_client)
    row = next(row for row in rows if row["request_id"] == "req-extract-1")
    assert row["model_slot"] == "document_ai_extract"
    assert row["ttfa_ms"] == 6900.0
    assert row["row_source"] == "live"
    assert row["extra"]["job_id"] == "job-live-1"
    assert row["extra"]["elapsed_s"] == 6.9
    assert row["extra"]["regions"] == 1
    assert row["extra"]["source_kind"] == "live"


def test_rate_limiter_token_bucket_and_refill():
    now = [100.0]
    limiter = RateLimiter(clock=lambda: now[0])
    assert limiter.check("1.2.3.4", "respond", capacity=2, window_seconds=60) == (True, 0.0)
    assert limiter.check("1.2.3.4", "respond", capacity=2, window_seconds=60) == (True, 0.0)
    allowed, retry = limiter.check("1.2.3.4", "respond", capacity=2, window_seconds=60)
    assert allowed is False
    assert retry > 0
    assert limiter.check("5.6.7.8", "respond", capacity=2, window_seconds=60) == (True, 0.0)
    now[0] += 30.0
    assert limiter.check("1.2.3.4", "respond", capacity=2, window_seconds=60) == (True, 0.0)


def test_upload_rate_limit_returns_clear_429(tmp_path, offline_settings):
    settings = replace(
        offline_settings,
        db_path=tmp_path / "rl.db",
        cache_dir=tmp_path / "cache",
        uploads_dir=tmp_path / "uploads",
        rate_limit_per_minute=10,
        upload_limit_per_10min=1,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        first = _upload(client)
        assert first["poster"]["status"] == "UNVERIFIED"
        with open(POSTER_PATH, "rb") as handle:
            second = client.post(
                "/api/posters/upload",
                files={"file": ("grease_fire_poster.png", handle, "image/png")},
                data={"language_code": "en-IN"},
            )
        assert second.status_code == 429
        body = second.json()
        assert "Rate limit exceeded for upload" in body["detail"]
        assert int(second.headers["retry-after"]) >= 1

        # A different client IP gets its own bucket.
        with open(POSTER_PATH, "rb") as handle:
            other = client.post(
                "/api/posters/upload",
                files={"file": ("grease_fire_poster.png", handle, "image/png")},
                data={"language_code": "en-IN"},
                headers={"X-Forwarded-For": "203.0.113.9"},
            )
        assert other.status_code == 200


def test_verify_and_respond_rate_limits(tmp_path, offline_settings):
    settings = replace(
        offline_settings,
        db_path=tmp_path / "rl2.db",
        cache_dir=tmp_path / "cache",
        uploads_dir=tmp_path / "uploads",
        rate_limit_per_minute=1,
        upload_limit_per_10min=100,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        uploaded = _upload(client)
        poster = uploaded["poster"]
        first_verify = _verify(client, poster, uploaded["poster_token"])
        assert first_verify["poster"]["status"] == "VERIFIED"
        second_verify = client.post(
            f"/api/posters/{poster['id']}/verify",
            json={
                "hazards": poster["hazards"],
                "critical_dos": poster["critical_dos"],
                "critical_donts": poster["critical_donts"],
                "verified_by": "trainee",
                "confirmed": True,
            },
        )
        assert second_verify.status_code == 429
        assert "Rate limit exceeded for verify" in second_verify.json()["detail"]

    settings2 = replace(
        offline_settings,
        db_path=tmp_path / "rl3.db",
        cache_dir=tmp_path / "cache2",
        uploads_dir=tmp_path / "uploads2",
        rate_limit_per_minute=1,
        upload_limit_per_10min=100,
    )
    app2 = create_app(settings2)
    with TestClient(app2) as client:
        start = client.post("/api/drills/grease-fire/start", json={})
        first = client.post(
            f"/api/drills/{start.json()['run_id']}/respond",
            json={
                "rule_hash": start.json()["rule_hash"],
                "action_text": "Turn off the stove and cover the pan with a metal lid",
                "response_time_ms": 1200,
                "language_code": "en-IN",
            },
        )
        assert first.status_code == 200
        start2 = client.post("/api/drills/grease-fire/start", json={})
        second = client.post(
            f"/api/drills/{start2.json()['run_id']}/respond",
            json={
                "rule_hash": start2.json()["rule_hash"],
                "action_text": "Turn off the stove and cover the pan with a metal lid",
                "response_time_ms": 1200,
                "language_code": "en-IN",
            },
        )
        assert second.status_code == 429
        assert "Rate limit exceeded for respond" in second.json()["detail"]


def test_multipart_respond_consumes_dictate_bucket(tmp_path, offline_settings):
    settings = replace(
        offline_settings,
        db_path=tmp_path / "rl4.db",
        cache_dir=tmp_path / "cache",
        uploads_dir=tmp_path / "uploads",
        rate_limit_per_minute=1,
        upload_limit_per_10min=100,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        start = client.post("/api/drills/grease-fire/start", json={})
        response = client.post(
            f"/api/drills/{start.json()['run_id']}/respond",
            data={
                "rule_hash": start.json()["rule_hash"],
                "action_text": "Turn off the stove and cover the pan with a metal lid",
                "response_time_ms": "1500",
                "language_code": "en-IN",
            },
            files={"audio": ("clip.wav", _wav_bytes(), "audio/wav")},
        )
        assert response.status_code == 200, response.text
        allowed, _ = app.state.rate_limiter.check(
            "testclient", "dictate", capacity=1, window_seconds=60
        )
        assert allowed is False


def test_default_coordinator_pin_warns_in_health_and_logs(tmp_path, offline_settings, caplog):
    settings = replace(
        offline_settings,
        db_path=tmp_path / "pin.db",
        cache_dir=tmp_path / "cache",
        uploads_dir=tmp_path / "uploads",
        coordinator_pin="demo-pin-2026",
    )
    app = create_app(settings)
    with caplog.at_level(logging.WARNING, logger="aapdadrill"):
        with TestClient(app) as client:
            health = client.get("/api/health").json()
            assert health["coordinator_pin_default"] is True
            assert any("COORDINATOR_PIN" in warning for warning in health["warnings"])
            config = client.get("/api/config").json()
            assert config["coordinator_pin_default"] is True
    assert any("COORDINATOR_PIN" in record.message for record in caplog.records)

    custom = replace(settings, coordinator_pin="private-pin-9999")
    app2 = create_app(custom)
    with TestClient(app2) as client:
        health = client.get("/api/health").json()
        assert health["coordinator_pin_default"] is False
        assert health["warnings"] == []


def test_tts_concurrency_cap_is_shared_with_debrief(tmp_path):
    class SlowClient:
        def __init__(self):
            self.active = 0
            self.max_active = 0

        async def post(self, path, json=None):
            self.active += 1
            self.max_active = max(self.max_active, self.active)
            await asyncio.sleep(0.05)
            self.active -= 1
            wav_b64 = base64.b64encode(_wav_bytes(0.1)).decode("ascii")
            return httpx.Response(200, json={"request_id": "req-slow", "audios": [wav_b64]})

    settings = replace(_live_settings(), tts_concurrency=2)
    fake = SlowClient()

    async def run_tts():
        tts = SarvamTTS(settings=settings, client=fake)
        await asyncio.gather(
            *[
                tts.synthesize(
                    text=f"<shout>Help {i}!</shout>",
                    language_code="en-IN",
                    speaker="varun_en_suspense",
                )
                for i in range(4)
            ]
        )

    asyncio.run(run_tts())
    assert fake.max_active <= 2

    fake2 = SlowClient()

    async def run_debrief():
        debrief = SarvamDebrief(settings=settings, client=fake2, tts_semaphore=asyncio.Semaphore(1))
        await asyncio.gather(
            debrief.flash_tts("Stay calm and call 112.", "en-IN"),
            debrief.flash_tts("Cover the pan with a lid.", "en-IN"),
        )

    asyncio.run(run_debrief())
    assert fake2.max_active == 1


def test_request_id_captured_from_x_request_id_header():
    def prism_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"x-request-id": "hdr-prism-1"},
            json={
                "answers": {
                    "sop_compliance": {
                        "choice": "safe_correct",
                        "probabilities": {"safe_correct": 0.9, "partial_missing_step": 0.05, "critical_violation": 0.05},
                    }
                }
            },
        )

    def translate_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"x-request-id": "hdr-mayura-1"},
            json={"translated_text": "अनुवाद"},
        )

    def tts_handler(request: httpx.Request) -> httpx.Response:
        wav_b64 = base64.b64encode(_wav_bytes(0.1)).decode("ascii")
        return httpx.Response(
            200,
            headers={"x-request-id": "hdr-tts-1"},
            json={"audios": [wav_b64]},
        )

    settings = _live_settings()

    async def run():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(prism_handler), base_url="https://api.sarvam.ai"
        ) as client:
            prism = SarvamPrism(settings=settings, client=client)
            prism_result = await prism.evaluate(rules={"critical_dos": ["Turn off the stove"]}, action_text="Turn off the stove")
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(translate_handler), base_url="https://api.sarvam.ai"
        ) as client:
            debrief = SarvamDebrief(settings=settings, client=client)
            translate_result = await debrief.translate("hello", "en-IN", "hi-IN")
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(tts_handler), base_url="https://api.sarvam.ai"
        ) as client:
            tts = SarvamTTS(settings=settings, client=client)
            tts_result = await tts.synthesize(
                text="<shout>Help!</shout>", language_code="en-IN", speaker="varun_en_suspense"
            )
        return prism_result, translate_result, tts_result

    prism_result, translate_result, tts_result = asyncio.run(run())
    assert prism_result["request_id"] == "hdr-prism-1"
    assert translate_result["request_id"] == "hdr-mayura-1"
    assert tts_result["request_id"] == "hdr-tts-1"


def test_extract_captures_request_id_header():
    class FakeResponse:
        def __init__(self, payload, headers=None):
            self._payload = payload
            self.status_code = 200
            self.headers = headers or {}
            self.text = json.dumps(payload)

        def json(self):
            return self._payload

    class FakeExtractClient:
        async def post(self, url, data=None, files=None):
            return FakeResponse(
                {"job_id": "job-hdr-1", "status": "completed"},
                headers={"x-request-id": "hdr-extract-1"},
            )

        async def get(self, url):
            if "/status" in url:
                return FakeResponse({"status": "completed"})
            return FakeResponse(
                {
                    "result": {
                        "poster_title": "Test",
                        "hazards": ["Fire"],
                        "critical_dos": ["Cover the pan"],
                        "critical_donts": ["Do NOT pour water"],
                    },
                    "annotations": {},
                }
            )

    settings = _live_settings()
    extract = SarvamExtract(settings=settings, client=FakeExtractClient())
    result = asyncio.run(extract.extract(b"fake-image", "poster.png", "en-IN"))
    assert result["job_id"] == "job-hdr-1"
    assert result["request_id"] == "hdr-extract-1"
    assert result["extract_meta"]["request_id"] == "hdr-extract-1"


def test_generate_debrief_returns_telemetry_metadata(tmp_path):
    async def fake_translate(text, source_language_code="en-IN", target_language_code="hi-IN", mode="modern-colloquial"):
        return {
            "ok": True,
            "translated_text": "अनुवाद",
            "latency_ms": 123.0,
            "request_id": "req-tr-meta",
            "target_language_code": target_language_code,
        }

    async def fake_flash_tts(text, language_code, speaker=None):
        return {
            "ok": True,
            "ttfa_ms": 2401.5,
            "request_id": "req-tts-meta",
            "warnings": [],
            "analysis": {"raw_clipped_samples": 0, "raw_peak_dbfs": -3.0},
            "master_info": {"mastered_peak_dbtp": -1.0, "mastered_lufs": -16.0},
            "mastered_wav": _wav_bytes(),
        }

    debrief = SarvamDebrief(settings=_live_settings())
    debrief.translate = fake_translate
    debrief.flash_tts = fake_flash_tts
    result = asyncio.run(
        debrief.generate_debrief(
            english_text="Stay calm and call 112.",
            language_code="hi-IN",
            speaker="sanchita_hi_edtech",
            cache_dir=tmp_path,
        )
    )
    assert result["translate_attempted"] is True
    assert result["translate_request_id"] == "req-tr-meta"
    assert result["translate_latency_ms"] == 123.0
    assert result["tts_attempted"] is True
    assert result["tts_request_id"] == "req-tts-meta"
    assert result["ttfa_ms"] == 2401.5
    assert result["speaker"] == "sanchita_hi_edtech"
    assert result["text_hash"]
    assert result["translated"] is True
