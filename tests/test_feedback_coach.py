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


CUSTOM_RULES = {
    "hazards": ["Burning oil in pan", "Heavy kitchen smoke"],
    "critical_dos": [
        "Turn off the stove and gas knob immediately",
        "Cover the pan with a metal lid or metal tray to smother the fire",
    ],
    "critical_donts": [
        "Do NOT pour water on a grease or oil fire",
        "Do NOT use a glass lid or cloth to cover the pan",
    ],
}


def test_custom_partial_feedback_uses_poster_counts_not_hardcoded_hint():
    fb = build_feedback(
        verdict="PARTIAL",
        rules=CUSTOM_RULES,
        final_action_text="Cover the pan with a metal lid",
        block_hits=[],
        drill_id=None,
        is_custom=True,
    )
    assert fb["missing_steps"] == ["Turn off the stove and gas knob immediately"]
    assert "2 critical steps" in fb["hint"]
    assert "covered 1" in fb["hint"]
    assert "Look at the verified poster" not in fb["hint"]
    assert "Look at the verified poster" not in fb["spoken_text"]


def test_custom_unsafe_feedback_quotes_poster_dont_and_hazard():
    fb = build_feedback(
        verdict="CRITICAL_HAZARD",
        rules=CUSTOM_RULES,
        final_action_text="Use a glass lid to cover the pan",
        block_hits=[],
        drill_id=None,
        is_custom=True,
    )
    assert "The poster says:" in fb["spoken_text"]
    assert "glass lid" in fb["spoken_text"]
    assert "Burning oil in pan" in fb["hint"]
    assert "Look at the verified poster" not in fb["spoken_text"]


def test_custom_unsafe_blocklist_uses_poster_dont_not_drill_hint():
    hits = check_critical_donts("Pour water on the burning oil pan", ["grease_fire"])
    fb = build_feedback(
        verdict="CRITICAL_HAZARD",
        rules=CUSTOM_RULES,
        final_action_text="Pour water on the burning oil pan",
        block_hits=hits,
        drill_id=None,
        is_custom=True,
    )
    assert "The poster says: Do NOT pour water on a grease or oil fire." in fb["spoken_text"]
    assert "cover the pan with a metal lid" not in fb["spoken_text"].lower()
    assert "Burning oil in pan" in fb["hint"]


def test_custom_timeout_feedback_uses_poster_hazard():
    fb = build_feedback(
        verdict="TIMED_OUT",
        rules=CUSTOM_RULES,
        final_action_text="",
        block_hits=[],
        drill_id=None,
        is_custom=True,
    )
    assert "Burning oil in pan" in fb["hint"]
    assert "Look at the verified poster" not in fb["spoken_text"]


def test_custom_unsafe_without_matching_rule_uses_hazard_fallback():
    fb = build_feedback(
        verdict="CRITICAL_HAZARD",
        rules={
            "hazards": ["Chemical spill on floor"],
            "critical_dos": ["Evacuate and call 112"],
            "critical_donts": ["Do NOT touch the spill"],
        },
        final_action_text="Wipe it with a cloth",
        block_hits=[],
        drill_id=None,
        is_custom=True,
    )
    assert "Chemical spill on floor" in fb["spoken_text"]
    assert "Chemical spill on floor" in fb["hint"]


def test_custom_panic_text_is_alert_only():
    from backend.main import _custom_panic_text

    text = _custom_panic_text(
        {
            "hazards": ["Burning oil in pan"],
            "critical_dos": ["Turn off the stove and gas knob immediately"],
        }
    )
    assert "Burning oil in pan" in text
    assert "Turn off the stove" not in text


def test_custom_panic_text_shields_long_or_tagged_hazard():
    from backend.main import _custom_panic_text

    text = _custom_panic_text(
        {
            "hazards": ["<sarcasm>" + "Very long burning hazard description " * 30 + "</sarcasm>"],
            "critical_dos": ["Turn off the stove"],
        }
    )
    assert len(text) <= 360
    assert text.startswith("<shout>Help! ")
    assert text.endswith("</shout> [COUGH] <fear>What do I do?!</fear>")
    assert "<sarcasm>" not in text
    assert "Very long burning hazard description" in text


def test_custom_poster_api_feedback_uses_poster_rules(client):
    with open("data/fixtures/posters/grease_fire_poster.png", "rb") as handle:
        upload = client.post(
            "/api/posters/upload",
            files={"file": ("grease_fire_poster.png", handle, "image/png")},
            data={"language_code": "en-IN"},
        )
    poster = upload.json()["poster"]
    verify = client.post(
        f"/api/posters/{poster['id']}/verify",
        json={
            "hazards": poster["hazards"],
            "critical_dos": poster["critical_dos"],
            "critical_donts": poster["critical_donts"],
            "verified_by": "trainee",
            "confirmed": True,
        },
    )
    assert verify.status_code == 200
    start = client.post(f"/api/posters/{poster['id']}/start", json={})
    run_id = start.json()["run_id"]
    rule_hash = start.json()["rule_hash"]
    unsafe = client.post(
        f"/api/drills/{run_id}/respond",
        json={
            "rule_hash": rule_hash,
            "action_text": "Pour water on the burning oil pan",
            "response_time_ms": 900,
            "language_code": "en-IN",
        },
    )
    assert unsafe.status_code == 200
    fb = unsafe.json()["feedback"]
    assert "The poster says:" in fb["spoken_text"]
    assert "Do NOT pour water" in fb["spoken_text"]
    assert "Burning oil in pan" in fb["hint"]
    assert "Look at the verified poster" not in fb["spoken_text"]

    start2 = client.post(f"/api/posters/{poster['id']}/start", json={})
    partial = client.post(
        f"/api/drills/{start2.json()['run_id']}/respond",
        json={
            "rule_hash": start2.json()["rule_hash"],
            "action_text": "Cover the pan with a metal lid",
            "response_time_ms": 1200,
            "language_code": "en-IN",
        },
    )
    assert partial.status_code == 200
    pfb = partial.json()["feedback"]
    assert "4 critical steps" in pfb["hint"]
    assert "covered 1" in pfb["hint"]
    assert "Look at the verified poster" not in pfb["spoken_text"]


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
