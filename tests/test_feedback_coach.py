from __future__ import annotations

from backend.drills import DRILLS, get_drill, hint_for_missing
from backend.feedback_coach import build_feedback
from backend.sop_engine import check_critical_donts, match_critical_dos


def test_match_critical_dos_reports_matched_and_missing():
    drill = get_drill("grease-fire")
    assert drill is not None
    safe = match_critical_dos("Turn off the stove and cover the pan with a metal lid", drill.rules)
    assert len(safe["matched"]) == 2
    assert safe["missing"] == []
    partial = match_critical_dos("Cover the pan with a metal lid", drill.rules)
    assert len(partial["matched"]) == 1
    assert len(partial["missing"]) == 1


def test_safe_feedback_ends_session():
    drill = get_drill("grease-fire")
    assert drill is not None
    fb = build_feedback(
        verdict="SAFE_CORRECT",
        rules=drill.rules,
        final_action_text="Turn off the stove and cover the pan with a metal lid",
        block_hits=[],
        drill_id=drill.id,
    )
    assert fb["session_complete"] is True
    assert fb["next_action"] == "end"
    assert fb["spoken_text"].startswith("Safe call.")
    assert "Session complete" in fb["spoken_text"]
    assert fb["hint"] == ""


def test_partial_feedback_names_missing_step_and_hint():
    drill = get_drill("grease-fire")
    assert drill is not None
    fb = build_feedback(
        verdict="PARTIAL",
        rules=drill.rules,
        final_action_text="Cover the pan with a metal lid",
        block_hits=[],
        drill_id=drill.id,
    )
    assert fb["session_complete"] is False
    assert fb["next_action"] == "retry"
    assert fb["missing_steps"]
    assert "You missed" in fb["spoken_text"]
    assert fb["hint"] == hint_for_missing(drill.id, fb["missing_steps"])
    assert fb["hint"].endswith("?")


def test_critical_feedback_explains_why_and_gives_hint():
    drill = get_drill("grease-fire")
    assert drill is not None
    hits = check_critical_donts("Pour water on the burning oil pan", drill.hazard_tags)
    assert hits and hits[0]["hint"]
    fb = build_feedback(
        verdict="CRITICAL_HAZARD",
        rules=drill.rules,
        final_action_text="Pour water on the burning oil pan",
        block_hits=hits,
        drill_id=drill.id,
    )
    assert fb["session_complete"] is False
    assert fb["next_action"] == "retry"
    assert fb["spoken_text"].startswith("That's unsafe.")
    assert "Hint:" in fb["spoken_text"]
    assert fb["hint"] == hits[0]["hint"]
    assert "water" in fb["spoken_text"].lower()


def test_timeout_feedback_gives_hint():
    drill = get_drill("choking")
    assert drill is not None
    fb = build_feedback(
        verdict="TIMED_OUT",
        rules=drill.rules,
        final_action_text="",
        block_hits=[],
        drill_id=drill.id,
    )
    assert fb["session_complete"] is False
    assert fb["next_action"] == "retry"
    assert fb["spoken_text"].startswith("Time ran out.")
    assert fb["hint"]


def test_alert_prompts_are_alert_only():
    solution_markers = {
        "grease-fire": ["turn off the stove", "metal lid", "गैस बंद", "धातु के ढक्कन", "அடுப்பை அணைத்து", "গ্যাস বন্ধ"],
        "choking": ["back blows", "abdominal thrusts", "पीठ पर", "पेट पर"],
        "electrical-panel": ["main breaker", "circuit breaker", "call 112", "मुख्य ब्रेकर", "112"],
    }
    for drill in DRILLS:
        for lang, prompt in drill.alert_prompts.items():
            lowered = prompt.lower()
            for marker in solution_markers[drill.id]:
                assert marker.lower() not in lowered, f"{drill.id}/{lang} leaks solution: {marker}"


def test_drills_api_exposes_alert_and_alert_only_prompts(client):
    drills = client.get("/api/drills").json()["drills"]
    for drill in drills:
        assert drill["alert"]["url"] == "/api/audio/fixtures/audio/alert_siren.wav"
        assert drill["alert"]["source"] == "procedural_siren"
        assert drill["alert_prompts"] == drill["panic_prompts"]
        for prompt in drill["alert_prompts"].values():
            assert "metal lid" not in prompt.lower()
    audio = client.get("/api/audio/fixtures/audio/alert_siren.wav")
    assert audio.status_code == 200
    assert audio.content[:4] == b"RIFF"


def test_respond_returns_spoken_feedback_and_session_end(client):
    start = client.post("/api/drills/grease-fire/start", json={})
    run_id = start.json()["run_id"]
    rule_hash = start.json()["rule_hash"]
    safe = client.post(
        f"/api/drills/{run_id}/respond",
        json={
            "rule_hash": rule_hash,
            "action_text": "Turn off the stove and cover the pan with a metal lid",
            "response_time_ms": 1800,
            "language_code": "en-IN",
        },
    )
    assert safe.status_code == 200
    body = safe.json()
    feedback = body["feedback"]
    assert feedback["session_complete"] is True
    assert feedback["next_action"] == "end"
    assert feedback["spoken_text"].startswith("Safe call.")
    assert feedback["text"] == feedback["spoken_text"]
    assert body["debrief"]["text"] == feedback["spoken_text"]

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
    hazard_fb = hazard.json()["feedback"]
    assert hazard_fb["session_complete"] is False
    assert hazard_fb["next_action"] == "retry"
    assert hazard_fb["hint"]
    assert "Hint:" in hazard_fb["spoken_text"]


def test_timeout_returns_spoken_feedback(client):
    start = client.post("/api/drills/choking/start", json={})
    run_id = start.json()["run_id"]
    rule_hash = start.json()["rule_hash"]
    timeout = client.post(
        f"/api/drills/{run_id}/timeout",
        json={"rule_hash": rule_hash, "language_code": "en-IN"},
    )
    assert timeout.status_code == 200
    body = timeout.json()
    assert body["verdict"] == "TIMED_OUT"
    assert body["feedback"]["next_action"] == "retry"
    assert body["feedback"]["hint"]
    assert body["feedback"]["spoken_text"].startswith("Time ran out.")
