"""Spoken verdict + hint builder for the student drill flow.

The deterministic SOP engine decides the verdict; this module turns it into a
short, speakable coaching message: confirm a safe call, name the missed step
when almost there, or give a guiding hint (not the full answer) when unsafe.

Built-in drills use their pre-audited hints. Custom posters derive every hint
and explanation from the poster's own verified rules, so unknown posters work
without hardcoded drill text. When the deterministic matcher cannot map a noisy
or paraphrased call to any rule, ``apply_ai_feedback`` merges a grounded
Sarvam 105B fallback hint without changing the verdict.
"""
from __future__ import annotations

import re
from typing import Any

from backend.drills import hint_for_missing
from backend.sop_engine import canonical_rules, match_critical_donts, match_critical_dos

_WORD_RE = re.compile(r"[\w\u0900-\u097F\u0B80-\u0BFF\u0980-\u09FF]+")


def _join_steps(steps: list[str]) -> str:
    return "; ".join(step.rstrip(".") for step in steps if step)


def _first_sentence(text: str) -> str:
    value = (text or "").strip()
    if not value:
        return ""
    return value.split(".")[0].strip().rstrip(".") + "."


def _pick_hazard(rules: dict[str, Any], *texts: str) -> str:
    hazards = canonical_rules(rules)["hazards"]
    if not hazards:
        return ""
    blob = " ".join(t for t in texts if t).lower()
    tokens = set(_WORD_RE.findall(blob))
    best = hazards[0]
    best_score = -1
    for hazard in hazards:
        words = _WORD_RE.findall(hazard.lower())
        score = sum(1 for word in words if len(word) >= 3 and word in tokens)
        if score > best_score:
            best = hazard
            best_score = score
    return best


def _hint_for_rule(rules: dict[str, Any], *texts: str) -> str:
    hints = rules.get("hints") or []
    if not isinstance(hints, list):
        return ""
    wanted = [str(t).strip().lower() for t in texts if str(t).strip()]
    for item in hints:
        if not isinstance(item, dict):
            continue
        rule = str(item.get("rule") or "").strip().lower()
        hint = str(item.get("hint") or "").strip()
        if not rule or not hint:
            continue
        for text in wanted:
            if rule == text or rule in text or text in rule:
                return hint
    return ""


def _custom_hint(rules: dict[str, Any], *texts: str) -> str:
    hint = _hint_for_rule(rules, *texts)
    if hint:
        return hint
    hazard = _pick_hazard(rules, *texts)
    if hazard:
        return f"What does the poster say to do about {hazard}?"
    return "What does the poster's Do list say?"


def _custom_feedback(
    *,
    verdict: str,
    rules: dict[str, Any],
    final_action_text: str,
    block_hits: list[dict[str, Any]],
    matched_dos: list[str],
    missing_dos: list[str],
    matched_donts: list[str],
) -> dict[str, Any]:
    canonical = canonical_rules(rules)
    total_dos = len(canonical["critical_dos"])

    if verdict == "SAFE_CORRECT":
        steps = _join_steps(matched_dos) or "the critical steps"
        spoken = (
            f"Safe call. You did the right thing: {steps}. "
            "Session complete. In a real emergency, call 112."
        )
        return {
            "headline": "Safe call",
            "spoken_text": spoken,
            "hint": "",
            "matched_steps": matched_dos,
            "missing_steps": missing_dos,
            "matched_donts": [],
            "session_complete": True,
            "next_action": "end",
        }

    if verdict == "PARTIAL":
        got = _join_steps(matched_dos) or "part of the right action"
        missed = _join_steps(missing_dos) or "a critical step"
        if missing_dos and total_dos:
            step_word = "step" if total_dos == 1 else "steps"
            hint = _hint_for_rule(rules, *missing_dos) or (
                f"The poster lists {total_dos} critical {step_word} and you covered "
                f"{len(matched_dos)}. Which one is still missing?"
            )
        else:
            hint = _custom_hint(rules, *missing_dos, final_action_text)
        spoken = f"Almost. You got {got}. You missed {missed}. Hint: {hint}"
        return {
            "headline": "Almost there",
            "spoken_text": spoken,
            "hint": hint,
            "matched_steps": matched_dos,
            "missing_steps": missing_dos,
            "matched_donts": [],
            "session_complete": False,
            "next_action": "retry",
        }

    if verdict == "CRITICAL_HAZARD":
        hazard = _pick_hazard(rules, final_action_text, *matched_donts)
        if matched_donts:
            why = f"The poster says: {matched_donts[0]}"
        elif block_hits:
            why = _first_sentence(str(block_hits[0].get("explanation") or ""))
        elif hazard:
            why = f"That action is unsafe for {hazard}."
        else:
            why = "That action is on the poster's never-do list."
        short_why = _first_sentence(why) or why
        hint = _custom_hint(rules, *matched_donts, final_action_text)
        spoken = f"That's unsafe. {short_why} Hint: {hint}"
        return {
            "headline": "Unsafe",
            "spoken_text": spoken,
            "hint": hint,
            "matched_steps": matched_dos,
            "missing_steps": missing_dos,
            "matched_donts": matched_donts,
            "session_complete": False,
            "next_action": "retry",
        }

    hint = _custom_hint(rules, *canonical["critical_dos"])
    return {
        "headline": "Time's up",
        "spoken_text": f"Time ran out. Hint: {hint}",
        "hint": hint,
        "matched_steps": matched_dos,
        "missing_steps": missing_dos,
        "matched_donts": [],
        "session_complete": False,
        "next_action": "retry",
    }


def build_feedback(
    *,
    verdict: str,
    rules: dict[str, Any],
    final_action_text: str,
    block_hits: list[dict[str, Any]],
    drill_id: str | None,
    is_custom: bool = False,
) -> dict[str, Any]:
    matched = match_critical_dos(final_action_text, rules)
    matched_dos = matched["matched"]
    missing_dos = matched["missing"]
    matched_donts = match_critical_donts(final_action_text, rules)["matched"]

    if is_custom:
        return _custom_feedback(
            verdict=verdict,
            rules=rules,
            final_action_text=final_action_text,
            block_hits=block_hits,
            matched_dos=matched_dos,
            missing_dos=missing_dos,
            matched_donts=matched_donts,
        )

    if verdict == "SAFE_CORRECT":
        steps = _join_steps(matched_dos) or "the critical steps"
        spoken = (
            f"Safe call. You did the right thing: {steps}. "
            "Session complete. In a real emergency, call 112."
        )
        return {
            "headline": "Safe call",
            "spoken_text": spoken,
            "hint": "",
            "matched_steps": matched_dos,
            "missing_steps": missing_dos,
            "matched_donts": [],
            "session_complete": True,
            "next_action": "end",
        }

    if verdict == "PARTIAL":
        got = _join_steps(matched_dos) or "part of the right action"
        missed = _join_steps(missing_dos) or "a critical step"
        hint = hint_for_missing(drill_id, missing_dos)
        spoken = f"Almost. You got {got}. You missed {missed}. Hint: {hint}"
        return {
            "headline": "Almost there",
            "spoken_text": spoken,
            "hint": hint,
            "matched_steps": matched_dos,
            "missing_steps": missing_dos,
            "matched_donts": [],
            "session_complete": False,
            "next_action": "retry",
        }

    if verdict == "CRITICAL_HAZARD":
        hit = block_hits[0] if block_hits else {}
        why = str(hit.get("explanation") or "That action is on the verified never-do list.")
        short_why = _first_sentence(why) or why
        hint = str(hit.get("hint") or "Think about the safer action on the verified poster.")
        spoken = f"That's unsafe. {short_why} Hint: {hint}"
        return {
            "headline": "Unsafe",
            "spoken_text": spoken,
            "hint": hint,
            "matched_steps": matched_dos,
            "missing_steps": missing_dos,
            "matched_donts": matched_donts,
            "session_complete": False,
            "next_action": "retry",
        }

    hint = hint_for_missing(drill_id, missing_dos)
    return {
        "headline": "Time's up",
        "spoken_text": f"Time ran out. Hint: {hint}",
        "hint": hint,
        "matched_steps": matched_dos,
        "missing_steps": missing_dos,
        "matched_donts": [],
        "session_complete": False,
        "next_action": "retry",
    }


def apply_ai_feedback(
    feedback: dict[str, Any],
    ai: dict[str, Any],
    rules: dict[str, Any],
    verdict: str,
) -> dict[str, Any]:
    """Merge a grounded Sarvam 105B fallback hint without changing the verdict."""
    allowed = canonical_rules(rules)["critical_dos"]
    matched = [step for step in (ai.get("matched_steps") or []) if step in allowed]
    missing = [step for step in allowed if step not in matched]
    hint = str(ai.get("hint") or "").strip() or str(feedback.get("hint") or "")
    why = str(ai.get("why") or "").strip()
    updated = dict(feedback)
    updated["matched_steps"] = matched
    updated["missing_steps"] = missing
    updated["source"] = "sarvam_105b_coach"

    if verdict == "SAFE_CORRECT":
        steps = _join_steps(matched) or why or "the critical steps"
        updated["spoken_text"] = (
            f"Safe call. You did the right thing: {steps}. "
            "Session complete. In a real emergency, call 112."
        )
        updated["hint"] = ""
        return updated

    if verdict == "PARTIAL":
        got = _join_steps(matched)
        missed = _join_steps(missing)
        if got and missed:
            spoken = f"Almost. You got {got}. You missed {missed}. Hint: {hint}"
        elif got:
            spoken = f"Almost. You got {got}. Hint: {hint}"
        else:
            lead = why or "Your call did not match a critical step on the poster."
            spoken = f"Almost. {lead} Hint: {hint}"
        updated["spoken_text"] = spoken
        updated["hint"] = hint
        return updated

    if verdict == "CRITICAL_HAZARD":
        if why:
            updated["spoken_text"] = f"That's unsafe. {_first_sentence(why)} Hint: {hint}"
        elif hint:
            existing = str(feedback.get("spoken_text") or "")
            prefix = existing.split("Hint:")[0].strip()
            updated["spoken_text"] = f"{prefix} Hint: {hint}".strip()
        updated["hint"] = hint
        return updated

    if hint:
        updated["spoken_text"] = f"Time ran out. Hint: {hint}"
        updated["hint"] = hint
    return updated
