from __future__ import annotations

from pathlib import Path

from backend.sarvam_extract import (
    build_negation_warnings,
    has_negation,
    normalize_extract_result,
    parse_extract_regions,
    pick_fixture_poster,
)

FIXTURES = Path(__file__).resolve().parent.parent / "data" / "fixtures"


def test_has_negation_multilingual():
    assert has_negation("Do NOT pour water on a grease fire")
    assert has_negation("Never touch the panel")
    assert has_negation("पानी मत डालो")
    assert not has_negation("Pour water on the pan")


def test_build_negation_warnings_flags_missing_and_extra_negation():
    warnings = build_negation_warnings(
        ["Burning oil"],
        ["Do NOT do this in a DO list"],
        ["Pour water on the pan"],
    )
    fields = {(w["field"], w["index"]) for w in warnings}
    assert ("critical_dos", 0) in fields
    assert ("critical_donts", 0) in fields


def test_parse_extract_regions_live_shape_fills_text_from_result():
    annotations = {
        "hazards": [
            {
                "confidence": 1,
                "sources": [{"page_num": 1, "bbox_norm": [0.1, 0.2, 0.3, 0.25]}],
            }
        ],
        "critical_donts": [
            {
                "confidence": 0.98,
                "sources": [{"page_num": 1, "bbox_norm": [0.1, 0.6, 0.7, 0.65]}],
            }
        ],
    }
    result = {
        "hazards": ["Burning oil in pan"],
        "critical_donts": ["Do NOT pour water on a grease or oil fire"],
    }
    regions = parse_extract_regions(annotations, result)
    assert len(regions) == 2
    assert regions[0]["field"] == "hazards"
    assert regions[0]["text"] == "Burning oil in pan"
    assert regions[0]["bbox_norm"] == [0.1, 0.2, 0.3, 0.25]
    assert regions[1]["text"] == "Do NOT pour water on a grease or oil fire"


def test_normalize_extract_result_handles_dict_items():
    result = {
        "poster_title": {"value": "Kitchen Safety"},
        "hazards": [{"value": "Burning oil"}, "Heavy smoke"],
        "critical_dos": {"value": "Turn off the stove"},
        "critical_donts": ["Do NOT pour water"],
    }
    normalized = normalize_extract_result(result)
    assert normalized["title"] == "Kitchen Safety"
    assert normalized["hazards"] == ["Burning oil", "Heavy smoke"]
    assert normalized["critical_dos"] == ["Turn off the stove"]
    assert normalized["critical_donts"] == ["Do NOT pour water"]


def test_pick_fixture_poster_matches_filename_keywords():
    assert pick_fixture_poster(FIXTURES, "grease_fire_poster.png")["slug"] == "grease_fire_poster"
    assert pick_fixture_poster(FIXTURES, "choking_poster.png")["slug"] == "choking_poster"
    assert pick_fixture_poster(FIXTURES, "electrical_panel_poster.png")["slug"] == "electrical_panel_poster"
    assert pick_fixture_poster(FIXTURES, "my_kitchen_photo.jpg")["slug"] == "grease_fire_poster"
