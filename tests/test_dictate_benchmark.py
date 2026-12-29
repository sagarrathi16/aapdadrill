from __future__ import annotations

from scripts.dictate_benchmark import (
    UTTERANCES,
    aggregate_results,
    analyze_corrections_semantics,
    build_results_doc,
    concept_present,
    evaluate_recovery,
    latency_stats,
    normalize_text,
    render_dictate_markdown,
    score_item,
    word_error_rate,
)


def test_utterance_fixtures_are_complete_and_balanced():
    assert len(UTTERANCES) == 20
    ids = [u["id"] for u in UTTERANCES]
    assert len(set(ids)) == 20
    categories = {}
    for item in UTTERANCES:
        categories[item["category"]] = categories.get(item["category"], 0) + 1
        assert item["language_code"] in {"hi-IN", "en-IN", "ta-IN", "bn-IN"}
        assert item["mode"] in {"codemix", "transcribe"}
        assert item["raw_utterance"]
        assert item["reference_final"]
        assert item["final_concepts"]
        assert item["retracted_concepts"]
        assert item["speaker"]
    assert categories == {"hinglish": 10, "hindi": 3, "english": 3, "tamil": 2, "bengali": 2}


def test_normalize_text_and_wer():
    assert normalize_text("पानी डालो। नहीं नहीं, wait!") == "पानी डालो नहीं नहीं wait"
    assert normalize_text("  Hello,   WORLD!! ") == "hello world"
    assert word_error_rate("turn off the stove", "turn off the stove") == 0.0
    assert word_error_rate("turn off the stove", "turn off stove") == 0.25
    assert word_error_rate("turn off the stove", "turn on the stove") == 0.25
    assert word_error_rate("", "") == 0.0
    assert word_error_rate("", "extra") == 1.0


def test_concept_present_uses_word_boundaries_for_latin_and_substring_for_indic():
    assert concept_present("gas band karo aur dhakkan lagao", ["ढक्कन", "dhakkan", "lid"]) is True
    assert concept_present("gas band karo", ["ऑन", "on"]) is False
    assert concept_present("only gas off", ["on"]) is False
    assert concept_present("gas off", ["off"]) is True
    assert concept_present("गैस बंद करो", ["गैस", "gas"]) is True
    assert concept_present("पीठ पर थपकियां दो", ["थपक", "thapki"]) is True
    assert concept_present("", ["gas"]) is False


def test_evaluate_recovery_requires_final_and_no_retracted():
    item = UTTERANCES[0]
    good = evaluate_recovery("धातु का ढक्कन लगाओ और गैस बंद करो", item)
    assert good["recovered"] is True
    assert good["retracted_hit_count"] == 0
    bad = evaluate_recovery("पानी डालो और गैस बंद करो", item)
    assert bad["recovered"] is False
    assert bad["retracted_hit_count"] == 1
    missing = evaluate_recovery("गैस बंद करो", item)
    assert missing["recovered"] is False
    assert missing["final_hit_count"] == 1


def test_score_item_computes_wer_and_recovery():
    item = UTTERANCES[0]
    dictate = {
        "ok": True,
        "transcript": "पानी डालो नहीं नहीं रुको धातु का ढक्कन लगाओ और गैस बंद करो",
        "text": "धातु का ढक्कन लगाओ और गैस बंद करो",
        "backtrack_diff": {"changed": True, "removed_words": ["पानी", "डालो"], "added_words": []},
    }
    saaras = {"ok": True, "transcript": "पानी डालो नहीं नहीं रुको धातु का ढक्कन लगाओ और गैस बंद करो"}
    scores = score_item(item, dictate, saaras)
    assert scores["dictate_ok"] is True
    assert scores["recovery_clean"]["recovered"] is True
    assert scores["recovery_raw"]["recovered"] is False
    assert scores["saaras_recovery"]["recovered"] is False
    assert scores["clean_wer"] == 0.0
    assert scores["backtrack_changed"] is True
    assert scores["removed_words"] == ["पानी", "डालो"]


def test_latency_stats():
    stats = latency_stats([100.0, 200.0, 300.0, 400.0])
    assert stats["count"] == 4
    assert stats["mean_ms"] == 250.0
    assert stats["p50_ms"] == 250.0
    assert stats["p95_ms"] == 385.0
    assert stats["max_ms"] == 400.0
    assert latency_stats([])["count"] == 0


def test_analyze_corrections_semantics_detects_vocabulary_only():
    results = [
        {
            "id": "a",
            "dictate": {
                "corrections": [{"heard": "metal lead", "wrote": "metal lid", "source": "vocabulary"}],
                "backtrack_diff": {"changed": True, "removed_words": ["पानी"], "added_words": []},
            },
        },
        {
            "id": "b",
            "dictate": {
                "corrections": [],
                "backtrack_diff": {"changed": True, "removed_words": ["water"], "added_words": []},
            },
        },
    ]
    semantics = analyze_corrections_semantics(results)
    assert semantics["items_with_corrections"] == 1
    assert semantics["items_with_backtrack_diff"] == 2
    assert semantics["corrections_overlap_backtrack"] == 0
    assert semantics["examples"][0]["id"] == "a"


def test_aggregate_results_and_render_markdown():
    results = []
    for item in UTTERANCES[:2]:
        dictate = {
            "ok": True,
            "transcript": item["raw_utterance"],
            "text": item["reference_final"],
            "request_id": f"req-{item['id']}",
            "latency_ms": 1000.0,
            "degraded": None,
            "fallback_used": None,
            "corrections": [],
            "backtrack_diff": {"changed": True, "removed_words": ["x"], "added_words": []},
        }
        saaras = {
            "ok": True,
            "transcript": item["raw_utterance"],
            "request_id": f"saaras-{item['id']}",
            "latency_ms": 500.0,
        }
        results.append(
            {
                "id": item["id"],
                "category": item["category"],
                "language_code": item["language_code"],
                "mode": item["mode"],
                "speaker": item["speaker"],
                "raw_utterance": item["raw_utterance"],
                "reference_final": item["reference_final"],
                "tts": {"ok": True, "request_id": f"tts-{item['id']}", "latency_ms": 2000.0, "mastered_wav": f"data/fixtures/audio/dictate-benchmark/{item['id']}.wav"},
                "dictate": dictate,
                "saaras": saaras,
                "scores": score_item(item, dictate, saaras),
            }
        )
    summary = aggregate_results(results)
    assert summary["total_utterances"] == 2
    assert summary["dictate_ok"] == 2
    assert summary["recovered_clean"] == 2
    assert summary["recovered_raw"] == 0
    assert summary["saaras_recovered"] == 0
    assert summary["clean_wer_mean"] == 0.0
    assert summary["latency"]["dictate"]["p50_ms"] == 1000.0
    assert summary["by_category"]["hinglish"]["recovered_clean"] == 2
    assert summary["by_category"]["hinglish"]["total"] == 2
    assert "Dictate cleaned-text recovery 2/2" in summary["verdict"]

    doc = build_results_doc({r["id"]: r for r in results}, generated_at="2026-12-28T00:00:00+00:00")
    markdown = render_dictate_markdown(doc)
    assert "# Dictate Panic Self-Correction Benchmark" in markdown
    assert "req-dc01_kitchen_lid" in markdown
    assert "corrections[]" in markdown
    assert "Honest limitations" in markdown
    assert "test-model-secret" not in markdown
