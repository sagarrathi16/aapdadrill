"""Sarvam 105B poster-rule reasoner.

Document AI Extract reads what is printed on a poster. Many real posters show a
hazard and a slogan but do not print explicit Do's and Don'ts. When extraction
returns an empty Do or Don't list, this module asks Sarvam 105B to reason from
the poster's title, hazards, and visible text to propose the minimum safe
actions, forbidden actions, and guiding hints.

The result is only a suggestion: the poster stays UNVERIFIED until the student
or coordinator explicitly confirms the rules, and the deterministic blocklist
always runs before any model output at scoring time.
"""
from __future__ import annotations

import json
import time
from typing import Any

import httpx

from backend.config import COACH_MODEL_ID, get_settings
from backend.sarvam_extract import has_negation
from backend.sop_engine import (
    BLOCK_RULES,
    deterministic_donts_for_tags,
    infer_hazard_tags,
)

RULE_SCHEMA = {
    "type": "object",
    "properties": {
        "hazards": {"type": "array", "items": {"type": "string"}},
        "critical_dos": {"type": "array", "items": {"type": "string"}},
        "critical_donts": {"type": "array", "items": {"type": "string"}},
        "hints": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "rule": {"type": "string"},
                    "hint": {"type": "string"},
                },
                "required": ["rule", "hint"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["hazards", "critical_dos", "critical_donts", "hints"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = (
    "You are a safety-poster reasoning assistant for a school emergency-drill app. "
    "The poster may not print Do's and Don'ts clearly. Use your safety knowledge to infer "
    "the immediate safe actions (critical_dos) and forbidden actions (critical_donts) for "
    "the hazard shown, even if the poster does not print them. For example, a grease fire "
    "needs turning off the stove and covering the pan with a metal lid; an electrical hazard "
    "needs switching off the main breaker from a dry distance; choking needs back blows and "
    "a call to 112. Keep rules grounded in the hazard and poster context; do not invent "
    "unrelated hazards. Make each hazard a short descriptive phrase (for example "
    "'Burning oil in a pan' instead of just 'fire'). Aim for 2-4 critical_dos and "
    "1-3 critical_donts. Each critical_dos "
    "must be a short imperative action with no negation. Each critical_donts must start "
    "with 'Do NOT' or 'Never'. Return one short guiding hint (a question, not the answer) "
    "for every rule. Keep everything speakable and under 18 words per rule. Reply with "
    "JSON only."
)


class ReasonerUnavailableError(RuntimeError):
    pass


def _clean_text(value: Any, max_len: int = 160) -> str:
    text = " ".join(str(value or "").split()).strip(" .")
    return text[:max_len]


def _clean_list(values: Any, limit: int = 6, max_len: int = 160) -> list[str]:
    if not isinstance(values, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = _clean_text(value, max_len=max_len)
        key = text.lower()
        if text and key not in seen:
            seen.add(key)
            out.append(text)
        if len(out) >= limit:
            break
    return out


def _dedupe(values: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for value in values:
        text = _clean_text(value)
        key = text.lower()
        if text and key not in seen:
            seen.add(key)
            out.append(text)
    return out


def ensure_negation(text: str) -> str:
    value = _clean_text(text)
    if not value or has_negation(value):
        return value
    if value[0].isupper() and not value.startswith(("Do NOT", "Never", "No ")):
        value = value[0].lower() + value[1:]
    return f"Do NOT {value}"


def _fallback_do_hint(rule: str, hazard: str) -> str:
    if hazard:
        return f"What should you do about {hazard}?"
    return "What step on the poster keeps everyone safe?"


def _fallback_dont_hint(rule: str) -> str:
    lowered = rule.lower()
    for block in BLOCK_RULES:
        if block.rule.lower() == lowered:
            return block.hint
    return "What safe step on the poster should you do instead?"


def _normalize_hints(
    raw_hints: Any,
    critical_dos: list[str],
    critical_donts: list[str],
    hazards: list[str],
) -> list[dict[str, str]]:
    by_rule: dict[str, str] = {}
    if isinstance(raw_hints, list):
        for item in raw_hints:
            if not isinstance(item, dict):
                continue
            rule = _clean_text(item.get("rule"))
            hint = _clean_text(item.get("hint"), max_len=180)
            if rule and hint and rule.lower() not in by_rule:
                by_rule[rule.lower()] = hint
    hazard = hazards[0] if hazards else ""
    hints: list[dict[str, str]] = []
    for rule in critical_dos:
        hint = by_rule.get(rule.lower()) or _fallback_do_hint(rule, hazard)
        hints.append({"rule": rule, "hint": hint})
    for rule in critical_donts:
        hint = by_rule.get(rule.lower()) or _fallback_dont_hint(rule)
        hints.append({"rule": rule, "hint": hint})
    return hints


def normalize_reasoned_rules(
    parsed: dict[str, Any],
    *,
    title: str = "",
    hazards: list[str] | None = None,
    critical_dos: list[str] | None = None,
    critical_donts: list[str] | None = None,
    poster_text: str = "",
) -> dict[str, Any]:
    """Clean model output, enforce polarity, and add deterministic Don'ts."""
    raw_hazards = _clean_list(parsed.get("hazards"))
    raw_dos = _clean_list(parsed.get("critical_dos"))
    raw_donts = _clean_list(parsed.get("critical_donts"))

    dos: list[str] = []
    moved_donts: list[str] = []
    for item in raw_dos:
        if has_negation(item):
            moved_donts.append(ensure_negation(item))
        else:
            dos.append(item)
    donts = [ensure_negation(item) for item in raw_donts] + moved_donts

    merged_hazards = _dedupe(raw_hazards)
    merged_dos = _dedupe(dos)
    merged_donts = _dedupe(donts)

    tags = infer_hazard_tags(
        title,
        *(hazards or []),
        *(critical_dos or []),
        *(critical_donts or []),
        *merged_hazards,
        *merged_dos,
        *merged_donts,
        poster_text,
    )
    merged_donts = _dedupe([*merged_donts, *deterministic_donts_for_tags(tags)])

    hints = _normalize_hints(parsed.get("hints"), merged_dos, merged_donts, merged_hazards)
    return {
        "hazards": merged_hazards,
        "critical_dos": merged_dos,
        "critical_donts": merged_donts,
        "hints": hints,
    }


def merge_reasoned_rules(extracted: dict[str, Any], reasoned: dict[str, Any]) -> dict[str, Any]:
    """Merge extracted rules with reasoned rules, keeping valid extracted rules first."""
    extracted_hazards = _clean_list(extracted.get("hazards"))
    extracted_dos = [d for d in _clean_list(extracted.get("critical_dos")) if not has_negation(d)]
    extracted_donts = [d for d in _clean_list(extracted.get("critical_donts")) if has_negation(d)]
    reasoned_hazards = _clean_list(reasoned.get("hazards"))
    reasoned_dos = [d for d in _clean_list(reasoned.get("critical_dos")) if not has_negation(d)]
    reasoned_donts = [ensure_negation(d) for d in _clean_list(reasoned.get("critical_donts"))]

    hazards = _dedupe([*extracted_hazards, *reasoned_hazards])
    dos = _dedupe([*extracted_dos, *reasoned_dos])
    donts = _dedupe([*extracted_donts, *reasoned_donts])
    tags = infer_hazard_tags(*hazards, *dos, *donts)
    donts = _dedupe([*donts, *deterministic_donts_for_tags(tags)])

    raw_hints: list[dict[str, str]] = []
    for source in (extracted.get("hints"), reasoned.get("hints")):
        if isinstance(source, list):
            raw_hints.extend(item for item in source if isinstance(item, dict))
    hints = _normalize_hints(raw_hints, dos, donts, hazards)
    return {
        "hazards": hazards,
        "critical_dos": dos,
        "critical_donts": donts,
        "hints": hints,
        "added_hazards": max(0, len(hazards) - len(extracted_hazards)),
        "added_dos": max(0, len(dos) - len(extracted_dos)),
        "added_donts": max(0, len(donts) - len(extracted_donts)),
    }


def poster_text_from_extract(raw_result: Any, raw_annotations: Any, limit: int = 4000) -> str:
    """Collect visible strings from Document AI Extract output for the reasoner."""
    chunks: list[str] = []
    seen: set[str] = set()

    def walk(node: Any) -> None:
        if isinstance(node, str):
            text = " ".join(node.split()).strip()
            if len(text) >= 2 and text.lower() not in seen:
                seen.add(text.lower())
                chunks.append(text)
        elif isinstance(node, dict):
            for key, value in node.items():
                if key in {"bbox_norm", "bbox", "confidence", "page_num", "sources"}:
                    continue
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(raw_result)
    walk(raw_annotations)
    return " | ".join(chunks)[:limit]


class SarvamRuleReasoner:
    def __init__(self, settings=None, client: httpx.AsyncClient | None = None):
        self.settings = settings or get_settings()
        self._own_client = client is None
        self.client = client or httpx.AsyncClient(
            base_url=self.settings.sarvam_base_url,
            headers={"api-subscription-key": self.settings.sarvam_api_key},
            timeout=httpx.Timeout(20.0, connect=5.0),
        )

    async def aclose(self) -> None:
        if self._own_client:
            await self.client.aclose()

    async def infer_rules(
        self,
        *,
        title: str,
        hazards: list[str] | None = None,
        critical_dos: list[str] | None = None,
        critical_donts: list[str] | None = None,
        poster_text: str = "",
        language_code: str = "en-IN",
    ) -> dict[str, Any]:
        if not self.settings.use_live:
            raise ReasonerUnavailableError("Live Sarvam credentials are not configured")
        user_prompt = (
            f"Poster title: {title or '(untitled)'}\n"
            f"Language: {language_code}\n"
            f"Hazards extracted: {'; '.join(hazards or []) or '(none)'}\n"
            f"Critical Do extracted: {'; '.join(critical_dos or []) or '(none)'}\n"
            f"Critical Do NOT extracted: {'; '.join(critical_donts or []) or '(none)'}\n"
            f"Poster text / OCR:\n{poster_text[:4000] or '(no extra text)'}\n\n"
            "Return the complete minimum set of critical_dos and critical_donts for this "
            "hazard, including the immediate first-response actions a student should take. "
            "Include any extracted rule that is correct. If an extracted rule is not a real "
            "safe action or forbidden action (for example, a hazard label placed in "
            "critical_donts), do not copy it; put hazards in hazards and write proper Do's "
            "and Don'ts. Aim for 2-4 critical_dos and 1-3 critical_donts. Every critical_donts "
            "must start with 'Do NOT' or 'Never'. Return JSON with hazards, critical_dos, "
            "critical_donts, and hints (each hint has rule + hint)."
        )
        payload = {
            "model": COACH_MODEL_ID,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "poster_rules", "schema": RULE_SCHEMA},
            },
            "temperature": 0.2,
            "max_tokens": 600,
        }
        start = time.perf_counter()
        try:
            resp = await self.client.post("/v2/chat/completions", json=payload)
            latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
        except Exception as exc:  # noqa: BLE001
            raise ReasonerUnavailableError(self.settings.sanitize(str(exc))) from exc
        if resp.status_code != 200:
            raise ReasonerUnavailableError(
                f"Reasoner HTTP {resp.status_code}: {self.settings.sanitize(resp.text[:300])}"
            )
        body = resp.json()
        content = ((body.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        try:
            parsed = json.loads(content)
        except (json.JSONDecodeError, TypeError) as exc:
            raise ReasonerUnavailableError("Reasoner returned non-JSON content") from exc
        if not isinstance(parsed, dict):
            raise ReasonerUnavailableError("Reasoner returned an unexpected payload")
        normalized = normalize_reasoned_rules(
            parsed,
            title=title,
            hazards=hazards,
            critical_dos=critical_dos,
            critical_donts=critical_donts,
            poster_text=poster_text,
        )
        if not normalized["critical_dos"] or not normalized["critical_donts"]:
            raise ReasonerUnavailableError("Reasoner returned incomplete rules")
        return {
            "ok": True,
            "hazards": normalized["hazards"],
            "critical_dos": normalized["critical_dos"],
            "critical_donts": normalized["critical_donts"],
            "hints": normalized["hints"],
            "latency_ms": latency_ms,
            "request_id": body.get("id") or body.get("request_id") or getattr(resp, "headers", {}).get("x-request-id"),
            "usage": body.get("usage"),
            "model": body.get("model") or COACH_MODEL_ID,
            "source": "sarvam_105b_reasoner",
        }
