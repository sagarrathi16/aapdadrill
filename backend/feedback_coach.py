"""Spoken verdict + hint builder for the student drill flow.

The deterministic SOP engine decides the verdict; this module turns it into a
short, speakable coaching message: confirm a safe call, name the missed step
when almost there, or give a guiding hint (not the full answer) when unsafe.
"""
from __future__ import annotations

from typing import Any

from backend.drills import hint_for_missing
from backend.sop_engine import match_critical_dos


def _join_steps(steps: list[str]) -> str:
    return "; ".join(step.rstrip(".") for step in steps if step)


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
            "session_complete": True,
            "next_action": "end",
        }

    if verdict == "PARTIAL":
        got = _join_steps(matched_dos) or "part of the right action"
        missed = _join_steps(missing_dos) or "a critical step"
        hint = (
            "Look at the verified poster — which critical step did you miss?"
            if is_custom
            else hint_for_missing(drill_id, missing_dos)
        )
        spoken = f"Almost. You got {got}. You missed {missed}. Hint: {hint}"
        return {
            "headline": "Almost there",
            "spoken_text": spoken,
            "hint": hint,
            "matched_steps": matched_dos,
            "missing_steps": missing_dos,
            "session_complete": False,
            "next_action": "retry",
        }

    if verdict == "CRITICAL_HAZARD":
        hit = block_hits[0] if block_hits else {}
        why = str(hit.get("explanation") or "That action is on the verified never-do list.")
        short_why = why.split(".")[0].strip().rstrip(".") + "."
        hint = str(
            hit.get("hint")
            or (
                "Look at the verified poster — what is the safer action?"
                if is_custom
                else "Think about the safer action on the verified poster."
            )
        )
        spoken = f"That's unsafe. {short_why} Hint: {hint}"
        return {
            "headline": "Unsafe",
            "spoken_text": spoken,
            "hint": hint,
            "matched_steps": matched_dos,
            "missing_steps": missing_dos,
            "session_complete": False,
            "next_action": "retry",
        }

    hint = (
        "Look at the verified poster — what is the first critical action?"
        if is_custom
        else hint_for_missing(drill_id, missing_dos)
    )
    return {
        "headline": "Time's up",
        "spoken_text": f"Time ran out. Hint: {hint}",
        "hint": hint,
        "matched_steps": matched_dos,
        "missing_steps": missing_dos,
        "session_complete": False,
        "next_action": "retry",
    }
