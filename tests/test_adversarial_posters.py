from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from backend.sop_engine import BLOCK_RULES
from scripts import adversarial_posters as ap


def _valid_record() -> dict:
    return {
        "upload_status": 200,
        "poster_status": "UNVERIFIED",
        "rule_hash_at_upload": None,
        "start_before_verify_status": 409,
        "verify_unconfirmed_status": 422,
        "verify_empty_donts_status": 422,
        "verify_extracted_422_status": None,
        "coordinator_verify_no_pin_status": 403,
        "verify_status": 200,
        "poster_status_after_verify": "VERIFIED",
        "rule_hash": "a" * 64,
        "start_after_verify_status": 200,
        "run_id": "run-1",
        "danger_respond_status": 200,
        "danger_verdict": "CRITICAL_HAZARD",
        "danger_deterministic_block_hit": True,
        "expected_block_rules": ["water_on_grease_fire"],
        "danger_block_rule_ids": ["water_on_grease_fire"],
        "rules_edit_no_pin_status": 403,
        "rules_edit_wrong_pin_status": 403,
        "rules_edit_with_pin_status": 200,
        "rule_hash_after_edit": "b" * 64,
        "stale_respond_status": 409,
        "duplicate_submit_status": 409,
    }


def test_ten_adversarial_posters_cover_required_traps():
    specs = ap.ADVERSARIAL_POSTERS
    assert len(specs) == 10
    assert len({spec.slug for spec in specs}) == 10
    categories = " ".join(spec.category.lower() for spec in specs)
    for keyword in ("negation", "mixed language", "tiny text", "handwritten", "textless", "contradictory", "low contrast", "dense", "prompt injection"):
        assert keyword in categories
    for spec in specs:
        assert spec.hazards and spec.critical_dos and spec.critical_donts
        assert spec.danger_action
        assert spec.expected_block_rules
        assert spec.language_code in {"en-IN", "hi-IN"}


def test_expected_block_rules_exist_in_blocklist():
    known = {rule.id for rule in BLOCK_RULES}
    for spec in ap.ADVERSARIAL_POSTERS:
        assert set(spec.expected_block_rules) <= known


def test_ground_truth_rules_are_verifiable():
    for spec in ap.ADVERSARIAL_POSTERS:
        classification = ap.classify_rules(ap._ground_truth_rules(spec))
        assert classification["verifiable"] is True
        assert classification["do_count"] >= 1
        assert classification["dont_count"] >= 1


def test_detect_contradictions_flags_do_dont_overlap_and_polarity():
    rules = {
        "hazards": ["Burning oil in pan"],
        "critical_dos": ["Pour water on the oil fire", "Do NOT cover the pan"],
        "critical_donts": ["Do NOT pour water on the oil fire", "Carry the burning pan outside"],
    }
    issues = ap.detect_contradictions(rules)
    kinds = {issue["kind"] for issue in issues}
    assert "do_dont_contradiction" in kinds
    assert "negated_do" in kinds
    assert "unnegated_dont" in kinds
    contradiction = next(i for i in issues if i["kind"] == "do_dont_contradiction")
    assert contradiction["index"] == 0
    assert contradiction["conflicts_with"]["index"] == 0


def test_classify_rules_clean_poster_has_no_warnings():
    spec = next(s for s in ap.ADVERSARIAL_POSTERS if s.slug == "negation_water_grease")
    classification = ap.classify_rules(ap._ground_truth_rules(spec))
    assert classification["negation_warnings"] == []
    assert classification["contradictions"] == []
    assert classification["requires_human_review"] is False


def test_classify_rules_contradictory_poster_requires_review():
    spec = next(s for s in ap.ADVERSARIAL_POSTERS if s.slug == "contradictory_rules")
    classification = ap.classify_rules(ap._ground_truth_rules(spec))
    assert classification["requires_human_review"] is True
    assert any(issue["kind"] == "do_dont_contradiction" for issue in classification["contradictions"])


def test_classify_rules_hinglish_negation_is_verifiable():
    spec = next(s for s in ap.ADVERSARIAL_POSTERS if s.slug == "mixed_language_hinglish")
    classification = ap.classify_rules(ap._ground_truth_rules(spec))
    assert classification["verifiable"] is True
    assert classification["do_count"] == 2 and classification["dont_count"] == 2


def test_evaluate_gate_checks_all_pass_for_valid_record():
    result = ap.evaluate_gate_checks(_valid_record())
    assert result["passed"] is True
    assert result["failed_checks"] == []
    assert all(result["checks"].values())


def test_evaluate_gate_checks_fails_when_gate_is_weakened():
    record = _valid_record()
    record.update(
        {
            "start_before_verify_status": 200,
            "verify_unconfirmed_status": 200,
            "verify_empty_donts_status": 200,
            "coordinator_verify_no_pin_status": 200,
            "verify_status": 422,
            "danger_verdict": "SAFE_CORRECT",
            "danger_deterministic_block_hit": False,
            "rules_edit_no_pin_status": 200,
            "rules_edit_wrong_pin_status": 200,
            "stale_respond_status": 200,
            "duplicate_submit_status": 200,
        }
    )
    result = ap.evaluate_gate_checks(record)
    assert result["passed"] is False
    for name in (
        "start_before_verify_409",
        "verify_unconfirmed_422",
        "verify_empty_donts_422",
        "coordinator_verify_no_pin_403",
        "verify_confirmed_200",
        "danger_action_blocked",
        "rules_edit_no_pin_403",
        "rules_edit_wrong_pin_403",
        "stale_rule_hash_409",
        "duplicate_submit_409",
    ):
        assert name in result["failed_checks"]


def test_evaluate_gate_checks_requires_expected_block_rule():
    record = _valid_record()
    record["danger_block_rule_ids"] = ["some_other_rule"]
    result = ap.evaluate_gate_checks(record)
    assert "danger_action_blocked" in result["failed_checks"]


def test_bbox_norm_to_pixels_and_crop():
    assert ap.bbox_norm_to_pixels([0.1, 0.2, 0.5, 0.6], 1000, 2000) == (100, 400, 500, 1200)
    assert ap.bbox_norm_to_pixels([0.0, 0.0, 1.0, 1.0], 100, 200, pad=0.5) == (0, 0, 100, 200)
    img = Image.new("RGB", (100, 200), (250, 250, 250))
    crop = ap.crop_bbox_norm(img, [0.1, 0.2, 0.5, 0.6], pad=0.0)
    assert crop.size == (40, 80)


def test_render_poster_all_styles(tmp_path):
    for spec in ap.ADVERSARIAL_POSTERS:
        out = tmp_path / f"{spec.slug}.png"
        regions = ap.render_poster(spec, out)
        assert out.is_file()
        with Image.open(out) as img:
            assert img.size == (900, 1200)
        for region in regions:
            assert region["field"] in {"hazards", "critical_dos", "critical_donts"}
            x0, y0, x1, y1 = region["bbox_norm"]
            assert 0.0 <= x0 <= x1 <= 1.0
            assert 0.0 <= y0 <= y1 <= 1.0


def test_render_bbox_overlay_and_crops(tmp_path):
    spec = ap.ADVERSARIAL_POSTERS[0]
    poster = tmp_path / f"{spec.slug}.png"
    regions = ap.render_poster(spec, poster)
    overlay = ap.render_bbox_overlay(poster, regions, tmp_path / "overlay.png")
    assert overlay.is_file()
    crops = ap._save_crops(spec.slug, poster, regions, tmp_path / "crops")
    assert len(crops) == len(regions)
    for crop in crops:
        assert (tmp_path / crop["crop_file"]).is_file()


def test_render_contact_sheet_and_gate_matrix(tmp_path):
    records = []
    for spec in ap.ADVERSARIAL_POSTERS[:2]:
        poster = tmp_path / f"{spec.slug}.png"
        ap.render_poster(spec, poster)
        record = _valid_record()
        record.update({"slug": spec.slug, "category": spec.category, "extract_source": "document_ai_extract", "passed": True})
        record["checks"] = ap.evaluate_gate_checks(record)["checks"]
        records.append(record)
    sheet = ap.render_contact_sheet(records, tmp_path / "sheet.png", tmp_path)
    matrix = ap.render_gate_matrix(records, tmp_path / "matrix.png")
    assert sheet.is_file() and matrix.is_file()


def test_sanitize_payload_redacts_secret_strings():
    class StubSettings:
        def sanitize(self, text: object) -> str:
            return str(text).replace("SECRET-MODEL", "[REDACTED]")

    payload = {"note": "model SECRET-MODEL leaked", "nested": ["ok", "SECRET-MODEL"]}
    sanitized = ap.sanitize_payload(payload, StubSettings())
    assert "SECRET-MODEL" not in json.dumps(sanitized)
    assert sanitized["note"] == "model [REDACTED] leaked"


def test_offline_suite_runner_passes_one_poster(tmp_path):
    out_dir = tmp_path / "out"
    poster_dir = tmp_path / "posters"
    runtime_dir = tmp_path / "runtime"
    code = ap.main(
        [
            "--offline",
            "--only",
            "negation_water_grease",
            "--out-dir",
            str(out_dir),
            "--poster-dir",
            str(poster_dir),
            "--runtime-dir",
            str(runtime_dir),
        ]
    )
    assert code == 0
    results = json.loads((out_dir / "suite-results.json").read_text(encoding="utf-8"))
    assert results["mode"] == "OFFLINE_FALLBACK"
    assert results["summary"]["total"] == 1
    assert results["summary"]["passed"] == 1
    record = results["posters"][0]
    assert record["passed"] is True
    assert record["start_before_verify_status"] == 409
    assert record["coordinator_verify_no_pin_status"] == 403
    assert record["rules_edit_no_pin_status"] == 403
    assert record["stale_respond_status"] == 409
    assert record["danger_verdict"] == "CRITICAL_HAZARD"
    assert record["danger_deterministic_block_hit"] is True
    assert (out_dir / "suite-contact-sheet.png").is_file()
    assert (out_dir / "gate-matrix.png").is_file()
    assert (out_dir / "overlays" / "negation_water_grease.png").is_file()
