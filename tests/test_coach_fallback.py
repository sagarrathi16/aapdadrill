from __future__ import annotations

import asyncio
import json
from dataclasses import replace

import pytest

from backend.config import get_settings
from backend.drills import get_drill
from backend.feedback_coach import apply_ai_feedback, build_feedback
from backend.sarvam_coach import CoachUnavailableError, SarvamCoach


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


def _live_settings():
    return replace(
        get_settings(),
        sarvam_api_key="test-key",
        sarvam_tts_model="test-model-secret-xyz",
        force_offline=False,
    )


def _chat_payload(content: str, request_id: str = "req-coach-1"):
    return {
        "id": request_id,
        "model": "sarvam-105b-conversations",
        "choices": [{"message": {"content": content}}],
        "usage": {"prompt_tokens": 100, "completion_tokens": 30, "total_tokens": 130},
    }


def test_apply_ai_feedback_partial_maps_steps_and_hint():
    drill = get_drill("grease-fire")
    assert drill is not None
    base = build_feedback(
        verdict="PARTIAL",
        rules=drill.rules,
        final_action_text="uhh maybe something with the pan",
        block_hits=[],
        drill_id=drill.id,
    )
    ai = {
        "matched_steps": [drill.rules["critical_dos"][0]],
        "missing_steps": [],
        "hint": "What should you cover the pan with?",
        "why": "Your call was unclear.",
    }
    merged = apply_ai_feedback(base, ai, drill.rules, "PARTIAL")
    assert merged["matched_steps"] == [drill.rules["critical_dos"][0]]
    assert merged["missing_steps"] == [drill.rules["critical_dos"][1]]
    assert "You got Turn off the stove and gas knob immediately" in merged["spoken_text"]
    assert "Hint: What should you cover the pan with?" in merged["spoken_text"]
    assert merged["source"] == "sarvam_105b_coach"


def test_apply_ai_feedback_partial_with_no_matched_steps_uses_why():
    drill = get_drill("grease-fire")
    assert drill is not None
    base = build_feedback(
        verdict="PARTIAL",
        rules=drill.rules,
        final_action_text="garbled audio",
        block_hits=[],
        drill_id=drill.id,
    )
    ai = {
        "matched_steps": [],
        "missing_steps": [],
        "hint": "What does the poster say to do about the smoke?",
        "why": "I could not match your call to a poster step.",
    }
    merged = apply_ai_feedback(base, ai, drill.rules, "PARTIAL")
    assert merged["spoken_text"].startswith("Almost. I could not match your call to a poster step.")
    assert "Hint: What does the poster say to do about the smoke?" in merged["spoken_text"]


def test_apply_ai_feedback_ignores_steps_not_on_the_poster():
    drill = get_drill("grease-fire")
    assert drill is not None
    base = build_feedback(
        verdict="PARTIAL",
        rules=drill.rules,
        final_action_text="garbled audio",
        block_hits=[],
        drill_id=drill.id,
    )
    ai = {
        "matched_steps": ["Invented step not on the poster"],
        "missing_steps": [],
        "hint": "Check the poster.",
        "why": "Your call was unclear.",
    }
    merged = apply_ai_feedback(base, ai, drill.rules, "PARTIAL")
    assert merged["matched_steps"] == []
    assert merged["missing_steps"] == list(drill.rules["critical_dos"])


def test_apply_ai_feedback_safe_uses_matched_steps():
    drill = get_drill("grease-fire")
    assert drill is not None
    base = build_feedback(
        verdict="SAFE_CORRECT",
        rules=drill.rules,
        final_action_text="garbled audio",
        block_hits=[],
        drill_id=drill.id,
    )
    ai = {
        "matched_steps": list(drill.rules["critical_dos"]),
        "missing_steps": [],
        "hint": "",
        "why": "You did it.",
    }
    merged = apply_ai_feedback(base, ai, drill.rules, "SAFE_CORRECT")
    assert "Safe call. You did the right thing:" in merged["spoken_text"]
    assert drill.rules["critical_dos"][0] in merged["spoken_text"]
    assert merged["session_complete"] is True


def test_apply_ai_feedback_critical_uses_why_and_hint():
    drill = get_drill("grease-fire")
    assert drill is not None
    base = build_feedback(
        verdict="CRITICAL_HAZARD",
        rules=drill.rules,
        final_action_text="garbled audio",
        block_hits=[],
        drill_id=drill.id,
    )
    ai = {
        "matched_steps": [],
        "missing_steps": [],
        "hint": "What should you do instead of water?",
        "why": "Water spreads a grease fire.",
    }
    merged = apply_ai_feedback(base, ai, drill.rules, "CRITICAL_HAZARD")
    assert merged["spoken_text"] == "That's unsafe. Water spreads a grease fire. Hint: What should you do instead of water?"
    assert merged["hint"] == "What should you do instead of water?"


def test_sarvam_coach_parses_structured_response():
    drill = get_drill("grease-fire")
    assert drill is not None
    content = json.dumps(
        {
            "matched_steps": [drill.rules["critical_dos"][0]],
            "missing_steps": [],
            "hint": "What should you cover the pan with?",
            "why": "Your call was unclear.",
        }
    )
    http = FakeHttpClient(FakeResponse(_chat_payload(content)))
    coach = SarvamCoach(settings=_live_settings(), client=http)
    result = asyncio.run(
        coach.coach(
            rules=drill.rules,
            action_text="uhh maybe something with the pan",
            verdict="PARTIAL",
        )
    )
    assert result["matched_steps"] == [drill.rules["critical_dos"][0]]
    assert result["missing_steps"] == [drill.rules["critical_dos"][1]]
    assert result["hint"] == "What should you cover the pan with?"
    assert result["request_id"] == "req-coach-1"
    assert result["source"] == "sarvam_105b_coach"
    assert http.calls[0]["url"] == "/v2/chat/completions"
    assert http.calls[0]["json"]["model"] == "sarvam-105b-conversations"
    assert http.calls[0]["json"]["response_format"]["type"] == "json_schema"


def test_sarvam_coach_rejects_non_json_content():
    drill = get_drill("grease-fire")
    assert drill is not None
    http = FakeHttpClient(FakeResponse(_chat_payload("not json at all")))
    coach = SarvamCoach(settings=_live_settings(), client=http)
    with pytest.raises(CoachUnavailableError):
        asyncio.run(coach.coach(rules=drill.rules, action_text="garbled", verdict="PARTIAL"))


def test_sarvam_coach_requires_live_credentials():
    drill = get_drill("grease-fire")
    assert drill is not None
    settings = replace(_live_settings(), force_offline=True)
    coach = SarvamCoach(settings=settings, client=FakeHttpClient(FakeResponse({})))
    with pytest.raises(CoachUnavailableError):
        asyncio.run(coach.coach(rules=drill.rules, action_text="garbled", verdict="PARTIAL"))


class FakeCoach:
    def __init__(self, result):
        self.result = result
        self.calls = []

    async def coach(self, **kwargs):
        self.calls.append(kwargs)
        return self.result

    async def aclose(self):
        pass


def _mock_live_services(live_client, prism_choice="needs_clarification"):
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

    live_client.app.state.prism.evaluate = fake_prism
    live_client.app.state.debrief.generate_debrief = fake_debrief


def test_respond_uses_ai_coach_fallback_for_unmatched_call(live_client):
    _mock_live_services(live_client)
    drill = get_drill("grease-fire")
    assert drill is not None
    fake = FakeCoach(
        {
            "ok": True,
            "matched_steps": [drill.rules["critical_dos"][0]],
            "missing_steps": [drill.rules["critical_dos"][1]],
            "hint": "What should you cover the pan with?",
            "why": "Your call was unclear.",
            "latency_ms": 1800.0,
            "request_id": "req-coach-1",
            "model": "sarvam-105b-conversations",
            "source": "sarvam_105b_coach",
        }
    )
    live_client.app.state.coach = fake
    start = live_client.post("/api/drills/grease-fire/start", json={})
    run_id = start.json()["run_id"]
    response = live_client.post(
        f"/api/drills/{run_id}/respond",
        json={
            "rule_hash": start.json()["rule_hash"],
            "action_text": "uhh maybe something with the pan I don't know",
            "response_time_ms": 1500,
            "language_code": "en-IN",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["verdict"] == "PARTIAL"
    assert body["feedback"]["source"] == "sarvam_105b_coach"
    assert body["feedback"]["coach"]["request_id"] == "req-coach-1"
    assert "Hint: What should you cover the pan with?" in body["feedback"]["spoken_text"]
    assert len(fake.calls) == 1
    assert fake.calls[0]["verdict"] == "PARTIAL"
    assert fake.calls[0]["rules"] == drill.rules


def test_respond_skips_ai_coach_for_clear_safe_call(live_client):
    _mock_live_services(live_client, prism_choice="safe_correct")
    fake = FakeCoach({"matched_steps": [], "missing_steps": [], "hint": "unused", "why": "unused"})
    live_client.app.state.coach = fake
    start = live_client.post("/api/drills/grease-fire/start", json={})
    response = live_client.post(
        f"/api/drills/{start.json()['run_id']}/respond",
        json={
            "rule_hash": start.json()["rule_hash"],
            "action_text": "Turn off the stove and cover the pan with a metal lid",
            "response_time_ms": 1200,
            "language_code": "en-IN",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["verdict"] == "SAFE_CORRECT"
    assert body["feedback"]["source"] == "deterministic"
    assert fake.calls == []


def test_respond_skips_ai_coach_for_blocklist_hit(live_client):
    _mock_live_services(live_client)
    fake = FakeCoach({"matched_steps": [], "missing_steps": [], "hint": "unused", "why": "unused"})
    live_client.app.state.coach = fake
    start = live_client.post("/api/drills/grease-fire/start", json={})
    response = live_client.post(
        f"/api/drills/{start.json()['run_id']}/respond",
        json={
            "rule_hash": start.json()["rule_hash"],
            "action_text": "Pour water on the burning oil pan",
            "response_time_ms": 900,
            "language_code": "en-IN",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["verdict"] == "CRITICAL_HAZARD"
    assert body["feedback"]["source"] == "deterministic"
    assert fake.calls == []


def test_respond_ai_coach_failure_falls_back_to_deterministic(live_client):
    _mock_live_services(live_client)

    class BrokenCoach:
        async def coach(self, **kwargs):
            raise CoachUnavailableError("timeout")

        async def aclose(self):
            pass

    live_client.app.state.coach = BrokenCoach()
    start = live_client.post("/api/drills/grease-fire/start", json={})
    response = live_client.post(
        f"/api/drills/{start.json()['run_id']}/respond",
        json={
            "rule_hash": start.json()["rule_hash"],
            "action_text": "uhh maybe something with the pan I don't know",
            "response_time_ms": 1500,
            "language_code": "en-IN",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["verdict"] == "PARTIAL"
    assert body["feedback"]["source"] == "deterministic"
    assert body["feedback"]["coach"]["source"] == "deterministic"
    assert "timeout" in body["feedback"]["coach"]["error"]
    assert body["feedback"]["spoken_text"].startswith("Almost.")
