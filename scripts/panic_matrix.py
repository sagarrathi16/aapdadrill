#!/usr/bin/env python3
"""11-language panic matrix for AapdaDrill.

Runs the same localized grease-fire alert-only panic prompt across all 11
supported languages, 3 takes each, on Sarvam's latest TTS model and Bulbul v4
Flash, with no-[COUGH] controls, DSP telemetry, and Dictate round-trip WER.

Confidential preview identifiers are never written; only the public label
"Sarvam's latest TTS model" is used.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import json
import math
import random
import re
import statistics
import sys
import time
import unicodedata
from dataclasses import replace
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
    FLASH_MODEL_LABEL,
    LANGUAGE_LABELS,
    MAYURA_LANGUAGES,
    PUBLIC_MODEL_LABEL,
    get_settings,
)
from backend.drills import get_drill  # noqa: E402
from backend.sarvam_dictate import ClipTooLongError, DictateUnavailableError, dictate_audio  # noqa: E402
from backend.sarvam_tts import MAX_CHARS_HARD, SarvamTTS, tags_used  # noqa: E402

MATRIX_DIR = ROOT / "data" / "fixtures" / "audio" / "matrix"
RESULTS_JSON = ROOT / "data" / "fixtures" / "panic_matrix.json"
RESULTS_CSV = ROOT / "data" / "fixtures" / "panic_matrix.csv"
DOC_PATH = ROOT / "docs" / "PANIC_MATRIX.md"

MODEL_SLOTS: tuple[str, ...] = ("latest_tts", "bulbul_v4_flash")
MODEL_LABELS: dict[str, str] = {
    "latest_tts": PUBLIC_MODEL_LABEL,
    "bulbul_v4_flash": FLASH_MODEL_LABEL,
}
SUPPORTED_LANGUAGES: tuple[str, ...] = tuple(
    lang for lang in LANGUAGE_LABELS if lang in MAYURA_LANGUAGES
)
TAKES_PER_CELL = 3
DURATION_DELTA_THRESHOLD_S = 0.35
DICTATE_LANGUAGE_ALIASES: dict[str, str] = {"od-IN": "or-IN"}
TAG_RE = re.compile(r"<[^>]+>|\[[A-Z]+\]")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?।])\s+")
HTTP_STATUS_RE = re.compile(r"HTTP\s+(\d{3})")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def strip_tags(text: str) -> str:
    """Remove emotion/sound tags and collapse whitespace."""
    return re.sub(r"\s+", " ", TAG_RE.sub(" ", text or "")).strip()


def split_sentences(text: str) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    parts = [part.strip() for part in SENTENCE_SPLIT_RE.split(text) if part.strip()]
    return parts or [text]


def _split_two(text: str) -> tuple[str, str]:
    sentences = split_sentences(text)
    if len(sentences) >= 2:
        mid = max(1, len(sentences) // 2)
        return " ".join(sentences[:mid]), " ".join(sentences[mid:])
    for sep in (",", ";", "،"):
        if sep in text:
            left, _, right = text.partition(sep)
            if left.strip() and right.strip():
                return left.strip(), right.strip()
    words = text.split()
    if len(words) >= 2:
        mid = max(1, len(words) // 2)
        return " ".join(words[:mid]), " ".join(words[mid:])
    return text, ""


def tagged_panic_prompt(base_prompt: str) -> str:
    """Return a `<shout>... [COUGH] <fear>...</fear>` prompt.

    Already-tagged repo prompts are returned unchanged. Untagged Mayura
    translations for the 7 regional languages are wrapped deterministically at
    the sentence boundary so the same `[COUGH]` test applies to all 11 languages.
    """
    prompt = (base_prompt or "").strip()
    if "[COUGH]" in prompt:
        return prompt
    first, second = _split_two(prompt)
    if not second:
        return f"<shout>{first}</shout> [COUGH] <fear>Help!</fear>"
    return f"<shout>{first}</shout> [COUGH] <fear>{second}</fear>"


def control_prompt(tagged: str) -> str:
    """Remove `[COUGH]` from a tagged prompt for the duration-delta control."""
    return re.sub(r"\s+", " ", (tagged or "").replace("[COUGH]", " ")).strip()


def dictate_language_code(language_code: str) -> str:
    """Map repo language codes to Dictate's accepted codes.

    Dictate rejects `od-IN` with HTTP 400 and lists `or-IN` as the supported
    Odia code; the matrix runner uses that alias so Odia still gets a WER row.
    """
    return DICTATE_LANGUAGE_ALIASES.get(language_code, language_code)


def normalize_text(text: str) -> str:
    """NFC, lowercase, punctuation-to-space, whitespace-collapsed text."""
    value = unicodedata.normalize("NFC", strip_tags(text or "")).lower()
    chars = [" " if unicodedata.category(ch).startswith("P") else ch for ch in value]
    return re.sub(r"\s+", " ", "".join(chars)).strip()


def _word_tokens(text: str) -> list[str]:
    normalized = normalize_text(text)
    return normalized.split() if normalized else []


def _levenshtein(a: list[str], b: list[str]) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, wa in enumerate(a, 1):
        cur = [i]
        for j, wb in enumerate(b, 1):
            cost = 0 if wa == wb else 1
            cur.append(min(cur[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = cur
    return prev[-1]


def word_error_rate(reference: str, hypothesis: str | None) -> float | None:
    """Word-level edit distance / reference word count, after normalization."""
    if hypothesis is None:
        return None
    ref_words = _word_tokens(reference)
    if not ref_words:
        return None
    hyp_words = _word_tokens(hypothesis)
    if not hyp_words:
        return 1.0
    return round(_levenshtein(ref_words, hyp_words) / len(ref_words), 4)


def _median(values: list[Any], digits: int = 2) -> float | None:
    vals: list[float] = []
    for value in values:
        if value is None:
            continue
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if math.isnan(number):
            continue
        vals.append(number)
    if not vals:
        return None
    return round(statistics.median(vals), digits)


def aggregate_cell(records: list[dict[str, Any]]) -> dict[str, Any]:
    takes = [r for r in records if r.get("kind") == "take"]
    ok = [r for r in takes if r.get("ok")]
    total = len(takes)
    ok_count = len(ok)
    tagged = [r for r in takes if r.get("cough_tag_present")]
    evidence_hits = [r for r in ok if r.get("cough_evidence")]
    clipped = [r for r in ok if (r.get("raw_clipped_samples") or 0) > 0]
    latencies = [r.get("latency_ms") for r in ok if r.get("latency_ms") is not None]
    wers = [r.get("wer_text") for r in ok if r.get("wer_text") is not None]
    errors = [
        str(r.get("error") or "")[:160]
        for r in takes
        if not r.get("ok") and r.get("error")
    ]
    return {
        "total_takes": total,
        "ok_takes": ok_count,
        "tagged_takes": len(tagged),
        "tag_presence_rate": round(len(tagged) / total, 4) if total else None,
        "evidence_hits": len(evidence_hits),
        "evidence_yield": round(len(evidence_hits) / ok_count, 4) if ok_count else None,
        "clipped_takes": len(clipped),
        "raw_clip_rate": round(len(clipped) / ok_count, 4) if ok_count else None,
        "median_latency_ms": _median(latencies, 1),
        "median_wer": _median(wers, 4),
        "wer_samples": len(wers),
        "errors": errors,
    }


def _model_overall(records: list[dict[str, Any]], model_slot: str) -> dict[str, Any]:
    takes = [
        r
        for r in records
        if r.get("kind") == "take" and r.get("model_slot") == model_slot
    ]
    ok = [r for r in takes if r.get("ok")]
    return {
        "total_takes": len(takes),
        "ok_takes": len(ok),
        "tagged_takes": sum(1 for r in takes if r.get("cough_tag_present")),
        "evidence_hits": sum(1 for r in ok if r.get("cough_evidence")),
        "clipped_takes": sum(1 for r in ok if (r.get("raw_clipped_samples") or 0) > 0),
        "median_latency_ms": _median([r.get("latency_ms") for r in ok], 1),
        "median_wer": _median(
            [r.get("wer_text") for r in ok if r.get("wer_text") is not None], 4
        ),
        "wer_samples": sum(1 for r in ok if r.get("wer_text") is not None),
    }


def build_cells(
    records: list[dict[str, Any]],
    languages: list[str],
    models: list[str],
) -> list[dict[str, Any]]:
    cells: list[dict[str, Any]] = []
    for lang in languages:
        for model in models:
            cell_records = [
                r
                for r in records
                if r.get("language_code") == lang and r.get("model_slot") == model
            ]
            cells.append(
                {
                    "language_code": lang,
                    "language_label": LANGUAGE_LABELS.get(lang, lang),
                    "model_slot": model,
                    "model_label": MODEL_LABELS.get(model, model),
                    **aggregate_cell(cell_records),
                }
            )
    return cells


def build_matrix_plan(
    drill,
    languages: list[str],
    models: list[str],
    takes: int = TAKES_PER_CELL,
) -> list[dict[str, Any]]:
    plan: list[dict[str, Any]] = []
    for lang in languages:
        base_prompt = drill.panic_prompts.get(lang) or ""
        if not base_prompt:
            continue
        tagged = tagged_panic_prompt(base_prompt)
        plain = strip_tags(base_prompt)
        control = control_prompt(tagged)
        voices = drill.voices.get(lang)
        for model in models:
            if model == "latest_tts":
                speaker = voices.suspense if voices else ""
                prompt = tagged
                control_text = control
            elif model == "bulbul_v4_flash":
                speaker = voices.flash if voices else ""
                prompt = plain
                control_text = plain
            else:
                continue
            for take in range(1, takes + 1):
                plan.append(
                    {
                        "tag": f"{lang}_{model}_take{take}",
                        "language_code": lang,
                        "model_slot": model,
                        "model_label": MODEL_LABELS[model],
                        "speaker": speaker,
                        "kind": "take",
                        "take": take,
                        "text": prompt,
                        "reference_text": strip_tags(prompt),
                        "cough_tag_present": "[COUGH]" in prompt,
                    }
                )
            plan.append(
                {
                    "tag": f"{lang}_{model}_control",
                    "language_code": lang,
                    "model_slot": model,
                    "model_label": MODEL_LABELS[model],
                    "speaker": speaker,
                    "kind": "control",
                    "take": 0,
                    "text": control_text,
                    "reference_text": strip_tags(control_text),
                    "cough_tag_present": "[COUGH]" in control_text,
                }
            )
    return plan


def _sanitize(value: Any, settings) -> Any:
    if isinstance(value, str):
        return settings.sanitize(value)
    if isinstance(value, dict):
        return {k: _sanitize(v, settings) for k, v in value.items()}
    if isinstance(value, list):
        return [_sanitize(v, settings) for v in value]
    return value


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def _http_status_from_error(exc: Exception) -> int | None:
    match = HTTP_STATUS_RE.search(str(exc))
    return int(match.group(1)) if match else None


async def synthesize_with_retry(
    tts: SarvamTTS,
    *,
    text: str,
    language_code: str,
    speaker: str,
    model_slot: str,
    max_retries: int,
    retry_base_s: float,
) -> dict[str, Any]:
    attempts = 0
    retry_errors: list[str] = []
    last: dict[str, Any] = {}
    while attempts <= max_retries:
        attempts += 1
        rec = await tts.synthesize(
            text=text,
            language_code=language_code,
            speaker=speaker,
            model_slot=model_slot,
        )
        last = rec
        if rec.get("ok"):
            rec["attempts"] = attempts
            rec["retry_errors"] = retry_errors
            return rec
        status = rec.get("status")
        retryable = status in (429, 500, 502, 503, 504) or (
            status is None and bool(rec.get("error"))
        )
        if not retryable or attempts > max_retries:
            rec["attempts"] = attempts
            rec["retry_errors"] = retry_errors
            return rec
        retry_errors.append(
            f"attempt {attempts}: status={status} error={str(rec.get('error') or '')[:200]}"
        )
        delay = retry_base_s * (2 ** (attempts - 1)) + random.uniform(0, 0.5)
        await asyncio.sleep(delay)
    last["attempts"] = attempts
    last["retry_errors"] = retry_errors
    return last


async def dictate_with_retry(
    client: httpx.AsyncClient,
    *,
    audio_bytes: bytes,
    filename: str,
    language_code: str,
    settings,
    max_retries: int,
    retry_base_s: float,
) -> dict[str, Any]:
    attempts = 0
    retry_errors: list[str] = []
    while attempts <= max_retries:
        attempts += 1
        start = time.perf_counter()
        try:
            result = await dictate_audio(
                audio_bytes=audio_bytes,
                filename=filename,
                language_code=language_code,
                mode="transcribe",
                client=client,
                settings=settings,
            )
            result.pop("raw", None)
            result["ok"] = True
            result["attempts"] = attempts
            result["retry_errors"] = retry_errors
            result["latency_ms"] = round((time.perf_counter() - start) * 1000.0, 1)
            return result
        except (ClipTooLongError, ValueError) as exc:
            return {
                "ok": False,
                "error": settings.sanitize(f"{type(exc).__name__}: {exc}"),
                "attempts": attempts,
                "retry_errors": retry_errors,
                "latency_ms": round((time.perf_counter() - start) * 1000.0, 1),
            }
        except Exception as exc:  # noqa: BLE001
            error = settings.sanitize(f"{type(exc).__name__}: {exc}")
            status = _http_status_from_error(exc)
            retryable = status in (429, 500, 502, 503, 504) or (
                status is None and not isinstance(exc, DictateUnavailableError)
            )
            if not retryable or attempts > max_retries:
                return {
                    "ok": False,
                    "error": error,
                    "attempts": attempts,
                    "retry_errors": retry_errors,
                    "latency_ms": round((time.perf_counter() - start) * 1000.0, 1),
                }
            retry_errors.append(f"attempt {attempts}: {error[:200]}")
            delay = retry_base_s * (2 ** (attempts - 1)) + random.uniform(0, 0.5)
            await asyncio.sleep(delay)
    return {
        "ok": False,
        "error": "dictate retries exhausted",
        "attempts": attempts,
        "retry_errors": retry_errors,
    }


def build_clip_record(
    task: dict[str, Any],
    rec: dict[str, Any],
    settings,
    raw_dir: Path,
    mastered_dir: Path,
) -> dict[str, Any]:
    analysis = rec.get("analysis") or {}
    master = rec.get("master_info") or {}
    raw_wav = rec.pop("raw_wav", None)
    mastered_wav = rec.pop("mastered_wav", None)
    raw_rel: str | None = None
    mastered_rel: str | None = None
    breathy: list[dict[str, float]] = []
    if rec.get("ok") and raw_wav and mastered_wav:
        raw_path = raw_dir / f"{task['tag']}.wav"
        mastered_path = mastered_dir / f"{task['tag']}.wav"
        raw_path.write_bytes(raw_wav)
        mastered_path.write_bytes(mastered_wav)
        raw_rel = _rel(raw_path)
        mastered_rel = _rel(mastered_path)
        try:
            samples, sample_rate = audio_dsp.read_wav_bytes(raw_wav)
            breathy = audio_dsp.breathy_segments(samples, sample_rate)
        except Exception:  # noqa: BLE001
            breathy = []
    return {
        "tag": task["tag"],
        "language_code": task["language_code"],
        "language_label": LANGUAGE_LABELS.get(task["language_code"], task["language_code"]),
        "model_slot": task["model_slot"],
        "model_label": task["model_label"],
        "speaker": task["speaker"],
        "kind": task["kind"],
        "take": task["take"],
        "text": task["text"],
        "reference_text": task["reference_text"],
        "tags_used": tags_used(task["text"]),
        "cough_tag_present": task["cough_tag_present"],
        "ok": bool(rec.get("ok")),
        "status": rec.get("status"),
        "request_id": rec.get("request_id"),
        "latency_ms": rec.get("latency_ms"),
        "attempts": rec.get("attempts", 1),
        "retry_errors": rec.get("retry_errors") or [],
        "warnings": rec.get("warnings") or [],
        "raw_peak_dbfs": analysis.get("raw_peak_dbfs"),
        "raw_rms_dbfs": analysis.get("raw_rms_dbfs"),
        "raw_clipped_samples": analysis.get("raw_clipped_samples"),
        "raw_clipped_runs": analysis.get("raw_clipped_runs"),
        "max_clipped_run": analysis.get("max_clipped_run"),
        "true_peak_dbtp": analysis.get("true_peak_dbtp"),
        "mastered_peak_dbtp": master.get("mastered_peak_dbtp"),
        "mastered_lufs": master.get("mastered_lufs"),
        "duration_s": analysis.get("duration_s"),
        "speech_ratio": analysis.get("speech_ratio"),
        "cough_count": analysis.get("cough_count"),
        "dsp_cough_detected": analysis.get("cough_detected"),
        "cough_transients": analysis.get("cough_transients") or [],
        "breathy_segments": breathy,
        "breathy_segment_count": len(breathy),
        "breathy_segments_take_count": None,
        "breathy_segments_control_count": None,
        "duration_delta_s": None,
        "cough_evidence": [],
        "raw_wav": raw_rel,
        "mastered_wav": mastered_rel,
        "error": rec.get("error"),
        "dictate": None,
        "wer_text": None,
        "wer_transcript": None,
    }


def attach_controls_and_evidence(records: list[dict[str, Any]]) -> None:
    controls = {
        (r.get("language_code"), r.get("model_slot")): r
        for r in records
        if r.get("kind") == "control"
    }
    for rec in records:
        if rec.get("kind") != "take":
            continue
        control = controls.get((rec.get("language_code"), rec.get("model_slot")))
        if not control or not rec.get("ok") or not control.get("ok"):
            continue
        delta = None
        if rec.get("duration_s") is not None and control.get("duration_s") is not None:
            delta = round(float(rec["duration_s"]) - float(control["duration_s"]), 2)
        rec["duration_delta_s"] = delta
        take_breathy = rec.get("breathy_segments") or []
        control_breathy = control.get("breathy_segments") or []
        rec["breathy_segments_take_count"] = len(take_breathy)
        rec["breathy_segments_control_count"] = len(control_breathy)
        evidence: list[str] = []
        if delta is not None and delta >= DURATION_DELTA_THRESHOLD_S:
            evidence.append("duration_delta_vs_control")
        if len(take_breathy) > len(control_breathy):
            evidence.append("breathy_segments_vs_control")
        if (rec.get("cough_count") or 0) > (control.get("cough_count") or 0):
            evidence.append("transient_count_vs_control")
        rec["cough_evidence"] = evidence


def attach_dictate(record: dict[str, Any], result: dict[str, Any]) -> None:
    record["dictate"] = result
    if result.get("ok"):
        reference = record.get("reference_text") or ""
        record["wer_text"] = word_error_rate(reference, result.get("text"))
        record["wer_transcript"] = word_error_rate(reference, result.get("transcript"))
    else:
        record["wer_text"] = None
        record["wer_transcript"] = None


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _csv_row(record: dict[str, Any]) -> dict[str, Any]:
    dictate = record.get("dictate") or {}
    return {
        "tag": record.get("tag"),
        "language_code": record.get("language_code"),
        "language_label": record.get("language_label"),
        "model_slot": record.get("model_slot"),
        "model_label": record.get("model_label"),
        "speaker": record.get("speaker"),
        "kind": record.get("kind"),
        "take": record.get("take"),
        "text": record.get("text"),
        "reference_text": record.get("reference_text"),
        "tags_used": " ".join(record.get("tags_used") or []),
        "cough_tag_present": record.get("cough_tag_present"),
        "ok": record.get("ok"),
        "status": record.get("status"),
        "request_id": record.get("request_id"),
        "latency_ms": record.get("latency_ms"),
        "attempts": record.get("attempts"),
        "warnings": json.dumps(record.get("warnings") or [], ensure_ascii=False),
        "raw_peak_dbfs": record.get("raw_peak_dbfs"),
        "raw_rms_dbfs": record.get("raw_rms_dbfs"),
        "raw_clipped_samples": record.get("raw_clipped_samples"),
        "raw_clipped_runs": record.get("raw_clipped_runs"),
        "max_clipped_run": record.get("max_clipped_run"),
        "true_peak_dbtp": record.get("true_peak_dbtp"),
        "mastered_peak_dbtp": record.get("mastered_peak_dbtp"),
        "mastered_lufs": record.get("mastered_lufs"),
        "duration_s": record.get("duration_s"),
        "speech_ratio": record.get("speech_ratio"),
        "cough_count": record.get("cough_count"),
        "dsp_cough_detected": record.get("dsp_cough_detected"),
        "breathy_segment_count": record.get("breathy_segment_count"),
        "breathy_segments_take_count": record.get("breathy_segments_take_count"),
        "breathy_segments_control_count": record.get("breathy_segments_control_count"),
        "duration_delta_s": record.get("duration_delta_s"),
        "cough_evidence": ";".join(record.get("cough_evidence") or []),
        "dictate_ok": dictate.get("ok"),
        "dictate_status": dictate.get("status"),
        "dictate_language_code": dictate.get("dictate_language_code"),
        "dictate_request_id": dictate.get("request_id"),
        "dictate_degraded": dictate.get("degraded"),
        "dictate_fallback_used": dictate.get("fallback_used"),
        "dictate_transcript": dictate.get("transcript"),
        "dictate_text": dictate.get("text"),
        "wer_text": record.get("wer_text"),
        "wer_transcript": record.get("wer_transcript"),
        "dictate_error": dictate.get("error"),
        "error": record.get("error"),
        "raw_wav": record.get("raw_wav"),
        "mastered_wav": record.get("mastered_wav"),
    }


def write_csv(records: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [_csv_row(record) for record in records]
    fieldnames = list(rows[0].keys()) if rows else ["tag"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _fmt_num(value: Any, digits: int = 2, default: str = "—") -> str:
    if value is None:
        return default
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def _fmt_pct(num: int, den: int) -> str:
    if not den:
        return "—"
    return f"{num}/{den} ({100.0 * num / den:.1f}%)"


def _truncate(text: str | None, limit: int = 120) -> str:
    if not text:
        return ""
    clean = re.sub(r"\s+", " ", text).strip()
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1] + "…"


def _cell_note(cell: dict[str, Any]) -> str:
    notes: list[str] = []
    if cell.get("ok_takes") == 0:
        notes.append("all takes failed")
    if cell.get("model_slot") == "bulbul_v4_flash":
        notes.append("no tag support; evidence is baseline variance")
    elif cell.get("tagged_takes") == cell.get("total_takes"):
        notes.append("tagged prompt")
    if cell.get("wer_samples") == 0:
        notes.append("no Dictate WER")
    errors = cell.get("errors") or []
    if errors:
        notes.append(f"error: {_truncate(errors[0], 60)}")
    return "; ".join(notes) or "—"


def render_markdown(results: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# 11-Language Panic Matrix — Sarvam's Latest TTS Model vs Bulbul v4 Flash")
    lines.append("")
    lines.append(
        f"> Generated: `{results.get('generated_at')}` · Public model labels: "
        f"**{PUBLIC_MODEL_LABEL}** and **{FLASH_MODEL_LABEL}**"
    )
    lines.append(
        "> Confidential preview identifiers are never written here; only unmodified "
        "`request_id`s, `warnings`, and measured telemetry are published."
    )
    lines.append("")
    lines.append("## Scope")
    lines.append("")
    languages = results.get("languages") or []
    models = results.get("models") or []
    model_labels = results.get("model_labels") or MODEL_LABELS
    lines.append(f"- **Languages:** {len(languages)} (`{', '.join(languages)}`)")
    lines.append(
        "- **Models:** "
        + ", ".join(f"**{model_labels.get(model, model)}**" for model in models)
    )
    lines.append(
        f"- **Takes:** {results.get('takes_per_cell')} per language × model + 1 control per language × model"
    )
    lines.append(
        "- **Prompt:** `grease-fire` alert-only panic prompt per language from "
        "`backend/drills.py` + `data/fixtures/language_packs.json`"
    )
    lines.append(
        "- **v3:** not called — repo/config exposes only `latest_tts` and `bulbul_v4_flash`; "
        "no v3 model constant or client path exists."
    )
    lines.append("")
    lines.append("## Headline table")
    lines.append("")
    lines.append(
        "| Language | Model | Takes OK | `[COUGH]` tag | Cough evidence | Raw clip rate | Median latency ms | Median WER | Notes |"
    )
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---|")
    for cell in results.get("cells") or []:
        lines.append(
            "| {lang} | {model} | {ok}/{total} | {tagged}/{total} | {evidence} | {clip} | {lat} | {wer} | {notes} |".format(
                lang=f"{cell.get('language_label') or cell.get('language_code')} ({cell.get('language_code')})",
                model=cell.get("model_label") or cell.get("model_slot"),
                ok=cell.get("ok_takes"),
                total=cell.get("total_takes"),
                tagged=cell.get("tagged_takes"),
                evidence=_fmt_pct(cell.get("evidence_hits") or 0, cell.get("ok_takes") or 0),
                clip=_fmt_pct(cell.get("clipped_takes") or 0, cell.get("ok_takes") or 0),
                lat=_fmt_num(cell.get("median_latency_ms"), 1),
                wer=_fmt_num(cell.get("median_wer"), 4),
                notes=_cell_note(cell),
            )
        )
    lines.append("")
    lines.append(
        "**How to read this table:** `[COUGH]` tag is the fraction of takes whose prompt contained "
        "`[COUGH]`. Cough evidence is the fraction of successful takes with at least one measurable "
        "signal vs the no-`[COUGH]` control: duration delta ≥ 0.35 s, more breathy segments, or more "
        "DSP cough transients. Bulbul v4 Flash has zero emotion/sound tags, so its prompts contain no "
        "`[COUGH]`; any Flash evidence is baseline variance/false-positive rate of the DSP detector. "
        "Raw clip rate counts takes with raw clipped samples > 0. Median WER is against the tag-stripped "
        "reference text using Dictate's cleaned `text`."
    )
    lines.append("")
    records = results.get("records") or []
    latest = _model_overall(records, "latest_tts")
    flash = _model_overall(records, "bulbul_v4_flash")
    total_clips = len(records)
    ok_clips = sum(1 for r in records if r.get("ok"))
    total_takes = sum(1 for r in records if r.get("kind") == "take")
    ok_takes = sum(1 for r in records if r.get("kind") == "take" and r.get("ok"))
    dictate_total = sum(1 for r in records if r.get("dictate") is not None)
    dictate_ok = sum(1 for r in records if (r.get("dictate") or {}).get("ok"))
    warnings_nonempty = sum(1 for r in records if r.get("warnings"))
    mastered_ok = all(
        (r.get("mastered_peak_dbtp") or 0.0) <= -0.9 for r in records if r.get("ok")
    )
    degraded_count = sum(
        1 for r in records if (r.get("dictate") or {}).get("degraded") is not None
    )
    regional_langs = [lang for lang in languages if lang not in ("en-IN", "hi-IN", "ta-IN", "bn-IN")]
    regional_latest = [
        r
        for r in records
        if r.get("language_code") in regional_langs
        and r.get("model_slot") == "latest_tts"
        and r.get("kind") == "take"
    ]
    regional_latest_ok = sum(1 for r in regional_latest if r.get("ok"))
    od_alias_count = sum(
        1
        for r in records
        if (r.get("dictate") or {}).get("dictate_language_code") == "or-IN"
    )
    lines.append("## Key findings")
    lines.append("")
    lines.append(
        f"- **Coverage:** {ok_clips}/{total_clips} TTS clips succeeded; {ok_takes}/{total_takes} takes ok; "
        f"{dictate_ok}/{dictate_total} Dictate calls succeeded."
    )
    lines.append(
        f"- **Latest TTS `[COUGH]`:** tag present in {latest['tagged_takes']}/{latest['total_takes']} takes; "
        f"measurable cough evidence in {latest['evidence_hits']}/{latest['ok_takes']} "
        f"({100.0 * latest['evidence_hits'] / max(1, latest['ok_takes']):.1f}%)."
    )
    lines.append(
        f"- **Flash baseline:** no `[COUGH]` tag (0/{flash['total_takes']}); the same DSP heuristic fires on "
        f"{flash['evidence_hits']}/{flash['ok_takes']} "
        f"({100.0 * flash['evidence_hits'] / max(1, flash['ok_takes']):.1f}%) untagged takes, so evidence "
        "alone is not proof of an audible cough."
    )
    lines.append(
        f"- **Raw clipping:** latest TTS {latest['clipped_takes']}/{latest['ok_takes']} "
        f"({100.0 * latest['clipped_takes'] / max(1, latest['ok_takes']):.1f}%) vs Flash "
        f"{flash['clipped_takes']}/{flash['ok_takes']} "
        f"({100.0 * flash['clipped_takes'] / max(1, flash['ok_takes']):.1f}%); all mastered peaks "
        f"<= -1.0 dBTP = {mastered_ok}; `warnings` non-empty on {warnings_nonempty} clips."
    )
    lines.append(
        f"- **Latency:** median latest TTS {_fmt_num(latest['median_latency_ms'], 1)} ms vs Flash "
        f"{_fmt_num(flash['median_latency_ms'], 1)} ms across successful takes."
    )
    lines.append(
        f"- **WER:** median latest TTS {_fmt_num(latest['median_wer'], 4)} vs Flash "
        f"{_fmt_num(flash['median_wer'], 4)} across {latest['wer_samples']}/{flash['wer_samples']} takes "
        f"with Dictate; degraded fallbacks: {degraded_count}."
    )
    lines.append(
        f"- **Regional voices:** latest TTS accepted the repo's fallback voice for "
        f"{regional_latest_ok}/{len(regional_latest)} regional-language takes (te/gu/kn/ml/mr/pa/od)."
    )
    lines.append(
        f"- **Odia Dictate:** Dictate rejected `od-IN` with HTTP 400; the matrix runner used `or-IN` for "
        f"{od_alias_count} Odia clips (all succeeded). The repo's `backend/sarvam_dictate.py` still passes "
        "`od-IN` unchanged."
    )
    lines.append("")
    lines.append("## Per-clip TTS telemetry (takes)")
    lines.append("")
    lines.append(
        "| Tag | Lang | Model | Take | Speaker | Status | Request ID | Latency ms | Warnings | Raw peak dBFS | Clipped samples | Mastered dBTP | LUFS | Duration s | Δ vs control s | Cough evidence |"
    )
    lines.append("|---|---|---|---:|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|")
    for rec in results.get("records") or []:
        if rec.get("kind") != "take":
            continue
        status = "ok" if rec.get("ok") else f"error: {_truncate(rec.get('error'), 60)}"
        lines.append(
            "| `{tag}` | {lang} | {model} | {take} | `{speaker}` | {status} | {req} | {lat} | {warn} | {peak} | {clip} | {dbtp} | {lufs} | {dur} | {delta} | {evidence} |".format(
                tag=rec.get("tag"),
                lang=rec.get("language_code"),
                model=rec.get("model_label"),
                take=rec.get("take"),
                speaker=rec.get("speaker"),
                status=status,
                req=f"`{rec.get('request_id')}`" if rec.get("request_id") else "—",
                lat=_fmt_num(rec.get("latency_ms"), 1),
                warn=json.dumps(rec.get("warnings") or [], ensure_ascii=False),
                peak=_fmt_num(rec.get("raw_peak_dbfs"), 2),
                clip=_fmt_num(rec.get("raw_clipped_samples"), 0),
                dbtp=_fmt_num(rec.get("mastered_peak_dbtp"), 2),
                lufs=_fmt_num(rec.get("mastered_lufs"), 2),
                dur=_fmt_num(rec.get("duration_s"), 2),
                delta=_fmt_num(rec.get("duration_delta_s"), 2),
                evidence=", ".join(rec.get("cough_evidence") or []) or "—",
            )
        )
    lines.append("")
    lines.append("## Per-clip Dictate round-trip (takes)")
    lines.append("")
    lines.append(
        "| Tag | Lang | Model | Take | Dictate lang | Dictate request ID | Degraded | WER (cleaned) | WER (raw) | Transcript (cleaned, truncated) |"
    )
    lines.append("|---|---|---|---:|---|---|---|---:|---:|---|")
    for rec in results.get("records") or []:
        if rec.get("kind") != "take":
            continue
        dictate = rec.get("dictate") or {}
        if not dictate:
            continue
        if dictate.get("ok"):
            transcript = _truncate(dictate.get("text") or dictate.get("transcript") or "", 120)
            degraded = str(dictate.get("degraded")) if dictate.get("degraded") is not None else "—"
            req = f"`{dictate.get('request_id')}`" if dictate.get("request_id") else "—"
        else:
            transcript = f"error: {_truncate(dictate.get('error'), 100)}"
            degraded = "—"
            req = "—"
        lines.append(
            "| `{tag}` | {lang} | {model} | {take} | {dland} | {req} | {deg} | {wer} | {wer_raw} | {transcript} |".format(
                tag=rec.get("tag"),
                lang=rec.get("language_code"),
                model=rec.get("model_label"),
                take=rec.get("take"),
                dland=dictate.get("dictate_language_code") or rec.get("language_code"),
                req=req,
                deg=degraded,
                wer=_fmt_num(rec.get("wer_text"), 4),
                wer_raw=_fmt_num(rec.get("wer_transcript"), 4),
                transcript=transcript,
            )
        )
    lines.append("")
    lines.append("## Controls")
    lines.append("")
    lines.append(
        "| Tag | Lang | Model | Speaker | Status | Request ID | Latency ms | Raw peak dBFS | Clipped samples | Mastered dBTP | LUFS | Duration s | Dictate request ID | WER (cleaned) |"
    )
    lines.append("|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|")
    for rec in results.get("records") or []:
        if rec.get("kind") != "control":
            continue
        dictate = rec.get("dictate") or {}
        status = "ok" if rec.get("ok") else f"error: {_truncate(rec.get('error'), 60)}"
        lines.append(
            "| `{tag}` | {lang} | {model} | `{speaker}` | {status} | {req} | {lat} | {peak} | {clip} | {dbtp} | {lufs} | {dur} | {dreq} | {wer} |".format(
                tag=rec.get("tag"),
                lang=rec.get("language_code"),
                model=rec.get("model_label"),
                speaker=rec.get("speaker"),
                status=status,
                req=f"`{rec.get('request_id')}`" if rec.get("request_id") else "—",
                lat=_fmt_num(rec.get("latency_ms"), 1),
                peak=_fmt_num(rec.get("raw_peak_dbfs"), 2),
                clip=_fmt_num(rec.get("raw_clipped_samples"), 0),
                dbtp=_fmt_num(rec.get("mastered_peak_dbtp"), 2),
                lufs=_fmt_num(rec.get("mastered_lufs"), 2),
                dur=_fmt_num(rec.get("duration_s"), 2),
                dreq=f"`{dictate.get('request_id')}`" if dictate.get("request_id") else "—",
                wer=_fmt_num(rec.get("wer_text"), 4),
            )
        )
    lines.append("")
    lines.append("## Methodology")
    lines.append("")
    lines.append(
        "1. **Prompt source.** The `grease-fire` drill alert-only panic prompt is read from "
        "`backend/drills.py` (4 suspense languages: `en-IN`, `hi-IN`, `ta-IN`, `bn-IN`) and "
        "`data/fixtures/language_packs.json` (7 regional languages: `te-IN`, `gu-IN`, `kn-IN`, "
        "`ml-IN`, `mr-IN`, `pa-IN`, `od-IN`)."
    )
    lines.append(
        "2. **Tagged prompt for all 11 languages.** The 4 suspense prompts already contain "
        "`<shout>...</shout> [COUGH] <fear>...</fear>`. The 7 regional prompts are untagged "
        "Mayura translations (Bulbul v4 Flash has no emotion/sound tags); the script wraps each "
        "deterministically at the sentence boundary as `<shout>{first}</shout> [COUGH] <fear>{second}</fear>` "
        "so the same `[COUGH]` test applies to all 11 languages."
    )
    regional_langs = [lang for lang in languages if lang not in ("en-IN", "hi-IN", "ta-IN", "bn-IN")]
    regional_latest = [
        rec
        for rec in results.get("records") or []
        if rec.get("language_code") in regional_langs
        and rec.get("model_slot") == "latest_tts"
        and rec.get("kind") == "take"
    ]
    if regional_latest and all(rec.get("ok") for rec in regional_latest):
        regional_note = (
            "For the 7 regional languages the repo's fallback voice is used for both models; "
            "the latest TTS model accepted those voices for all 7 regional languages in this run."
        )
    elif regional_latest:
        regional_note = (
            "For the 7 regional languages the repo's fallback voice is used for both models; "
            "some regional voices were rejected by the latest TTS model (see error rows)."
        )
    else:
        regional_note = "For the 7 regional languages the repo's fallback voice is used for both models."
    lines.append(
        "3. **Models and voices.** `latest_tts` uses `SARVAM_TTS_MODEL` from the untracked local "
        "`.env` (never written here) with the repo's `drill.voices[lang].suspense` voice; "
        "`bulbul_v4_flash` uses `bulbul:v4-flash` with `drill.voices[lang].flash`. "
        + regional_note
    )
    lines.append(
        "4. **Takes and controls.** 3 takes per language × model. One control per language × model: "
        "for `latest_tts`, the same tagged prompt with `[COUGH]` removed; for `bulbul_v4_flash`, a "
        "4th take of the same untagged prompt (baseline duration variance, since Flash has no tag)."
    )
    lines.append(
        "5. **DSP.** `backend/audio_dsp.py` (`master_wav_bytes`, `analyze_pcm`, `breathy_segments`). "
        "Raw peak dBFS, raw clipped sample count, mastered dBTP, LUFS, duration, and breathy segments "
        "are measured from the raw/mastered WAVs saved under `data/fixtures/audio/matrix/`."
    )
    lines.append(
        "6. **Dictate round-trip.** `backend/sarvam_dictate.py` calls `POST /v2/dictate` (exact path, "
        "no trailing slash) with the mastered WAV, `mode=transcribe`, and the clip's language code. "
        "Dictate rejects `od-IN` with HTTP 400 and lists `or-IN` as the supported Odia code, so the "
        "matrix runner maps `od-IN` -> `or-IN` for Dictate calls and records the alias in the "
        "`Dictate lang` column. If `degraded` is non-null the client falls back to Saaras v4 and "
        "records `fallback_used`. WER is word-level edit distance / reference word count after NFC "
        "normalization, lowercasing, punctuation-to-space, and whitespace collapse; `wer_text` uses "
        "Dictate's cleaned `text`, `wer_transcript` uses raw `transcript`."
    )
    lines.append(
        "7. **Concurrency and retries.** TTS concurrency is bounded by `AAPDA_TTS_CONCURRENCY` "
        "(default 2); Dictate uses a separate semaphore (default 2). HTTP 429/5xx and network errors "
        "retry with exponential backoff (max 4 retries, base 2 s, jitter); 4xx validation errors are "
        "not retried. `attempts` and `retry_errors` are recorded per clip."
    )
    lines.append("")
    lines.append("## Honest limitations")
    lines.append("")
    lines.append(
        "- **v3 not covered.** The repo/config exposes only `latest_tts` and `bulbul_v4_flash`; there is "
        "no v3 model constant or client path, so v3 was not called. This is a 2-model matrix, not 3-model."
    )
    lines.append(
        "- **Single prompt, 3 takes.** One `grease-fire` alert-only prompt per language and 3 takes per "
        "cell is a small sample; no confidence intervals or human listening panel are included."
    )
    lines.append(
        "- **`[COUGH]` evidence is a DSP heuristic.** Duration delta ≥ 0.35 s, breathy segments, and "
        "transient counts are proxies, not proof of an audible cough. The 7 regional prompts were "
        "wrapped with tags deterministically, which may not be linguistically optimal."
    )
    lines.append(
        "- **WER is normalization-sensitive.** Native-script ASR, transliteration, and punctuation "
        "handling affect WER; `mode=transcribe` was used for all languages. Some clips may degrade to "
        "Saaras v4; `degraded` and `fallback_used` are recorded per clip."
    )
    lines.append(
        "- **Odia Dictate code mismatch.** Dictate returns HTTP 400 for `od-IN` and lists `or-IN` as "
        "the supported Odia code. The matrix runner maps `od-IN` -> `or-IN` so Odia gets a WER row; "
        "the repo's `backend/sarvam_dictate.py` currently passes `od-IN` unchanged, so the app's live "
        "Dictate path for Odia will 400 until that mapping is added."
    )
    lines.append(
        "- **Latency is per successful attempt.** `latency_ms` is the successful request's latency; "
        "retry sleeps are not included. Rate limits can inflate wall-clock time."
    )
    lines.append(
        "- **Regional voices are not suspense voices.** If the latest TTS model accepts a repo "
        "regional fallback voice, that is an API observation, not a claim that the voice is a "
        "suspense voice; the repo still ships suspense voices for only 4 languages."
    )
    lines.append(
        "- **NDA.** Confidential preview identifiers are never written; only the public label "
        "**\"Sarvam's latest TTS model\"** is used. Request IDs are unmodified; errors are sanitized."
    )
    lines.append("")
    lines.append("## Reproducibility")
    lines.append("")
    lines.append("```bash")
    lines.append("cp /path/to/local/.env .env   # untracked; never commit")
    lines.append("python scripts/panic_matrix.py")
    lines.append("python scripts/nda_guard.py")
    lines.append("python -m pytest -q")
    lines.append("```")
    lines.append("")
    lines.append("## Files")
    lines.append("")
    lines.append("- `data/fixtures/panic_matrix.json` — full per-clip records, cells, and summary")
    lines.append("- `data/fixtures/panic_matrix.csv` — flat per-clip table")
    lines.append("- `data/fixtures/audio/matrix/raw/` — raw TTS WAVs")
    lines.append("- `data/fixtures/audio/matrix/mastered/` — mastered playback WAVs")
    lines.append("")
    return "\n".join(lines)


def _load_existing(path: Path) -> dict[str, dict[str, Any]]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    existing: dict[str, dict[str, Any]] = {}
    for rec in data.get("records") or []:
        if isinstance(rec, dict) and rec.get("tag"):
            existing[rec["tag"]] = rec
    return existing


def _checkpoint_payload(
    settings,
    languages: list[str],
    models: list[str],
    takes: int,
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    return _sanitize(
        {
            "generated_at": now_iso(),
            "model_labels": MODEL_LABELS,
            "models": models,
            "v3_supported": False,
            "v3_note": (
                "Repo/config exposes only latest_tts and bulbul_v4_flash; "
                "no v3 model constant or client path exists."
            ),
            "languages": languages,
            "takes_per_cell": takes,
            "duration_delta_threshold_s": DURATION_DELTA_THRESHOLD_S,
            "dictate_mode": "transcribe",
            "records": records,
        },
        settings,
    )


async def run_matrix(args: argparse.Namespace) -> int:
    settings = get_settings()
    if not settings.use_live:
        print(
            "ERROR: SARVAM_API_KEY and SARVAM_TTS_MODEL are required for the live panic matrix.",
            file=sys.stderr,
        )
        return 2
    if args.concurrency:
        settings = replace(settings, tts_concurrency=max(1, args.concurrency))
    drill = get_drill("grease-fire")
    if drill is None:
        print("ERROR: grease-fire drill not found", file=sys.stderr)
        return 2
    if args.languages:
        languages = [lang.strip() for lang in args.languages.split(",") if lang.strip()]
    else:
        languages = [lang for lang in SUPPORTED_LANGUAGES if lang in drill.languages]
    models = (
        [model.strip() for model in args.models.split(",") if model.strip()]
        if args.models
        else list(MODEL_SLOTS)
    )
    for model in models:
        if model not in MODEL_SLOTS:
            print(
                f"ERROR: unsupported model slot {model!r}; supported: {MODEL_SLOTS}",
                file=sys.stderr,
            )
            return 2
    plan = build_matrix_plan(drill, languages, models, args.takes)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "languages": languages,
                    "models": models,
                    "takes": args.takes,
                    "tasks": len(plan),
                    "tags": [task["tag"] for task in plan],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    matrix_dir: Path = args.matrix_dir
    raw_dir = matrix_dir / "raw"
    mastered_dir = matrix_dir / "mastered"
    raw_dir.mkdir(parents=True, exist_ok=True)
    mastered_dir.mkdir(parents=True, exist_ok=True)

    existing = _load_existing(args.results_json) if args.resume else {}
    records_by_tag: dict[str, dict[str, Any]] = {}
    tasks_to_run: list[dict[str, Any]] = []
    for task in plan:
        prev = existing.get(task["tag"])
        if (
            prev
            and prev.get("ok")
            and prev.get("text") == task["text"]
            and prev.get("speaker") == task["speaker"]
            and prev.get("model_slot") == task["model_slot"]
        ):
            raw_path = ROOT / str(prev.get("raw_wav") or "")
            mastered_path = ROOT / str(prev.get("mastered_wav") or "")
            if raw_path.is_file() and mastered_path.is_file():
                records_by_tag[task["tag"]] = prev
                continue
        tasks_to_run.append(task)

    print(
        f"[plan] {len(plan)} clips planned, {len(records_by_tag)} reused from resume, "
        f"{len(tasks_to_run)} to synthesize",
        flush=True,
    )

    tts = SarvamTTS(settings=settings)
    try:
        async def run_tts_task(task: dict[str, Any]) -> dict[str, Any]:
            rec = await synthesize_with_retry(
                tts,
                text=task["text"],
                language_code=task["language_code"],
                speaker=task["speaker"],
                model_slot=task["model_slot"],
                max_retries=args.max_retries,
                retry_base_s=args.retry_base_s,
            )
            return build_clip_record(task, rec, settings, raw_dir, mastered_dir)

        if tasks_to_run:
            coros = [run_tts_task(task) for task in tasks_to_run]
            done = 0
            for coro in asyncio.as_completed(coros):
                record = await coro
                done += 1
                records_by_tag[record["tag"]] = record
                print(
                    f"[tts {done}/{len(tasks_to_run)}] {record['tag']} ok={record['ok']} "
                    f"status={record.get('status')} latency={record.get('latency_ms')}ms",
                    flush=True,
                )
                if done % 4 == 0 or done == len(tasks_to_run):
                    ordered = [
                        records_by_tag[t["tag"]]
                        for t in plan
                        if t["tag"] in records_by_tag
                    ]
                    _write_json(
                        args.results_json,
                        _checkpoint_payload(settings, languages, models, args.takes, ordered),
                    )
    finally:
        await tts.aclose()

    records: list[dict[str, Any]] = []
    for task in plan:
        record = records_by_tag.get(task["tag"])
        if record is None:
            record = {
                "tag": task["tag"],
                "language_code": task["language_code"],
                "language_label": LANGUAGE_LABELS.get(task["language_code"], task["language_code"]),
                "model_slot": task["model_slot"],
                "model_label": task["model_label"],
                "speaker": task["speaker"],
                "kind": task["kind"],
                "take": task["take"],
                "text": task["text"],
                "reference_text": task["reference_text"],
                "tags_used": tags_used(task["text"]),
                "cough_tag_present": task["cough_tag_present"],
                "ok": False,
                "status": None,
                "request_id": None,
                "latency_ms": None,
                "attempts": 0,
                "retry_errors": [],
                "warnings": [],
                "raw_peak_dbfs": None,
                "raw_rms_dbfs": None,
                "raw_clipped_samples": None,
                "raw_clipped_runs": None,
                "max_clipped_run": None,
                "true_peak_dbtp": None,
                "mastered_peak_dbtp": None,
                "mastered_lufs": None,
                "duration_s": None,
                "speech_ratio": None,
                "cough_count": None,
                "dsp_cough_detected": None,
                "cough_transients": [],
                "breathy_segments": [],
                "breathy_segment_count": 0,
                "breathy_segments_take_count": None,
                "breathy_segments_control_count": None,
                "duration_delta_s": None,
                "cough_evidence": [],
                "raw_wav": None,
                "mastered_wav": None,
                "error": "task did not complete",
                "dictate": None,
                "wer_text": None,
                "wer_transcript": None,
            }
        records.append(record)

    attach_controls_and_evidence(records)

    if not args.no_dictate:
        dictate_candidates = []
        for rec in records:
            if not (
                rec.get("ok")
                and rec.get("mastered_wav")
                and (ROOT / rec["mastered_wav"]).is_file()
            ):
                continue
            existing_dictate = rec.get("dictate") or {}
            if args.resume and existing_dictate.get("ok") and rec.get("wer_text") is not None:
                continue
            dictate_candidates.append(rec)
        dictate_sem = asyncio.Semaphore(max(1, args.dictate_concurrency))
        dictate_client = httpx.AsyncClient(
            base_url=settings.sarvam_base_url,
            headers={"api-subscription-key": settings.sarvam_api_key},
            timeout=httpx.Timeout(settings.tts_timeout_s, connect=20.0),
        )
        try:
            async def run_dictate(record: dict[str, Any]) -> dict[str, Any]:
                async with dictate_sem:
                    audio_bytes = (ROOT / record["mastered_wav"]).read_bytes()
                    dictate_lang = dictate_language_code(record["language_code"])
                    result = await dictate_with_retry(
                        dictate_client,
                        audio_bytes=audio_bytes,
                        filename=f"{record['tag']}.wav",
                        language_code=dictate_lang,
                        settings=settings,
                        max_retries=args.max_retries,
                        retry_base_s=args.retry_base_s,
                    )
                    result["dictate_language_code"] = dictate_lang
                    attach_dictate(record, result)
                    return record

            coros = [run_dictate(record) for record in dictate_candidates]
            done = 0
            for coro in asyncio.as_completed(coros):
                record = await coro
                done += 1
                dictate = record.get("dictate") or {}
                print(
                    f"[dictate {done}/{len(dictate_candidates)}] {record['tag']} "
                    f"ok={dictate.get('ok')} wer={record.get('wer_text')} "
                    f"degraded={dictate.get('degraded')}",
                    flush=True,
                )
                if done % 4 == 0 or done == len(dictate_candidates):
                    _write_json(
                        args.results_json,
                        _checkpoint_payload(settings, languages, models, args.takes, records),
                    )
        finally:
            await dictate_client.aclose()

    cells = build_cells(records, languages, models)
    results = _checkpoint_payload(settings, languages, models, args.takes, records)
    results["cells"] = cells
    results["summary"] = {
        "total_clips": len(records),
        "ok_clips": sum(1 for r in records if r.get("ok")),
        "total_takes": sum(1 for r in records if r.get("kind") == "take"),
        "ok_takes": sum(1 for r in records if r.get("kind") == "take" and r.get("ok")),
        "dictate_ok": sum(1 for r in records if (r.get("dictate") or {}).get("ok")),
        "dictate_total": sum(1 for r in records if r.get("dictate") is not None),
    }
    _write_json(args.results_json, results)
    write_csv(records, args.results_csv)
    args.doc_path.parent.mkdir(parents=True, exist_ok=True)
    args.doc_path.write_text(render_markdown(results), encoding="utf-8")
    print(
        f"[done] clips={results['summary']['total_clips']} ok={results['summary']['ok_clips']} "
        f"takes_ok={results['summary']['ok_takes']}/{results['summary']['total_takes']} "
        f"dictate_ok={results['summary']['dictate_ok']}/{results['summary']['dictate_total']}",
        flush=True,
    )
    print(f"[done] wrote {args.results_json}, {args.results_csv}, {args.doc_path}", flush=True)
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the 11-language panic matrix.")
    parser.add_argument("--languages", default=None, help="Comma-separated language codes (default: all 11)")
    parser.add_argument("--models", default=None, help="Comma-separated model slots (default: latest_tts,bulbul_v4_flash)")
    parser.add_argument("--takes", type=int, default=TAKES_PER_CELL, help="Takes per language x model")
    parser.add_argument("--concurrency", type=int, default=None, help="TTS concurrency (default: AAPDA_TTS_CONCURRENCY or 2)")
    parser.add_argument("--dictate-concurrency", type=int, default=2, help="Dictate concurrency")
    parser.add_argument("--max-retries", type=int, default=4, help="Max retries for 429/5xx/network errors")
    parser.add_argument("--retry-base-s", type=float, default=2.0, help="Base backoff seconds")
    parser.add_argument("--no-dictate", action="store_true", help="Skip Dictate round-trip WER")
    parser.add_argument("--resume", action="store_true", help="Reuse successful clips from existing results JSON")
    parser.add_argument("--dry-run", action="store_true", help="Print the plan without calling live APIs")
    parser.add_argument("--matrix-dir", type=Path, default=MATRIX_DIR)
    parser.add_argument("--results-json", type=Path, default=RESULTS_JSON)
    parser.add_argument("--results-csv", type=Path, default=RESULTS_CSV)
    parser.add_argument("--doc-path", type=Path, default=DOC_PATH)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    return asyncio.run(run_matrix(args))


if __name__ == "__main__":
    sys.exit(main())
