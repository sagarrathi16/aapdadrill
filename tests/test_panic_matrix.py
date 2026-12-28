from __future__ import annotations

from dataclasses import replace

from backend.config import get_settings
from backend.drills import get_drill
from backend.sarvam_tts import MAX_CHARS_HARD
from scripts import panic_matrix as pm


def test_strip_tags_removes_emotion_and_sound_tags():
    text = "<shout>Help! Fire!</shout> [COUGH] <fear>What do I do?!</fear>"
    assert pm.strip_tags(text) == "Help! Fire! What do I do?!"


def test_tagged_panic_prompt_keeps_existing_tags():
    text = "<shout>Help!</shout> [COUGH] <fear>What do I do?!</fear>"
    assert pm.tagged_panic_prompt(text) == text


def test_tagged_panic_prompt_wraps_untagged_regional_prompt():
    base = "సహాయం! పాన్‌లోని నూనెకు నిప్పు అంటుకుంది! పొగ ప్రతిచోటా ఉంది! నాకు కనిపించడం లేదు! నేను ఏమి చేయాలి?!"
    tagged = pm.tagged_panic_prompt(base)
    assert tagged.startswith("<shout>")
    assert "[COUGH]" in tagged
    assert "<fear>" in tagged
    assert tagged.endswith("</fear>")
    assert pm.strip_tags(tagged) == pm.strip_tags(base)
    assert len(tagged) <= MAX_CHARS_HARD


def test_tagged_panic_prompt_handles_single_sentence():
    tagged = pm.tagged_panic_prompt("Help, the kitchen is on fire!")
    assert tagged.startswith("<shout>")
    assert "[COUGH]" in tagged
    assert "<fear>" in tagged
    assert "Help" in tagged and "kitchen is on fire!" in tagged


def test_control_prompt_removes_cough_and_collapses_spaces():
    tagged = "<shout>Help!</shout> [COUGH] <fear>What do I do?!</fear>"
    control = pm.control_prompt(tagged)
    assert "[COUGH]" not in control
    assert "  " not in control
    assert control == "<shout>Help!</shout> <fear>What do I do?!</fear>"


def test_dictate_language_code_maps_odia_alias():
    assert pm.dictate_language_code("od-IN") == "or-IN"
    assert pm.dictate_language_code("hi-IN") == "hi-IN"


def test_normalize_text_handles_punctuation_and_case():
    assert pm.normalize_text("Hello, WORLD!  यह  आग है।") == "hello world यह आग है"


def test_word_error_rate_identical_and_substitution():
    assert pm.word_error_rate("turn off the stove", "turn off the stove") == 0.0
    assert pm.word_error_rate("turn off the stove", "turn off the gas") == 0.25


def test_word_error_rate_deletion_and_empty_hypothesis():
    assert pm.word_error_rate("turn off the stove now", "turn off the stove") == 0.2
    assert pm.word_error_rate("turn off the stove", "") == 1.0


def test_word_error_rate_none_cases():
    assert pm.word_error_rate("", "anything") is None
    assert pm.word_error_rate("hello", None) is None


def test_word_error_rate_indic_script():
    ref = "बचाओ कड़ाही में आग लगी है"
    assert pm.word_error_rate(ref, "बचाओ कड़ाही में आग लगी है") == 0.0
    assert pm.word_error_rate(ref, "बचाओ कड़ाही में आग") == 0.3333


def test_aggregate_cell_computes_rates_and_medians():
    records = [
        {
            "kind": "take",
            "ok": True,
            "cough_tag_present": True,
            "cough_evidence": ["duration_delta_vs_control"],
            "raw_clipped_samples": 2,
            "latency_ms": 100.0,
            "wer_text": 0.1,
        },
        {
            "kind": "take",
            "ok": True,
            "cough_tag_present": True,
            "cough_evidence": [],
            "raw_clipped_samples": 0,
            "latency_ms": 300.0,
            "wer_text": 0.3,
        },
        {
            "kind": "take",
            "ok": False,
            "cough_tag_present": True,
            "error": "HTTP 429",
        },
        {"kind": "control", "ok": True},
    ]
    summary = pm.aggregate_cell(records)
    assert summary["total_takes"] == 3
    assert summary["ok_takes"] == 2
    assert summary["tagged_takes"] == 3
    assert summary["tag_presence_rate"] == 1.0
    assert summary["evidence_hits"] == 1
    assert summary["evidence_yield"] == 0.5
    assert summary["clipped_takes"] == 1
    assert summary["raw_clip_rate"] == 0.5
    assert summary["median_latency_ms"] == 200.0
    assert summary["median_wer"] == 0.2
    assert summary["wer_samples"] == 2
    assert summary["errors"] == ["HTTP 429"]


def test_aggregate_cell_handles_all_failed():
    summary = pm.aggregate_cell(
        [{"kind": "take", "ok": False, "cough_tag_present": True, "error": "HTTP 400"}]
    )
    assert summary["ok_takes"] == 0
    assert summary["evidence_yield"] is None
    assert summary["raw_clip_rate"] is None
    assert summary["median_latency_ms"] is None
    assert summary["median_wer"] is None
    assert summary["errors"] == ["HTTP 400"]


def test_build_matrix_plan_covers_11_languages_and_2_models():
    drill = get_drill("grease-fire")
    assert drill is not None
    plan = pm.build_matrix_plan(drill, list(pm.SUPPORTED_LANGUAGES), list(pm.MODEL_SLOTS), 3)
    assert len(pm.SUPPORTED_LANGUAGES) == 11
    assert len(plan) == 11 * 2 * 4
    assert len({task["tag"] for task in plan}) == len(plan)
    for task in plan:
        assert task["speaker"]
        assert len(task["text"]) <= MAX_CHARS_HARD
        if task["kind"] == "control":
            continue
        if task["model_slot"] == "latest_tts":
            assert task["cough_tag_present"] is True
            assert "[COUGH]" in task["text"]
            assert "<shout>" in task["text"] and "<fear>" in task["text"]
        else:
            assert task["cough_tag_present"] is False
            assert "[COUGH]" not in task["text"]
            assert "<shout>" not in task["text"]
    controls = [task for task in plan if task["kind"] == "control"]
    assert len(controls) == 11 * 2
    for control in controls:
        assert control["cough_tag_present"] is False
        assert "[COUGH]" not in control["text"]


def test_build_cells_groups_by_language_and_model():
    records = [
        {
            "kind": "take",
            "language_code": "en-IN",
            "model_slot": "latest_tts",
            "ok": True,
            "cough_tag_present": True,
            "cough_evidence": ["duration_delta_vs_control"],
            "raw_clipped_samples": 1,
            "latency_ms": 100.0,
            "wer_text": 0.0,
        },
        {
            "kind": "take",
            "language_code": "en-IN",
            "model_slot": "bulbul_v4_flash",
            "ok": True,
            "cough_tag_present": False,
            "cough_evidence": [],
            "raw_clipped_samples": 0,
            "latency_ms": 50.0,
            "wer_text": 0.0,
        },
    ]
    cells = pm.build_cells(records, ["en-IN"], ["latest_tts", "bulbul_v4_flash"])
    assert len(cells) == 2
    assert cells[0]["model_slot"] == "latest_tts"
    assert cells[0]["evidence_hits"] == 1
    assert cells[1]["model_slot"] == "bulbul_v4_flash"
    assert cells[1]["tagged_takes"] == 0


def test_attach_controls_and_evidence_marks_duration_delta():
    records = [
        {
            "kind": "take",
            "language_code": "en-IN",
            "model_slot": "latest_tts",
            "ok": True,
            "duration_s": 10.0,
            "breathy_segments": [{"duration_s": 0.2}],
            "cough_count": 2,
        },
        {
            "kind": "control",
            "language_code": "en-IN",
            "model_slot": "latest_tts",
            "ok": True,
            "duration_s": 9.0,
            "breathy_segments": [],
            "cough_count": 0,
        },
    ]
    pm.attach_controls_and_evidence(records)
    take = records[0]
    assert take["duration_delta_s"] == 1.0
    assert take["breathy_segments_take_count"] == 1
    assert take["breathy_segments_control_count"] == 0
    assert "duration_delta_vs_control" in take["cough_evidence"]
    assert "breathy_segments_vs_control" in take["cough_evidence"]
    assert "transient_count_vs_control" in take["cough_evidence"]


def test_attach_dictate_computes_wer():
    record = {"reference_text": "turn off the stove", "wer_text": None, "wer_transcript": None}
    pm.attach_dictate(
        record,
        {"ok": True, "text": "turn off the gas", "transcript": "turn off the gas"},
    )
    assert record["wer_text"] == 0.25
    assert record["wer_transcript"] == 0.25
    failed = {"reference_text": "turn off the stove", "wer_text": 0.0, "wer_transcript": 0.0}
    pm.attach_dictate(failed, {"ok": False, "error": "HTTP 429"})
    assert failed["wer_text"] is None
    assert failed["wer_transcript"] is None


def test_render_markdown_contains_headline_and_limitations():
    results = {
        "generated_at": "2026-12-28T00:00:00+00:00",
        "languages": ["en-IN"],
        "models": ["latest_tts", "bulbul_v4_flash"],
        "model_labels": pm.MODEL_LABELS,
        "takes_per_cell": 3,
        "cells": [
            {
                "language_code": "en-IN",
                "language_label": "English",
                "model_slot": "latest_tts",
                "model_label": pm.PUBLIC_MODEL_LABEL,
                "total_takes": 3,
                "ok_takes": 3,
                "tagged_takes": 3,
                "evidence_hits": 2,
                "clipped_takes": 1,
                "median_latency_ms": 2500.0,
                "median_wer": 0.1,
                "wer_samples": 3,
                "errors": [],
            }
        ],
        "records": [
            {
                "tag": "en-IN_latest_tts_take1",
                "language_code": "en-IN",
                "model_label": pm.PUBLIC_MODEL_LABEL,
                "model_slot": "latest_tts",
                "speaker": "varun_en_suspense",
                "kind": "take",
                "take": 1,
                "ok": True,
                "status": 200,
                "request_id": "req-tts-1",
                "latency_ms": 2500.0,
                "warnings": [],
                "raw_peak_dbfs": 0.0,
                "raw_clipped_samples": 2,
                "mastered_peak_dbtp": -1.0,
                "mastered_lufs": -16.0,
                "duration_s": 10.0,
                "duration_delta_s": 1.0,
                "cough_evidence": ["duration_delta_vs_control"],
                "dictate": {
                    "ok": True,
                    "request_id": "req-dictate-1",
                    "degraded": None,
                    "text": "help the oil in the pan has caught fire",
                    "transcript": "help the oil in the pan has caught fire",
                },
                "wer_text": 0.1,
                "wer_transcript": 0.1,
            }
        ],
    }
    markdown = pm.render_markdown(results)
    assert "## Headline table" in markdown
    assert "## Methodology" in markdown
    assert "## Honest limitations" in markdown
    assert "v3 not covered" in markdown
    assert "req-tts-1" in markdown
    assert "req-dictate-1" in markdown
    assert pm.PUBLIC_MODEL_LABEL in markdown
    assert pm.FLASH_MODEL_LABEL in markdown


def test_sanitize_redacts_confidential_model_string():
    settings = replace(
        get_settings(),
        sarvam_tts_model="confidential-model-xyz",
        sarvam_preview_docs_host="https://preview-secret.example.test",
    )
    sanitized = pm._sanitize(
        {
            "error": "model confidential-model-xyz failed at https://preview-secret.example.test",
            "nested": ["confidential-model-xyz"],
        },
        settings,
    )
    assert "confidential-model-xyz" not in sanitized["error"]
    assert "preview-secret.example.test" not in sanitized["error"]
    assert "[REDACTED]" in sanitized["error"]
    assert sanitized["nested"] == ["[REDACTED]"]


def test_csv_row_flattens_nested_dictate():
    record = {
        "tag": "en-IN_latest_tts_take1",
        "language_code": "en-IN",
        "model_slot": "latest_tts",
        "kind": "take",
        "take": 1,
        "ok": True,
        "cough_evidence": ["duration_delta_vs_control", "transient_count_vs_control"],
        "dictate": {
            "ok": True,
            "status": 200,
            "request_id": "req-dictate-1",
            "degraded": None,
            "text": "hello",
            "transcript": "hello",
        },
        "wer_text": 0.0,
    }
    row = pm._csv_row(record)
    assert row["cough_evidence"] == "duration_delta_vs_control;transient_count_vs_control"
    assert row["dictate_request_id"] == "req-dictate-1"
    assert row["wer_text"] == 0.0
