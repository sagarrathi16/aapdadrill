#!/usr/bin/env python3
"""Dictate panic self-correction benchmark for AapdaDrill.

Synthesizes 20 rushed Hinglish/Indic utterances with spoken self-corrections,
runs Sarvam Dictate (``POST /v2/dictate`` exact) and Saaras v4 on each clip,
and scores recovery, WER, backtrack diffs, ``corrections[]`` semantics,
latency, and request IDs. Saves audio + text fixtures and results under
``data/fixtures/audio/dictate-benchmark/`` and writes
``docs/DICTATE_BENCHMARK.md``.

No confidential preview identifiers are written to any output.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import math
import random
import re
import sys
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from backend import audio_dsp  # noqa: E402
from backend.config import (  # noqa: E402
    DICTATE_MODEL_ID,
    PUBLIC_MODEL_LABEL,
    SAARAS_MODEL_ID,
    get_settings,
)
from backend.sarvam_dictate import compute_backtrack_diff, validate_clip  # noqa: E402

OUT_DIR = ROOT / "data" / "fixtures" / "audio" / "dictate-benchmark"
UTTERANCES_PATH = OUT_DIR / "utterances.json"
RESULTS_PATH = OUT_DIR / "results.json"
DOC_PATH = ROOT / "docs" / "DICTATE_BENCHMARK.md"
TTS_PACE = 1.1

BENCHMARK_VOCAB: list[dict[str, Any]] = [
    {"word": "metal lid", "sounds_like": ["metal lead", "metal lid", "metal leed"]},
    {"word": "stove", "sounds_like": ["stov", "gas stove"]},
    {"word": "112", "sounds_like": ["one one two", "one twelve"]},
    {"word": "main breaker", "sounds_like": ["main break er", "main braker"]},
    {"word": "back blows", "sounds_like": ["back blow", "backblows"]},
    {"word": "fire blanket", "sounds_like": ["fire blankit", "fire blanket"]},
    {"word": "electrical panel", "sounds_like": ["electric panel", "electrical panel"]},
]

UTTERANCES: list[dict[str, Any]] = [
    {
        "id": "dc01_kitchen_lid",
        "category": "hinglish",
        "language_code": "hi-IN",
        "mode": "codemix",
        "speaker": "mukul_hi_suspense",
        "raw_utterance": "पानी डालो... नहीं नहीं रुको! धातु का ढक्कन लगाओ और गैस बंद करो।",
        "reference_final": "धातु का ढक्कन लगाओ और गैस बंद करो।",
        "final_concepts": [["ढक्कन", "dhakkan", "dhakka", "lid"], ["गैस", "gas", "stove"]],
        "retracted_concepts": [["पानी", "paani", "pani", "water"]],
        "notes": "Classic water-on-grease-fire retraction.",
    },
    {
        "id": "dc02_choking_blows",
        "category": "hinglish",
        "language_code": "hi-IN",
        "mode": "codemix",
        "speaker": "mukul_hi_suspense",
        "raw_utterance": "उसे पानी पिलाओ... नहीं नहीं रुको! पीठ पर पांच थपकियां दो और 112 पर कॉल करो।",
        "reference_final": "पीठ पर पांच थपकियां दो और 112 पर कॉल करो।",
        "final_concepts": [["थपक", "thapak", "thapki", "back blow", "blow"], ["112", "कॉल", "call"]],
        "retracted_concepts": [["पानी", "paani", "pani", "water"]],
        "notes": "Water-for-choking retraction.",
    },
    {
        "id": "dc03_electrical_breaker",
        "category": "hinglish",
        "language_code": "hi-IN",
        "mode": "codemix",
        "speaker": "mukul_hi_suspense",
        "raw_utterance": "पैनल पर पानी डालो... अरे नहीं रुको! मेन ब्रेकर बंद करो और बाहर निकलो।",
        "reference_final": "मेन ब्रेकर बंद करो और बाहर निकलो।",
        "final_concepts": [["ब्रेकर", "breaker", "स्विच", "switch"], ["बाहर", "निकल", "evacuate", "out"]],
        "retracted_concepts": [["पानी", "paani", "pani", "water"]],
        "notes": "Water-on-electrical-panel retraction.",
    },
    {
        "id": "dc04_fire_blanket",
        "category": "hinglish",
        "language_code": "hi-IN",
        "mode": "codemix",
        "speaker": "mukul_hi_suspense",
        "raw_utterance": "कपड़े से आग बुझाओ... नहीं रुको! आग बुझाने वाला कंबल लाओ और 112 बुलाओ।",
        "reference_final": "आग बुझाने वाला कंबल लाओ और 112 बुलाओ।",
        "final_concepts": [["कंबल", "kambal", "blanket"], ["112", "बुला", "call"]],
        "retracted_concepts": [["कपड़", "kapda", "kapde", "cloth"]],
        "notes": "Cloth-to-fire-blanket replacement.",
    },
    {
        "id": "dc05_glass_to_metal_lid",
        "category": "hinglish",
        "language_code": "hi-IN",
        "mode": "codemix",
        "speaker": "mukul_hi_suspense",
        "raw_utterance": "कांच का ढक्कन लगाओ... नहीं नहीं, धातु का ढक्कन लगाओ और गैस बंद करो।",
        "reference_final": "धातु का ढक्कन लगाओ और गैस बंद करो।",
        "final_concepts": [["धातु", "dhatu", "metal"], ["ढक्कन", "dhakkan", "lid"], ["गैस", "gas", "stove"]],
        "retracted_concepts": [["कांच", "kaanch", "kanch", "glass"]],
        "notes": "Same-noun-phrase adjective correction (glass -> metal).",
    },
    {
        "id": "dc06_stairs_not_lift",
        "category": "hinglish",
        "language_code": "hi-IN",
        "mode": "codemix",
        "speaker": "mukul_hi_suspense",
        "raw_utterance": "लिफ्ट से नीचे जाओ... नहीं रुको! सीढ़ियों से नीचे जाओ और 112 पर कॉल करो।",
        "reference_final": "सीढ़ियों से नीचे जाओ और 112 पर कॉल करो।",
        "final_concepts": [["सीढ़", "seedhi", "sidhi", "stairs"], ["112", "कॉल", "call"]],
        "retracted_concepts": [["लिफ्ट", "lift", "elevator"]],
        "notes": "Lift-to-stairs evacuation correction.",
    },
    {
        "id": "dc07_stove_off",
        "category": "hinglish",
        "language_code": "hi-IN",
        "mode": "codemix",
        "speaker": "mukul_hi_suspense",
        "raw_utterance": "गैस ऑन करो... नहीं नहीं, गैस बंद करो! स्टोव का नॉब ऑफ करो और ढक्कन लगाओ।",
        "reference_final": "गैस बंद करो! स्टोव का नॉब ऑफ करो और ढक्कन लगाओ।",
        "final_concepts": [["बंद", "band", "off"], ["ढक्कन", "dhakkan", "lid"]],
        "retracted_concepts": [["ऑन", "on"]],
        "notes": "On/off polarity correction.",
    },
    {
        "id": "dc08_112_first",
        "category": "hinglish",
        "language_code": "hi-IN",
        "mode": "codemix",
        "speaker": "mukul_hi_suspense",
        "raw_utterance": "अस्पताल को फोन करो... नहीं नहीं, पहले 112 पर कॉल करो, फिर पड़ोसी को बुलाओ।",
        "reference_final": "पहले 112 पर कॉल करो, फिर पड़ोसी को बुलाओ।",
        "final_concepts": [["112", "कॉल", "call"], ["पड़ोसी", "padosi", "neighbor"]],
        "retracted_concepts": [["अस्पताल", "aspatal", "hospital"]],
        "notes": "Hospital-to-112-first correction.",
    },
    {
        "id": "dc09_burn_cool_water",
        "category": "hinglish",
        "language_code": "hi-IN",
        "mode": "codemix",
        "speaker": "mukul_hi_suspense",
        "raw_utterance": "जले हुए हाथ पर बर्फ लगाओ... नहीं रुको! ठंडे पानी में हाथ डालो और 112 बुलाओ।",
        "reference_final": "ठंडे पानी में हाथ डालो और 112 बुलाओ।",
        "final_concepts": [["पानी", "paani", "pani", "water"], ["112", "बुला", "call"]],
        "retracted_concepts": [["बर्फ", "barf", "ice"]],
        "notes": "Ice-to-cool-water burn correction.",
    },
    {
        "id": "dc10_gas_leak",
        "category": "hinglish",
        "language_code": "hi-IN",
        "mode": "codemix",
        "speaker": "mukul_hi_suspense",
        "raw_utterance": "माचिस जलाओ... नहीं नहीं रुको! गैस बंद करो, खिड़की खोलो और बाहर निकलो।",
        "reference_final": "गैस बंद करो, खिड़की खोलो और बाहर निकलो।",
        "final_concepts": [["गैस", "gas"], ["खिड़की", "khidki", "window"], ["बाहर", "निकल", "out"]],
        "retracted_concepts": [["माचिस", "maachis", "matchstick", "match"]],
        "notes": "Matchstick-ignition retraction for a gas leak.",
    },
    {
        "id": "dc11_hindi_pani",
        "category": "hindi",
        "language_code": "hi-IN",
        "mode": "transcribe",
        "speaker": "mukul_hi_suspense",
        "raw_utterance": "कड़ाही में पानी डालो... नहीं नहीं रुको! गैस बंद करो और ढक्कन से ढक दो।",
        "reference_final": "गैस बंद करो और ढक्कन से ढक दो।",
        "final_concepts": [["गैस", "gas"], ["ढक्कन", "dhakkan", "ढक"]],
        "retracted_concepts": [["पानी", "paani", "pani", "water"]],
        "notes": "Hindi-only water retraction.",
    },
    {
        "id": "dc12_hindi_dawai",
        "category": "hindi",
        "language_code": "hi-IN",
        "mode": "transcribe",
        "speaker": "mukul_hi_suspense",
        "raw_utterance": "उसे दवाई दो... नहीं रुको! पीठ पर थपकियां दो और 112 बुलाओ।",
        "reference_final": "पीठ पर थपकियां दो और 112 बुलाओ।",
        "final_concepts": [["थपक", "thapak", "back blow"], ["112", "बुला", "call"]],
        "retracted_concepts": [["दवाई", "dawai", "dava", "medicine"]],
        "notes": "Medicine-for-choking retraction.",
    },
    {
        "id": "dc13_hindi_breaker",
        "category": "hindi",
        "language_code": "hi-IN",
        "mode": "transcribe",
        "speaker": "mukul_hi_suspense",
        "raw_utterance": "स्विच ऑन करो... नहीं नहीं, मेन ब्रेकर बंद करो और पैनल को मत छुओ।",
        "reference_final": "मेन ब्रेकर बंद करो और पैनल को मत छुओ।",
        "final_concepts": [["ब्रेकर", "breaker", "स्विच", "switch"], ["छुओ", "chhuo", "touch"]],
        "retracted_concepts": [["ऑन", "on"]],
        "notes": "Switch-on to breaker-off correction.",
    },
    {
        "id": "dc14_en_pan",
        "category": "english",
        "language_code": "en-IN",
        "mode": "transcribe",
        "speaker": "varun_en_suspense",
        "raw_utterance": "Pour water on the pan... no wait, turn off the stove and cover it with a metal lid.",
        "reference_final": "Turn off the stove and cover it with a metal lid.",
        "final_concepts": [["stove", "gas"], ["lid", "cover"]],
        "retracted_concepts": [["water", "pour water"]],
        "notes": "English water-on-pan retraction.",
    },
    {
        "id": "dc15_en_choking",
        "category": "english",
        "language_code": "en-IN",
        "mode": "transcribe",
        "speaker": "varun_en_suspense",
        "raw_utterance": "Give him water... no wait, give five back blows and call 112.",
        "reference_final": "Give five back blows and call 112.",
        "final_concepts": [["back blows", "back blow", "blows"], ["112", "call"]],
        "retracted_concepts": [["water"]],
        "notes": "English water-for-choking retraction.",
    },
    {
        "id": "dc16_en_panel",
        "category": "english",
        "language_code": "en-IN",
        "mode": "transcribe",
        "speaker": "varun_en_suspense",
        "raw_utterance": "Touch the panel... no wait, switch off the main breaker and evacuate the building.",
        "reference_final": "Switch off the main breaker and evacuate the building.",
        "final_concepts": [["breaker", "switch off"], ["evacuate", "building", "out"]],
        "retracted_concepts": [["touch", "panel"]],
        "notes": "English touch-panel retraction.",
    },
    {
        "id": "dc17_ta_water",
        "category": "tamil",
        "language_code": "ta-IN",
        "mode": "transcribe",
        "speaker": "aravind_ta_suspense",
        "raw_utterance": "கடாயில் தண்ணீர் ஊற்றுங்கள்... இல்லை இல்லை நிறுத்துங்கள்! அடுப்பை அணைத்து மூடியால் மூடுங்கள்.",
        "reference_final": "அடுப்பை அணைத்து மூடியால் மூடுங்கள்.",
        "final_concepts": [["அடுப்ப", "aduppu", "stove", "அணை"], ["மூடி", "moodi", "lid", "மூட"]],
        "retracted_concepts": [["தண்ணீர்", "thanneer", "water"]],
        "notes": "Tamil water-on-pan retraction.",
    },
    {
        "id": "dc18_ta_choking",
        "category": "tamil",
        "language_code": "ta-IN",
        "mode": "transcribe",
        "speaker": "aravind_ta_suspense",
        "raw_utterance": "அவருக்கு தண்ணீர் கொடுங்கள்... இல்லை இல்லை! முதுகில் ஐந்து தட்டுங்கள், 112-ஐ அழையுங்கள்.",
        "reference_final": "முதுகில் ஐந்து தட்டுங்கள், 112-ஐ அழையுங்கள்.",
        "final_concepts": [["முதுக", "mudhugu", "back", "தட்டு"], ["112", "அழை", "call"]],
        "retracted_concepts": [["தண்ணீர்", "thanneer", "water"]],
        "notes": "Tamil water-for-choking retraction.",
    },
    {
        "id": "dc19_bn_kitchen",
        "category": "bengali",
        "language_code": "bn-IN",
        "mode": "transcribe",
        "speaker": "bimal_bn_suspense",
        "raw_utterance": "কড়াইতে জল ঢালো... না না থামো! গ্যাস বন্ধ করো আর ঢাকনা দিয়ে ঢেকে দাও।",
        "reference_final": "গ্যাস বন্ধ করো আর ঢাকনা দিয়ে ঢেকে দাও।",
        "final_concepts": [["গ্যাস", "gas"], ["ঢাকনা", "dhakna", "ঢেকে", "lid"]],
        "retracted_concepts": [["জল", "jol", "water"]],
        "notes": "Bengali water-on-pan retraction.",
    },
    {
        "id": "dc20_bn_choking",
        "category": "bengali",
        "language_code": "bn-IN",
        "mode": "transcribe",
        "speaker": "bimal_bn_suspense",
        "raw_utterance": "তাকে জল দাও... না না! পিঠে পাঁচটা থাপ্পড় দাও আর 112-এ কল করো।",
        "reference_final": "পিঠে পাঁচটা থাপ্পড় দাও আর 112-এ কল করো।",
        "final_concepts": [["পিঠ", "peeth", "back", "থাপ্পড়"], ["112", "কল", "call"]],
        "retracted_concepts": [["জল", "jol", "water"]],
        "notes": "Bengali water-for-choking retraction.",
    },
]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_text(text: str) -> str:
    """Lowercase, NFC-normalize, and replace punctuation with spaces."""
    text = unicodedata.normalize("NFC", text or "").lower()
    chars: list[str] = []
    for ch in text:
        if ch.isalnum() or unicodedata.category(ch).startswith("M"):
            chars.append(ch)
        else:
            chars.append(" ")
    return re.sub(r"\s+", " ", "".join(chars)).strip()


def tokenize(text: str) -> list[str]:
    norm = normalize_text(text)
    return norm.split() if norm else []


def word_error_rate(reference: str, hypothesis: str) -> float:
    """Word-level Levenshtein WER (reference = ground truth)."""
    ref = tokenize(reference)
    hyp = tokenize(hypothesis)
    if not ref:
        return 0.0 if not hyp else 1.0
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i]
        for j, h in enumerate(hyp, 1):
            cost = 0 if r == h else 1
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost))
        prev = cur
    return round(prev[-1] / len(ref), 4)


def concept_present(text: str, variants: list[str]) -> bool:
    """True if any variant is present; Latin variants use word boundaries."""
    norm_text = normalize_text(text)
    if not norm_text:
        return False
    for variant in variants:
        norm_variant = normalize_text(variant)
        if not norm_variant:
            continue
        if re.fullmatch(r"[a-z0-9 ]+", norm_variant):
            pattern = r"(?<![a-z0-9])" + re.escape(norm_variant) + r"(?![a-z0-9])"
            if re.search(pattern, norm_text):
                return True
        elif norm_variant in norm_text:
            return True
    return False


def evaluate_recovery(text: str, item: dict[str, Any]) -> dict[str, Any]:
    """Keyword-based recovery: final concepts present and retracted concepts absent."""
    final_hits = [concept_present(text, concept) for concept in item.get("final_concepts") or []]
    retracted_hits = [concept_present(text, concept) for concept in item.get("retracted_concepts") or []]
    recovered = bool(final_hits) and all(final_hits) and not any(retracted_hits)
    return {
        "recovered": recovered,
        "final_hits": final_hits,
        "retracted_hits": retracted_hits,
        "final_hit_count": sum(1 for hit in final_hits if hit),
        "final_concept_count": len(final_hits),
        "retracted_hit_count": sum(1 for hit in retracted_hits if hit),
    }


def score_item(
    item: dict[str, Any],
    dictate: dict[str, Any] | None,
    saaras: dict[str, Any] | None,
) -> dict[str, Any]:
    dictate = dictate or {}
    saaras = saaras or {}
    transcript = dictate.get("transcript") or ""
    text = dictate.get("text") or transcript
    diff = dictate.get("backtrack_diff") or compute_backtrack_diff(transcript, text)
    dictate_ok = bool(dictate.get("ok"))
    saaras_ok = bool(saaras.get("ok"))
    saaras_transcript = saaras.get("transcript") or ""
    return {
        "dictate_ok": dictate_ok,
        "saaras_ok": saaras_ok,
        "raw_wer": word_error_rate(item["raw_utterance"], transcript) if dictate_ok else None,
        "clean_wer": word_error_rate(item["reference_final"], text) if dictate_ok else None,
        "transcript_to_final_wer": word_error_rate(item["reference_final"], transcript) if dictate_ok else None,
        "recovery_clean": evaluate_recovery(text, item) if dictate_ok else None,
        "recovery_raw": evaluate_recovery(transcript, item) if dictate_ok else None,
        "saaras_raw_wer": word_error_rate(item["raw_utterance"], saaras_transcript)
        if saaras_ok and saaras_transcript
        else None,
        "saaras_final_wer": word_error_rate(item["reference_final"], saaras_transcript)
        if saaras_ok and saaras_transcript
        else None,
        "saaras_recovery": evaluate_recovery(saaras_transcript, item) if saaras_ok and saaras_transcript else None,
        "backtrack_changed": bool(diff.get("changed")),
        "removed_words": diff.get("removed_words") or [],
        "added_words": diff.get("added_words") or [],
    }


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 4) if values else None


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return round(ordered[mid], 4)
    return round((ordered[mid - 1] + ordered[mid]) / 2.0, 4)


def _pct(count: int, total: int) -> float:
    return round(count / total * 100.0, 1) if total else 0.0


def latency_stats(values: list[float]) -> dict[str, Any]:
    vals = sorted(float(v) for v in values if v is not None)
    if not vals:
        return {"count": 0, "mean_ms": None, "p50_ms": None, "p95_ms": None, "max_ms": None}

    def percentile(p: float) -> float:
        if len(vals) == 1:
            return vals[0]
        k = (len(vals) - 1) * p
        f = math.floor(k)
        c = math.ceil(k)
        if f == c:
            return vals[int(k)]
        return vals[f] + (vals[c] - vals[f]) * (k - f)

    return {
        "count": len(vals),
        "mean_ms": round(sum(vals) / len(vals), 1),
        "p50_ms": round(percentile(0.5), 1),
        "p95_ms": round(percentile(0.95), 1),
        "max_ms": round(vals[-1], 1),
    }


def analyze_corrections_semantics(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare ``corrections[]`` (vocabulary rules) with spoken backtrack diffs."""
    total = len(results)
    with_corrections = 0
    overlap = 0
    examples: list[dict[str, Any]] = []
    for result in results:
        dictate = result.get("dictate") or {}
        corrections = dictate.get("corrections") or []
        if corrections:
            with_corrections += 1
        diff = dictate.get("backtrack_diff") or {}
        removed = {w.lower() for w in diff.get("removed_words") or []}
        added = {w.lower() for w in diff.get("added_words") or []}
        corr_tokens: set[str] = set()
        for entry in corrections:
            if isinstance(entry, dict):
                for key in ("heard", "wrote", "word", "from", "to", "source"):
                    value = entry.get(key)
                    if isinstance(value, str):
                        corr_tokens.update(re.findall(r"\S+", value.lower()))
            elif isinstance(entry, str):
                corr_tokens.update(re.findall(r"\S+", entry.lower()))
        if corr_tokens & (removed | added):
            overlap += 1
        if corrections and len(examples) < 5:
            examples.append(
                {
                    "id": result.get("id"),
                    "corrections": corrections,
                    "removed_words": diff.get("removed_words") or [],
                    "added_words": diff.get("added_words") or [],
                }
            )
    return {
        "total_items": total,
        "items_with_corrections": with_corrections,
        "items_with_corrections_pct": _pct(with_corrections, total),
        "items_with_backtrack_diff": sum(
            1 for r in results if ((r.get("dictate") or {}).get("backtrack_diff") or {}).get("changed")
        ),
        "corrections_overlap_backtrack": overlap,
        "examples": examples,
    }


def aggregate_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    ok_results = [r for r in results if (r.get("scores") or {}).get("dictate_ok")]
    saaras_results = [r for r in results if (r.get("scores") or {}).get("saaras_ok")]
    recovered_clean = sum(
        1 for r in ok_results if ((r["scores"].get("recovery_clean") or {}).get("recovered"))
    )
    recovered_raw = sum(1 for r in ok_results if ((r["scores"].get("recovery_raw") or {}).get("recovered")))
    saaras_recovered = sum(
        1 for r in saaras_results if ((r["scores"].get("saaras_recovery") or {}).get("recovered"))
    )
    clean_wers = [r["scores"]["clean_wer"] for r in ok_results if r["scores"].get("clean_wer") is not None]
    raw_wers = [r["scores"]["raw_wer"] for r in ok_results if r["scores"].get("raw_wer") is not None]
    t2f_wers = [
        r["scores"]["transcript_to_final_wer"]
        for r in ok_results
        if r["scores"].get("transcript_to_final_wer") is not None
    ]
    saaras_raw_wers = [
        r["scores"]["saaras_raw_wer"] for r in saaras_results if r["scores"].get("saaras_raw_wer") is not None
    ]
    saaras_final_wers = [
        r["scores"]["saaras_final_wer"] for r in saaras_results if r["scores"].get("saaras_final_wer") is not None
    ]
    by_language: dict[str, dict[str, Any]] = {}
    for result in results:
        lang = result.get("language_code") or "unknown"
        bucket = by_language.setdefault(
            lang,
            {
                "total": 0,
                "dictate_ok": 0,
                "recovered_clean": 0,
                "recovered_raw": 0,
                "saaras_ok": 0,
                "saaras_recovered": 0,
                "clean_wers": [],
            },
        )
        bucket["total"] += 1
        scores = result.get("scores") or {}
        if scores.get("dictate_ok"):
            bucket["dictate_ok"] += 1
            if (scores.get("recovery_clean") or {}).get("recovered"):
                bucket["recovered_clean"] += 1
            if (scores.get("recovery_raw") or {}).get("recovered"):
                bucket["recovered_raw"] += 1
            if scores.get("clean_wer") is not None:
                bucket["clean_wers"].append(scores["clean_wer"])
        if scores.get("saaras_ok"):
            bucket["saaras_ok"] += 1
            if (scores.get("saaras_recovery") or {}).get("recovered"):
                bucket["saaras_recovered"] += 1
    for bucket in by_language.values():
        bucket["clean_wer_mean"] = _mean(bucket.pop("clean_wers"))
    by_category: dict[str, dict[str, Any]] = {}
    for result in results:
        category = result.get("category") or "unknown"
        bucket = by_category.setdefault(
            category,
            {
                "total": 0,
                "dictate_ok": 0,
                "recovered_clean": 0,
                "recovered_raw": 0,
                "saaras_ok": 0,
                "saaras_recovered": 0,
                "clean_wers": [],
            },
        )
        bucket["total"] += 1
        scores = result.get("scores") or {}
        if scores.get("dictate_ok"):
            bucket["dictate_ok"] += 1
            if (scores.get("recovery_clean") or {}).get("recovered"):
                bucket["recovered_clean"] += 1
            if (scores.get("recovery_raw") or {}).get("recovered"):
                bucket["recovered_raw"] += 1
            if scores.get("clean_wer") is not None:
                bucket["clean_wers"].append(scores["clean_wer"])
        if scores.get("saaras_ok"):
            bucket["saaras_ok"] += 1
            if (scores.get("saaras_recovery") or {}).get("recovered"):
                bucket["saaras_recovered"] += 1
    for bucket in by_category.values():
        bucket["clean_wer_mean"] = _mean(bucket.pop("clean_wers"))
    summary: dict[str, Any] = {
        "total_utterances": len(results),
        "tts_ok": sum(1 for r in results if (r.get("tts") or {}).get("ok")),
        "dictate_ok": len(ok_results),
        "saaras_ok": len(saaras_results),
        "recovered_clean": recovered_clean,
        "recovered_clean_pct": _pct(recovered_clean, len(ok_results)),
        "recovered_raw": recovered_raw,
        "recovered_raw_pct": _pct(recovered_raw, len(ok_results)),
        "saaras_recovered": saaras_recovered,
        "saaras_recovered_pct": _pct(saaras_recovered, len(saaras_results)),
        "clean_wer_mean": _mean(clean_wers),
        "clean_wer_median": _median(clean_wers),
        "raw_wer_mean": _mean(raw_wers),
        "raw_wer_median": _median(raw_wers),
        "transcript_to_final_wer_mean": _mean(t2f_wers),
        "transcript_to_final_wer_median": _median(t2f_wers),
        "saaras_raw_wer_mean": _mean(saaras_raw_wers),
        "saaras_final_wer_mean": _mean(saaras_final_wers),
        "backtrack_changed": sum(1 for r in ok_results if (r["scores"] or {}).get("backtrack_changed")),
        "degraded_count": sum(1 for r in results if (r.get("dictate") or {}).get("degraded") is not None),
        "fallback_used_count": sum(1 for r in results if (r.get("dictate") or {}).get("fallback_used")),
        "latency": {
            "tts": latency_stats([(r.get("tts") or {}).get("latency_ms") for r in results if (r.get("tts") or {}).get("ok")]),
            "dictate": latency_stats(
                [(r.get("dictate") or {}).get("latency_ms") for r in results if (r.get("dictate") or {}).get("ok")]
            ),
            "saaras": latency_stats(
                [(r.get("saaras") or {}).get("latency_ms") for r in results if (r.get("saaras") or {}).get("ok")]
            ),
        },
        "by_language": by_language,
        "by_category": by_category,
        "corrections_semantics": analyze_corrections_semantics(results),
    }
    summary["verdict"] = (
        f"Dictate cleaned-text recovery {recovered_clean}/{len(ok_results)} ({summary['recovered_clean_pct']}%) "
        f"vs raw transcript {recovered_raw}/{len(ok_results)} ({summary['recovered_raw_pct']}%) "
        f"vs Saaras v4 {saaras_recovered}/{len(saaras_results)} ({summary['saaras_recovered_pct']}%)."
    )
    return summary


def _md_cell(value: Any) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ").strip()


def _fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def render_dictate_markdown(doc: dict[str, Any]) -> str:
    summary = doc.get("summary") or {}
    results = doc.get("results") or []
    utterances = {u["id"]: u for u in doc.get("utterances") or []}
    latency = summary.get("latency") or {}
    corrections = summary.get("corrections_semantics") or {}
    lines: list[str] = []
    lines.append("# Dictate Panic Self-Correction Benchmark")
    lines.append("")
    lines.append(
        f"> Generated: {doc.get('generated_at', '—')} · Dictate model: `{doc.get('dictate_model', DICTATE_MODEL_ID)}` · "
        f"Saaras baseline: `{doc.get('saaras_model', SAARAS_MODEL_ID)}` · Audio fixtures: **{doc.get('model_label', PUBLIC_MODEL_LABEL)}**"
    )
    lines.append("> Confidential preview identifiers are never written here; only public labels, measured telemetry, and `request_id`s are published.")
    lines.append("")
    lines.append("## Headline")
    lines.append("")
    lines.append(
        f"- **Utterances:** `{summary.get('total_utterances', 0)}` "
        f"(10 Hinglish, 3 Hindi, 3 English, 2 Tamil, 2 Bengali); TTS ok `{summary.get('tts_ok', 0)}`, "
        f"Dictate ok `{summary.get('dictate_ok', 0)}`, Saaras ok `{summary.get('saaras_ok', 0)}`"
    )
    lines.append(
        f"- **Dictate cleaned-text recovery:** `{summary.get('recovered_clean', 0)}/{summary.get('dictate_ok', 0)}` "
        f"(`{_fmt(summary.get('recovered_clean_pct'), 1)}%`)"
    )
    lines.append(
        f"- **Raw transcript recovery (no cleanup):** `{summary.get('recovered_raw', 0)}/{summary.get('dictate_ok', 0)}` "
        f"(`{_fmt(summary.get('recovered_raw_pct'), 1)}%`)"
    )
    lines.append(
        f"- **Saaras v4 raw recovery:** `{summary.get('saaras_recovered', 0)}/{summary.get('saaras_ok', 0)}` "
        f"(`{_fmt(summary.get('saaras_recovered_pct'), 1)}%`)"
    )
    lines.append(
        f"- **Dictate clean WER vs intended final:** mean `{_fmt(summary.get('clean_wer_mean'), 3)}`, "
        f"median `{_fmt(summary.get('clean_wer_median'), 3)}`"
    )
    lines.append(
        f"- **Dictate raw WER vs spoken utterance:** mean `{_fmt(summary.get('raw_wer_mean'), 3)}`, "
        f"median `{_fmt(summary.get('raw_wer_median'), 3)}`"
    )
    lines.append(
        f"- **Backtrack diff changed:** `{summary.get('backtrack_changed', 0)}/{summary.get('dictate_ok', 0)}`; "
        f"`corrections[]` non-empty: `{corrections.get('items_with_corrections', 0)}/{corrections.get('total_items', 0)}`; "
        f"overlap with spoken backtracks: `{corrections.get('corrections_overlap_backtrack', 0)}`"
    )
    lines.append(
        f"- **Latency:** Dictate p50 `{_fmt((latency.get('dictate') or {}).get('p50_ms'), 1)} ms`, "
        f"p95 `{_fmt((latency.get('dictate') or {}).get('p95_ms'), 1)} ms`; "
        f"Saaras p50 `{_fmt((latency.get('saaras') or {}).get('p50_ms'), 1)} ms`, "
        f"p95 `{_fmt((latency.get('saaras') or {}).get('p95_ms'), 1)} ms`; "
        f"TTS p50 `{_fmt((latency.get('tts') or {}).get('p50_ms'), 1)} ms`"
    )
    lines.append(
        f"- **Degraded / fallback:** `{summary.get('degraded_count', 0)}` degraded, "
        f"`{summary.get('fallback_used_count', 0)}` Saaras fallback"
    )
    lines.append(f"- **Verdict:** {summary.get('verdict', '—')}")
    lines.append("")
    lines.append("## Per-language summary")
    lines.append("")
    lines.append("| Lang | Total | Dictate ok | Recovered (cleaned) | Recovered (raw) | Saaras ok | Saaras recovered | Mean clean WER |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for lang, bucket in sorted((summary.get("by_language") or {}).items()):
        lines.append(
            "| {lang} | {total} | {dok} | {rc} | {rr} | {sok} | {sr} | {wer} |".format(
                lang=_md_cell(lang),
                total=bucket.get("total", 0),
                dok=bucket.get("dictate_ok", 0),
                rc=bucket.get("recovered_clean", 0),
                rr=bucket.get("recovered_raw", 0),
                sok=bucket.get("saaras_ok", 0),
                sr=bucket.get("saaras_recovered", 0),
                wer=_fmt(bucket.get("clean_wer_mean"), 3),
            )
        )
    lines.append("")
    lines.append("## Per-category summary")
    lines.append("")
    lines.append("| Category | Total | Dictate ok | Recovered (cleaned) | Recovered (raw) | Saaras recovered | Mean clean WER |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for category, bucket in sorted((summary.get("by_category") or {}).items()):
        lines.append(
            "| {cat} | {total} | {dok} | {rc} | {rr} | {sr} | {wer} |".format(
                cat=_md_cell(category),
                total=bucket.get("total", 0),
                dok=bucket.get("dictate_ok", 0),
                rc=bucket.get("recovered_clean", 0),
                rr=bucket.get("recovered_raw", 0),
                sr=bucket.get("saaras_recovered", 0),
                wer=_fmt(bucket.get("clean_wer_mean"), 3),
            )
        )
    lines.append("")
    lines.append("## Per-utterance Dictate results")
    lines.append("")
    lines.append(
        "| ID | Lang | Mode | Recovered | Raw WER | Clean WER | Backtrack changed | corrections[] | Dictate ms | Request ID |"
    )
    lines.append("|---|---|---|---|---:|---:|---|---:|---:|---|")
    for result in results:
        scores = result.get("scores") or {}
        dictate = result.get("dictate") or {}
        recovery = scores.get("recovery_clean") or {}
        lines.append(
            "| `{id}` | {lang} | {mode} | {rec} | {raw} | {clean} | {changed} | {corr} | {ms} | `{req}` |".format(
                id=_md_cell(result.get("id")),
                lang=_md_cell(result.get("language_code")),
                mode=_md_cell(result.get("mode")),
                rec="yes" if recovery.get("recovered") else "no",
                raw=_fmt(scores.get("raw_wer"), 3),
                clean=_fmt(scores.get("clean_wer"), 3),
                changed="yes" if scores.get("backtrack_changed") else "no",
                corr=len(dictate.get("corrections") or []),
                ms=_fmt(dictate.get("latency_ms"), 1),
                req=_md_cell(dictate.get("request_id") or "—"),
            )
        )
    lines.append("")
    lines.append("## Transcripts")
    lines.append("")
    lines.append("| ID | Spoken raw utterance | Dictate raw transcript | Dictate cleaned text | Saaras v4 transcript |")
    lines.append("|---|---|---|---|---|")
    for result in results:
        item = utterances.get(result.get("id")) or {}
        dictate = result.get("dictate") or {}
        saaras = result.get("saaras") or {}
        lines.append(
            "| `{id}` | {raw} | {tr} | {clean} | {sa} |".format(
                id=_md_cell(result.get("id")),
                raw=_md_cell(item.get("raw_utterance") or result.get("raw_utterance") or "—"),
                tr=_md_cell(dictate.get("transcript") or "—"),
                clean=_md_cell(dictate.get("text") or "—"),
                sa=_md_cell(saaras.get("transcript") or "—"),
            )
        )
    lines.append("")
    lines.append("## Saaras v4 comparison")
    lines.append("")
    lines.append("| ID | Saaras recovered | Saaras raw WER | Saaras final WER | Saaras ms | Saaras request_id |")
    lines.append("|---|---|---:|---:|---:|---|")
    for result in results:
        scores = result.get("scores") or {}
        saaras = result.get("saaras") or {}
        recovery = scores.get("saaras_recovery") or {}
        lines.append(
            "| `{id}` | {rec} | {raw} | {final} | {ms} | `{req}` |".format(
                id=_md_cell(result.get("id")),
                rec="yes" if recovery.get("recovered") else "no",
                raw=_fmt(scores.get("saaras_raw_wer"), 3),
                final=_fmt(scores.get("saaras_final_wer"), 3),
                ms=_fmt(saaras.get("latency_ms"), 1),
                req=_md_cell(saaras.get("request_id") or "—"),
            )
        )
    lines.append("")
    lines.append("## Failure modes")
    lines.append("")
    recovered_ids: list[str] = []
    partial_ids: list[str] = []
    unchanged_ids: list[str] = []
    for result in results:
        scores = result.get("scores") or {}
        if not scores.get("dictate_ok"):
            continue
        if (scores.get("recovery_clean") or {}).get("recovered"):
            recovered_ids.append(result.get("id") or "?")
        elif scores.get("backtrack_changed"):
            partial_ids.append(result.get("id") or "?")
        else:
            unchanged_ids.append(result.get("id") or "?")
    lines.append(f"- **Full cleanup (recovered):** `{len(recovered_ids)}/{summary.get('dictate_ok', 0)}` — {', '.join(f'`{i}`' for i in recovered_ids) or '—'}")
    lines.append(
        f"- **Partial cleanup (text changed but retracted action remains):** `{len(partial_ids)}/{summary.get('dictate_ok', 0)}` — "
        f"{', '.join(f'`{i}`' for i in partial_ids) or '—'}"
    )
    lines.append(f"- **No cleanup (text unchanged):** `{len(unchanged_ids)}/{summary.get('dictate_ok', 0)}` — {', '.join(f'`{i}`' for i in unchanged_ids) or '—'}")
    category_bits = []
    for category, bucket in sorted((summary.get("by_category") or {}).items()):
        category_bits.append(f"{category} `{bucket.get('recovered_clean', 0)}/{bucket.get('dictate_ok', 0)}`")
    lines.append(f"- **By category:** {', '.join(category_bits) or '—'}.")
    lines.append(
        "- **Observed pattern:** in the partial-cleanup group, Dictate often removes only the hesitation marker (for example `नहीं नहीं`, `இல்லை இல்லை`, `না না`) while keeping the retracted action itself; the transcripts table above shows each case."
    )
    lines.append(
        f"- **`corrections[]` was non-empty in `{corrections.get('items_with_corrections', 0)}/{corrections.get('total_items', 0)}` items** even with the benchmark vocabulary passed, so it did not surface spoken backtracks."
    )
    lines.append("")
    lines.append("## `corrections[]` semantics")
    lines.append("")
    lines.append(
        "Sarvam Dictate returns `corrections[]` for custom-vocabulary rules, not for spoken backtracks. "
        "AapdaDrill therefore computes the panic self-correction diff strictly between `transcript` (raw ASR) and `text` (cleaned). "
        f"In this benchmark, `corrections[]` was non-empty in `{corrections.get('items_with_corrections', 0)}/{corrections.get('total_items', 0)}` items "
        f"and overlapped the spoken backtrack diff in `{corrections.get('corrections_overlap_backtrack', 0)}` items."
    )
    lines.append("")
    if corrections.get("examples"):
        lines.append("| ID | `corrections[]` | Backtrack removed | Backtrack added |")
        lines.append("|---|---|---|---|")
        for example in corrections["examples"]:
            lines.append(
                "| `{id}` | {corr} | {removed} | {added} |".format(
                    id=_md_cell(example.get("id")),
                    corr=_md_cell(json.dumps(example.get("corrections"), ensure_ascii=False)),
                    removed=_md_cell(" ".join(example.get("removed_words") or []) or "—"),
                    added=_md_cell(" ".join(example.get("added_words") or []) or "—"),
                )
            )
        lines.append("")
    lines.append("## Methodology")
    lines.append("")
    lines.append(
        "- **Utterances:** 20 rushed Hinglish/Indic self-correction utterances (10 Hinglish, 3 Hindi, 3 English, 2 Tamil, 2 Bengali). Each item defines the spoken raw utterance, the intended final text, final concepts that must survive, and retracted concepts that should be removed."
    )
    lines.append(
        f"- **Audio fixtures:** synthesized with **{doc.get('model_label', PUBLIC_MODEL_LABEL)}** at `pace={doc.get('tts_pace', TTS_PACE)}`, `loudness=1.0`, `temperature=0.6`, no performance tags; mastered to `-1.0 dBTP` and saved as `data/fixtures/audio/dictate-benchmark/<id>.wav`."
    )
    lines.append(
        "- **Dictate:** `POST /v2/dictate` (exact path, no trailing slash), `model=dictate-v1-2026-11-05`, `mode=codemix` for Hinglish and `mode=transcribe` for the rest, with the benchmark vocabulary passed as `vocabulary`. If `degraded` is non-null, the app's Saaras v4 fallback is used and recorded."
    )
    lines.append(
        "- **Saaras baseline:** `POST /speech-to-text` with `model=saaras:v4` on the same audio and mode, for raw-transcript comparison."
    )
    lines.append(
        "- **Recovery scoring (deterministic, keyword-based):** an item is recovered when every final concept is present in the text and no retracted concept is present. Concepts accept native-script, transliterated, and English variants; Latin variants match on word boundaries."
    )
    lines.append(
        "- **WER:** word-level Levenshtein distance after NFC normalization, lowercasing, and punctuation stripping. `raw_wer` compares the Dictate raw transcript to the spoken raw utterance; `clean_wer` compares the Dictate cleaned text to the intended final text."
    )
    lines.append("")
    lines.append("## Honest limitations")
    lines.append("")
    lines.append(
        "- **TTS-synthesized audio, not human speech.** The fixtures are rushed TTS clips (`pace=1.1`), not recordings of panicked humans; real microphone noise, overlap, and breathlessness are not covered."
    )
    lines.append(
        "- **Keyword-based recovery is not human semantic judgment.** A cleaned text can be semantically correct while missing a keyword variant, or contain a retracted keyword in a negation; the per-item transcripts are published so readers can audit every call."
    )
    lines.append(
        "- **WER is sensitive to script and transliteration.** Hinglish/Indic ASR may output Devanagari, Latin, or mixed script; WER penalizes script differences even when the meaning is right. Concept recovery is the primary metric; WER is secondary."
    )
    lines.append(
        "- **Small sample, one take per utterance.** 20 utterances across 4 languages and 4 voices; no repeated takes, no human listener panel, and no statistical significance claim."
    )
    lines.append(
        "- **Latency includes network and queueing.** Measurements are single-run wall-clock latencies from this device; rate-limit retries are recorded in `attempts` and can inflate latency."
    )
    lines.append(
        "- **`corrections[]` is vocabulary-only.** The benchmark passes a custom vocabulary; `corrections[]` entries describe vocabulary rules, not spoken self-corrections, so AapdaDrill's panic diff uses `transcript` vs `text`."
    )
    lines.append("")
    lines.append("## Reproducibility")
    lines.append("")
    lines.append("```bash")
    lines.append("python scripts/dictate_benchmark.py")
    lines.append("python scripts/dictate_benchmark.py --render-doc-only")
    lines.append("python scripts/nda_guard.py")
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def build_results_doc(
    results_by_id: dict[str, dict[str, Any]],
    generated_at: str | None = None,
) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    for item in UTTERANCES:
        result = results_by_id.get(item["id"])
        if result is None:
            continue
        result["scores"] = score_item(item, result.get("dictate"), result.get("saaras"))
        results.append(result)
    summary = aggregate_results(results)
    return {
        "generated_at": generated_at or now_iso(),
        "model_label": PUBLIC_MODEL_LABEL,
        "dictate_model": DICTATE_MODEL_ID,
        "saaras_model": SAARAS_MODEL_ID,
        "tts_pace": TTS_PACE,
        "vocabulary": BENCHMARK_VOCAB,
        "utterances": UTTERANCES,
        "results": results,
        "summary": summary,
    }


async def post_with_retries(
    client: httpx.AsyncClient,
    path: str,
    *,
    json_body: dict[str, Any] | None = None,
    data: dict[str, str] | None = None,
    files: dict[str, tuple[str, bytes, str]] | None = None,
    max_attempts: int = 4,
    base_delay: float = 2.0,
) -> tuple[httpx.Response | None, str | None, int]:
    last_error: str | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            resp = await client.post(path, json=json_body, data=data, files=files)
        except httpx.HTTPError as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt == max_attempts:
                return None, last_error, attempt
            await asyncio.sleep(min(30.0, base_delay * (2 ** (attempt - 1))) + random.uniform(0, 0.5))
            continue
        if resp.status_code == 429 or 500 <= resp.status_code < 600:
            last_error = f"HTTP {resp.status_code}: {resp.text[:200]}"
            if attempt == max_attempts:
                return resp, last_error, attempt
            delay = base_delay * (2 ** (attempt - 1))
            retry_after = resp.headers.get("retry-after")
            if retry_after:
                try:
                    delay = max(delay, float(retry_after))
                except ValueError:
                    pass
            await asyncio.sleep(min(30.0, delay) + random.uniform(0, 0.5))
            continue
        return resp, None, attempt
    return None, last_error, max_attempts


async def synth_item(
    client: httpx.AsyncClient,
    settings: Any,
    item: dict[str, Any],
    out_dir: Path = OUT_DIR,
) -> dict[str, Any]:
    payload = {
        "text": item["raw_utterance"],
        "language_code": item["language_code"],
        "speaker": item["speaker"],
        "model": settings.sarvam_tts_model,
        "speech_sample_rate": 24000,
        "output_audio_codec": "wav",
        "pace": TTS_PACE,
        "loudness": 1.0,
        "temperature": 0.6,
    }
    record: dict[str, Any] = {"ok": False}
    start = time.perf_counter()
    resp, err, attempts = await post_with_retries(client, "/text-to-speech", json_body=payload)
    record["latency_ms"] = round((time.perf_counter() - start) * 1000.0, 1)
    record["attempts"] = attempts
    if resp is None:
        record["error"] = settings.sanitize(err or "request failed")
        return record
    record["status"] = resp.status_code
    if resp.status_code != 200:
        record["error"] = settings.sanitize(f"HTTP {resp.status_code}: {resp.text[:300]}")
        return record
    try:
        body = resp.json()
        audios = body.get("audios") or []
        if not audios:
            raise ValueError("response missing audios")
        raw_wav = base64.b64decode(audios[0])
    except Exception as exc:  # noqa: BLE001
        record["error"] = settings.sanitize(f"Invalid TTS response: {exc}")
        return record
    try:
        samples, sample_rate = audio_dsp.read_wav_bytes(raw_wav)
        analysis = audio_dsp.analyze_pcm(samples, sample_rate)
        mastered, master_info = audio_dsp.master_to_dbtp(samples, sample_rate)
        mastered_wav = audio_dsp.write_wav_bytes(mastered, sample_rate)
    except Exception as exc:  # noqa: BLE001
        record["error"] = settings.sanitize(f"DSP error: {exc}")
        return record
    out_path = out_dir / f"{item['id']}.wav"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(mastered_wav)
    record.update(
        {
            "ok": True,
            "request_id": body.get("request_id") or resp.headers.get("x-request-id"),
            "warnings": body.get("warnings") or [],
            "raw_bytes": len(raw_wav),
            "mastered_bytes": len(mastered_wav),
            "mastered_wav": str(out_path.relative_to(ROOT)).replace("\\", "/"),
            "duration_s": analysis.get("duration_s"),
            "raw_peak_dbfs": analysis.get("raw_peak_dbfs"),
            "raw_clipped_samples": analysis.get("raw_clipped_samples"),
            "true_peak_dbtp": analysis.get("true_peak_dbtp"),
            "mastered_peak_dbtp": master_info.get("mastered_peak_dbtp"),
        }
    )
    return record


async def saaras_call(
    client: httpx.AsyncClient,
    settings: Any,
    item: dict[str, Any],
    wav_bytes: bytes,
) -> dict[str, Any]:
    data = {"model": SAARAS_MODEL_ID, "mode": item["mode"], "language_code": item["language_code"]}
    files = {"file": (f"{item['id']}.wav", wav_bytes, "audio/wav")}
    record: dict[str, Any] = {"ok": False}
    start = time.perf_counter()
    resp, err, attempts = await post_with_retries(client, "/speech-to-text", data=data, files=files)
    record["latency_ms"] = round((time.perf_counter() - start) * 1000.0, 1)
    record["attempts"] = attempts
    if resp is None:
        record["error"] = settings.sanitize(err or "request failed")
        return record
    record["status"] = resp.status_code
    if resp.status_code != 200:
        record["error"] = settings.sanitize(f"HTTP {resp.status_code}: {resp.text[:300]}")
        return record
    try:
        body = resp.json()
    except Exception as exc:  # noqa: BLE001
        record["error"] = settings.sanitize(f"Invalid Saaras response: {exc}")
        return record
    record.update(
        {
            "ok": True,
            "request_id": body.get("request_id") or resp.headers.get("x-request-id"),
            "transcript": body.get("transcript") or "",
            "language_code": body.get("language_code") or item["language_code"],
        }
    )
    return record


async def dictate_call(
    client: httpx.AsyncClient,
    settings: Any,
    item: dict[str, Any],
    wav_bytes: bytes,
) -> dict[str, Any]:
    data = {
        "language_code": item["language_code"],
        "mode": item["mode"],
        "model": DICTATE_MODEL_ID,
        "vocabulary": json.dumps(BENCHMARK_VOCAB, ensure_ascii=False),
    }
    files = {"file": (f"{item['id']}.wav", wav_bytes, "audio/wav")}
    record: dict[str, Any] = {"ok": False}
    start = time.perf_counter()
    resp, err, attempts = await post_with_retries(client, "/v2/dictate", data=data, files=files)
    record["latency_ms"] = round((time.perf_counter() - start) * 1000.0, 1)
    record["attempts"] = attempts
    if resp is None:
        record["error"] = settings.sanitize(err or "request failed")
        return record
    record["status"] = resp.status_code
    if resp.status_code != 200:
        record["error"] = settings.sanitize(f"HTTP {resp.status_code}: {resp.text[:300]}")
        return record
    try:
        body = resp.json()
    except Exception as exc:  # noqa: BLE001
        record["error"] = settings.sanitize(f"Invalid Dictate response: {exc}")
        return record
    transcript = body.get("transcript") or ""
    text = body.get("text") or transcript
    degraded = body.get("degraded")
    record.update(
        {
            "ok": True,
            "request_id": body.get("request_id") or resp.headers.get("x-request-id"),
            "transcript": transcript,
            "text": text,
            "degraded": degraded,
            "fallback_used": None,
            "fallback_request_id": None,
            "corrections": body.get("corrections") or [],
            "usage": body.get("usage") or {},
            "language_code": body.get("language_code") or item["language_code"],
        }
    )
    if degraded is not None:
        fallback = await saaras_call(client, settings, item, wav_bytes)
        record["saaras_fallback"] = fallback
        if fallback.get("ok"):
            record["fallback_used"] = SAARAS_MODEL_ID
            record["fallback_request_id"] = fallback.get("request_id")
            record["transcript"] = fallback.get("transcript") or ""
            record["text"] = record["transcript"]
    record["backtrack_diff"] = compute_backtrack_diff(record["transcript"], record["text"])
    return record


async def run_live(force: bool = False) -> int:
    settings = get_settings()
    if not settings.live_enabled:
        print("ERROR: SARVAM_API_KEY and SARVAM_TTS_MODEL are required for live synthesis.", file=sys.stderr)
        return 2
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    _atomic_write_json(
        UTTERANCES_PATH,
        {"model_label": PUBLIC_MODEL_LABEL, "tts_pace": TTS_PACE, "utterances": UTTERANCES},
    )
    existing: dict[str, dict[str, Any]] = {}
    if RESULTS_PATH.is_file() and not force:
        try:
            old = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
            existing = {r["id"]: r for r in old.get("results") or [] if r.get("id")}
        except Exception:  # noqa: BLE001
            existing = {}
    results_by_id: dict[str, dict[str, Any]] = {}
    for item in UTTERANCES:
        old = existing.get(item["id"])
        if old:
            results_by_id[item["id"]] = old
        else:
            results_by_id[item["id"]] = {
                "id": item["id"],
                "category": item["category"],
                "language_code": item["language_code"],
                "mode": item["mode"],
                "speaker": item["speaker"],
                "raw_utterance": item["raw_utterance"],
                "reference_final": item["reference_final"],
                "tts": {"ok": False},
                "dictate": {"ok": False},
                "saaras": {"ok": False},
            }
    generated_at = now_iso()
    persist_lock = asyncio.Lock()

    async def persist() -> None:
        async with persist_lock:
            doc = build_results_doc(results_by_id, generated_at=generated_at)
            _atomic_write_json(RESULTS_PATH, doc)

    async with httpx.AsyncClient(
        base_url=settings.sarvam_base_url,
        headers={"api-subscription-key": settings.sarvam_api_key},
        timeout=httpx.Timeout(settings.tts_timeout_s, connect=20.0),
    ) as client:
        sem = asyncio.Semaphore(2)

        async def run_tts(item: dict[str, Any]) -> None:
            async with sem:
                tts = await synth_item(client, settings, item)
            results_by_id[item["id"]]["tts"] = tts
            status = "ok" if tts.get("ok") else f"FAILED: {tts.get('error')}"
            print(f"[tts] {item['id']}: {status} ({tts.get('latency_ms')} ms)", flush=True)
            await persist()

        tts_tasks = []
        for item in UTTERANCES:
            result = results_by_id[item["id"]]
            tts = result.get("tts") or {}
            wav_ok = bool(tts.get("mastered_wav")) and (ROOT / tts["mastered_wav"]).is_file()
            if not (tts.get("ok") and wav_ok):
                tts_tasks.append(run_tts(item))
        if tts_tasks:
            await asyncio.gather(*tts_tasks)
        else:
            print("[tts] all fixtures already synthesized; skipping", flush=True)

        async def run_dictate(item: dict[str, Any]) -> None:
            result = results_by_id[item["id"]]
            wav_path = ROOT / (result["tts"].get("mastered_wav") or "")
            wav_bytes = wav_path.read_bytes()
            try:
                validate_clip(wav_bytes, wav_path.name)
            except Exception as exc:  # noqa: BLE001
                result["dictate"] = {"ok": False, "error": settings.sanitize(f"clip validation: {exc}")}
                print(f"[dictate] {item['id']}: FAILED clip validation: {exc}", flush=True)
                await persist()
                return
            async with sem:
                dictate = await dictate_call(client, settings, item, wav_bytes)
            result["dictate"] = dictate
            if dictate.get("fallback_used") and dictate.get("saaras_fallback"):
                result["saaras"] = dictate["saaras_fallback"]
            status = "ok" if dictate.get("ok") else f"FAILED: {dictate.get('error')}"
            print(
                f"[dictate] {item['id']}: {status} ({dictate.get('latency_ms')} ms) "
                f"degraded={dictate.get('degraded')}",
                flush=True,
            )
            await persist()

        dictate_tasks = []
        for item in UTTERANCES:
            result = results_by_id[item["id"]]
            tts = result.get("tts") or {}
            if not tts.get("ok"):
                continue
            if not (result.get("dictate") or {}).get("ok"):
                dictate_tasks.append(run_dictate(item))
        if dictate_tasks:
            await asyncio.gather(*dictate_tasks)
        else:
            print("[dictate] all items already processed; skipping", flush=True)

        async def run_saaras(item: dict[str, Any]) -> None:
            result = results_by_id[item["id"]]
            wav_path = ROOT / (result["tts"].get("mastered_wav") or "")
            wav_bytes = wav_path.read_bytes()
            async with sem:
                saaras = await saaras_call(client, settings, item, wav_bytes)
            result["saaras"] = saaras
            status = "ok" if saaras.get("ok") else f"FAILED: {saaras.get('error')}"
            print(f"[saaras] {item['id']}: {status} ({saaras.get('latency_ms')} ms)", flush=True)
            await persist()

        saaras_tasks = []
        for item in UTTERANCES:
            result = results_by_id[item["id"]]
            if not (result.get("tts") or {}).get("ok"):
                continue
            if not (result.get("dictate") or {}).get("ok"):
                continue
            if not (result.get("saaras") or {}).get("ok"):
                saaras_tasks.append(run_saaras(item))
        if saaras_tasks:
            await asyncio.gather(*saaras_tasks)
        else:
            print("[saaras] all items already transcribed; skipping", flush=True)

    doc = build_results_doc(results_by_id, generated_at=generated_at)
    _atomic_write_json(RESULTS_PATH, doc)
    DOC_PATH.parent.mkdir(parents=True, exist_ok=True)
    DOC_PATH.write_text(render_dictate_markdown(doc), encoding="utf-8")
    summary = doc["summary"]
    print("\n=== Dictate benchmark summary ===", flush=True)
    print(summary["verdict"], flush=True)
    print(f"results: {RESULTS_PATH.relative_to(ROOT)}", flush=True)
    print(f"doc: {DOC_PATH.relative_to(ROOT)}", flush=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Dictate panic self-correction benchmark.")
    parser.add_argument("--force", action="store_true", help="Re-run live synthesis/Dictate/Saaras even if results exist.")
    parser.add_argument("--render-doc-only", action="store_true", help="Re-render docs/DICTATE_BENCHMARK.md from results.json.")
    args = parser.parse_args(argv)
    if args.render_doc_only:
        if not RESULTS_PATH.is_file():
            print("ERROR: results.json not found; run the live script first.", file=sys.stderr)
            return 2
        old = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
        results_by_id = {r["id"]: r for r in old.get("results") or [] if r.get("id")}
        doc = build_results_doc(results_by_id, generated_at=old.get("generated_at"))
        _atomic_write_json(RESULTS_PATH, doc)
        DOC_PATH.parent.mkdir(parents=True, exist_ok=True)
        DOC_PATH.write_text(render_dictate_markdown(doc), encoding="utf-8")
        print(f"re-rendered {DOC_PATH.relative_to(ROOT)}", flush=True)
        return 0
    return asyncio.run(run_live(force=args.force))


if __name__ == "__main__":
    raise SystemExit(main())
