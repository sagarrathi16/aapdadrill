from __future__ import annotations

from scripts.untagged_control import (
    VOICES,
    aggregate_controls,
    aggregate_panel_ratings,
    build_manifest,
    build_panel_assignments,
    clip_metrics,
    control_verdict,
    detect_spoken_tags,
    render_untagged_markdown,
    strip_tags,
    summarize_pair,
    tags_used,
)


def _clip(
    clip_id: str,
    lang: str,
    speaker: str,
    condition: str,
    take: int,
    *,
    duration: float = 10.0,
    breathy: int = 1,
    transients: int = 2,
    strong: int = 1,
    clipped: int = 0,
    spoken_tags: list[str] | None = None,
    request_id: str | None = None,
) -> dict:
    return {
        "clip_id": clip_id,
        "language_code": lang,
        "speaker": speaker,
        "condition": condition,
        "take": take,
        "ok": True,
        "request_id": request_id or f"req-{clip_id}",
        "spoken_tags": spoken_tags or [],
        "metrics": {
            "duration_s": duration,
            "breathy_count": breathy,
            "breathy_total_s": round(breathy * 0.25, 3),
            "transient_count": transients,
            "strong_transient_count": strong,
            "raw_clipped_samples": clipped,
        },
        "asr": {"ok": True, "request_id": f"asr-{clip_id}", "transcript": "..."},
    }


def test_strip_tags_removes_performance_markers_and_collapses_space():
    text = "<shout>Help! Fire!</shout> [COUGH] <fear>What do I do?!</fear> Stay calm."
    assert strip_tags(text) == "Help! Fire! What do I do?! Stay calm."
    assert tags_used(text) == ["<shout>", "</shout>", "[COUGH]", "<fear>", "</fear>"]


def test_detect_spoken_tags_english_and_indic():
    assert detect_spoken_tags("Help! [COUGH] what do I do") == ["cough"]
    assert detect_spoken_tags("बचाओ, मुझे डर लग रहा है, चिल्लाओ मत") == ["shout", "fear"]
    assert detect_spoken_tags("அவர் இருமல் மற்றும் பயம்") == ["cough", "fear"]
    assert detect_spoken_tags("বাঁচাও, কাশি হচ্ছে") == ["cough"]
    assert detect_spoken_tags("Turn off the stove and cover the pan") == []


def test_clip_metrics_and_summarize_pair():
    analysis = {
        "duration_s": 12.5,
        "raw_peak_dbfs": 0.0,
        "raw_clipped_samples": 3,
        "raw_clipped_runs": 1,
        "max_clipped_run": 2,
        "true_peak_dbtp": 0.4,
        "cough_transients": [{"score": 0.8}, {"score": 0.2}],
        "cough_count": 1,
        "speech_ratio": 0.7,
    }
    metrics = clip_metrics(analysis, [{"start_s": 1.0, "duration_s": 0.3}])
    assert metrics["transient_count"] == 2
    assert metrics["strong_transient_count"] == 1
    assert metrics["breathy_count"] == 1
    assert metrics["breathy_total_s"] == 0.3

    tagged = _clip("t", "en-IN", "varun_en_suspense", "tagged", 1, duration=12.5, breathy=2, transients=4, strong=2, clipped=3, spoken_tags=["cough"])
    untagged = _clip("u", "en-IN", "varun_en_suspense", "untagged", 1, duration=10.0, breathy=1, transients=2, strong=1, clipped=0)
    pair = summarize_pair(tagged, untagged)
    assert pair["duration_delta_s"] == 2.5
    assert pair["breathy_count_delta"] == 1
    assert pair["transient_count_delta"] == 2
    assert pair["strong_transient_count_delta"] == 1
    assert pair["raw_clipped_samples_delta"] == 3
    assert pair["tagged_tag_spoken"] == ["cough"]
    assert pair["untagged_tag_spoken"] == []


def test_aggregate_controls_and_verdict():
    clips = []
    pairs = []
    for lang, speaker in VOICES:
        for take in (1, 2, 3):
            tagged = _clip(
                f"{lang}_{speaker}_tagged_take{take}",
                lang,
                speaker,
                "tagged",
                take,
                duration=12.0,
                breathy=2,
                transients=4,
                strong=2,
                clipped=1,
                spoken_tags=["cough"] if take == 1 else [],
            )
            untagged = _clip(
                f"{lang}_{speaker}_untagged_take{take}",
                lang,
                speaker,
                "untagged",
                take,
                duration=10.0,
                breathy=1,
                transients=2,
                strong=1,
                clipped=0,
            )
            clips.extend([tagged, untagged])
            pairs.append(
                {
                    "pair_id": f"pair_{lang}_{take}",
                    "language_code": lang,
                    "speaker": speaker,
                    "take": take,
                    "tagged_clip_id": tagged["clip_id"],
                    "untagged_clip_id": untagged["clip_id"],
                    "ok": True,
                    **summarize_pair(tagged, untagged),
                }
            )
    summary = aggregate_controls(clips, pairs)
    assert summary["ok_pairs"] == 12
    assert summary["duration_delta_mean_s"] == 2.0
    assert summary["duration_delta_ge_threshold_pairs"] == 12
    assert summary["breathy_increase_pairs"] == 12
    assert summary["transient_increase_pairs"] == 12
    assert summary["tagged_clipped_clips"] == 12
    assert summary["untagged_clipped_clips"] == 0
    assert summary["tagged_tag_spoken_clips"] == 4
    assert summary["verdict"].startswith("Tag effect is supported")
    assert len(summary["per_voice"]) == 4


def test_control_verdict_weak_and_empty():
    assert "could not be evaluated" in control_verdict({"ok_pairs": 0})
    weak = control_verdict(
        {
            "ok_pairs": 12,
            "duration_delta_ge_threshold_pairs": 1,
            "breathy_increase_pairs": 2,
            "transient_increase_pairs": 1,
            "tagged_ok_clips": 12,
            "tagged_tag_spoken_clips": 0,
        }
    )
    assert "weak" in weak
    mixed = control_verdict(
        {
            "ok_pairs": 12,
            "duration_delta_ge_threshold_pairs": 5,
            "breathy_increase_pairs": 2,
            "transient_increase_pairs": 2,
            "tagged_ok_clips": 12,
            "tagged_tag_spoken_clips": 1,
        }
    )
    assert "mixed" in mixed


def test_build_panel_assignments_is_deterministic_and_balanced():
    pair_ids = [f"pair_{i}" for i in range(12)]
    first = build_panel_assignments(pair_ids)
    second = build_panel_assignments(pair_ids)
    assert first == second
    assert set(first) == {"L1", "L2", "L3", "L4", "L5"}
    for listener, items in first.items():
        assert sorted(item["pair_id"] for item in items) == sorted(pair_ids)
        assert all(isinstance(item["swap"], bool) for item in items)
    assert first["L1"] != first["L2"]


def test_aggregate_panel_ratings_counts_conditions():
    panel_manifest = {
        "pairs": [
            {
                "pair_id": "pair_en-IN_1",
                "clip1": {"file": "panel/pair_en-IN_1_clip1.wav", "condition": "tagged"},
                "clip2": {"file": "panel/pair_en-IN_1_clip2.wav", "condition": "untagged"},
            }
        ]
    }
    ratings = [
        {
            "listener_id": "L1",
            "responses": [
                {
                    "pair_id": "pair_en-IN_1",
                    "a_clip": "panel/pair_en-IN_1_clip1.wav",
                    "b_clip": "panel/pair_en-IN_1_clip2.wav",
                    "cough_choice": "A",
                    "shout_choice": "A",
                    "tag_spoken_choice": "neither",
                    "preference": "A",
                }
            ],
        },
        {
            "listener_id": "L2",
            "responses": [
                {
                    "pair_id": "pair_en-IN_1",
                    "a_clip": "panel/pair_en-IN_1_clip2.wav",
                    "b_clip": "panel/pair_en-IN_1_clip1.wav",
                    "cough_choice": "B",
                    "shout_choice": "A",
                    "tag_spoken_choice": "B",
                    "preference": "same",
                }
            ],
        },
    ]
    result = aggregate_panel_ratings(ratings, panel_manifest)
    assert result["listeners"] == 2
    assert result["pending"] is True
    assert result["counts"]["cough_identification"]["tagged"] == 2
    assert result["counts"]["shout_identification"]["tagged"] == 1
    assert result["counts"]["shout_identification"]["untagged"] == 1
    assert result["counts"]["tag_spoken_reports"]["neither"] == 1
    assert result["counts"]["tag_spoken_reports"]["tagged"] == 1
    assert result["counts"]["preference"]["tagged"] == 1
    assert result["counts"]["preference"]["same"] == 1


def test_build_manifest_and_render_markdown():
    clips_by_id = {}
    for lang, speaker in VOICES:
        for take in (1, 2, 3):
            tagged = _clip(f"{lang}_{speaker}_tagged_take{take}", lang, speaker, "tagged", take, duration=12.0, breathy=2, transients=4, clipped=1)
            untagged = _clip(f"{lang}_{speaker}_untagged_take{take}", lang, speaker, "untagged", take, duration=10.0, breathy=1, transients=2)
            clips_by_id[tagged["clip_id"]] = tagged
            clips_by_id[untagged["clip_id"]] = untagged
    manifest = build_manifest(clips_by_id, generated_at="2026-12-28T00:00:00+00:00")
    assert manifest["summary"]["ok_pairs"] == 12
    assert manifest["panel"]["human_ratings_pending"] is True
    doc = render_untagged_markdown(manifest)
    assert "# Untagged Control" in doc
    assert "human ratings pending" in doc.lower()
    assert "req-en-IN_varun_en_suspense_tagged_take1" in doc
    assert "Sarvam's latest TTS model" in doc
    assert "test-model-secret" not in doc
