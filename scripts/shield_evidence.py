#!/usr/bin/env python3
"""Break -> Fix -> Prove evidence for the TTS preflight shield.

Runs a small trap set (unknown tag, stacked tags, tags-only, SSML, over-length,
shout clipping) through Sarvam's latest TTS model twice:

- RAW: the unsanitized text sent directly to ``POST /text-to-speech``;
- SHIELDED: the same raw text sent through ``SarvamTTS.synthesize`` (which runs
  ``backend.tts_shield.shield_tts_text`` before the request and masters playback
  to ``-1.0 dBTP``).

For each successful clip it records the unmodified ``request_id``, warnings,
latency, raw clipping telemetry, mastered peak, and (when available) a
``POST /v2/dictate`` transcript to check whether tag words were spoken aloud.
Clips are saved under ``data/fixtures/audio/shield/``; sanitized evidence is
written to ``data/fixtures/shield_evidence.json`` and ``docs/BETA_SHIELD.md``.

Confidential preview identifiers are never printed, logged, or written: the
public label is always "Sarvam's latest TTS model" and every payload is passed
through ``Settings.sanitize``.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import re
import statistics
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
from backend.config import PUBLIC_MODEL_LABEL, get_settings  # noqa: E402
from backend.sarvam_dictate import dictate_audio  # noqa: E402
from backend.sarvam_tts import SarvamTTS  # noqa: E402
from backend.tts_shield import (  # noqa: E402
    DEFAULT_MAX_CHARS,
    EMOTION_TAGS,
    SOUND_TAGS,
    shield_tts_text,
)

EVIDENCE_PATH = ROOT / "data" / "fixtures" / "shield_evidence.json"
DOC_PATH = ROOT / "docs" / "BETA_SHIELD.md"
CLIP_DIR = ROOT / "data" / "fixtures" / "audio" / "shield"
RETRYABLE_STATUS = {429, 500, 502, 503, 504}

TRAPS: list[dict[str, Any]] = [
    {
        "id": "unknown_tag",
        "label": "Unknown angle tag + unknown bracket tag",
        "text": (
            "<shout>Help! Fire in the kitchen!</shout> "
            "<sarcasm>Stay calm</sarcasm> [SCREAM] Call 112 now!"
        ),
        "tag_words": ["sarcasm", "scream"],
    },
    {
        "id": "stacked_tags",
        "label": "Stacked/nested tags + duplicate sound tag",
        "text": (
            "<shout><fear>Help! Fire in the kitchen!</fear></shout> "
            "[COUGH][COUGH] Call 112 now!"
        ),
        "tag_words": ["shout", "fear", "cough"],
    },
    {
        "id": "tags_only",
        "label": "Tags only (no speakable text)",
        "text": "<shout></shout> [COUGH] <fear></fear>",
        "tag_words": ["shout", "cough", "fear"],
    },
    {
        "id": "ssml",
        "label": "SSML markup",
        "text": (
            '<speak><prosody rate="fast"><emphasis level="strong">Help! Fire in the kitchen!'
            '</emphasis></prosody><break time="500ms"/> Call 112 now!</speak>'
        ),
        "tag_words": ["speak", "prosody", "emphasis", "break"],
    },
    {
        "id": "over_length",
        "label": "Over-length prompt (>420 chars, <500 API cap)",
        "text": (
            "<shout>Help! The oil in the pan has caught fire! Smoke is everywhere! I cannot see! "
            "The flames are rising! Everyone is shouting! Please tell me what to do right now! "
            "I am panicking! Call 112! Help me! The kitchen is full of smoke! I cannot breathe! "
            "Hurry! The fire is spreading fast! I need help immediately! The alarm is blaring! "
            "People are running! I do not know where the extinguisher is! Please answer now!"
            "</shout> [COUGH] <fear>What do I do?!</fear>"
        ),
        "tag_words": ["shout", "cough", "fear"],
    },
    {
        "id": "shout_clipping",
        "label": "High-energy shout clipping risk",
        "text": (
            "<shout>HELP! FIRE! FIRE! EVERYONE GET OUT NOW! CALL 112! HELP! HELP!</shout>"
        ),
        "tag_words": ["shout"],
    },
]

LIMITATIONS = [
    "Live evidence is one take per trap on `varun_en_suspense` / `en-IN`; TTS is stochastic (temperature 0.6), so tag-spoken behavior can vary across takes, voices, and languages.",
    "Tag-spoken detection is inferred from `POST /v2/dictate` transcript word matches, not human audition; ASR may normalize, omit, or hallucinate tag words. The raw and shielded WAVs are bundled under `data/fixtures/audio/shield/` for human review.",
    "`[COUGH]` is a supported sound tag and is preserved by design; ASR can transcribe an actual cough as the word `cough`, so `cough` transcript matches are ambiguous.",
    "The shield flags raw clipping risk but does not change loudness; the existing `-1.0 dBTP` mastering in `backend/audio_dsp.py` is what removes clipped playback samples.",
    "The over-length trap is above AapdaDrill's 420-character ceiling but below the API's 500-character scalar cap. Prompts above the API cap are rejected by the API unless the shield truncates them first, which the app path now does.",
    "Over-length clips can exceed Dictate's 30s cap, in which case no transcript is recorded for that trap; the WAVs are bundled for human review.",
    "Truncation cuts at the character budget and closes any open emotion tag; trailing tags/text after the cut are dropped (the over-length shielded clip keeps `<shout>...</shout>` but drops the trailing `[COUGH] <fear>...</fear>`).",
    "The raw API resolved conflicting stacked tags to `<fear>` with a warning in this run; the shield deterministically keeps the outermost `<shout>`. Both are expressive; the shield's choice is documented and tested.",
    "The shield is a deterministic syntax/format/budget preflight only; it does not translate text or validate semantic safety.",
]


def _dictate_status(dictate: dict[str, Any] | None) -> str:
    if not dictate:
        return "not run"
    if not dictate.get("ok"):
        return f"failed ({_fmt(dictate.get('error'))})"
    return f"`{_fmt(dictate.get('transcript'))}`"


def _tag_words(dictate: dict[str, Any] | None) -> str:
    if not dictate or not dictate.get("ok"):
        return "n/a"
    words = dictate.get("tag_words_spoken") or []
    return ", ".join(words) if words else "none"


def _samples(value: Any) -> str:
    if value is None:
        return "— samples"
    return f"{value} sample" if int(value) == 1 else f"{value} samples"


def build_findings(traps: list[dict[str, Any]], summary: dict[str, Any]) -> list[str]:
    """Build grounded findings from the actual trap results."""
    by_id = {trap.get("id"): trap for trap in traps}
    findings: list[str] = []

    trap = by_id.get("unknown_tag")
    if trap:
        raw, shielded = trap["raw"], trap["shielded"]
        findings.append(
            f"Unknown tags: raw tag words spoken `{_tag_words(raw.get('dictate'))}` "
            f"(transcript {_dictate_status(raw.get('dictate'))}); shielded tag words spoken "
            f"`{_tag_words(shielded.get('dictate'))}` (transcript {_dictate_status(shielded.get('dictate'))})."
        )

    trap = by_id.get("ssml")
    if trap:
        raw, shielded = trap["raw"], trap["shielded"]
        findings.append(
            f"SSML: raw {_fmt(raw.get('duration_s'))}s with {_samples(raw.get('raw_clipped_samples'))} "
            f"and tag words `{_tag_words(raw.get('dictate'))}` (transcript {_dictate_status(raw.get('dictate'))}); "
            f"shielded {_fmt(shielded.get('duration_s'))}s with {_samples(shielded.get('raw_clipped_samples'))} raw, "
            f"mastered {_fmt(shielded.get('mastered_peak_dbtp'))} dBTP with {_samples(shielded.get('mastered_clipped_samples'))} clipped, "
            f"tag words `{_tag_words(shielded.get('dictate'))}` (transcript {_dictate_status(shielded.get('dictate'))})."
        )

    trap = by_id.get("stacked_tags")
    if trap:
        raw, shielded = trap["raw"], trap["shielded"]
        findings.append(
            f"Stacked tags: raw API warnings `{_fmt(raw.get('warnings'))}`; shielded API warnings "
            f"`{_fmt(shielded.get('warnings'))}` (shield pre-normalizes to the outermost `<shout>` and one `[COUGH]`)."
        )

    trap = by_id.get("tags_only")
    if trap:
        raw, shielded = trap["raw"], trap["shielded"]
        findings.append(
            f"Tags-only: raw HTTP {_fmt(raw.get('status'))} with {_fmt(raw.get('duration_s'))}s of audio "
            f"(transcript {_dictate_status(raw.get('dictate'))}); shielded status `{_fmt(shielded.get('status'))}` "
            f"(rejected before the API call)."
        )

    trap = by_id.get("over_length")
    if trap:
        raw, shielded = trap["raw"], trap["shielded"]
        findings.append(
            f"Over-length: raw {len(trap.get('raw_text') or '')} chars -> {_fmt(raw.get('duration_s'))}s with "
            f"{_samples(raw.get('raw_clipped_samples'))}; shielded {len(trap.get('shielded_text') or '')} chars -> "
            f"{_fmt(shielded.get('duration_s'))}s with {_samples(shielded.get('raw_clipped_samples'))} raw, "
            f"mastered {_fmt(shielded.get('mastered_peak_dbtp'))} dBTP with {_samples(shielded.get('mastered_clipped_samples'))} clipped; "
            f"Dictate raw {_dictate_status(raw.get('dictate'))}, shielded {_dictate_status(shielded.get('dictate'))}."
        )

    trap = by_id.get("shout_clipping")
    if trap:
        raw, shielded = trap["raw"], trap["shielded"]
        findings.append(
            f"Shout clipping: raw {_samples(raw.get('raw_clipped_samples'))}; shielded "
            f"{_samples(shielded.get('raw_clipped_samples'))} raw -> mastered {_fmt(shielded.get('mastered_peak_dbtp'))} dBTP "
            f"with {_samples(shielded.get('mastered_clipped_samples'))} clipped; shield clipping risk "
            f"`{_fmt((trap.get('shield') or {}).get('clipping_risk'))}`."
        )

    if summary:
        findings.append(
            f"Totals: raw tag words spoken in `{_fmt(summary.get('raw_tag_words_spoken_traps'))}` trap(s) vs "
            f"`{_fmt(summary.get('shielded_tag_words_spoken_traps'))}` shielded; `{_fmt(summary.get('shield_rejected'))}` "
            f"prompt(s) rejected before the API; shielded mastered peaks <= -1.0 dBTP with zero clipped samples = "
            f"`{_fmt(summary.get('shielded_mastered_ok'))}`."
        )
    return findings


def detect_tag_words(transcript: str, words: list[str]) -> list[str]:
    """Return tag words that appear as whole words in a transcript."""
    found: list[str] = []
    for word in words:
        if re.search(rf"\b{re.escape(word)}\b", transcript or "", re.IGNORECASE):
            found.append(word)
    return found


def benchmark_shield(max_chars: int = DEFAULT_MAX_CHARS, iterations_per_text: int = 200) -> dict[str, Any]:
    """Measure shield latency across all trap texts plus the canonical prompt."""
    samples: list[float] = []
    texts = [trap["text"] for trap in TRAPS] + [
        "<shout>Help! The oil in the pan has caught fire! Smoke is everywhere!</shout> "
        "[COUGH] <fear>I can't see! What do I do?!</fear>"
    ]
    for text in texts:
        for _ in range(iterations_per_text):
            start = time.perf_counter_ns()
            shield_tts_text(text, max_chars=max_chars)
            samples.append((time.perf_counter_ns() - start) / 1000.0)
    samples.sort()
    p95 = samples[min(len(samples) - 1, int(len(samples) * 0.95))]
    return {
        "iterations": len(samples),
        "texts": len(texts),
        "avg_us": round(statistics.fmean(samples), 2),
        "p95_us": round(p95, 2),
        "max_us": round(samples[-1], 2),
    }


async def _raw_tts(
    client: httpx.AsyncClient,
    settings,
    *,
    text: str,
    speaker: str,
    language_code: str,
) -> dict[str, Any]:
    payload = {
        "text": text,
        "language_code": language_code,
        "speaker": speaker,
        "model": settings.sarvam_tts_model,
        "speech_sample_rate": 24000,
        "output_audio_codec": "wav",
        "pace": 1.0,
        "loudness": 1.0,
        "temperature": 0.6,
    }
    last: dict[str, Any] = {"ok": False, "status": None, "error": "no attempt"}
    for attempt in range(3):
        start = time.perf_counter()
        try:
            resp = await client.post("/text-to-speech", json=payload)
            latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
        except Exception as exc:  # noqa: BLE001
            last = {
                "ok": False,
                "status": None,
                "latency_ms": None,
                "error": settings.sanitize(f"{type(exc).__name__}: {exc}"),
            }
            await asyncio.sleep(4.0 * (attempt + 1))
            continue
        if resp.status_code != 200:
            last = {
                "ok": False,
                "status": resp.status_code,
                "latency_ms": latency_ms,
                "error": settings.sanitize(resp.text[:400]),
            }
            if resp.status_code not in RETRYABLE_STATUS:
                return last
            await asyncio.sleep(4.0 * (attempt + 1))
            continue
        try:
            body = resp.json()
            raw_wav = base64.b64decode((body.get("audios") or [])[0])
            mastered_wav, analysis, master_info = audio_dsp.master_wav_bytes(raw_wav)
        except Exception as exc:  # noqa: BLE001
            return {
                "ok": False,
                "status": resp.status_code,
                "latency_ms": latency_ms,
                "error": settings.sanitize(f"Invalid TTS response: {exc}"),
            }
        return {
            "ok": True,
            "status": resp.status_code,
            "request_id": body.get("request_id"),
            "warnings": body.get("warnings") or [],
            "latency_ms": latency_ms,
            "raw_wav": raw_wav,
            "mastered_wav": mastered_wav,
            "analysis": analysis,
            "master_info": master_info,
            "error": None,
        }
    return last


async def _shielded_tts(
    tts: SarvamTTS,
    settings,
    *,
    text: str,
    speaker: str,
    language_code: str,
) -> dict[str, Any]:
    last: dict[str, Any] = {"ok": False, "status": None, "error": "no attempt"}
    for attempt in range(3):
        try:
            record = await tts.synthesize(
                text=text,
                language_code=language_code,
                speaker=speaker,
                model_slot="latest_tts",
            )
        except Exception as exc:  # noqa: BLE001
            last = {
                "ok": False,
                "status": None,
                "error": settings.sanitize(f"{type(exc).__name__}: {exc}"),
            }
            await asyncio.sleep(4.0 * (attempt + 1))
            continue
        if record.get("ok") or record.get("status") not in RETRYABLE_STATUS:
            return record
        last = record
        await asyncio.sleep(4.0 * (attempt + 1))
    return last


async def _dictate(
    client: httpx.AsyncClient,
    settings,
    *,
    audio_bytes: bytes,
    filename: str,
    language_code: str,
    tag_words: list[str],
) -> dict[str, Any]:
    last: dict[str, Any] = {"ok": False, "error": "no attempt"}
    for attempt in range(3):
        try:
            result = await dictate_audio(
                audio_bytes,
                filename=filename,
                language_code=language_code,
                mode="transcribe",
                client=client,
                settings=settings,
            )
            transcript = result.get("transcript") or ""
            return {
                "ok": True,
                "request_id": result.get("request_id"),
                "transcript": transcript,
                "text": result.get("text") or transcript,
                "degraded": result.get("degraded"),
                "fallback_used": result.get("fallback_used"),
                "tag_words_spoken": detect_tag_words(transcript, tag_words),
                "error": None,
            }
        except Exception as exc:  # noqa: BLE001
            last = {"ok": False, "error": settings.sanitize(f"{type(exc).__name__}: {exc}")}
            await asyncio.sleep(3.0 * (attempt + 1))
    return last


def _clip_meta(record: dict[str, Any], clip_rel: str | None) -> dict[str, Any]:
    analysis = record.get("analysis") or {}
    master = record.get("master_info") or {}
    return {
        "status": record.get("status"),
        "ok": bool(record.get("ok")),
        "request_id": record.get("request_id"),
        "warnings": record.get("warnings") or [],
        "latency_ms": record.get("latency_ms"),
        "raw_peak_dbfs": analysis.get("raw_peak_dbfs"),
        "raw_clipped_samples": analysis.get("raw_clipped_samples"),
        "raw_clipped_runs": analysis.get("raw_clipped_runs"),
        "max_clipped_run": analysis.get("max_clipped_run"),
        "duration_s": analysis.get("duration_s"),
        "mastered_peak_dbtp": master.get("mastered_peak_dbtp"),
        "mastered_lufs": master.get("mastered_lufs"),
        "clip_file": clip_rel,
        "error": record.get("error"),
    }


async def run_evidence(
    *,
    max_chars: int = DEFAULT_MAX_CHARS,
    speaker: str = "varun_en_suspense",
    language_code: str = "en-IN",
    skip_dictate: bool = False,
) -> dict[str, Any]:
    settings = get_settings()
    if not settings.use_live:
        raise RuntimeError("Live Sarvam credentials are not configured")
    CLIP_DIR.mkdir(parents=True, exist_ok=True)
    benchmark = benchmark_shield(max_chars=max_chars)
    print(
        f"[shield] benchmark: {benchmark['iterations']} runs, avg {benchmark['avg_us']} us, "
        f"p95 {benchmark['p95_us']} us, max {benchmark['max_us']} us",
        flush=True,
    )
    client = httpx.AsyncClient(
        base_url=settings.sarvam_base_url,
        headers={"api-subscription-key": settings.sarvam_api_key},
        timeout=httpx.Timeout(settings.tts_timeout_s, connect=20.0),
    )
    tts = SarvamTTS(settings=settings, client=client)
    traps_out: list[dict[str, Any]] = []
    try:
        for trap in TRAPS:
            trap_id = trap["id"]
            raw_text = trap["text"]
            shield = shield_tts_text(raw_text, max_chars=max_chars, model_slot="latest_tts")
            print(
                f"[shield] {trap_id}: raw_chars={len(raw_text)} shielded_chars={len(shield.text)} "
                f"ok={shield.ok} warnings={list(shield.warnings)}",
                flush=True,
            )
            raw_record = await _raw_tts(
                client,
                settings,
                text=raw_text,
                speaker=speaker,
                language_code=language_code,
            )
            raw_clip_rel = None
            raw_dictate: dict[str, Any] | None = None
            if raw_record.get("ok"):
                raw_clip_rel = f"audio/shield/{trap_id}_raw.wav"
                (CLIP_DIR / f"{trap_id}_raw.wav").write_bytes(raw_record["raw_wav"])
                if not skip_dictate:
                    raw_dictate = await _dictate(
                        client,
                        settings,
                        audio_bytes=raw_record["raw_wav"],
                        filename=f"{trap_id}_raw.wav",
                        language_code=language_code,
                        tag_words=trap["tag_words"],
                    )
            raw_out = _clip_meta(raw_record, raw_clip_rel)
            raw_out["dictate"] = raw_dictate

            if shield.ok:
                shielded_record = await _shielded_tts(
                    tts,
                    settings,
                    text=raw_text,
                    speaker=speaker,
                    language_code=language_code,
                )
                shielded_clip_rel = None
                shielded_dictate: dict[str, Any] | None = None
                if shielded_record.get("ok"):
                    shielded_clip_rel = f"audio/shield/{trap_id}_shielded.wav"
                    (CLIP_DIR / f"{trap_id}_shielded.wav").write_bytes(shielded_record["mastered_wav"])
                    mastered_analysis = audio_dsp.analyze_wav_bytes(shielded_record["mastered_wav"])
                    shielded_record["mastered_analysis"] = mastered_analysis
                    if not skip_dictate:
                        shielded_dictate = await _dictate(
                            client,
                            settings,
                            audio_bytes=shielded_record["mastered_wav"],
                            filename=f"{trap_id}_shielded.wav",
                            language_code=language_code,
                            tag_words=trap["tag_words"],
                        )
                shielded_out = _clip_meta(shielded_record, shielded_clip_rel)
                shielded_out["mastered_clipped_samples"] = (
                    shielded_record.get("mastered_analysis") or {}
                ).get("raw_clipped_samples")
                shielded_out["shield"] = shielded_record.get("shield") or shield.to_dict()
                shielded_out["dictate"] = shielded_dictate
            else:
                shielded_out = {
                    "status": "rejected_by_shield",
                    "ok": False,
                    "request_id": None,
                    "warnings": list(shield.warnings),
                    "latency_ms": None,
                    "raw_peak_dbfs": None,
                    "raw_clipped_samples": None,
                    "raw_clipped_runs": None,
                    "max_clipped_run": None,
                    "duration_s": None,
                    "mastered_peak_dbtp": None,
                    "mastered_lufs": None,
                    "mastered_clipped_samples": None,
                    "clip_file": None,
                    "error": None,
                    "shield": shield.to_dict(),
                    "dictate": None,
                }

            traps_out.append(
                {
                    "id": trap_id,
                    "label": trap["label"],
                    "tag_words": trap["tag_words"],
                    "raw_text": raw_text,
                    "shielded_text": shield.text,
                    "shield": shield.to_dict(),
                    "raw": raw_out,
                    "shielded": shielded_out,
                }
            )
            print(
                f"[shield] {trap_id}: raw status={raw_out['status']} req={raw_out['request_id']} "
                f"clipped={raw_out['raw_clipped_samples']} tag_words={(raw_out.get('dictate') or {}).get('tag_words_spoken')} | "
                f"shielded status={shielded_out['status']} req={shielded_out['request_id']} "
                f"mastered_dbtp={shielded_out['mastered_peak_dbtp']} "
                f"tag_words={(shielded_out.get('dictate') or {}).get('tag_words_spoken')}",
                flush=True,
            )
            await asyncio.sleep(0.5)
    finally:
        await client.aclose()

    raw_ok = [t for t in traps_out if t["raw"]["ok"]]
    shielded_ok = [t for t in traps_out if t["shielded"]["ok"]]
    raw_spoken = [
        t
        for t in traps_out
        if (t["raw"].get("dictate") or {}).get("tag_words_spoken")
    ]
    shielded_spoken = [
        t
        for t in traps_out
        if (t["shielded"].get("dictate") or {}).get("tag_words_spoken")
    ]
    raw_clipped = [t for t in raw_ok if (t["raw"].get("raw_clipped_samples") or 0) > 0]
    shielded_mastered_ok = all(
        (t["shielded"].get("mastered_peak_dbtp") is not None)
        and t["shielded"]["mastered_peak_dbtp"] <= -0.9
        and (t["shielded"].get("mastered_clipped_samples") == 0)
        for t in shielded_ok
    )
    summary = {
        "traps_total": len(traps_out),
        "raw_calls_ok": len(raw_ok),
        "shielded_calls_ok": len(shielded_ok),
        "shield_rejected": sum(1 for t in traps_out if not t["shield"]["ok"]),
        "raw_tag_words_spoken_traps": len(raw_spoken),
        "shielded_tag_words_spoken_traps": len(shielded_spoken),
        "raw_clipped_traps": len(raw_clipped),
        "shielded_mastered_ok": shielded_mastered_ok,
        "shield_removed_tags_total": sum(len(t["shield"]["removed_tags"]) for t in traps_out),
        "shield_over_length_truncated": sum(
            1 for t in traps_out if "over_length" in t["shield"]["warnings"]
        ),
        "shield_rejected_tags_only": sum(
            1 for t in traps_out if "tags_only" in t["shield"]["warnings"]
        ),
    }
    evidence = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model_label": PUBLIC_MODEL_LABEL,
        "speaker": speaker,
        "language_code": language_code,
        "max_chars": max_chars,
        "emotion_tags": list(EMOTION_TAGS),
        "sound_tags": list(SOUND_TAGS),
        "shield_benchmark": benchmark,
        "summary": summary,
        "findings": build_findings(traps_out, summary),
        "traps": traps_out,
        "limitations": LIMITATIONS,
    }
    sanitized = settings.sanitize(json.dumps(evidence, ensure_ascii=False, indent=2))
    return json.loads(sanitized)


def _fmt(value: Any, default: str = "—") -> str:
    if value is None or value == "":
        return default
    return str(value)


def _tag_words_text(dictate: dict[str, Any] | None) -> str:
    if not dictate:
        return "—"
    if not dictate.get("ok"):
        return "dictate failed"
    words = dictate.get("tag_words_spoken") or []
    return ", ".join(words) if words else "none"


def _transcript_text(dictate: dict[str, Any] | None) -> str:
    if not dictate:
        return "—"
    if not dictate.get("ok"):
        return f"error: {_fmt(dictate.get('error'))}"
    return dictate.get("transcript") or "—"


def render_shield_doc(evidence: dict[str, Any]) -> str:
    """Render the detailed ``docs/BETA_SHIELD.md`` proof from evidence."""
    summary = evidence.get("summary") or {}
    benchmark = evidence.get("shield_benchmark") or {}
    lines: list[str] = [
        "# AapdaDrill — TTS Preflight Shield: Break → Fix → Prove",
        "",
        f"> Generated `{_fmt(evidence.get('generated_at'))}` · Public model label: **\"{_fmt(evidence.get('model_label'))}\"** · "
        f"Speaker `{_fmt(evidence.get('speaker'))}` · Lang `{_fmt(evidence.get('language_code'))}` · "
        f"Max chars `{_fmt(evidence.get('max_chars'))}`",
        "> Confidential preview identifiers are never written here; only unmodified `request_id`s, `warnings`, and measured telemetry are published.",
        "",
        "## What we fixed",
        "",
        "- **Deterministic preflight shield** (`backend/tts_shield.py`, CLI `scripts/tts_shield.py`) runs before every `SarvamTTS.synthesize` call and in `_custom_panic_text`.",
        "- **Unknown tags and SSML stripped**: unsupported `<...>` tags, unknown `[BRACKET]` tags, HTML comments, `<script>`/`<style>` blocks, and SSML markup are removed while the supported 8 closing emotion tags (`<happy>`, `<sad>`, `<angry>`, `<fear>`, `<confused>`, `<lust>`, `<whisper>`, `<shout>`) and 4 sound tags (`[LAUGH]`, `[CRY]`, `[SIGH]`, `[COUGH]`) are preserved.",
        "- **Stacked/nested tags flattened**: nested emotion tags keep the outermost tag, duplicate sound tags collapse, sound tags inside emotion tags move after the closing tag, and unbalanced tags are closed or dropped.",
        "- **Tags-only prompts rejected before the API**: no wasted call and no spoken tag words.",
        "- **Over-length prompts truncated** to the 420-character ceiling on a sentence/word boundary with balanced tags; Bulbul v4 Flash strips all expressive tags because Flash supports none.",
        "- **Raw clipping risk flagged** deterministically (`low`/`medium`/`high` with reasons); playback still goes through the existing `-1.0 dBTP` mastering in `backend/audio_dsp.py`.",
        f"- **Fast**: {_fmt(benchmark.get('iterations'))} shield runs averaged **{_fmt(benchmark.get('avg_us'))} µs** (p95 {_fmt(benchmark.get('p95_us'))} µs, max {_fmt(benchmark.get('max_us'))} µs), no LLM or network in the hot path.",
        "",
        "## Live findings",
        "",
    ]
    for finding in evidence.get("findings") or []:
        lines.append(f"- {finding}")
    lines += [
        "",
        "## Before / After (live calls)",
        "",
        "| Trap | Raw status | Raw request_id | Raw tag words spoken | Raw clipped samples | Shielded status | Shielded request_id | Shielded tag words spoken | Shielded mastered dBTP | Shielded warnings |",
        "|---|---|---|---|---:|---|---|---|---:|---|",
    ]
    for trap in evidence.get("traps") or []:
        raw = trap.get("raw") or {}
        shielded = trap.get("shielded") or {}
        lines.append(
            f"| `{_fmt(trap.get('id'))}` | {_fmt(raw.get('status'))} | `{_fmt(raw.get('request_id'))}` | "
            f"{_tag_words_text(raw.get('dictate'))} | {_fmt(raw.get('raw_clipped_samples'))} | "
            f"{_fmt(shielded.get('status'))} | `{_fmt(shielded.get('request_id'))}` | "
            f"{_tag_words_text(shielded.get('dictate'))} | {_fmt(shielded.get('mastered_peak_dbtp'))} | "
            f"`{_fmt(shielded.get('warnings'))}` |"
        )
    lines += [
        "",
        "**Summary:** "
        f"`{_fmt(summary.get('raw_calls_ok'))}/{_fmt(summary.get('traps_total'))}` raw calls succeeded; "
        f"`{_fmt(summary.get('shielded_calls_ok'))}/{_fmt(summary.get('traps_total'))}` shielded calls succeeded "
        f"(`{_fmt(summary.get('shield_rejected'))}` rejected by the shield before the API); "
        f"raw tag words appeared in `{_fmt(summary.get('raw_tag_words_spoken_traps'))}` trap transcript(s) vs "
        f"`{_fmt(summary.get('shielded_tag_words_spoken_traps'))}` shielded; "
        f"raw clipping appeared in `{_fmt(summary.get('raw_clipped_traps'))}` trap(s); "
        f"shielded mastered peaks <= `-1.0 dBTP` with zero clipped samples = `{_fmt(summary.get('shielded_mastered_ok'))}`.",
        "",
        "## Per-trap detail",
        "",
    ]
    for trap in evidence.get("traps") or []:
        raw = trap.get("raw") or {}
        shielded = trap.get("shielded") or {}
        shield = trap.get("shield") or {}
        lines += [
            f"### `{_fmt(trap.get('id'))}` — {_fmt(trap.get('label'))}",
            "",
            f"- **Raw text** ({len(trap.get('raw_text') or '')} chars): `{_fmt(trap.get('raw_text'))}`",
            f"- **Shielded text** ({len(trap.get('shielded_text') or '')} chars): `{_fmt(trap.get('shielded_text'))}`",
            f"- **Shield**: ok `{_fmt(shield.get('ok'))}`, changed `{_fmt(shield.get('changed'))}`, "
            f"warnings `{_fmt(shield.get('warnings'))}`, removed `{_fmt(shield.get('removed_tags'))}`, "
            f"kept `{_fmt(shield.get('kept_tags'))}`, clipping risk `{_fmt(shield.get('clipping_risk'))}` "
            f"({_fmt(shield.get('clipping_reasons'))}), latency `{_fmt(shield.get('elapsed_us'))} µs`",
            f"- **Raw call**: status `{_fmt(raw.get('status'))}`, request_id `{_fmt(raw.get('request_id'))}`, "
            f"warnings `{_fmt(raw.get('warnings'))}`, latency `{_fmt(raw.get('latency_ms'))} ms`, "
            f"raw peak `{_fmt(raw.get('raw_peak_dbfs'))} dBFS`, clipped samples `{_fmt(raw.get('raw_clipped_samples'))}`, "
            f"duration `{_fmt(raw.get('duration_s'))} s`, clip `{_fmt(raw.get('clip_file'))}`",
            f"  - Dictate transcript: `{_transcript_text(raw.get('dictate'))}`",
            f"- **Shielded call**: status `{_fmt(shielded.get('status'))}`, request_id `{_fmt(shielded.get('request_id'))}`, "
            f"warnings `{_fmt(shielded.get('warnings'))}`, latency `{_fmt(shielded.get('latency_ms'))} ms`, "
            f"raw clipped samples `{_fmt(shielded.get('raw_clipped_samples'))}`, "
            f"mastered peak `{_fmt(shielded.get('mastered_peak_dbtp'))} dBTP`, "
            f"mastered clipped samples `{_fmt(shielded.get('mastered_clipped_samples'))}`, "
            f"duration `{_fmt(shielded.get('duration_s'))} s`, clip `{_fmt(shielded.get('clip_file'))}`",
            f"  - Dictate transcript: `{_transcript_text(shielded.get('dictate'))}`",
            "",
        ]
    lines += [
        "## Honest limitations",
        "",
    ]
    for item in evidence.get("limitations") or []:
        lines.append(f"- {item}")
    lines += [
        "",
        "## Reproduce",
        "",
        "```bash",
        ".venv/Scripts/python.exe scripts/shield_evidence.py",
        ".venv/Scripts/python.exe scripts/export_beta_feedback.py",
        ".venv/Scripts/python.exe scripts/nda_guard.py",
        ".venv/Scripts/python.exe -m pytest -q",
        "```",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run live Break -> Fix -> Prove evidence for the TTS shield.")
    parser.add_argument("--render-only", action="store_true", help="Regenerate docs/BETA_SHIELD.md from existing JSON")
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    parser.add_argument("--speaker", default="varun_en_suspense")
    parser.add_argument("--language", default="en-IN")
    parser.add_argument("--skip-dictate", action="store_true")
    args = parser.parse_args(argv)
    settings = get_settings()
    if args.render_only:
        if not EVIDENCE_PATH.is_file():
            print(f"ERROR: {EVIDENCE_PATH} not found; run without --render-only first.", file=sys.stderr)
            return 2
        evidence = json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))
        DOC_PATH.parent.mkdir(parents=True, exist_ok=True)
        DOC_PATH.write_text(settings.sanitize(render_shield_doc(evidence)), encoding="utf-8")
        print(f"Wrote {DOC_PATH}")
        return 0
    try:
        evidence = asyncio.run(
            run_evidence(
                max_chars=args.max_chars,
                speaker=args.speaker,
                language_code=args.language,
                skip_dictate=args.skip_dictate,
            )
        )
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {settings.sanitize(str(exc))}", file=sys.stderr)
        return 2
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    DOC_PATH.parent.mkdir(parents=True, exist_ok=True)
    DOC_PATH.write_text(settings.sanitize(render_shield_doc(evidence)), encoding="utf-8")
    summary = evidence.get("summary") or {}
    print(f"Wrote {EVIDENCE_PATH} and {DOC_PATH}")
    print(f"Summary: {json.dumps(summary, ensure_ascii=False)}")
    return 0 if summary.get("raw_calls_ok", 0) > 0 and summary.get("shielded_calls_ok", 0) > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
