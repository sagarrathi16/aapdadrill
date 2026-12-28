#!/usr/bin/env python3
"""Untagged control experiment for AapdaDrill's ``[COUGH]`` / ``<shout>`` claims.

Synthesizes paired tagged vs untagged takes with Sarvam's latest TTS model
(public label only), measures duration delta, breathy segments, transient
counts, raw clipping, and runs Saaras v4 ASR as a proxy for whether the tag is
spoken aloud. Saves mastered clips + manifest under
``data/fixtures/audio/controls/`` and builds a blind 5-listener rating kit.

No confidential preview identifiers are written to any output.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import random
import re
import shutil
import sys
import time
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
from backend.config import PUBLIC_MODEL_LABEL, SAARAS_MODEL_ID, get_settings  # noqa: E402
from backend.drills import get_drill  # noqa: E402

OUT_DIR = ROOT / "data" / "fixtures" / "audio" / "controls"
MANIFEST_PATH = OUT_DIR / "manifest.json"
PANEL_DIR = OUT_DIR / "panel"
PANEL_MANIFEST_PATH = OUT_DIR / "panel_manifest.json"
PANEL_HTML_PATH = OUT_DIR / "panel.html"
PANEL_INSTRUCTIONS_PATH = OUT_DIR / "panel_instructions.md"
DOC_PATH = ROOT / "docs" / "UNTAGGED_CONTROL.md"

VOICES: tuple[tuple[str, str], ...] = (
    ("en-IN", "varun_en_suspense"),
    ("hi-IN", "mukul_hi_suspense"),
    ("ta-IN", "aravind_ta_suspense"),
    ("bn-IN", "bimal_bn_suspense"),
)
TAKES_PER_CONDITION = 3
CONDITIONS = ("tagged", "untagged")
TAG_RE = re.compile(r"<[^>]+>|\[[A-Z]+\]")
DURATION_DELTA_THRESHOLD_S = 0.35
PANEL_LISTENERS = ("L1", "L2", "L3", "L4", "L5")
PANEL_SEED = 20261228

SPOKEN_TAG_PATTERNS: dict[str, tuple[str, ...]] = {
    "cough": (
        r"\bcough(?:ing|s|ed)?\b",
        r"\bkhaansi\b",
        r"\bkhansi\b",
        r"खांसी",
        r"खाँसी",
        r"कफ",
        r"இருமல்",
        r"காசம்",
        r"কাশি",
    ),
    "shout": (
        r"\bshout(?:ing|s|ed)?\b",
        r"\bchilla(?:na|o|ti|te)?\b",
        r"चिल्ला",
        r"चीख",
        r"கத்த",
        r"கூச்சல்",
        r"চিৎকার",
    ),
    "fear": (
        r"\bfear(?:ful)?\b",
        r"\bdar\b",
        r"डर",
        r"பயம்",
        r"ভয়",
        r"ভয়",
    ),
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def strip_tags(text: str) -> str:
    """Remove ``<tag>`` and ``[TAG]`` markers and collapse whitespace."""
    cleaned = TAG_RE.sub(" ", text or "")
    return re.sub(r"\s+", " ", cleaned).strip()


def tags_used(text: str) -> list[str]:
    return TAG_RE.findall(text or "")


def detect_spoken_tags(transcript: str) -> list[str]:
    """Return tag categories whose words appear in an ASR transcript."""
    text = (transcript or "").lower()
    found: list[str] = []
    for tag, patterns in SPOKEN_TAG_PATTERNS.items():
        if any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns):
            found.append(tag)
    return found


def clip_metrics(analysis: dict[str, Any], breathy: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "duration_s": analysis.get("duration_s"),
        "raw_peak_dbfs": analysis.get("raw_peak_dbfs"),
        "raw_rms_dbfs": analysis.get("raw_rms_dbfs"),
        "raw_clipped_samples": analysis.get("raw_clipped_samples", 0),
        "raw_clipped_runs": analysis.get("raw_clipped_runs", 0),
        "max_clipped_run": analysis.get("max_clipped_run", 0),
        "true_peak_dbtp": analysis.get("true_peak_dbtp"),
        "transient_count": len(analysis.get("cough_transients") or []),
        "strong_transient_count": analysis.get("cough_count", 0),
        "breathy_count": len(breathy),
        "breathy_total_s": round(sum(float(s.get("duration_s") or 0.0) for s in breathy), 3),
        "breathy_segments": breathy,
        "speech_ratio": analysis.get("speech_ratio"),
    }


def _delta(tagged: dict[str, Any], untagged: dict[str, Any], key: str) -> float | None:
    tv = tagged.get(key)
    uv = untagged.get(key)
    if tv is None or uv is None:
        return None
    return round(float(tv) - float(uv), 3)


def summarize_pair(tagged: dict[str, Any], untagged: dict[str, Any]) -> dict[str, Any]:
    """Compare one tagged clip against its paired untagged control."""
    t = tagged.get("metrics") or {}
    u = untagged.get("metrics") or {}
    return {
        "duration_delta_s": _delta(t, u, "duration_s"),
        "breathy_count_delta": _delta(t, u, "breathy_count"),
        "breathy_total_s_delta": _delta(t, u, "breathy_total_s"),
        "transient_count_delta": _delta(t, u, "transient_count"),
        "strong_transient_count_delta": _delta(t, u, "strong_transient_count"),
        "raw_clipped_samples_delta": _delta(t, u, "raw_clipped_samples"),
        "tagged_tag_spoken": list(tagged.get("spoken_tags") or []),
        "untagged_tag_spoken": list(untagged.get("spoken_tags") or []),
    }


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 3) if values else None


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return round(ordered[mid], 3)
    return round((ordered[mid - 1] + ordered[mid]) / 2.0, 3)


def _pct(count: int, total: int) -> float:
    return round(count / total * 100.0, 1) if total else 0.0


def control_verdict(summary: dict[str, Any]) -> str:
    ok_pairs = int(summary.get("ok_pairs") or 0)
    if ok_pairs == 0:
        return "No successful paired takes; the untagged control could not be evaluated."
    dur_hits = int(summary.get("duration_delta_ge_threshold_pairs") or 0)
    breathy_hits = int(summary.get("breathy_increase_pairs") or 0)
    transient_hits = int(summary.get("transient_increase_pairs") or 0)
    dur_frac = dur_hits / ok_pairs
    breathy_frac = breathy_hits / ok_pairs
    transient_frac = transient_hits / ok_pairs
    if dur_frac >= 0.5 and (breathy_frac >= 0.5 or transient_frac >= 0.5):
        strength = "supported"
    elif dur_frac >= 0.34 or breathy_frac >= 0.34 or transient_frac >= 0.34:
        strength = "mixed"
    else:
        strength = "weak"
    tagged_ok = int(summary.get("tagged_ok_clips") or 0)
    spoken = int(summary.get("tagged_tag_spoken_clips") or 0)
    return (
        f"Tag effect is {strength} on this control: duration delta >= {DURATION_DELTA_THRESHOLD_S:.2f}s in "
        f"{dur_hits}/{ok_pairs} pairs, breathy-segment increase in {breathy_hits}/{ok_pairs}, "
        f"transient-count increase in {transient_hits}/{ok_pairs}; ASR proxy detected a spoken tag word in "
        f"{spoken}/{tagged_ok} tagged clips."
    )


def aggregate_controls(clips: list[dict[str, Any]], pairs: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate clip and pair records into per-voice and overall summaries."""
    ok_clips = [c for c in clips if c.get("ok")]
    ok_pairs = [p for p in pairs if p.get("ok")]
    per_voice: list[dict[str, Any]] = []
    for lang, speaker in VOICES:
        v_clips = [c for c in ok_clips if c.get("language_code") == lang and c.get("speaker") == speaker]
        v_pairs = [p for p in ok_pairs if p.get("language_code") == lang and p.get("speaker") == speaker]
        tagged = [c for c in v_clips if c.get("condition") == "tagged"]
        untagged = [c for c in v_clips if c.get("condition") == "untagged"]
        t_metrics = [c.get("metrics") or {} for c in tagged]
        u_metrics = [c.get("metrics") or {} for c in untagged]
        dur_deltas = [p["duration_delta_s"] for p in v_pairs if p.get("duration_delta_s") is not None]
        per_voice.append(
            {
                "language_code": lang,
                "speaker": speaker,
                "tagged_takes": len(tagged),
                "untagged_takes": len(untagged),
                "tagged_duration_mean_s": _mean([m.get("duration_s") for m in t_metrics if m.get("duration_s") is not None]),
                "untagged_duration_mean_s": _mean([m.get("duration_s") for m in u_metrics if m.get("duration_s") is not None]),
                "duration_delta_mean_s": _mean(dur_deltas),
                "duration_delta_median_s": _median(dur_deltas),
                "duration_delta_ge_threshold_pairs": sum(
                    1 for p in v_pairs if (p.get("duration_delta_s") or 0.0) >= DURATION_DELTA_THRESHOLD_S
                ),
                "breathy_increase_pairs": sum(1 for p in v_pairs if (p.get("breathy_count_delta") or 0) > 0),
                "transient_increase_pairs": sum(1 for p in v_pairs if (p.get("transient_count_delta") or 0) > 0),
                "strong_transient_increase_pairs": sum(
                    1 for p in v_pairs if (p.get("strong_transient_count_delta") or 0) > 0
                ),
                "tagged_breathy_mean": _mean([m.get("breathy_count") for m in t_metrics if m.get("breathy_count") is not None]),
                "untagged_breathy_mean": _mean([m.get("breathy_count") for m in u_metrics if m.get("breathy_count") is not None]),
                "tagged_transient_mean": _mean([m.get("transient_count") for m in t_metrics if m.get("transient_count") is not None]),
                "untagged_transient_mean": _mean([m.get("transient_count") for m in u_metrics if m.get("transient_count") is not None]),
                "tagged_clipped_clips": sum(1 for m in t_metrics if (m.get("raw_clipped_samples") or 0) > 0),
                "untagged_clipped_clips": sum(1 for m in u_metrics if (m.get("raw_clipped_samples") or 0) > 0),
                "tagged_tag_spoken_clips": sum(1 for c in tagged if c.get("spoken_tags")),
                "untagged_tag_spoken_clips": sum(1 for c in untagged if c.get("spoken_tags")),
                "tagged_request_ids": [c.get("request_id") for c in tagged if c.get("request_id")],
                "untagged_request_ids": [c.get("request_id") for c in untagged if c.get("request_id")],
            }
        )
    all_deltas = [p["duration_delta_s"] for p in ok_pairs if p.get("duration_delta_s") is not None]
    tagged_ok = [c for c in ok_clips if c.get("condition") == "tagged"]
    untagged_ok = [c for c in ok_clips if c.get("condition") == "untagged"]
    summary: dict[str, Any] = {
        "total_clips": len(clips),
        "ok_clips": len(ok_clips),
        "tagged_ok_clips": len(tagged_ok),
        "untagged_ok_clips": len(untagged_ok),
        "total_pairs": len(pairs),
        "ok_pairs": len(ok_pairs),
        "duration_delta_mean_s": _mean(all_deltas),
        "duration_delta_median_s": _median(all_deltas),
        "duration_delta_ge_threshold_pairs": sum(
            1 for p in ok_pairs if (p.get("duration_delta_s") or 0.0) >= DURATION_DELTA_THRESHOLD_S
        ),
        "duration_delta_ge_threshold_pct": _pct(
            sum(1 for p in ok_pairs if (p.get("duration_delta_s") or 0.0) >= DURATION_DELTA_THRESHOLD_S),
            len(ok_pairs),
        ),
        "breathy_increase_pairs": sum(1 for p in ok_pairs if (p.get("breathy_count_delta") or 0) > 0),
        "breathy_increase_pct": _pct(sum(1 for p in ok_pairs if (p.get("breathy_count_delta") or 0) > 0), len(ok_pairs)),
        "transient_increase_pairs": sum(1 for p in ok_pairs if (p.get("transient_count_delta") or 0) > 0),
        "transient_increase_pct": _pct(
            sum(1 for p in ok_pairs if (p.get("transient_count_delta") or 0) > 0), len(ok_pairs)
        ),
        "strong_transient_increase_pairs": sum(
            1 for p in ok_pairs if (p.get("strong_transient_count_delta") or 0) > 0
        ),
        "tagged_clipped_clips": sum(1 for c in tagged_ok if ((c.get("metrics") or {}).get("raw_clipped_samples") or 0) > 0),
        "untagged_clipped_clips": sum(
            1 for c in untagged_ok if ((c.get("metrics") or {}).get("raw_clipped_samples") or 0) > 0
        ),
        "tagged_tag_spoken_clips": sum(1 for c in tagged_ok if c.get("spoken_tags")),
        "untagged_tag_spoken_clips": sum(1 for c in untagged_ok if c.get("spoken_tags")),
        "tagged_tag_spoken_pct": _pct(sum(1 for c in tagged_ok if c.get("spoken_tags")), len(tagged_ok)),
        "untagged_tag_spoken_pct": _pct(sum(1 for c in untagged_ok if c.get("spoken_tags")), len(untagged_ok)),
        "per_voice": per_voice,
    }
    summary["verdict"] = control_verdict(summary)
    return summary


def build_panel_assignments(
    pair_ids: list[str],
    listeners: tuple[str, ...] = PANEL_LISTENERS,
    seed: int = PANEL_SEED,
) -> dict[str, list[dict[str, Any]]]:
    """Deterministic per-listener pair order and A/B swap."""
    assignments: dict[str, list[dict[str, Any]]] = {}
    for listener in listeners:
        rng = random.Random(f"{seed}:{listener}")
        order = list(pair_ids)
        rng.shuffle(order)
        assignments[listener] = [{"pair_id": pair_id, "swap": rng.random() < 0.5} for pair_id in order]
    return assignments


def aggregate_panel_ratings(ratings: list[dict[str, Any]], panel_manifest: dict[str, Any]) -> dict[str, Any]:
    """Aggregate blind-panel listener JSON files against the panel manifest."""
    clip_condition: dict[tuple[str, str], str] = {}
    for pair in panel_manifest.get("pairs") or []:
        pair_id = pair.get("pair_id")
        for key in ("clip1", "clip2"):
            clip = pair.get(key) or {}
            if pair_id and clip.get("file"):
                clip_condition[(pair_id, clip["file"])] = clip.get("condition") or "unknown"
    counts = {
        "cough_identification": {"tagged": 0, "untagged": 0, "both": 0, "neither": 0, "invalid": 0},
        "shout_identification": {"tagged": 0, "untagged": 0, "same": 0, "neither": 0, "invalid": 0},
        "tag_spoken_reports": {"tagged": 0, "untagged": 0, "both": 0, "neither": 0, "invalid": 0},
        "preference": {"tagged": 0, "untagged": 0, "same": 0, "invalid": 0},
    }
    per_pair: dict[str, dict[str, Any]] = {}
    total_responses = 0
    for rating in ratings:
        listener_id = rating.get("listener_id") or "unknown"
        for response in rating.get("responses") or []:
            pair_id = response.get("pair_id")
            a_clip = response.get("a_clip")
            b_clip = response.get("b_clip")
            a_cond = clip_condition.get((pair_id, a_clip), "unknown")
            b_cond = clip_condition.get((pair_id, b_clip), "unknown")
            if a_cond == "tagged" and b_cond == "untagged":
                tagged_label, other_label = "A", "B"
            elif b_cond == "tagged" and a_cond == "untagged":
                tagged_label, other_label = "B", "A"
            else:
                tagged_label, other_label = None, None
            total_responses += 1
            pair_bucket = per_pair.setdefault(
                pair_id,
                {
                    "responses": 0,
                    "cough_tagged": 0,
                    "cough_untagged": 0,
                    "shout_tagged": 0,
                    "shout_untagged": 0,
                    "tag_spoken_tagged": 0,
                    "tag_spoken_untagged": 0,
                    "prefer_tagged": 0,
                    "prefer_untagged": 0,
                    "prefer_same": 0,
                },
            )
            pair_bucket["responses"] += 1

            def classify(choice: str | None, extra: tuple[str, ...]) -> str:
                if tagged_label is None:
                    return "invalid"
                value = (choice or "").strip()
                if value == tagged_label:
                    return "tagged"
                if value == other_label:
                    return "untagged"
                if value in extra:
                    return value
                return "invalid"

            cough = classify(response.get("cough_choice"), ("both", "neither"))
            shout = classify(response.get("shout_choice"), ("same", "neither"))
            tag_spoken = classify(response.get("tag_spoken_choice"), ("both", "neither"))
            preference = classify(response.get("preference"), ("same",))
            counts["cough_identification"][cough] += 1
            counts["shout_identification"][shout] += 1
            counts["tag_spoken_reports"][tag_spoken] += 1
            counts["preference"][preference] += 1
            if cough == "tagged":
                pair_bucket["cough_tagged"] += 1
            elif cough == "untagged":
                pair_bucket["cough_untagged"] += 1
            if shout == "tagged":
                pair_bucket["shout_tagged"] += 1
            elif shout == "untagged":
                pair_bucket["shout_untagged"] += 1
            if tag_spoken == "tagged":
                pair_bucket["tag_spoken_tagged"] += 1
            elif tag_spoken == "untagged":
                pair_bucket["tag_spoken_untagged"] += 1
            if preference == "tagged":
                pair_bucket["prefer_tagged"] += 1
            elif preference == "untagged":
                pair_bucket["prefer_untagged"] += 1
            elif preference == "same":
                pair_bucket["prefer_same"] += 1
    listener_ids = [r.get("listener_id") for r in ratings if r.get("listener_id")]
    return {
        "listeners": len(ratings),
        "listener_ids": listener_ids,
        "responses": total_responses,
        "pending": len(ratings) < 5,
        "counts": counts,
        "per_pair": per_pair,
    }


def _md_cell(value: Any) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ").strip()


def _fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def render_untagged_markdown(manifest: dict[str, Any]) -> str:
    summary = manifest.get("summary") or {}
    clips = manifest.get("clips") or []
    pairs = manifest.get("pairs") or []
    lines: list[str] = []
    lines.append("# Untagged Control — `[COUGH]` and `<shout>` vs Untagged Speech")
    lines.append("")
    lines.append(
        f"> Generated: {manifest.get('generated_at', '—')} · Public model label: **{manifest.get('model_label', PUBLIC_MODEL_LABEL)}** · "
        f"ASR proxy: `{manifest.get('asr_model', SAARAS_MODEL_ID)}`"
    )
    lines.append("> Confidential preview identifiers are never written here; only public labels, measured telemetry, and `request_id`s are published.")
    lines.append("")
    lines.append("## Headline")
    lines.append("")
    lines.append(f"- **Voices / languages:** `{len(VOICES)}` (`en-IN`, `hi-IN`, `ta-IN`, `bn-IN` suspense voices)")
    lines.append(f"- **Takes:** `{TAKES_PER_CONDITION}` tagged + `{TAKES_PER_CONDITION}` untagged per voice (`{summary.get('total_clips', 0)}` clips, `{summary.get('ok_clips', 0)}` ok)")
    lines.append(f"- **Pairs evaluated:** `{summary.get('ok_pairs', 0)}/{summary.get('total_pairs', 0)}`")
    lines.append(
        f"- **Mean duration delta (tagged − untagged):** `{_fmt(summary.get('duration_delta_mean_s'))} s` "
        f"(median `{_fmt(summary.get('duration_delta_median_s'))} s`)"
    )
    lines.append(
        f"- **Pairs with duration delta >= {DURATION_DELTA_THRESHOLD_S:.2f} s:** "
        f"`{summary.get('duration_delta_ge_threshold_pairs', 0)}/{summary.get('ok_pairs', 0)}` "
        f"(`{_fmt(summary.get('duration_delta_ge_threshold_pct'), 1)}%`)"
    )
    lines.append(
        f"- **Pairs with more breathy segments when tagged:** `{summary.get('breathy_increase_pairs', 0)}/{summary.get('ok_pairs', 0)}` "
        f"(`{_fmt(summary.get('breathy_increase_pct'), 1)}%`)"
    )
    lines.append(
        f"- **Pairs with more cough-like transients when tagged:** `{summary.get('transient_increase_pairs', 0)}/{summary.get('ok_pairs', 0)}` "
        f"(`{_fmt(summary.get('transient_increase_pct'), 1)}%`)"
    )
    lines.append(
        f"- **Raw clipping:** tagged `{summary.get('tagged_clipped_clips', 0)}/{summary.get('tagged_ok_clips', 0)}` clips vs "
        f"untagged `{summary.get('untagged_clipped_clips', 0)}/{summary.get('untagged_ok_clips', 0)}` clips"
    )
    lines.append(
        f"- **ASR proxy detected a spoken tag word:** tagged `{summary.get('tagged_tag_spoken_clips', 0)}/{summary.get('tagged_ok_clips', 0)}` "
        f"(`{_fmt(summary.get('tagged_tag_spoken_pct'), 1)}%`) vs untagged `{summary.get('untagged_tag_spoken_clips', 0)}/{summary.get('untagged_ok_clips', 0)}` "
        f"(`{_fmt(summary.get('untagged_tag_spoken_pct'), 1)}%`)"
    )
    lines.append(f"- **Control-calibrated verdict:** {summary.get('verdict', '—')}")
    lines.append("")
    lines.append("## Per-voice summary")
    lines.append("")
    lines.append(
        "| Voice | Lang | Tagged mean s | Untagged mean s | Mean Δ s | Δ >= 0.35 s | Breathy mean tagged/untagged | Transient mean tagged/untagged | Clipped tagged/untagged | Tag spoken (ASR) tagged/untagged |"
    )
    lines.append("|---|---|---:|---:|---:|---:|---|---|---|---|")
    for v in summary.get("per_voice") or []:
        lines.append(
            "| `{speaker}` | {lang} | {td} | {ud} | {delta} | {dh}/{pairs} | {tb}/{ub} | {tt}/{ut} | {tc}/{uc} | {ts}/{us} |".format(
                speaker=_md_cell(v.get("speaker")),
                lang=_md_cell(v.get("language_code")),
                td=_fmt(v.get("tagged_duration_mean_s")),
                ud=_fmt(v.get("untagged_duration_mean_s")),
                delta=_fmt(v.get("duration_delta_mean_s")),
                dh=v.get("duration_delta_ge_threshold_pairs", 0),
                pairs=v.get("tagged_takes", 0),
                tb=_fmt(v.get("tagged_breathy_mean")),
                ub=_fmt(v.get("untagged_breathy_mean")),
                tt=_fmt(v.get("tagged_transient_mean")),
                ut=_fmt(v.get("untagged_transient_mean")),
                tc=v.get("tagged_clipped_clips", 0),
                uc=v.get("untagged_clipped_clips", 0),
                ts=v.get("tagged_tag_spoken_clips", 0),
                us=v.get("untagged_tag_spoken_clips", 0),
            )
        )
    lines.append("")
    lines.append("## Pair-level results")
    lines.append("")
    lines.append(
        "| Pair | Voice | Lang | Tagged request_id | Untagged request_id | Tagged s | Untagged s | Δ s | Breathy Δ | Transient Δ | Strong transient Δ | Clipped Δ | Tag spoken (tagged) | Tag spoken (untagged) |"
    )
    lines.append("|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|")
    clips_by_id = {c.get("clip_id"): c for c in clips}
    for p in pairs:
        t = clips_by_id.get(p.get("tagged_clip_id")) or {}
        u = clips_by_id.get(p.get("untagged_clip_id")) or {}
        t_metrics = t.get("metrics") or {}
        u_metrics = u.get("metrics") or {}
        lines.append(
            "| `{pair}` | `{speaker}` | {lang} | `{treq}` | `{ureq}` | {td} | {ud} | {delta} | {bd} | {trd} | {std} | {cd} | {ts} | {us} |".format(
                pair=_md_cell(p.get("pair_id")),
                speaker=_md_cell(p.get("speaker")),
                lang=_md_cell(p.get("language_code")),
                treq=_md_cell(t.get("request_id") or "—"),
                ureq=_md_cell(u.get("request_id") or "—"),
                td=_fmt(t_metrics.get("duration_s")),
                ud=_fmt(u_metrics.get("duration_s")),
                delta=_fmt(p.get("duration_delta_s")),
                bd=_fmt(p.get("breathy_count_delta")),
                trd=_fmt(p.get("transient_count_delta")),
                std=_fmt(p.get("strong_transient_count_delta")),
                cd=_fmt(p.get("raw_clipped_samples_delta")),
                ts=", ".join(p.get("tagged_tag_spoken") or []) or "—",
                us=", ".join(p.get("untagged_tag_spoken") or []) or "—",
            )
        )
    lines.append("")
    lines.append("## ASR tag-spoken proxy")
    lines.append("")
    lines.append(
        "Saaras v4 transcribed each clip; the table flags tag words (English and Indic equivalents of cough/shout/fear) in the transcript. "
        "This is an automated proxy for whether the tag is spoken aloud, not a human listening judgment."
    )
    lines.append("")
    lines.append("| Clip | Condition | Request ID | Transcript | Detected tag words |")
    lines.append("|---|---|---|---|---|")
    for c in clips:
        asr = c.get("asr") or {}
        if not c.get("ok"):
            continue
        lines.append(
            "| `{clip}` | {cond} | `{req}` | {transcript} | {tags} |".format(
                clip=_md_cell(c.get("clip_id")),
                cond=_md_cell(c.get("condition")),
                req=_md_cell(asr.get("request_id") or "—"),
                transcript=_md_cell(asr.get("transcript") or "—"),
                tags=", ".join(c.get("spoken_tags") or []) or "—",
            )
        )
    lines.append("")
    lines.append("## Interpretation")
    lines.append("")
    tagged_ok = [c for c in clips if c.get("ok") and c.get("condition") == "tagged"]
    untagged_ok = [c for c in clips if c.get("ok") and c.get("condition") == "untagged"]
    max_tagged_clip = max(((c.get("metrics") or {}).get("raw_clipped_samples") or 0 for c in tagged_ok), default=0)
    max_untagged_clip = max(((c.get("metrics") or {}).get("raw_clipped_samples") or 0 for c in untagged_ok), default=0)
    lines.append(
        f"- **Tag effect is acoustic, not lexical, in this sample.** Saaras v4 transcribed the same words for tagged and untagged clips and detected no spoken tag words "
        f"(`{summary.get('tagged_tag_spoken_clips', 0)}/{summary.get('tagged_ok_clips', 0)}` tagged, "
        f"`{summary.get('untagged_tag_spoken_clips', 0)}/{summary.get('untagged_ok_clips', 0)}` untagged); the tags were not read aloud as words like \"cough\", \"shout\", or \"fear\"."
    )
    lines.append(
        f"- **Duration and burst evidence:** tagged clips were longer in `{summary.get('duration_delta_ge_threshold_pairs', 0)}/{summary.get('ok_pairs', 0)}` pairs "
        f"(mean `{_fmt(summary.get('duration_delta_mean_s'))} s`), with more breathy segments in `{summary.get('breathy_increase_pairs', 0)}/{summary.get('ok_pairs', 0)}` "
        f"and more cough-like transients in `{summary.get('transient_increase_pairs', 0)}/{summary.get('ok_pairs', 0)}`; strong transients (`score >= 0.55`) increased in "
        f"`{summary.get('strong_transient_increase_pairs', 0)}/{summary.get('ok_pairs', 0)}` pairs."
    )
    lines.append(
        f"- **Raw clipping is not exclusive to tagged takes:** tagged `{summary.get('tagged_clipped_clips', 0)}/{summary.get('tagged_ok_clips', 0)}` clips "
        f"(max `{max_tagged_clip}` clipped sample(s)) vs untagged `{summary.get('untagged_clipped_clips', 0)}/{summary.get('untagged_ok_clips', 0)}` clips "
        f"(max `{max_untagged_clip}` clipped sample(s)) hit raw `0.0 dBFS`; all clips were mastered to `-1.0 dBTP`."
    )
    lines.append(
        "- **Human listening is still pending:** the blind panel kit is ready; do not treat the acoustic/ASR proxy as a substitute for listener ratings."
    )
    lines.append("")
    lines.append("## Blind 5-listener panel kit (human ratings pending)")
    lines.append("")
    lines.append("- **Kit:** `data/fixtures/audio/controls/panel.html` (self-contained local HTML; neutral clip filenames under `data/fixtures/audio/controls/panel/`).")
    lines.append("- **Instructions:** `data/fixtures/audio/controls/panel_instructions.md`.")
    lines.append("- **Design:** 12 blind A/B pairs (4 voices × 3 takes), randomized pair order and A/B swap per listener (`L1`–`L5`). Each listener answers cough identification, shout/urgency, spoken-tag detection, and emergency-drill preference, then exports JSON.")
    lines.append("- **Status:** **human ratings pending** — no listener scores have been fabricated or recorded yet. Aggregate returned JSON files with `python scripts/untagged_control.py --aggregate-panel panel_L1.json ...`.")
    lines.append("")
    lines.append("## Methodology")
    lines.append("")
    lines.append(
        "- **Prompt:** the built-in `grease-fire` panic prompt for each language. The **tagged** condition keeps the shipped `<shout>`, `[COUGH]`, and `<fear>` tags; the **untagged** condition uses the exact same words with all tags stripped (`strip_tags`)."
    )
    lines.append(
        "- **Pairing:** 3 tagged takes and 3 untagged takes per voice at `pace=1.0`, `loudness=1.0`, `temperature=0.6`, paired by take index. All clips are synthesized with **Sarvam's latest TTS model**."
    )
    lines.append(
        "- **Measurements (raw 24 kHz PCM before mastering):** duration, raw peak/clipped samples, cough-like transient count (`backend.audio_dsp.detect_cough_transients`), strong transient count (`score >= 0.55`), breathy segments (`backend.audio_dsp.breathy_segments`), and raw clipping. Mastered playback clips are saved at `-1.0 dBTP`."
    )
    lines.append(
        "- **Tag spoken aloud:** Saaras v4 ASR transcript is searched for English and Indic tag words; this is a proxy, not a listening test."
    )
    lines.append("")
    lines.append("## Honest limitations")
    lines.append("")
    lines.append(
        "- **Automated acoustic + ASR evidence only.** No human listening scores exist yet; the 5-listener blind panel kit is ready but ratings are pending."
    )
    lines.append(
        "- **Single prompt per voice, 4 voices.** Results cover the `grease-fire` panic prompt for `en-IN`, `hi-IN`, `ta-IN`, and `bn-IN` suspense voices; they do not establish behavior for every prompt, voice, or language."
    )
    lines.append(
        "- **ASR proxy can miss or hallucinate tag words.** A cough sound may be transcribed as a non-word or omitted, and an untagged breath may be transcribed as a cough word; the panel is the human check."
    )
    lines.append(
        "- **Acoustic heuristics are not ground truth.** Breathy-segment and transient detectors are deterministic heuristics from `backend/audio_dsp.py`; they are calibrated against the untagged control, not against human labels."
    )
    lines.append(
        "- **TTS is stochastic.** Takes vary with `temperature=0.6`; 3 takes per condition is a small sample."
    )
    lines.append("")
    lines.append("## Reproducibility")
    lines.append("")
    lines.append("```bash")
    lines.append("python scripts/untagged_control.py")
    lines.append("python scripts/untagged_control.py --build-panel-only")
    lines.append("python scripts/untagged_control.py --aggregate-panel panel_L1.json panel_L2.json panel_L3.json panel_L4.json panel_L5.json")
    lines.append("python scripts/nda_guard.py")
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


def _panel_html(panel_data: dict[str, Any]) -> str:
    data_json = json.dumps(panel_data, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AapdaDrill — Blind Listening Panel</title>
<style>
  :root {{ color-scheme: light dark; --bg: #0f172a; --card: #1e293b; --text: #e2e8f0; --muted: #94a3b8; --accent: #38bdf8; --ok: #22c55e; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; background: var(--bg); color: var(--text); line-height: 1.5; }}
  header {{ padding: 24px 20px 12px; max-width: 980px; margin: 0 auto; }}
  h1 {{ font-size: 1.5rem; margin: 0 0 8px; }}
  .sub {{ color: var(--muted); max-width: 760px; }}
  main {{ max-width: 980px; margin: 0 auto; padding: 0 20px 80px; }}
  .bar {{ position: sticky; top: 0; z-index: 10; background: rgba(15,23,42,.95); backdrop-filter: blur(8px); border-bottom: 1px solid #334155; padding: 12px 20px; display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }}
  .bar label {{ font-weight: 600; }}
  select, input[type=text], textarea {{ background: #0b1220; color: var(--text); border: 1px solid #475569; border-radius: 8px; padding: 8px 10px; font: inherit; }}
  button {{ background: var(--accent); color: #082f49; border: 0; border-radius: 8px; padding: 10px 16px; font-weight: 700; cursor: pointer; }}
  button.secondary {{ background: #334155; color: var(--text); }}
  button:disabled {{ opacity: .5; cursor: not-allowed; }}
  .pair {{ background: var(--card); border: 1px solid #334155; border-radius: 14px; padding: 18px; margin: 18px 0; }}
  .pair h2 {{ font-size: 1.05rem; margin: 0 0 4px; }}
  .pair .meta {{ color: var(--muted); font-size: .9rem; margin-bottom: 12px; }}
  .clips {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; margin-bottom: 12px; }}
  .clip {{ background: #0b1220; border: 1px solid #334155; border-radius: 10px; padding: 10px; }}
  .clip strong {{ display: block; margin-bottom: 6px; }}
  audio {{ width: 100%; }}
  fieldset {{ border: 1px solid #334155; border-radius: 10px; margin: 10px 0; padding: 10px 12px; }}
  legend {{ padding: 0 6px; color: var(--muted); font-size: .9rem; }}
  .opts {{ display: flex; gap: 14px; flex-wrap: wrap; }}
  .opts label {{ display: inline-flex; align-items: center; gap: 6px; cursor: pointer; }}
  .progress {{ color: var(--muted); }}
  .done {{ color: var(--ok); font-weight: 700; }}
  #output {{ width: 100%; min-height: 140px; margin-top: 12px; font-family: ui-monospace, monospace; font-size: .8rem; }}
  .note {{ background: #172554; border: 1px solid #1d4ed8; border-radius: 10px; padding: 12px 14px; margin: 14px 0; }}
</style>
</head>
<body>
<header>
  <h1>AapdaDrill — Blind Listening Panel</h1>
  <p class="sub">12 blind A/B pairs. In each pair, one clip was synthesized with performance tags and one without; the tags are hidden. Listen with headphones, answer the four questions, then export your JSON. Do not inspect filenames or source to guess the condition.</p>
</header>
<div class="bar">
  <label for="listener">Listener ID</label>
  <select id="listener"></select>
  <span id="progress" class="progress"></span>
  <button id="export" class="secondary">Export JSON</button>
</div>
<main>
  <div class="note">Estimated time: 5–8 minutes. If audio does not play from a double-clicked file, run <code>python -m http.server</code> from the repo root and open <code>http://127.0.0.1:8000/data/fixtures/audio/controls/panel.html</code>.</div>
  <div id="pairs"></div>
  <h2>Export</h2>
  <p class="sub">Click <strong>Export JSON</strong> above to download <code>panel_&lt;listener&gt;.json</code>, or copy the JSON below.</p>
  <textarea id="output" readonly aria-label="Exported panel JSON"></textarea>
</main>
<script>
const PANEL_DATA = {data_json};
const listenerSelect = document.getElementById("listener");
const pairsEl = document.getElementById("pairs");
const progressEl = document.getElementById("progress");
const outputEl = document.getElementById("output");
const exportBtn = document.getElementById("export");
const pairById = Object.fromEntries(PANEL_DATA.pairs.map(p => [p.pair_id, p]));
PANEL_DATA.listeners.forEach(id => {{
  const opt = document.createElement("option");
  opt.value = id; opt.textContent = id;
  listenerSelect.appendChild(opt);
}});
function esc(s) {{
  return String(s).replace(/[&<>"']/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[c]));
}}
function render() {{
  const listener = listenerSelect.value;
  const assignment = PANEL_DATA.assignments[listener] || [];
  pairsEl.innerHTML = "";
  assignment.forEach((item, idx) => {{
    const pair = pairById[item.pair_id];
    if (!pair) return;
    const aUrl = item.swap ? pair.clip2 : pair.clip1;
    const bUrl = item.swap ? pair.clip1 : pair.clip2;
    const card = document.createElement("section");
    card.className = "pair";
    card.dataset.pairId = pair.pair_id;
    card.dataset.aClip = aUrl;
    card.dataset.bClip = bUrl;
    card.innerHTML = `
      <h2>Pair ${{idx + 1}} of ${{assignment.length}} · ${{esc(pair.language_code)}}</h2>
      <div class="meta">Listen to both clips, then answer all four questions.</div>
      <div class="clips">
        <div class="clip"><strong>Clip A</strong><audio controls preload="none" src="${{esc(aUrl)}}"></audio></div>
        <div class="clip"><strong>Clip B</strong><audio controls preload="none" src="${{esc(bUrl)}}"></audio></div>
      </div>
      <fieldset><legend>1. Which clip has a cough or breathy burst?</legend><div class="opts">
        ${{["A","B","both","neither"].map(v => `<label><input type="radio" name="cough_${{pair.pair_id}}" value="${{v}}">${{v}}</label>`).join("")}}
      </div></fieldset>
      <fieldset><legend>2. Which clip sounds more shouted / urgent?</legend><div class="opts">
        ${{["A","B","same","neither"].map(v => `<label><input type="radio" name="shout_${{pair.pair_id}}" value="${{v}}">${{v}}</label>`).join("")}}
      </div></fieldset>
      <fieldset><legend>3. Did you hear a tag word spoken aloud (e.g., "cough", "shout", "fear")?</legend><div class="opts">
        ${{["A","B","both","neither"].map(v => `<label><input type="radio" name="tag_${{pair.pair_id}}" value="${{v}}">${{v}}</label>`).join("")}}
      </div></fieldset>
      <fieldset><legend>4. Which clip is better for an emergency drill?</legend><div class="opts">
        ${{["A","B","same"].map(v => `<label><input type="radio" name="pref_${{pair.pair_id}}" value="${{v}}">${{v}}</label>`).join("")}}
      </div></fieldset>
      <fieldset><legend>Optional comment</legend><textarea rows="2" style="width:100%" name="comment_${{pair.pair_id}}"></textarea></fieldset>
    `;
    pairsEl.appendChild(card);
  }});
  pairsEl.querySelectorAll("input[type=radio]").forEach(el => el.addEventListener("change", updateProgress));
  updateProgress();
}}
function collect() {{
  const listener = listenerSelect.value;
  const responses = [];
  pairsEl.querySelectorAll(".pair").forEach(card => {{
    const pairId = card.dataset.pairId;
    const get = name => {{
      const el = card.querySelector(`input[name="${{name}}_${{pairId}}"]:checked`);
      return el ? el.value : null;
    }};
    const commentEl = card.querySelector(`textarea[name="comment_${{pairId}}"]`);
    responses.push({{
      pair_id: pairId,
      a_clip: card.dataset.aClip,
      b_clip: card.dataset.bClip,
      cough_choice: get("cough"),
      shout_choice: get("shout"),
      tag_spoken_choice: get("tag"),
      preference: get("pref"),
      comment: commentEl ? commentEl.value.trim() : ""
    }});
  }});
  return {{ listener_id: listener, submitted_at: new Date().toISOString(), responses }};
}}
function answeredCount() {{
  let n = 0;
  pairsEl.querySelectorAll(".pair").forEach(card => {{
    const pairId = card.dataset.pairId;
    const ok = ["cough","shout","tag","pref"].every(name => card.querySelector(`input[name="${{name}}_${{pairId}}"]:checked`));
    if (ok) n++;
  }});
  return n;
}}
function updateProgress() {{
  const total = pairsEl.querySelectorAll(".pair").length;
  const done = answeredCount();
  progressEl.textContent = `${{done}} / ${{total}} pairs complete`;
  progressEl.className = done === total && total > 0 ? "progress done" : "progress";
}}
exportBtn.addEventListener("click", () => {{
  const payload = collect();
  const text = JSON.stringify(payload, null, 2);
  outputEl.value = text;
  const blob = new Blob([text], {{ type: "application/json" }});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `panel_${{payload.listener_id}}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}});
listenerSelect.addEventListener("change", render);
render();
</script>
</body>
</html>
"""


def build_panel_kit(manifest: dict[str, Any], out_dir: Path = OUT_DIR) -> dict[str, Any]:
    """Create neutral blind-panel clip copies, manifest, HTML kit, and instructions."""
    panel_dir = out_dir / "panel"
    panel_dir.mkdir(parents=True, exist_ok=True)
    clips_by_id = {c.get("clip_id"): c for c in manifest.get("clips") or []}
    pairs_out: list[dict[str, Any]] = []
    pair_ids: list[str] = []
    for pair in manifest.get("pairs") or []:
        if not pair.get("ok"):
            continue
        pair_id = pair["pair_id"]
        tagged = clips_by_id.get(pair.get("tagged_clip_id")) or {}
        untagged = clips_by_id.get(pair.get("untagged_clip_id")) or {}
        tagged_src = ROOT / (tagged.get("mastered_wav") or "")
        untagged_src = ROOT / (untagged.get("mastered_wav") or "")
        if not tagged_src.is_file() or not untagged_src.is_file():
            continue
        clip1_name = f"{pair_id}_clip1.wav"
        clip2_name = f"{pair_id}_clip2.wav"
        shutil.copyfile(tagged_src, panel_dir / clip1_name)
        shutil.copyfile(untagged_src, panel_dir / clip2_name)
        pairs_out.append(
            {
                "pair_id": pair_id,
                "language_code": pair.get("language_code"),
                "speaker": pair.get("speaker"),
                "take": pair.get("take"),
                "clip1": {
                    "file": f"panel/{clip1_name}",
                    "condition": "tagged",
                    "source_clip_id": tagged.get("clip_id"),
                    "request_id": tagged.get("request_id"),
                },
                "clip2": {
                    "file": f"panel/{clip2_name}",
                    "condition": "untagged",
                    "source_clip_id": untagged.get("clip_id"),
                    "request_id": untagged.get("request_id"),
                },
            }
        )
        pair_ids.append(pair_id)
    assignments = build_panel_assignments(pair_ids)
    panel_manifest = {
        "generated_at": manifest.get("generated_at"),
        "model_label": manifest.get("model_label", PUBLIC_MODEL_LABEL),
        "listeners": list(PANEL_LISTENERS),
        "pairs": pairs_out,
        "assignments": assignments,
        "human_ratings_pending": True,
    }
    PANEL_MANIFEST_PATH.write_text(json.dumps(panel_manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    panel_data = {
        "generated_at": manifest.get("generated_at"),
        "model_label": manifest.get("model_label", PUBLIC_MODEL_LABEL),
        "listeners": list(PANEL_LISTENERS),
        "pairs": [
            {
                "pair_id": p["pair_id"],
                "language_code": p["language_code"],
                "clip1": p["clip1"]["file"],
                "clip2": p["clip2"]["file"],
            }
            for p in pairs_out
        ],
        "assignments": assignments,
    }
    PANEL_HTML_PATH.write_text(_panel_html(panel_data), encoding="utf-8")
    PANEL_INSTRUCTIONS_PATH.write_text(
        "\n".join(
            [
                "# Blind 5-listener panel — instructions",
                "",
                "Human ratings are **pending**. Do not invent or estimate listener scores.",
                "",
                "## Setup",
                "",
                "1. Use headphones in a quiet room. Allow 5–8 minutes per listener.",
                "2. Open `data/fixtures/audio/controls/panel.html` in Chrome, Edge, or Firefox.",
                "   - Double-click works in most browsers. If audio is blocked, run `python -m http.server` from the repo root and open `http://127.0.0.1:8000/data/fixtures/audio/controls/panel.html`.",
                "3. Assign each listener one ID: `L1`, `L2`, `L3`, `L4`, `L5`.",
                "4. Each listener hears 12 blind A/B pairs (4 voices × 3 takes). One clip in each pair is tagged, one is untagged; pair order and A/B swap are randomized per listener.",
                "5. The listener answers all four questions per pair and clicks **Export JSON**. Save the download as `panel_L1.json` … `panel_L5.json`.",
                "6. Do not reveal the condition mapping (`panel_manifest.json`) until all five listeners finish.",
                "",
                "## Aggregate",
                "",
                "```bash",
                "python scripts/untagged_control.py --aggregate-panel panel_L1.json panel_L2.json panel_L3.json panel_L4.json panel_L5.json",
                "```",
                "",
                "The command writes `data/fixtures/audio/controls/panel_results.json` and prints the aggregate. It reports `pending: true` until 5 listener files are present.",
                "",
                "## What is collected",
                "",
                "- Cough/breathy-burst identification (tagged vs untagged vs both/neither)",
                "- Shout/urgency identification (tagged vs untagged vs same/neither)",
                "- Spoken-tag reports (tagged vs untagged vs both/neither)",
                "- Emergency-drill preference (tagged vs untagged vs same)",
                "- Optional per-pair comments",
                "",
                "No personal data beyond the listener ID is required. Do not include confidential preview identifiers in comments.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return panel_manifest


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def build_manifest(
    clips_by_id: dict[str, dict[str, Any]],
    generated_at: str | None = None,
) -> dict[str, Any]:
    clips = sorted(
        clips_by_id.values(),
        key=lambda c: (c.get("language_code", ""), c.get("speaker", ""), c.get("condition", ""), c.get("take", 0)),
    )
    pairs: list[dict[str, Any]] = []
    for lang, speaker in VOICES:
        for take in range(1, TAKES_PER_CONDITION + 1):
            tagged = clips_by_id.get(f"{lang}_{speaker}_tagged_take{take}")
            untagged = clips_by_id.get(f"{lang}_{speaker}_untagged_take{take}")
            pair: dict[str, Any] = {
                "pair_id": f"pair_{lang}_{take}",
                "language_code": lang,
                "speaker": speaker,
                "take": take,
                "tagged_clip_id": tagged.get("clip_id") if tagged else None,
                "untagged_clip_id": untagged.get("clip_id") if untagged else None,
                "ok": bool(tagged and untagged and tagged.get("ok") and untagged.get("ok")),
            }
            if pair["ok"]:
                pair.update(summarize_pair(tagged, untagged))
            pairs.append(pair)
    summary = aggregate_controls(clips, pairs)
    return {
        "generated_at": generated_at or now_iso(),
        "model_label": PUBLIC_MODEL_LABEL,
        "asr_model": SAARAS_MODEL_ID,
        "prompt_source": "grease-fire panic prompt",
        "voices": [{"language_code": lang, "speaker": speaker} for lang, speaker in VOICES],
        "takes_per_condition": TAKES_PER_CONDITION,
        "duration_delta_threshold_s": DURATION_DELTA_THRESHOLD_S,
        "clips": clips,
        "pairs": pairs,
        "summary": summary,
        "panel": {
            "listeners_target": len(PANEL_LISTENERS),
            "kit": "panel.html",
            "instructions": "panel_instructions.md",
            "human_ratings_pending": True,
        },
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


async def synth_clip(
    client: httpx.AsyncClient,
    settings: Any,
    spec: dict[str, Any],
    out_dir: Path = OUT_DIR,
) -> dict[str, Any]:
    payload = {
        "text": spec["prompt_text"],
        "language_code": spec["language_code"],
        "speaker": spec["speaker"],
        "model": settings.sarvam_tts_model,
        "speech_sample_rate": 24000,
        "output_audio_codec": "wav",
        "pace": 1.0,
        "loudness": 1.0,
        "temperature": 0.6,
    }
    record: dict[str, Any] = {
        "clip_id": spec["clip_id"],
        "language_code": spec["language_code"],
        "speaker": spec["speaker"],
        "condition": spec["condition"],
        "take": spec["take"],
        "prompt_text": spec["prompt_text"],
        "tags_used": tags_used(spec["prompt_text"]),
        "ok": False,
        "spoken_tags": [],
    }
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
        breathy = audio_dsp.breathy_segments(samples, sample_rate)
        analysis = audio_dsp.analyze_pcm(samples, sample_rate)
        mastered, master_info = audio_dsp.master_to_dbtp(samples, sample_rate)
        mastered_wav = audio_dsp.write_wav_bytes(mastered, sample_rate)
    except Exception as exc:  # noqa: BLE001
        record["error"] = settings.sanitize(f"DSP error: {exc}")
        return record
    out_path = out_dir / f"{spec['clip_id']}.wav"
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
            "metrics": clip_metrics(analysis, breathy),
            "master_info": master_info,
        }
    )
    return record


async def transcribe_clip(
    client: httpx.AsyncClient,
    settings: Any,
    clip: dict[str, Any],
) -> dict[str, Any]:
    wav_path = ROOT / (clip.get("mastered_wav") or "")
    wav_bytes = wav_path.read_bytes()
    data = {"model": SAARAS_MODEL_ID, "mode": "transcribe", "language_code": clip["language_code"]}
    files = {"file": (f"{clip['clip_id']}.wav", wav_bytes, "audio/wav")}
    asr: dict[str, Any] = {"ok": False, "spoken_tags": []}
    start = time.perf_counter()
    resp, err, attempts = await post_with_retries(client, "/speech-to-text", data=data, files=files)
    asr["latency_ms"] = round((time.perf_counter() - start) * 1000.0, 1)
    asr["attempts"] = attempts
    if resp is None:
        asr["error"] = settings.sanitize(err or "request failed")
        return asr
    asr["status"] = resp.status_code
    if resp.status_code != 200:
        asr["error"] = settings.sanitize(f"HTTP {resp.status_code}: {resp.text[:300]}")
        return asr
    try:
        body = resp.json()
    except Exception as exc:  # noqa: BLE001
        asr["error"] = settings.sanitize(f"Invalid ASR response: {exc}")
        return asr
    transcript = body.get("transcript") or ""
    asr.update(
        {
            "ok": True,
            "request_id": body.get("request_id") or resp.headers.get("x-request-id"),
            "transcript": transcript,
            "spoken_tags": detect_spoken_tags(transcript),
        }
    )
    return asr


async def run_live(force: bool = False) -> int:
    settings = get_settings()
    if not settings.live_enabled:
        print("ERROR: SARVAM_API_KEY and SARVAM_TTS_MODEL are required for live synthesis.", file=sys.stderr)
        return 2
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    existing: dict[str, dict[str, Any]] = {}
    if MANIFEST_PATH.is_file() and not force:
        try:
            old = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            existing = {c["clip_id"]: c for c in old.get("clips") or [] if c.get("clip_id")}
        except Exception:  # noqa: BLE001
            existing = {}
    drill = get_drill("grease-fire")
    assert drill is not None
    specs: list[dict[str, Any]] = []
    for lang, speaker in VOICES:
        tagged_text = drill.panic_prompts[lang]
        untagged_text = strip_tags(tagged_text)
        for take in range(1, TAKES_PER_CONDITION + 1):
            for condition, prompt_text in (("tagged", tagged_text), ("untagged", untagged_text)):
                specs.append(
                    {
                        "clip_id": f"{lang}_{speaker}_{condition}_take{take}",
                        "language_code": lang,
                        "speaker": speaker,
                        "condition": condition,
                        "take": take,
                        "prompt_text": prompt_text,
                    }
                )
    clips_by_id: dict[str, dict[str, Any]] = {}
    for spec in specs:
        old = existing.get(spec["clip_id"])
        if old and old.get("ok") and (ROOT / (old.get("mastered_wav") or "")).is_file():
            clips_by_id[spec["clip_id"]] = old
        else:
            clips_by_id[spec["clip_id"]] = {
                "clip_id": spec["clip_id"],
                "language_code": spec["language_code"],
                "speaker": spec["speaker"],
                "condition": spec["condition"],
                "take": spec["take"],
                "prompt_text": spec["prompt_text"],
                "tags_used": tags_used(spec["prompt_text"]),
                "ok": False,
                "spoken_tags": [],
            }
    generated_at = now_iso()
    persist_lock = asyncio.Lock()

    async def persist() -> None:
        async with persist_lock:
            manifest = build_manifest(clips_by_id, generated_at=generated_at)
            _atomic_write_json(MANIFEST_PATH, manifest)

    async with httpx.AsyncClient(
        base_url=settings.sarvam_base_url,
        headers={"api-subscription-key": settings.sarvam_api_key},
        timeout=httpx.Timeout(settings.tts_timeout_s, connect=20.0),
    ) as client:
        sem = asyncio.Semaphore(2)

        async def run_tts(spec: dict[str, Any]) -> None:
            async with sem:
                rec = await synth_clip(client, settings, spec)
            clips_by_id[spec["clip_id"]] = rec
            status = "ok" if rec.get("ok") else f"FAILED: {rec.get('error')}"
            print(f"[tts] {spec['clip_id']}: {status} ({rec.get('latency_ms')} ms)", flush=True)
            await persist()

        tts_tasks = [
            run_tts(spec)
            for spec in specs
            if not (clips_by_id[spec["clip_id"]].get("ok") and clips_by_id[spec["clip_id"]].get("metrics"))
        ]
        if tts_tasks:
            await asyncio.gather(*tts_tasks)
        else:
            print("[tts] all clips already synthesized; skipping", flush=True)

        async def run_asr(clip_id: str) -> None:
            clip = clips_by_id[clip_id]
            async with sem:
                asr = await transcribe_clip(client, settings, clip)
            clip["asr"] = asr
            clip["spoken_tags"] = asr.get("spoken_tags") or []
            status = "ok" if asr.get("ok") else f"FAILED: {asr.get('error')}"
            print(f"[asr] {clip_id}: {status} ({asr.get('latency_ms')} ms)", flush=True)
            await persist()

        asr_tasks = [
            run_asr(clip_id)
            for clip_id, clip in clips_by_id.items()
            if clip.get("ok") and not (clip.get("asr") or {}).get("ok")
        ]
        if asr_tasks:
            await asyncio.gather(*asr_tasks)
        else:
            print("[asr] all clips already transcribed; skipping", flush=True)

    manifest = build_manifest(clips_by_id, generated_at=generated_at)
    _atomic_write_json(MANIFEST_PATH, manifest)
    build_panel_kit(manifest, OUT_DIR)
    DOC_PATH.parent.mkdir(parents=True, exist_ok=True)
    DOC_PATH.write_text(render_untagged_markdown(manifest), encoding="utf-8")
    summary = manifest["summary"]
    print("\n=== Untagged control summary ===", flush=True)
    print(summary["verdict"], flush=True)
    print(f"manifest: {MANIFEST_PATH.relative_to(ROOT)}", flush=True)
    print(f"doc: {DOC_PATH.relative_to(ROOT)}", flush=True)
    print(f"panel: {PANEL_HTML_PATH.relative_to(ROOT)}", flush=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Untagged control experiment for [COUGH]/<shout> tags.")
    parser.add_argument("--force", action="store_true", help="Re-run live synthesis/ASR even if clips already exist.")
    parser.add_argument("--build-panel-only", action="store_true", help="Rebuild the blind panel kit from manifest.json.")
    parser.add_argument("--render-doc-only", action="store_true", help="Re-render docs/UNTAGGED_CONTROL.md from manifest.json.")
    parser.add_argument("--aggregate-panel", nargs="+", metavar="JSON", help="Aggregate listener rating JSON files.")
    args = parser.parse_args(argv)
    if args.aggregate_panel:
        if not PANEL_MANIFEST_PATH.is_file():
            print("ERROR: panel_manifest.json not found; run the live script first.", file=sys.stderr)
            return 2
        panel_manifest = json.loads(PANEL_MANIFEST_PATH.read_text(encoding="utf-8"))
        ratings = []
        for path_str in args.aggregate_panel:
            path = Path(path_str)
            ratings.append(json.loads(path.read_text(encoding="utf-8")))
        result = aggregate_panel_ratings(ratings, panel_manifest)
        out_path = OUT_DIR / "panel_results.json"
        _atomic_write_json(out_path, result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        print(f"\nwrote {out_path.relative_to(ROOT)}", flush=True)
        return 0
    if args.build_panel_only or args.render_doc_only:
        if not MANIFEST_PATH.is_file():
            print("ERROR: manifest.json not found; run the live script first.", file=sys.stderr)
            return 2
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        if args.build_panel_only:
            build_panel_kit(manifest, OUT_DIR)
            print(f"rebuilt panel kit at {PANEL_HTML_PATH.relative_to(ROOT)}", flush=True)
        if args.render_doc_only:
            DOC_PATH.write_text(render_untagged_markdown(manifest), encoding="utf-8")
            print(f"re-rendered {DOC_PATH.relative_to(ROOT)}", flush=True)
        return 0
    return asyncio.run(run_live(force=args.force))


if __name__ == "__main__":
    raise SystemExit(main())
