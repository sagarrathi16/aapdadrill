from __future__ import annotations

import json
import subprocess
import sys
import time

import pytest

from backend.tts_shield import (
    DEFAULT_MAX_CHARS,
    EMOTION_TAGS,
    SOUND_TAGS,
    SUPPORTED_TAGS,
    is_supported_tag,
    shield_tts_text,
)

CANONICAL = (
    "<shout>Help! The oil in the pan has caught fire! Smoke is everywhere!</shout> "
    "[COUGH] <fear>I can't see! What do I do?!</fear>"
)


def test_supported_tag_catalog_matches_repo_evidence():
    assert EMOTION_TAGS == ("happy", "sad", "angry", "fear", "confused", "lust", "whisper", "shout")
    assert SOUND_TAGS == ("LAUGH", "CRY", "SIGH", "COUGH")
    assert len(SUPPORTED_TAGS) == 20
    assert is_supported_tag("<shout>") and is_supported_tag("</fear>") and is_supported_tag("[COUGH]")
    assert not is_supported_tag("<sarcasm>") and not is_supported_tag("[SCREAM]")


def test_canonical_builtin_prompt_is_unchanged_and_flags_clipping_risk():
    result = shield_tts_text(CANONICAL)
    assert result.ok is True
    assert result.text == CANONICAL
    assert result.changed is False
    assert result.kept_tags == ("<shout>", "</shout>", "[COUGH]", "<fear>", "</fear>")
    assert result.removed_tags == ()
    assert "unknown_tag" not in result.warnings
    assert result.clipping_risk == "high"
    assert "clipping_risk" in result.warnings
    assert "shout_tag" in result.clipping_reasons


def test_unknown_angle_and_bracket_tags_are_stripped_and_flagged():
    raw = "<shout>Help!</shout> <sarcasm>Stay calm</sarcasm> [SCREAM] Call 112!"
    result = shield_tts_text(raw)
    assert result.ok is True
    assert result.text == "<shout>Help!</shout> Stay calm Call 112!"
    assert "unknown_tag" in result.warnings
    assert "<sarcasm>" in result.removed_tags
    assert "</sarcasm>" in result.removed_tags
    assert "[SCREAM]" in result.removed_tags
    assert result.kept_tags == ("<shout>", "</shout>")


def test_ssml_markup_is_stripped_but_inner_text_is_kept():
    raw = (
        '<speak><prosody rate="fast"><emphasis level="strong">Help! Fire!</emphasis></prosody>'
        '<break time="500ms"/> Call 112 now!</speak>'
    )
    result = shield_tts_text(raw)
    assert result.ok is True
    assert result.text == "Help! Fire! Call 112 now!"
    assert "ssml_stripped" in result.warnings
    assert "unknown_tag" in result.warnings
    assert "<speak>" in result.removed_tags
    assert '<break time="500ms"/>' in result.removed_tags


def test_script_and_style_blocks_are_removed_with_content():
    raw = "<shout>Help!</shout><script>alert('x')</script><style>body{}</style> Call 112!"
    result = shield_tts_text(raw)
    assert result.text == "<shout>Help!</shout> Call 112!"
    assert "ssml_stripped" in result.warnings
    assert "alert" not in result.text


def test_stacked_and_nested_tags_are_flattened_and_duplicates_collapsed():
    raw = "<shout><fear>Help! Fire!</fear></shout> [COUGH][COUGH] Call 112!"
    result = shield_tts_text(raw)
    assert result.ok is True
    assert result.text == "<shout>Help! Fire!</shout> [COUGH] Call 112!"
    assert "stacked_tags" in result.warnings
    assert result.kept_tags == ("<shout>", "</shout>", "[COUGH]")


def test_sound_tag_inside_emotion_tag_is_moved_after_close():
    raw = "<shout>[COUGH] Help! Fire!</shout>"
    result = shield_tts_text(raw)
    assert result.text == "<shout>Help! Fire!</shout> [COUGH]"
    assert "stacked_tags" in result.warnings


def test_repeated_sound_tags_separated_by_whitespace_collapse():
    raw = "<shout>Help! Fire!</shout> [COUGH] [COUGH] Call 112!"
    result = shield_tts_text(raw)
    assert result.text == "<shout>Help! Fire!</shout> [COUGH] Call 112!"
    assert "stacked_tags" in result.warnings


def test_unbalanced_tags_are_closed_or_dropped():
    unclosed = shield_tts_text("<shout>Help! Fire!")
    assert unclosed.text == "<shout>Help! Fire!</shout>"
    assert "unbalanced_tag" in unclosed.warnings

    stray = shield_tts_text("Help!</shout>")
    assert stray.text == "Help!"
    assert "unbalanced_tag" in stray.warnings

    mismatched = shield_tts_text("<shout>Help!</fear>")
    assert mismatched.text == "<shout>Help!</shout>"
    assert "unbalanced_tag" in mismatched.warnings


def test_tags_only_and_empty_inputs_are_rejected():
    for raw in ("<shout></shout> [COUGH] <fear></fear>", "[COUGH] [SIGH]", "<sarcasm></sarcasm>"):
        result = shield_tts_text(raw)
        assert result.ok is False
        assert result.text == ""
        assert "tags_only" in result.warnings

    empty = shield_tts_text("   \n\t ")
    assert empty.ok is False
    assert empty.text == ""
    assert "empty" in empty.warnings


def test_over_length_is_truncated_on_boundary_and_closes_open_tags():
    raw = "<shout>" + "Help! " * 100 + "</shout>"
    result = shield_tts_text(raw, max_chars=120)
    assert result.ok is True
    assert len(result.text) <= 120
    assert result.text.startswith("<shout>")
    assert result.text.endswith("</shout>")
    assert "over_length" in result.warnings
    assert result.original_chars == len(raw)
    assert result.final_chars == len(result.text)


def test_default_max_chars_is_repo_ceiling():
    assert DEFAULT_MAX_CHARS == 420
    raw = "<shout>" + "Help! " * 100 + "</shout>"
    result = shield_tts_text(raw)
    assert len(result.text) <= 420
    assert "over_length" in result.warnings


def test_whitespace_and_zero_width_are_normalized():
    raw = "  <shout>Help!\u00a0\u00a0Fire!\n\nCall\u200b 112!  </shout>  "
    result = shield_tts_text(raw)
    assert result.text == "<shout>Help! Fire! Call 112!</shout>"
    assert "whitespace_normalized" in result.warnings


def test_tag_case_is_normalized():
    raw = "<SHOUT>Help!</SHOUT> [cough] <Fear>What?!</fear>"
    result = shield_tts_text(raw)
    assert result.text == "<shout>Help!</shout> [COUGH] <fear>What?!</fear>"
    assert "case_normalized" in result.warnings


def test_flash_model_slot_strips_all_expressive_tags():
    raw = "<shout>Help!</shout> [COUGH] <fear>What do I do?!</fear>"
    result = shield_tts_text(raw, model_slot="bulbul_v4_flash")
    assert result.ok is True
    assert result.text == "Help! What do I do?!"
    assert result.kept_tags == ()
    assert "tags_stripped_for_flash" in result.warnings


def test_clipping_risk_levels():
    calm = shield_tts_text("Stay calm. Turn off the stove and cover the pan with a metal lid.")
    assert calm.clipping_risk == "low"
    assert "clipping_risk" not in calm.warnings

    shout = shield_tts_text("<shout>HELP! FIRE! FIRE! EVERYONE GET OUT NOW! CALL 112! HELP! HELP!</shout>")
    assert shout.clipping_risk == "high"
    assert "clipping_risk" in shout.warnings
    assert "all_caps_text" in shout.clipping_reasons


def test_mixed_case_bracket_text_is_preserved():
    result = shield_tts_text("Take [Note] now")
    assert result.text == "Take [Note] now"
    assert "unknown_tag" not in result.warnings


def test_shield_is_idempotent():
    samples = [
        CANONICAL,
        "<shout><fear>Help! Fire!</fear></shout> [COUGH][COUGH]",
        "<SHOUT>Help!</SHOUT> [cough]",
        "  Hello\n\nworld  ",
        "<shout></shout> [COUGH]",
    ]
    for raw in samples:
        first = shield_tts_text(raw)
        second = shield_tts_text(first.text)
        assert second.text == first.text
        assert second.changed is False


def test_shield_is_sub_millisecond():
    samples: list[float] = []
    for _ in range(200):
        start = time.perf_counter()
        result = shield_tts_text(CANONICAL)
        samples.append((time.perf_counter() - start) * 1_000_000.0)
        assert result.ok is True
    average_us = sum(samples) / len(samples)
    assert average_us < 1000.0


def test_max_chars_must_be_positive():
    with pytest.raises(ValueError):
        shield_tts_text("Hello", max_chars=0)


def test_cli_json_output_and_exit_codes():
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/tts_shield.py",
            "--json",
            "--text",
            "<shout>Help!</shout> <sarcasm>Calm</sarcasm>",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["text"] == "<shout>Help!</shout> Calm"
    assert "unknown_tag" in payload["warnings"]

    rejected = subprocess.run(
        [sys.executable, "scripts/tts_shield.py", "--text", "<shout></shout> [COUGH]"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert rejected.returncode == 1
