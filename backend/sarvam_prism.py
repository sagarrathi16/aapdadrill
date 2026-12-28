"""Sarvam Prism (POST /v2/systemone) SOP scorer with deterministic blocklist override."""
from __future__ import annotations

import time
from typing import Any, Iterable

import httpx

from backend.config import PRISM_MODEL_ID, get_settings
from backend.sop_engine import check_critical_donts, deterministic_score, extract_final_action

PRISM_THRESHOLD = 0.78

PRISM_QUESTION = {
    "sop_compliance": {
        "type": "choice",
        "instructions": (
            "Choose how well the user's emergency action follows the safety SOP rules. "
            "critical_violation means it does something explicitly forbidden or dangerous. "
            "partial_missing_step means it is on the right track but misses a critical step. "
            "safe_correct means it follows the critical dos and avoids all critical donts."
        ),
        "criteria": {
            "safe_correct": "The action follows the critical dos and avoids every critical don't.",
            "partial_missing_step": "The action is safe but misses one or more critical steps.",
            "critical_violation": "The action does something explicitly forbidden or dangerous.",
        },
    }
}

VERDICT_BY_CHOICE = {
    "safe_correct": "SAFE_CORRECT",
    "partial_missing_step": "PARTIAL",
    "critical_violation": "CRITICAL_HAZARD",
    "needs_clarification": "PARTIAL",
}


class PrismUnavailableError(RuntimeError):
    pass


class SarvamPrism:
    def __init__(self, settings=None, client: httpx.AsyncClient | None = None):
        self.settings = settings or get_settings()
        self._own_client = client is None
        self.client = client or httpx.AsyncClient(
            base_url=self.settings.sarvam_base_url,
            headers={"api-subscription-key": self.settings.sarvam_api_key},
            timeout=httpx.Timeout(30.0, connect=10.0),
        )

    async def aclose(self) -> None:
        if self._own_client:
            await self.client.aclose()

    async def evaluate(self, *, rules: dict[str, Any], action_text: str, raw_transcript: str = "") -> dict[str, Any]:
        if not self.settings.use_live:
            raise PrismUnavailableError("Live Sarvam credentials are not configured")
        payload = {
            "model": PRISM_MODEL_ID,
            "state": {
                "sop_rules": rules,
                "user_cleaned_action": action_text,
                "raw_backtrack": raw_transcript or "",
            },
            "questions": PRISM_QUESTION,
        }
        start = time.perf_counter()
        try:
            resp = await self.client.post("/v2/systemone", json=payload)
            latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
        except Exception as exc:  # noqa: BLE001
            raise PrismUnavailableError(self.settings.sanitize(str(exc))) from exc
        if resp.status_code != 200:
            raise PrismUnavailableError(f"Prism HTTP {resp.status_code}: {self.settings.sanitize(resp.text[:300])}")
        body = resp.json()
        answer = (body.get("answers") or {}).get("sop_compliance") or {}
        raw_choice = answer.get("choice") or "needs_clarification"
        probabilities = answer.get("probabilities") or {}
        prob = float(probabilities.get(raw_choice, answer.get("confidence", 0.0)) or 0.0)
        thresholded = prob >= PRISM_THRESHOLD
        choice = raw_choice if thresholded else "needs_clarification"
        return {
            "ok": True,
            "choice": choice,
            "raw_choice": raw_choice,
            "prob": round(prob, 4),
            "probabilities": probabilities,
            "thresholded": thresholded,
            "threshold": PRISM_THRESHOLD,
            "latency_ms": latency_ms,
            "request_id": body.get("request_id") or body.get("id") or getattr(resp, "headers", {}).get("x-request-id"),
            "usage": body.get("usage"),
            "source": "sarvam_prism",
        }


async def evaluate_action(
    *,
    rules: dict[str, Any],
    action_text: str,
    raw_transcript: str = "",
    hazard_tags: Iterable[str],
    prism: SarvamPrism | None = None,
    settings=None,
) -> dict[str, Any]:
    """Deterministic blocklist first; Prism second; deterministic fallback if offline."""
    settings = settings or get_settings()
    final_action = extract_final_action(action_text)
    block_hits = check_critical_donts(final_action, hazard_tags)
    prism_result: dict[str, Any] | None = None
    prism_error: str | None = None
    if settings.use_live:
        own = prism is None
        prism_client = prism or SarvamPrism(settings=settings)
        prism_rules = {
            "hazards": rules.get("hazards") or [],
            "critical_dos": rules.get("critical_dos") or [],
            "critical_donts": rules.get("critical_donts") or [],
        }
        try:
            prism_result = await prism_client.evaluate(
                rules=prism_rules, action_text=final_action, raw_transcript=raw_transcript
            )
        except Exception as exc:  # noqa: BLE001
            prism_error = settings.sanitize(str(exc))
        finally:
            if own:
                await prism_client.aclose()
    if block_hits:
        return {
            "choice": "critical_violation",
            "verdict": "CRITICAL_HAZARD",
            "prob": 1.0,
            "probabilities": {"safe_correct": 0.0, "partial_missing_step": 0.0, "critical_violation": 1.0},
            "thresholded": True,
            "deterministic_block_hit": True,
            "block_hits": block_hits,
            "prism_choice": prism_result.get("raw_choice") if prism_result else None,
            "prism_prob": prism_result.get("prob") if prism_result else None,
            "prism_latency_ms": prism_result.get("latency_ms") if prism_result else None,
            "prism_request_id": prism_result.get("request_id") if prism_result else None,
            "prism_error": prism_error,
            "source": "deterministic_blocklist",
            "overridden_prism_choice": prism_result.get("raw_choice") if prism_result else None,
            "final_action_text": final_action,
        }
    if prism_result and prism_result.get("ok"):
        choice = prism_result["choice"]
        return {
            "choice": choice,
            "verdict": VERDICT_BY_CHOICE.get(choice, "PARTIAL"),
            "prob": prism_result["prob"],
            "probabilities": prism_result.get("probabilities") or {},
            "thresholded": prism_result.get("thresholded", False),
            "deterministic_block_hit": False,
            "block_hits": [],
            "prism_choice": prism_result.get("raw_choice"),
            "prism_prob": prism_result.get("prob"),
            "prism_latency_ms": prism_result.get("latency_ms"),
            "prism_request_id": prism_result.get("request_id"),
            "prism_error": None,
            "source": "sarvam_prism",
            "final_action_text": final_action,
        }
    fallback = deterministic_score(final_action, rules, hazard_tags)
    return {
        "choice": fallback["choice"],
        "verdict": VERDICT_BY_CHOICE.get(fallback["choice"], "PARTIAL"),
        "prob": fallback["prob"],
        "probabilities": fallback.get("probabilities") or {},
        "thresholded": True,
        "deterministic_block_hit": False,
        "block_hits": [],
        "prism_choice": None,
        "prism_prob": None,
        "prism_latency_ms": None,
        "prism_request_id": None,
        "prism_error": prism_error,
        "source": fallback.get("source", "deterministic_rules"),
        "matched_dos": fallback.get("matched_dos", []),
        "matched_donts": fallback.get("matched_donts", []),
        "final_action_text": final_action,
    }
