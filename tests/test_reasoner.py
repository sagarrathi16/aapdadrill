from __future__ import annotations

import asyncio
import json
from dataclasses import replace

import pytest

from backend.config import get_settings
from backend.sarvam_extract import SarvamExtract
from backend.sarvam_reasoner import (
    ReasonerUnavailableError,
    SarvamRuleReasoner,
    ensure_negation,
    merge_reasoned_rules,
    normalize_reasoned_rules,
    poster_text_from_extract,
)

POSTER_PATH = "data/fixtures/posters/grease_fire_poster.png"


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


class FakeHttpClient:
    def __init__(self, response):
        self.response = response
        self.calls = []

    async def post(self, url, json=None):
        self.calls.append({"url": url, "json": json})
        return self.response


class FakeExtractHttpClient:
    def __init__(self, submit_payload, results_payload):
        self.submit_payload = submit_payload
        self.results_payload = results_payload
        self.calls = []

    async def post(self, url, data=None, files=None):
        self.calls.append({"url": url, "data": data, "files": files})
        return FakeResponse(self.submit_payload, 201)

    async def get(self, url):
        if "/status" in url:
            return FakeResponse({"status": "completed"})
        if "/results" in url:
            return FakeResponse(self.results_payload)
        return FakeResponse({}, 404)


def test_infer_from_image_normalizes_vision_result():
    submit = {"job_id": "job-vision-1", "status": "completed"}
    results = {
        "result": {
            "poster_title": None,
            "scene_description": None,
            "hazards": ["fire in a pan"],
            "critical_dos": ["Cover the fire with a lid"],
            "critical_donts": ["Do NOT use water to put out a grease fire"],
        },
        "annotations": {
            "hazards": [
                {
                    "confidence": 0.9,
                    "sources": [{"page_num": 1, "bbox_norm": [0.2, 0.3, 0.6, 0.5]}],
                }
            ]
        },
    }
    http = FakeExtractHttpClient(submit, results)
    extract = SarvamExtract(settings=_live_settings(), client=http)
    result = asyncio.run(extract.infer_from_image(b"fake-image", "textless.png", "en-IN"))
    assert result["title"] == "Fire in a pan"
    assert result["hazards"] == ["fire in a pan"]
    assert result["critical_dos"] == ["Cover the fire with a lid"]
    assert result["critical_donts"] == ["Do NOT use water to put out a grease fire"]
    assert result["extract_meta"]["source"] == "document_ai_vision_infer"
    assert result["extract_meta"]["job_id"] == "job-vision-1"
    assert len(result["bbox_regions"]) == 1
    assert http.calls[0]["url"] == "/doc-ai/v1/job/extract"


def _live_settings():
    return replace(
        get_settings(),
        sarvam_api_key="test-key",
        sarvam_tts_model="test-model-secret-xyz",
        force_offline=False,
    )


def _chat_payload(content: str, request_id: str = "req-reasoner-1"):
    return {
        "id": request_id,
        "model": "sarvam-105b-conversations",
        "choices": [{"message": {"content": content}}],
        "usage": {"prompt_tokens": 120, "completion_tokens": 80, "total_tokens": 200},
    }


def test_ensure_negation_prefixes_missing_negation():
    assert ensure_negation("Pour water on a grease fire") == "Do NOT pour water on a grease fire"
    assert ensure_negation("Do NOT pour water on a grease fire") == "Do NOT pour water on a grease fire"
    assert ensure_negation("Never touch the panel") == "Never touch the panel"


def test_normalize_reasoned_rules_moves_negated_dos_and_adds_deterministic_donts():
    parsed = {
        "hazards": ["Burning oil in pan"],
        "critical_dos": [
            "Turn off the stove and gas knob immediately",
            "Do NOT pour water on the pan",
        ],
        "critical_donts": ["Carry the burning pan outside"],
        "hints": [
            {"rule": "Turn off the stove and gas knob immediately", "hint": "What should you switch off first?"},
        ],
    }
    result = normalize_reasoned_rules(parsed, title="KITCHEN SAFETY: GREASE FIRE")
    assert result["critical_dos"] == ["Turn off the stove and gas knob immediately"]
    assert "Do NOT pour water on the pan" in result["critical_donts"]
    assert "Do NOT carry the burning pan outside" in result["critical_donts"]
    assert "Do NOT pour water on a grease or oil fire" in result["critical_donts"]
    rules = {item["rule"] for item in result["hints"]}
    assert rules == set(result["critical_dos"]) | set(result["critical_donts"])
    assert result["hints"][0]["hint"] == "What should you switch off first?"


def test_merge_reasoned_rules_keeps_extracted_first_and_fills_missing():
    extracted = {
        "hazards": ["Burning oil in pan"],
        "critical_dos": ["Turn off the stove and gas knob immediately"],
        "critical_donts": [],
    }
    reasoned = {
        "hazards": ["Burning oil in pan", "Heavy kitchen smoke"],
        "critical_dos": [
            "Turn off the stove and gas knob immediately",
            "Cover the pan with a metal lid or metal tray",
        ],
        "critical_donts": ["Do NOT pour water on a grease or oil fire"],
        "hints": [
            {"rule": "Cover the pan with a metal lid or metal tray", "hint": "What should you cover the pan with?"},
        ],
    }
    merged = merge_reasoned_rules(extracted, reasoned)
    assert merged["hazards"] == ["Burning oil in pan", "Heavy kitchen smoke"]
    assert merged["critical_dos"] == [
        "Turn off the stove and gas knob immediately",
        "Cover the pan with a metal lid or metal tray",
    ]
    assert "Do NOT pour water on a grease or oil fire" in merged["critical_donts"]
    assert merged["added_hazards"] == 1
    assert merged["added_dos"] == 1
    assert merged["added_donts"] >= 1
    hints = {item["rule"]: item["hint"] for item in merged["hints"]}
    assert hints["Cover the pan with a metal lid or metal tray"] == "What should you cover the pan with?"
    assert set(hints) == set(merged["critical_dos"]) | set(merged["critical_donts"])


def test_merge_reasoned_rules_drops_misclassified_extracted_donts():
    extracted = {
        "hazards": ["Burning oil in pan", "Heavy kitchen smoke"],
        "critical_dos": ["Report hazards to the warden"],
        "critical_donts": ["Burning oil in pan", "Heavy kitchen smoke"],
    }
    reasoned = {
        "hazards": ["Burning oil in pan", "Heavy kitchen smoke"],
        "critical_dos": [
            "Report hazards to the warden",
            "Turn off the stove and gas knob immediately",
            "Cover the pan with a metal lid or metal tray",
        ],
        "critical_donts": ["Do NOT pour water on a grease or oil fire"],
        "hints": [
            {"rule": "Cover the pan with a metal lid or metal tray", "hint": "What should you cover the pan with?"},
        ],
    }
    merged = merge_reasoned_rules(extracted, reasoned)
    assert "Burning oil in pan" not in merged["critical_donts"]
    assert "Heavy kitchen smoke" not in merged["critical_donts"]
    assert all("not" in item.lower() or "never" in item.lower() for item in merged["critical_donts"])
    assert "Turn off the stove and gas knob immediately" in merged["critical_dos"]
    assert "Do NOT pour water on a grease or oil fire" in merged["critical_donts"]


def test_poster_text_from_extract_collects_visible_strings():
    raw_result = {
        "poster_title": "KITCHEN SAFETY",
        "hazards": ["Burning oil in pan"],
        "critical_dos": [],
        "critical_donts": [],
    }
    raw_annotations = {
        "hazards": [
            {
                "confidence": 0.98,
                "sources": [{"page_num": 1, "bbox_norm": [0.1, 0.2, 0.3, 0.25]}],
            }
        ]
    }
    text = poster_text_from_extract(raw_result, raw_annotations)
    assert "KITCHEN SAFETY" in text
    assert "Burning oil in pan" in text
    assert "bbox_norm" not in text


def test_sarvam_reasoner_parses_json_and_normalizes():
    content = json.dumps(
        {
            "hazards": ["Burning oil in pan"],
            "critical_dos": ["Turn off the stove and gas knob immediately", "Cover the pan with a metal lid"],
            "critical_donts": ["Pour water on a grease fire"],
            "hints": [
                {"rule": "Cover the pan with a metal lid", "hint": "What should you cover the pan with?"},
            ],
        }
    )
    http = FakeHttpClient(FakeResponse(_chat_payload(content)))
    reasoner = SarvamRuleReasoner(settings=_live_settings(), client=http)
    result = asyncio.run(
        reasoner.infer_rules(
            title="KITCHEN SAFETY: GREASE FIRE",
            hazards=["Burning oil in pan"],
            critical_dos=[],
            critical_donts=[],
            poster_text="Burning oil in pan | Smoke everywhere",
        )
    )
    assert result["ok"] is True
    assert result["source"] == "sarvam_105b_reasoner"
    assert result["request_id"] == "req-reasoner-1"
    assert result["critical_dos"] == [
        "Turn off the stove and gas knob immediately",
        "Cover the pan with a metal lid",
    ]
    assert "Do NOT pour water on a grease fire" in result["critical_donts"]
    assert "Do NOT pour water on a grease or oil fire" in result["critical_donts"]
    assert http.calls[0]["url"] == "/v2/chat/completions"
    assert http.calls[0]["json"]["model"] == "sarvam-105b-conversations"
    assert http.calls[0]["json"]["response_format"]["type"] == "json_schema"


def test_sarvam_reasoner_rejects_incomplete_rules():
    content = json.dumps(
        {
            "hazards": ["Burning oil in pan"],
            "critical_dos": [],
            "critical_donts": ["Do NOT pour water on a grease fire"],
            "hints": [],
        }
    )
    http = FakeHttpClient(FakeResponse(_chat_payload(content)))
    reasoner = SarvamRuleReasoner(settings=_live_settings(), client=http)
    with pytest.raises(ReasonerUnavailableError):
        asyncio.run(reasoner.infer_rules(title="Kitchen", poster_text="Burning oil"))


def test_sarvam_reasoner_requires_live_credentials():
    settings = replace(_live_settings(), force_offline=True)
    reasoner = SarvamRuleReasoner(settings=settings, client=FakeHttpClient(FakeResponse({})))
    with pytest.raises(ReasonerUnavailableError):
        asyncio.run(reasoner.infer_rules(title="Kitchen"))


class FakeReasoner:
    def __init__(self, result):
        self.result = result
        self.calls = []

    async def infer_rules(self, **kwargs):
        self.calls.append(kwargs)
        return self.result

    async def aclose(self):
        pass


def _mock_live_poster_services(live_client, prism_choice="needs_clarification"):
    async def fake_extract(image_bytes, filename="poster.png", language="en-IN"):
        return {
            "ok": True,
            "job_id": "job-reasoner-test",
            "status": "completed",
            "elapsed_s": 5.5,
            "polls": 1,
            "title": "KITCHEN SAFETY: GREASE FIRE",
            "hazards": ["Burning oil in pan"],
            "critical_dos": [],
            "critical_donts": [],
            "bbox_regions": [],
            "negation_warnings": [],
            "raw_result": {
                "poster_title": "KITCHEN SAFETY: GREASE FIRE",
                "hazards": ["Burning oil in pan", "Heavy kitchen smoke"],
                "critical_dos": [],
                "critical_donts": [],
            },
            "raw_annotations": {},
            "extract_meta": {"source": "document_ai_extract", "model": "sarvam-vision-v1", "job_id": "job-reasoner-test"},
        }

    async def fake_tts(**kwargs):
        return {"ok": False}

    async def fake_prism(**kwargs):
        if prism_choice == "safe_correct":
            return {
                "ok": True,
                "choice": "safe_correct",
                "raw_choice": "safe_correct",
                "prob": 0.95,
                "probabilities": {"safe_correct": 0.95, "partial_missing_step": 0.03, "critical_violation": 0.02},
                "thresholded": True,
                "latency_ms": 40.0,
                "request_id": "req-mocked-prism",
            }
        return {
            "ok": True,
            "choice": "needs_clarification",
            "raw_choice": "partial_missing_step",
            "prob": 0.6,
            "probabilities": {"safe_correct": 0.2, "partial_missing_step": 0.6, "critical_violation": 0.2},
            "thresholded": False,
            "latency_ms": 40.0,
            "request_id": "req-mocked-prism",
        }

    async def fake_debrief(**kwargs):
        return {"text": kwargs.get("local_text") or "stub", "audio_url": None, "translated": False, "ttfa_ms": None}

    live_client.app.state.extract.extract = fake_extract

    async def fail_vision(*args, **kwargs):
        raise AssertionError("vision infer should not run when text extract has usable content")

    live_client.app.state.extract.infer_from_image = fail_vision
    live_client.app.state.tts.synthesize = fake_tts
    live_client.app.state.prism.evaluate = fake_prism
    live_client.app.state.debrief.generate_debrief = fake_debrief


def test_upload_reasons_missing_rules_and_drill_uses_hints(live_client):
    _mock_live_poster_services(live_client)
    fake_reasoner = FakeReasoner(
        {
            "ok": True,
            "hazards": ["Burning oil in pan", "Heavy kitchen smoke"],
            "critical_dos": [
                "Turn off the stove and gas knob immediately",
                "Cover the pan with a metal lid or metal tray",
            ],
            "critical_donts": ["Do NOT pour water on a grease or oil fire"],
            "hints": [
                {
                    "rule": "Turn off the stove and gas knob immediately",
                    "hint": "What should you switch off first?",
                },
                {
                    "rule": "Cover the pan with a metal lid or metal tray",
                    "hint": "What should you cover the pan with?",
                },
                {
                    "rule": "Do NOT pour water on a grease or oil fire",
                    "hint": "What should you use instead of water?",
                },
            ],
            "latency_ms": 1800.0,
            "request_id": "req-reasoner-1",
            "model": "sarvam-105b-conversations",
            "source": "sarvam_105b_reasoner",
        }
    )
    live_client.app.state.reasoner = fake_reasoner

    with open(POSTER_PATH, "rb") as handle:
        upload = live_client.post(
            "/api/posters/upload",
            files={"file": ("plain_safety_poster.png", handle, "image/png")},
            data={"language_code": "en-IN"},
        )
    assert upload.status_code == 200, upload.text
    poster = upload.json()["poster"]
    assert poster["status"] == "UNVERIFIED"
    assert poster["critical_dos"] == [
        "Turn off the stove and gas knob immediately",
        "Cover the pan with a metal lid or metal tray",
    ]
    assert "Do NOT pour water on a grease or oil fire" in poster["critical_donts"]
    assert poster["reasoned_rules"]["request_id"] == "req-reasoner-1"
    assert len(poster["reasoned_rules"]["hints"]) >= 3
    assert poster["extract_meta"]["reasoned_rules"]["source"] == "sarvam_105b_reasoner"
    assert len(fake_reasoner.calls) == 1
    assert "KITCHEN SAFETY" in fake_reasoner.calls[0]["poster_text"]

    telemetry = live_client.get("/api/telemetry").json()
    assert telemetry["db_counts"]["beta_telemetry"] > 0
    audit = live_client.get("/api/audit").json()["rows"]
    upload_row = next(row for row in audit if row["event_type"] == "POSTER_UPLOADED")
    assert upload_row["detail"]["reasoned_rules"] is True

    verify = live_client.post(
        f"/api/posters/{poster['id']}/verify",
        json={
            "hazards": poster["hazards"],
            "critical_dos": poster["critical_dos"],
            "critical_donts": poster["critical_donts"],
            "verified_by": "trainee",
            "confirmed": True,
        },
    )
    assert verify.status_code == 200, verify.text
    assert verify.json()["poster"]["status"] == "VERIFIED"

    start = live_client.post(f"/api/posters/{poster['id']}/start", json={})
    assert start.status_code == 200, start.text
    partial = live_client.post(
        f"/api/drills/{start.json()['run_id']}/respond",
        json={
            "rule_hash": start.json()["rule_hash"],
            "action_text": "Turn off the stove and gas knob immediately",
            "response_time_ms": 1500,
            "language_code": "en-IN",
        },
    )
    assert partial.status_code == 200, partial.text
    assert partial.json()["verdict"] == "PARTIAL"
    assert "What should you cover the pan with?" in partial.json()["feedback"]["spoken_text"]

    start2 = live_client.post(f"/api/posters/{poster['id']}/start", json={})
    hazard = live_client.post(
        f"/api/drills/{start2.json()['run_id']}/respond",
        json={
            "rule_hash": start2.json()["rule_hash"],
            "action_text": "Pour water on the burning oil pan",
            "response_time_ms": 900,
            "language_code": "en-IN",
        },
    )
    assert hazard.status_code == 200, hazard.text
    assert hazard.json()["verdict"] == "CRITICAL_HAZARD"
    assert hazard.json()["deterministic_block_hit"] is True
    assert "What should you use instead of water?" in hazard.json()["feedback"]["spoken_text"]


def test_upload_reasons_when_extracted_donts_lack_negation(live_client):
    _mock_live_poster_services(live_client)

    async def fake_extract(image_bytes, filename="poster.png", language="en-IN"):
        return {
            "ok": True,
            "job_id": "job-reasoner-test-2",
            "status": "completed",
            "elapsed_s": 5.5,
            "polls": 1,
            "title": "KITCHEN SAFETY",
            "hazards": ["Burning oil in pan", "Heavy kitchen smoke"],
            "critical_dos": ["Report hazards to the warden"],
            "critical_donts": ["Burning oil in pan", "Heavy kitchen smoke"],
            "bbox_regions": [],
            "negation_warnings": [],
            "raw_result": {
                "poster_title": "KITCHEN SAFETY",
                "hazards": ["Burning oil in pan", "Heavy kitchen smoke"],
                "critical_dos": ["Report hazards to the warden"],
                "critical_donts": ["Burning oil in pan", "Heavy kitchen smoke"],
            },
            "raw_annotations": {},
            "extract_meta": {"source": "document_ai_extract", "model": "sarvam-vision-v1", "job_id": "job-reasoner-test-2"},
        }

    live_client.app.state.extract.extract = fake_extract
    fake_reasoner = FakeReasoner(
        {
            "ok": True,
            "hazards": ["Burning oil in pan", "Heavy kitchen smoke"],
            "critical_dos": [
                "Report hazards to the warden",
                "Turn off the stove and gas knob immediately",
                "Cover the pan with a metal lid or metal tray",
            ],
            "critical_donts": ["Do NOT pour water on a grease or oil fire"],
            "hints": [
                {"rule": "Turn off the stove and gas knob immediately", "hint": "What should you switch off first?"},
                {"rule": "Cover the pan with a metal lid or metal tray", "hint": "What should you cover the pan with?"},
            ],
            "latency_ms": 2100.0,
            "request_id": "req-reasoner-2",
            "model": "sarvam-105b-conversations",
            "source": "sarvam_105b_reasoner",
        }
    )
    live_client.app.state.reasoner = fake_reasoner

    with open(POSTER_PATH, "rb") as handle:
        upload = live_client.post(
            "/api/posters/upload",
            files={"file": ("plain_safety_poster.png", handle, "image/png")},
            data={"language_code": "en-IN"},
        )
    assert upload.status_code == 200, upload.text
    poster = upload.json()["poster"]
    assert len(fake_reasoner.calls) == 1
    assert poster["reasoned_rules"]["request_id"] == "req-reasoner-2"
    assert "Burning oil in pan" not in poster["critical_donts"]
    assert "Heavy kitchen smoke" not in poster["critical_donts"]
    assert all("not" in item.lower() or "never" in item.lower() for item in poster["critical_donts"])
    assert "Turn off the stove and gas knob immediately" in poster["critical_dos"]
    assert "Do NOT pour water on a grease or oil fire" in poster["critical_donts"]


def test_upload_uses_vision_infer_for_textless_poster(live_client):
    _mock_live_poster_services(live_client)

    async def empty_extract(image_bytes, filename="poster.png", language="en-IN"):
        return {
            "ok": True,
            "job_id": "job-empty-text",
            "status": "completed",
            "elapsed_s": 5.0,
            "polls": 1,
            "title": "Uploaded Safety Poster",
            "hazards": [],
            "critical_dos": [],
            "critical_donts": [],
            "bbox_regions": [],
            "negation_warnings": [],
            "raw_result": {"poster_title": None, "hazards": [], "critical_dos": [], "critical_donts": []},
            "raw_annotations": {},
            "extract_meta": {"source": "document_ai_extract", "model": "sarvam-vision-v1", "job_id": "job-empty-text"},
        }

    vision_calls = []

    async def vision_infer(image_bytes, filename="poster.png", language="en-IN"):
        vision_calls.append({"filename": filename, "language": language})
        return {
            "ok": True,
            "job_id": "job-vision-1",
            "status": "completed",
            "elapsed_s": 11.0,
            "polls": 2,
            "title": "Fire in a pan",
            "scene_description": "",
            "hazards": ["fire in a pan"],
            "critical_dos": ["Cover the fire with a lid"],
            "critical_donts": ["Do NOT use water to put out a grease fire"],
            "bbox_regions": [],
            "negation_warnings": [],
            "raw_result": {
                "hazards": ["fire in a pan"],
                "critical_dos": ["Cover the fire with a lid"],
                "critical_donts": ["Do NOT use water to put out a grease fire"],
            },
            "raw_annotations": {},
            "extract_meta": {
                "source": "document_ai_vision_infer",
                "model": "sarvam-vision-v1",
                "job_id": "job-vision-1",
            },
        }

    live_client.app.state.extract.extract = empty_extract
    live_client.app.state.extract.infer_from_image = vision_infer
    fake_reasoner = FakeReasoner(
        {
            "ok": True,
            "hazards": ["fire in a pan"],
            "critical_dos": ["Turn off the stove immediately", "Cover the fire with a lid"],
            "critical_donts": ["Do NOT use water to put out a grease fire"],
            "hints": [
                {"rule": "Turn off the stove immediately", "hint": "What should you switch off first?"},
                {"rule": "Cover the fire with a lid", "hint": "What should you cover the pan with?"},
            ],
            "latency_ms": 900.0,
            "request_id": "req-reasoner-vision-1",
            "model": "sarvam-105b-conversations",
            "source": "sarvam_105b_reasoner",
        }
    )
    live_client.app.state.reasoner = fake_reasoner

    with open(POSTER_PATH, "rb") as handle:
        upload = live_client.post(
            "/api/posters/upload",
            files={"file": ("textless_poster.png", handle, "image/png")},
            data={"language_code": "en-IN"},
        )
    assert upload.status_code == 200, upload.text
    poster = upload.json()["poster"]
    assert len(vision_calls) == 1
    assert len(fake_reasoner.calls) == 1
    assert poster["title"] == "Fire in a pan"
    assert poster["extract_meta"]["source"] == "document_ai_vision_infer"
    assert poster["extract_meta"]["first_pass"]["job_id"] == "job-empty-text"
    assert poster["reasoned_rules"]["request_id"] == "req-reasoner-vision-1"
    assert "Turn off the stove immediately" in poster["critical_dos"]
    assert "Cover the fire with a lid" in poster["critical_dos"]
    assert "Do NOT use water to put out a grease fire" in poster["critical_donts"]
    assert poster["status"] == "UNVERIFIED"
