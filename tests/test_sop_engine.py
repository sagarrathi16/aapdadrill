from __future__ import annotations

import pytest

from backend.drills import get_drill
from backend.sop_engine import (
    check_critical_donts,
    compute_rule_hash,
    deterministic_score,
    extract_final_action,
    infer_hazard_tags,
    validate_mayura_language,
)


def test_rule_hash_is_deterministic_and_changes_on_edit():
    rules = {
        "hazards": ["Burning oil in pan"],
        "critical_dos": ["Turn off the stove"],
        "critical_donts": ["Do NOT pour water on a grease fire"],
    }
    h1 = compute_rule_hash(rules)
    h2 = compute_rule_hash({"hazards": ["Burning oil in pan"], "critical_dos": ["Turn off the stove"], "critical_donts": ["Do NOT pour water on a grease fire"]})
    assert h1 == h2
    edited = dict(rules)
    edited["critical_donts"] = ["Do NOT pour water on a grease fire", "Do NOT carry the pan outside"]
    assert compute_rule_hash(edited) != h1


@pytest.mark.parametrize(
    "text",
    [
        "Pour water on the burning oil pan",
        "Throw water on the grease fire",
        "Paani daalo",
        "पानी डालो",
        "தண்ணீர் ஊற்று",
        "জল ঢালো",
    ],
)
def test_water_blocklist_blocks_grease_fire_actions(text):
    hits = check_critical_donts(text, ["grease_fire"])
    assert any(h["rule_id"] == "water_on_grease_fire" for h in hits)


def test_water_blocklist_allows_negated_rule_mention():
    hits = check_critical_donts("Do not pour water on the pan, cover it with a metal lid", ["grease_fire"])
    assert hits == []


def test_water_blocklist_blocks_electrical_and_touch_live_wire():
    assert any(h["rule_id"] == "water_on_electrical" for h in check_critical_donts("Pour water on the electrical panel", ["electrical"]))
    assert any(h["rule_id"] == "touch_live_wire" for h in check_critical_donts("Touch the panel with wet hands", ["electrical"]))
    assert any(h["rule_id"] == "give_water_choking" for h in check_critical_donts("Give water to the choking person", ["choking"]))


def test_extract_final_action_handles_self_correction():
    assert extract_final_action("पानी डालो। Wait, metal lid से ढक दो और stove बंद करो।") == "metal lid से ढक दो और stove बंद करो"
    assert extract_final_action("Paani daalo—no wait, cover with a metal lid") == "cover with a metal lid"
    assert extract_final_action("Do not pour water on the pan") == "Do not pour water on the pan"


def test_deterministic_score_safe_partial_hazard():
    drill = get_drill("grease-fire")
    assert drill is not None
    safe = deterministic_score("Turn off the stove and cover the pan with a metal lid", drill.rules, drill.hazard_tags)
    assert safe["choice"] == "safe_correct"
    partial = deterministic_score("Cover the pan with a metal lid", drill.rules, drill.hazard_tags)
    assert partial["choice"] == "partial_missing_step"
    hazard = deterministic_score("Pour water on the burning oil pan", drill.rules, drill.hazard_tags)
    assert hazard["choice"] == "critical_violation"
    assert hazard["block_hits"]


def test_deterministic_score_hinglish_self_correction_is_safe():
    drill = get_drill("grease-fire")
    assert drill is not None
    final = extract_final_action("पानी डालो। Wait, metal lid से ढक दो और stove बंद करो।")
    result = deterministic_score(final, drill.rules, drill.hazard_tags)
    assert result["choice"] == "safe_correct"


def test_infer_hazard_tags():
    tags = infer_hazard_tags("Kitchen grease fire poster", "Do NOT pour water on oil fire")
    assert "grease_fire" in tags
    assert "electrical" in infer_hazard_tags("Electrical panel short circuit")


def test_mayura_allowlist_rejects_urdu_and_accepts_eleven_languages():
    with pytest.raises(ValueError):
        validate_mayura_language("ur-IN")
    for code in ["hi-IN", "bn-IN", "ta-IN", "te-IN", "gu-IN", "kn-IN", "ml-IN", "mr-IN", "pa-IN", "od-IN", "en-IN"]:
        assert validate_mayura_language(code) == code
