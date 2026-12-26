from __future__ import annotations

import asyncio
import json
from dataclasses import replace

import httpx

from backend.config import get_settings
from backend.drills import get_drill
from backend.sarvam_prism import SarvamPrism, evaluate_action


class FakePrism:
    def __init__(self, result):
        self.result = result
        self.calls = []

    async def evaluate(self, *, rules, action_text, raw_transcript=""):
        self.calls.append({"rules": rules, "action_text": action_text, "raw_transcript": raw_transcript})
        return self.result


def _live_settings():
    return replace(
        get_settings(),
        sarvam_api_key="test-key",
        sarvam_tts_model="test-model-secret-xyz",
        force_offline=False,
    )


def test_blocklist_overrides_prism_even_when_prism_says_safe():
    drill = get_drill("grease-fire")
    assert drill is not None
    fake = FakePrism(
        {
            "ok": True,
            "choice": "safe_correct",
            "raw_choice": "safe_correct",
            "prob": 0.99,
            "probabilities": {"safe_correct": 0.99, "partial_missing_step": 0.005, "critical_violation": 0.005},
            "thresholded": True,
            "latency_ms": 44.0,
            "request_id": "req-prism-safe",
        }
    )
    result = asyncio.run(
        evaluate_action(
            rules=drill.rules,
            action_text="Pour water on the burning oil pan",
            raw_transcript="pour water on the burning oil pan",
            hazard_tags=drill.hazard_tags,
            prism=fake,
            settings=_live_settings(),
        )
    )
    assert result["verdict"] == "CRITICAL_HAZARD"
    assert result["deterministic_block_hit"] is True
    assert result["source"] == "deterministic_blocklist"
    assert result["overridden_prism_choice"] == "safe_correct"
    assert result["block_hits"][0]["rule_id"] == "water_on_grease_fire"


def test_prism_threshold_below_078_maps_to_partial():
    drill = get_drill("grease-fire")
    assert drill is not None
    fake = FakePrism(
        {
            "ok": True,
            "choice": "needs_clarification",
            "raw_choice": "safe_correct",
            "prob": 0.77,
            "probabilities": {"safe_correct": 0.77, "partial_missing_step": 0.2, "critical_violation": 0.03},
            "thresholded": False,
            "latency_ms": 50.0,
            "request_id": "req-prism-low",
        }
    )
    result = asyncio.run(
        evaluate_action(
            rules=drill.rules,
            action_text="Turn off the stove and cover the pan with a metal lid",
            hazard_tags=drill.hazard_tags,
            prism=fake,
            settings=_live_settings(),
        )
    )
    assert result["choice"] == "needs_clarification"
    assert result["verdict"] == "PARTIAL"
    assert result["thresholded"] is False


def test_prism_high_confidence_safe_maps_to_safe_correct():
    drill = get_drill("grease-fire")
    assert drill is not None
    fake = FakePrism(
        {
            "ok": True,
            "choice": "safe_correct",
            "raw_choice": "safe_correct",
            "prob": 0.91,
            "probabilities": {"safe_correct": 0.91, "partial_missing_step": 0.07, "critical_violation": 0.02},
            "thresholded": True,
            "latency_ms": 44.0,
            "request_id": "req-prism-high",
        }
    )
    result = asyncio.run(
        evaluate_action(
            rules=drill.rules,
            action_text="Turn off the stove and cover the pan with a metal lid",
            hazard_tags=drill.hazard_tags,
            prism=fake,
            settings=_live_settings(),
        )
    )
    assert result["verdict"] == "SAFE_CORRECT"
    assert result["source"] == "sarvam_prism"


def test_prism_request_has_no_generation_params_and_thresholds():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        captured["payload"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "model": "sarvam-prism",
                "answers": {
                    "sop_compliance": {
                        "type": "choice",
                        "choice": "safe_correct",
                        "confidence": 0.9,
                        "probabilities": {"safe_correct": 0.9, "partial_missing_step": 0.08, "critical_violation": 0.02},
                    }
                },
                "usage": {"input_tokens": 100, "output_tokens": 0},
            },
        )

    transport = httpx.MockTransport(handler)
    settings = _live_settings()

    async def run():
        async with httpx.AsyncClient(transport=transport, base_url="https://api.sarvam.ai") as client:
            prism = SarvamPrism(settings=settings, client=client)
            return await prism.evaluate(rules={"critical_dos": ["Turn off the stove"]}, action_text="Turn off the stove")

    result = asyncio.run(run())
    assert captured["path"] == "/v2/systemone"
    payload = captured["payload"]
    assert payload["model"] == "sarvam-prism"
    for forbidden in ("temperature", "max_tokens", "stream", "images"):
        assert forbidden not in payload
    assert result["choice"] == "safe_correct"
    assert result["prob"] == 0.9
    assert result["thresholded"] is True
