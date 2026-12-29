"""Sarvam 105B fallback coach for noisy or ambiguous drill calls.

Secondary only: the deterministic SOP engine + Prism decide the verdict. When
the deterministic matcher cannot map the cleaned action to any of the poster's
critical Do's (noisy audio, paraphrase, unknown poster), this module asks
Sarvam 105B Conversations for a short, grounded hint and matched-step mapping.
It never changes the verdict and never overrides the deterministic blocklist.
"""
from __future__ import annotations

import json
import time
from typing import Any

import httpx

from backend.config import COACH_MODEL_ID, get_settings
from backend.sop_engine import canonical_rules

COACH_SCHEMA = {
    "type": "object",
    "properties": {
        "matched_steps": {"type": "array", "items": {"type": "string"}},
        "missing_steps": {"type": "array", "items": {"type": "string"}},
        "hint": {"type": "string"},
        "why": {"type": "string"},
    },
    "required": ["matched_steps", "missing_steps", "hint", "why"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = (
    "You are a calm emergency-drill coach for students. Use ONLY the verified poster rules "
    "given by the user. Never invent steps, never add rules that are not listed, and never "
    "change the verdict. Keep every sentence short and speakable. Reply with JSON only."
)


class CoachUnavailableError(RuntimeError):
    pass


class SarvamCoach:
    def __init__(self, settings=None, client: httpx.AsyncClient | None = None):
        self.settings = settings or get_settings()
        self._own_client = client is None
        self.client = client or httpx.AsyncClient(
            base_url=self.settings.sarvam_base_url,
            headers={"api-subscription-key": self.settings.sarvam_api_key},
            timeout=httpx.Timeout(12.0, connect=5.0),
        )

    async def aclose(self) -> None:
        if self._own_client:
            await self.client.aclose()

    async def coach(
        self,
        *,
        rules: dict[str, Any],
        action_text: str,
        verdict: str,
        block_hits: list[dict[str, Any]] | None = None,
        deterministic_hint: str = "",
        language_code: str = "en-IN",
    ) -> dict[str, Any]:
        if not self.settings.use_live:
            raise CoachUnavailableError("Live Sarvam credentials are not configured")
        canonical = canonical_rules(rules)
        block_line = ""
        if block_hits:
            block_line = f"Deterministic blocklist hit: {block_hits[0].get('explanation')}\n"
        user_prompt = (
            "Verified poster rules:\n"
            f"Hazards: {'; '.join(canonical['hazards']) or '(none)'}\n"
            f"Critical Do: {'; '.join(canonical['critical_dos']) or '(none)'}\n"
            f"Critical Do NOT: {'; '.join(canonical['critical_donts']) or '(none)'}\n\n"
            f'User action (noisy transcript): "{action_text[:500]}"\n'
            f"Verdict (already decided, do not change): {verdict}\n"
            f"{block_line}"
            "\nReturn JSON:\n"
            "- matched_steps: exact strings copied from Critical Do that the user's action covers (empty if none)\n"
            "- missing_steps: exact strings copied from Critical Do that are still missing\n"
            "- hint: one guiding question, max 18 words, grounded in the poster rules\n"
            "- why: one short sentence, max 18 words, explaining the verdict without inventing facts\n"
            "Do not claim the user said something they did not say. If the transcript is garbled, "
            "say the call was unclear and give a hint that helps them check the poster."
        )
        payload = {
            "model": COACH_MODEL_ID,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "coach_feedback", "schema": COACH_SCHEMA},
            },
            "temperature": 0.2,
            "max_tokens": 220,
        }
        start = time.perf_counter()
        try:
            resp = await self.client.post("/v2/chat/completions", json=payload)
            latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
        except Exception as exc:  # noqa: BLE001
            raise CoachUnavailableError(self.settings.sanitize(str(exc))) from exc
        if resp.status_code != 200:
            raise CoachUnavailableError(
                f"Coach HTTP {resp.status_code}: {self.settings.sanitize(resp.text[:300])}"
            )
        body = resp.json()
        content = ((body.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        try:
            parsed = json.loads(content)
        except (json.JSONDecodeError, TypeError) as exc:
            raise CoachUnavailableError("Coach returned non-JSON content") from exc
        if not isinstance(parsed, dict):
            raise CoachUnavailableError("Coach returned an unexpected payload")
        allowed = canonical["critical_dos"]

        def _clean_steps(values: Any) -> list[str]:
            if not isinstance(values, list):
                return []
            cleaned: list[str] = []
            for value in values:
                text = str(value).strip()
                if text in allowed and text not in cleaned:
                    cleaned.append(text)
            return cleaned

        matched = _clean_steps(parsed.get("matched_steps"))
        missing = [step for step in allowed if step not in matched]
        hint = str(parsed.get("hint") or "").strip()[:220]
        why = str(parsed.get("why") or "").strip()[:220]
        if not hint and not why:
            raise CoachUnavailableError("Coach returned empty feedback")
        return {
            "ok": True,
            "matched_steps": matched,
            "missing_steps": missing,
            "hint": hint,
            "why": why,
            "latency_ms": latency_ms,
            "request_id": body.get("id") or body.get("request_id") or getattr(resp, "headers", {}).get("x-request-id"),
            "usage": body.get("usage"),
            "model": body.get("model") or COACH_MODEL_ID,
            "source": "sarvam_105b_coach",
        }
