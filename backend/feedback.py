"""Beta Feedback Lab payloads and BETA_FEEDBACK.md exporter."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.config import (
    FLASH_MODEL_LABEL,
    LANGUAGE_LABELS,
    MAYURA_LANGUAGES,
    PUBLIC_MODEL_LABEL,
    REGIONAL_SUSPENSE_GAPS,
    SUSPENSE_VOICES,
    get_settings,
)
from backend import db
from backend.sarvam_debrief import DEFAULT_FLASH_SPEAKERS

REGIONAL_FALLBACK_VOICES = {
    code: DEFAULT_FLASH_SPEAKERS[code]
    for code in REGIONAL_SUSPENSE_GAPS
    if code in DEFAULT_FLASH_SPEAKERS
}


def load_drill_fixtures(fixtures_dir: Path) -> dict[str, Any]:
    path = Path(fixtures_dir) / "drills.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def load_shield_evidence(fixtures_dir: Path) -> dict[str, Any]:
    path = Path(fixtures_dir) / "shield_evidence.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def regional_parity_rows() -> list[dict[str, Any]]:
    rows = []
    for code in MAYURA_LANGUAGES:
        has_suspense = code in SUSPENSE_VOICES
        rows.append(
            {
                "language_code": code,
                "language": LANGUAGE_LABELS.get(code, code),
                "suspense_voice": SUSPENSE_VOICES.get(code),
                "suspense_available": has_suspense,
                "fallback_voice": None if has_suspense else REGIONAL_FALLBACK_VOICES.get(code, "shubh_enhi_ads"),
                "fallback_model": None if has_suspense else FLASH_MODEL_LABEL,
                "note": (
                    "Verified suspense voice"
                    if has_suspense
                    else "No suspense voice in the preview catalog; pre-audited Bulbul v4 Flash fallback audio + calm coach voice"
                ),
            }
        )
    return rows


def build_telemetry_payload(conn, settings=None) -> dict[str, Any]:
    settings = settings or get_settings()
    fixtures = load_drill_fixtures(settings.fixtures_dir)
    db_rows = db.list_telemetry(conn, limit=300)
    for row in db_rows:
        extra = row.get("extra") if isinstance(row.get("extra"), dict) else {}
        row["row_source"] = "live" if extra.get("source_kind") == "live" else "seeded_fixture"
    spike_a = fixtures.get("spike_a") or {}
    takes = spike_a.get("takes") or []
    clipping_rows = []
    for take in takes:
        clipping_rows.append(
            {
                "speaker": take.get("speaker"),
                "language_code": take.get("language_code"),
                "take": take.get("tag"),
                "model_slot": "latest_tts",
                "model_label": PUBLIC_MODEL_LABEL,
                "raw_peak_dbfs": take.get("raw_peak_dbfs"),
                "raw_clipped_samples": take.get("raw_clipped_samples"),
                "raw_clipped_runs": take.get("raw_clipped_runs"),
                "max_clipped_run": take.get("max_clipped_run"),
                "true_peak_dbtp": take.get("true_peak_dbtp"),
                "mastered_peak_dbtp": take.get("mastered_peak_dbtp"),
                "mastered_lufs": take.get("mastered_lufs"),
                "request_id": take.get("request_id"),
                "warnings": take.get("warnings"),
                "cough_detected": take.get("cough_detected"),
                "cough_evidence": take.get("cough_evidence"),
                "duration_delta_s": take.get("duration_delta_s"),
                "latency_ms": take.get("latency_ms"),
            }
        )
    for rec in (fixtures.get("fixture_synthesis") or {}).get("flash", []):
        clipping_rows.append(
            {
                "speaker": rec.get("speaker"),
                "language_code": rec.get("language_code"),
                "take": rec.get("tag"),
                "model_slot": "bulbul_v4_flash",
                "model_label": FLASH_MODEL_LABEL,
                "raw_peak_dbfs": rec.get("raw_peak_dbfs"),
                "raw_clipped_samples": rec.get("raw_clipped_samples"),
                "raw_clipped_runs": rec.get("raw_clipped_runs"),
                "max_clipped_run": rec.get("max_clipped_run"),
                "true_peak_dbtp": rec.get("true_peak_dbtp"),
                "mastered_peak_dbtp": rec.get("mastered_peak_dbtp"),
                "mastered_lufs": rec.get("mastered_lufs"),
                "request_id": rec.get("request_id"),
                "warnings": rec.get("warnings"),
                "cough_detected": None,
                "cough_evidence": [],
                "duration_delta_s": None,
                "latency_ms": rec.get("latency_ms"),
            }
        )
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model_label": PUBLIC_MODEL_LABEL,
        "flash_model_label": FLASH_MODEL_LABEL,
        "spike_decision": (fixtures.get("decision") or {}).get("decision"),
        "spike_gates": (fixtures.get("decision") or {}).get("gates"),
        "cough_yield": spike_a.get("summary") or {},
        "cough_takes": takes,
        "cough_controls": spike_a.get("controls") or [],
        "cough_only": spike_a.get("cough_only") or [],
        "short_calibration": spike_a.get("short_calibration") or [],
        "clipping_rows": clipping_rows,
        "dictate_probes": fixtures.get("dictate") or [],
        "prism_probes": fixtures.get("prism") or [],
        "extract_probes": fixtures.get("extract") or [],
        "mayura_probes": fixtures.get("mayura") or [],
        "probe": fixtures.get("probe") or {},
        "spike_b": fixtures.get("spike_b") or {},
        "regional_parity": regional_parity_rows(),
        "regional_suspense_gaps": list(REGIONAL_SUSPENSE_GAPS),
        "shield_evidence": load_shield_evidence(settings.fixtures_dir),
        "db_counts": {
            "posters": db.count_rows(conn, "posters"),
            "drill_runs": db.count_rows(conn, "drill_runs"),
            "drill_audit": db.count_rows(conn, "drill_audit"),
            "beta_telemetry": db.count_rows(conn, "beta_telemetry"),
            "sessions": db.count_rows(conn, "sessions"),
        },
        "db_telemetry": db_rows,
        "live_telemetry_count": sum(1 for row in db_rows if row.get("row_source") == "live"),
        "seeded_telemetry_count": sum(1 for row in db_rows if row.get("row_source") == "seeded_fixture"),
        "disclaimer": settings.public_config()["disclaimer"],
    }


def _fmt(value: Any, default: str = "—") -> str:
    if value is None or value == "":
        return default
    return str(value)


def generate_beta_feedback_md(conn, settings=None) -> str:
    settings = settings or get_settings()
    payload = build_telemetry_payload(conn, settings)
    summary = payload.get("cough_yield") or {}
    lines: list[str] = [
        "# AapdaDrill (`आपदा ड्रिल`) — Beta Feedback for Team Sarvam",
        "",
        f"> **Track 09: Beta Testers** · Generated `{payload['generated_at']}`  ",
        f"> Public model label: **\"{PUBLIC_MODEL_LABEL}\"** · Flash baseline: **{FLASH_MODEL_LABEL}**  ",
        "> Confidential preview identifiers are never written here; only unmodified `request_id`s, `warnings`, and measured telemetry are published.",
        "",
        "## 1. Executive Summary",
        "",
        f"- **Hour 0–4 spike decision:** `{_fmt(payload.get('spike_decision'))}`",
        f"- **`[COUGH]` multi-take tag presence:** `{_fmt(summary.get('cough_hits'))}/{_fmt(summary.get('total_takes'))}` (`{_fmt(summary.get('cough_yield_pct'))}%`)",
        f"- **Duration-delta evidence vs no-`[COUGH]` controls:** `{_fmt(summary.get('duration_delta_hits'))}/{_fmt(summary.get('ok_takes'))}` (`{_fmt(summary.get('duration_delta_yield_pct'))}%`)",
        f"- **Isolated `[COUGH]` clip durations:** `{_fmt(summary.get('cough_only_durations_s'))}` seconds",
        f"- **Short-prompt calibration deltas (with − without `[COUGH]`):** `{_fmt(summary.get('short_calibration_deltas_s'))}` seconds",
        f"- **Raw `<shout>` clipping:** `{_fmt(summary.get('clipped_takes'))}` of `{_fmt(summary.get('ok_takes'))}` takes hit raw `0.0 dBFS` clipped samples; max `{_fmt(summary.get('max_raw_clipped_samples'))}` samples",
        f"- **Mastered playback:** all mastered peaks <= `-1.0 dBTP` = `{_fmt(summary.get('mastered_ok'))}`",
        "",
        "## 2. `[COUGH]` Multi-Take Yield (`hi/en/ta/bn` suspense voices)",
        "",
        "| Voice | Lang | Take | Tag present | Evidence | Duration Δ s | Raw Peak dBFS | Clipped | Max Run | Mastered dBTP | LUFS | Latency ms | Request ID | Warnings |",
        "|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for t in payload.get("cough_takes", []):
        take = str(t.get("tag", "")).split("take")[-1]
        lines.append(
            f"| `{_fmt(t.get('speaker'))}` | {_fmt(t.get('language_code'))} | {take} | {_fmt(t.get('cough_detected'))} | "
            f"{', '.join(t.get('cough_evidence') or []) or '—'} | {_fmt(t.get('duration_delta_s'))} | {_fmt(t.get('raw_peak_dbfs'))} | "
            f"{_fmt(t.get('raw_clipped_samples'))} | {_fmt(t.get('max_clipped_run'))} | {_fmt(t.get('mastered_peak_dbtp'))} | "
            f"{_fmt(t.get('mastered_lufs'))} | {_fmt(t.get('latency_ms'))} | `{_fmt(t.get('request_id'))}` | `{_fmt(t.get('warnings'))}` |"
        )
    lines += [
        "",
        "**Methodology & honest caveat:** `[COUGH]` tag presence is measured by comparing each take against a no-`[COUGH]` control synthesized with the same voice and prompt (duration delta + breathy-segment count), plus isolated `[COUGH]` calibration clips and short with/without prompts. This is an automated acoustic check; the raw and mastered WAVs are bundled under `data/fixtures/audio/` for human audition. In full prompts the cough often renders as a softer breathy burst rather than a loud isolated cough, while isolated `[COUGH]` clips are clearly audible.",
        "",
        "### Per-voice controls and isolated `[COUGH]` clips",
        "",
        "| Clip | Speaker | Lang | Duration s | Raw Peak dBFS | Clipped | Request ID |",
        "|---|---|---|---:|---:|---:|---|",
    ]
    for c in payload.get("cough_controls", []) + payload.get("cough_only", []):
        lines.append(
            f"| `{_fmt(c.get('tag'))}` | `{_fmt(c.get('speaker'))}` | {_fmt(c.get('language_code'))} | {_fmt(c.get('duration_s'))} | "
            f"{_fmt(c.get('raw_peak_dbfs'))} | {_fmt(c.get('raw_clipped_samples'))} | `{_fmt(c.get('request_id'))}` |"
        )
    lines += [
        "",
        "### Short-prompt calibration",
        "",
        "| Lang | Speaker | With `[COUGH]` s | Without `[COUGH]` s | Delta s |",
        "|---|---|---:|---:|---:|",
    ]
    for c in payload.get("short_calibration", []):
        lines.append(
            f"| {_fmt(c.get('language_code'))} | `{_fmt(c.get('speaker'))}` | {_fmt(c.get('with_cough_duration_s'))} | "
            f"{_fmt(c.get('without_cough_duration_s'))} | {_fmt(c.get('delta_s'))} |"
        )
    lines += [
        "",
        "## 3. Raw `<shout>` Clipping Headroom Matrix (`0.0 dBFS` vs `-1.0 dBTP`)",
        "",
        "| Speaker | Lang | Model | Raw Peak dBFS | Clipped Samples | Clipped Runs | Max Run | True Peak dBTP | Mastered dBTP | Mastered LUFS | Request ID | Warnings |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for row in payload.get("clipping_rows", []):
        lines.append(
            f"| `{_fmt(row.get('speaker'))}` | {_fmt(row.get('language_code'))} | {_fmt(row.get('model_label'))} | "
            f"{_fmt(row.get('raw_peak_dbfs'))} | {_fmt(row.get('raw_clipped_samples'))} | {_fmt(row.get('raw_clipped_runs'))} | "
            f"{_fmt(row.get('max_clipped_run'))} | {_fmt(row.get('true_peak_dbtp'))} | {_fmt(row.get('mastered_peak_dbtp'))} | "
            f"{_fmt(row.get('mastered_lufs'))} | `{_fmt(row.get('request_id'))}` | `{_fmt(row.get('warnings'))}` |"
        )
    lines += [
        "",
        "**Finding:** Raw `<shout>` output frequently hits `0.0 dBFS` with `warnings: []` (the API does not warn about clipping). AapdaDrill measures raw consecutive clipped samples in `backend/audio_dsp.py` and serves `-1.0 dBTP` true-peak-normalized audio for playback.",
        "",
        "## 4. `Sarvam Dictate` Panic Recovery (`POST /v2/dictate`, exact path, no trailing slash)",
        "",
    ]
    for d in payload.get("dictate_probes", []):
        diff = d.get("backtrack_diff") or {}
        lines += [
            f"- **{_fmt(d.get('tag'))}** — status `{_fmt(d.get('status'))}`, degraded `{_fmt(d.get('degraded'))}`, request_id `{_fmt(d.get('request_id'))}`",
            f"  - raw `transcript`: `{_fmt(d.get('transcript'))}`",
            f"  - cleaned `text`: `{_fmt(d.get('text'))}`",
            f"  - backtrack diff (`transcript` vs `text`, not `corrections[]`): `{_fmt(diff.get('summary'))}`",
        ]
    if not payload.get("dictate_probes"):
        lines.append("- No live Dictate probe recorded yet.")
    lines += [
        "",
        "## 5. `Sarvam Prism` (`POST /v2/systemone`, `sarvam-prism`)",
        "",
        "| Probe | Status | Choice | Probabilities | Latency ms |",
        "|---|---|---|---|---:|",
    ]
    for p in payload.get("prism_probes", []):
        lines.append(
            f"| `{_fmt(p.get('tag'))}` | {_fmt(p.get('status'))} | `{_fmt(p.get('choice'))}` | `{_fmt(p.get('probabilities'))}` | {_fmt(p.get('latency_ms'))} |"
        )
    lines += [
        "",
        "**Note:** These are the Hour 0–4 spike probes against the initial 4-step SOP. After the spike, the shipped built-in drills were tightened to 2 core `critical_dos` (+ 2 `secondary_dos`), and live probes now score `safe_correct` (grease Hinglish 0.94, choking English 0.836, electrical English 0.96, electrical Hinglish 0.851). The deterministic blocklist still overrides Prism for dangerous actions.",
        "",
        "## 6. `Document AI Extract` (`sarvam-vision-v1`, poll >= 5s)",
        "",
        "| Poster | Status | Elapsed s | Job ID | Parsed bbox regions |",
        "|---|---|---:|---|---:|",
    ]
    for e in payload.get("extract_probes", []):
        lines.append(
            f"| `{_fmt(e.get('slug'))}` | `{_fmt(e.get('status'))}` | {_fmt(e.get('elapsed_s'))} | `{_fmt(e.get('job_id'))}` | {len(e.get('parsed_regions') or [])} |"
        )
    lines += [
        "",
        "## 7. `Mayura` Translation & Regional Suspense Parity",
        "",
        "| Target | Status | OK |",
        "|---|---|---|",
    ]
    for m in payload.get("mayura_probes", []):
        lines.append(f"| `{_fmt(m.get('target'))}` | {_fmt(m.get('status'))} | {_fmt(m.get('ok'))} |")
    lines += [
        "",
        "`ur-IN` is explicitly rejected by the Mayura allowlist (`backend/sop_engine.py:validate_mayura_language`).",
        "",
        "| Language | Code | Suspense voice | Available | Fallback |",
        "|---|---|---|---|---|",
    ]
    for row in payload.get("regional_parity", []):
        lines.append(
            f"| {row['language']} | `{row['language_code']}` | `{_fmt(row['suspense_voice'])}` | {row['suspense_available']} | {_fmt(row['fallback_voice'])} ({_fmt(row['fallback_model'])}) |"
        )
    lines += [
        "",
        "**Honest gap:** The preview `suspense` voice category covers `hi/en/ta/bn` only. `gu/mr/te/kn/pa/ml/od` have no `suspense` voice; AapdaDrill uses `Bulbul v4 Flash` regional voices for the alert-only panic fallback and calm coach/compare-voice lines, and discloses this gap instead of pretending parity.",
        "",
        "## 8. Provisioning & Stream Probe",
        "",
        f"- `POST /text-to-speech`: status `{_fmt((payload.get('probe') or {}).get('tts', {}).get('status'))}`, latency `{_fmt((payload.get('probe') or {}).get('tts', {}).get('latency_ms'))} ms`",
        f"- `POST /text-to-speech/stream`: status `{_fmt((payload.get('probe') or {}).get('stream', {}).get('status'))}`, stream enabled `{_fmt((payload.get('probe') or {}).get('stream', {}).get('stream_enabled'))}`",
        "",
        "## 9. Safety, Tests & Reproducibility",
        "",
        "- Deterministic `critical_donts` blocklist (`water_on_grease_fire`, `water_on_electrical`, `touch_live_wire`, `give_water_choking`, `carry_burning_pan`) always overrides Prism/LLM output.",
        "- Secondary AI fallback: when a noisy or paraphrased call matches none of the poster's critical Do's, `sarvam-105b-conversations` maps the call to the poster's rules and writes a short grounded hint; it never changes the verdict and is logged with its `request_id`.",
        "- Custom posters require `UNVERIFIED -> VERIFIED` human confirmation with SHA-256 `rule_hash` TOCTOU lock (`409` on unverified/stale/duplicate), Coordinator PIN (`403`), append-only `drill_audit`/`beta_telemetry`, and visible *\"Training simulation only — Dial 112\"* notice.",
        "- `scripts/nda_guard.py` checks source, docs, fixtures, compiled `frontend/dist/`, and git history for confidential preview identifiers.",
        "",
        "```bash",
        ".venv/Scripts/python.exe scripts/make_posters.py",
        ".venv/Scripts/python.exe scripts/spike_beta_aapdadrill.py",
        ".venv/Scripts/python.exe scripts/build_fixtures.py",
        ".venv/Scripts/python.exe scripts/nda_guard.py",
        ".venv/Scripts/python.exe -m pytest -q",
        "```",
        "",
    ]
    shield = payload.get("shield_evidence") or {}
    if shield:
        lines += _render_shield_section(shield)
    return settings.sanitize("\n".join(lines))


def _render_shield_section(evidence: dict[str, Any]) -> list[str]:
    summary = evidence.get("summary") or {}
    benchmark = evidence.get("shield_benchmark") or {}
    lines = [
        "## 10. What we fixed — TTS Preflight Shield (Break → Fix → Prove)",
        "",
        "Full proof, per-trap transcripts, and clips: [docs/BETA_SHIELD.md](docs/BETA_SHIELD.md).",
        "",
        "- Deterministic preflight shield (`backend/tts_shield.py`) strips unknown tags/SSML, flattens stacked tags, rejects tags-only prompts, truncates over-length prompts to 420 chars, preserves the 8 closing emotion tags + 4 sound tags, and flags raw clipping risk before every `SarvamTTS.synthesize` call.",
        f"- Shield latency: avg `{_fmt(benchmark.get('avg_us'))} µs`, p95 `{_fmt(benchmark.get('p95_us'))} µs` over `{_fmt(benchmark.get('iterations'))}` runs (no LLM/network).",
    ]
    for finding in (evidence.get("findings") or [])[:4]:
        lines.append(f"- {finding}")
    lines += [
        "",
        "| Trap | Raw status | Raw request_id | Raw tag words spoken | Raw clipped samples | Shielded status | Shielded request_id | Shielded tag words spoken | Shielded mastered dBTP |",
        "|---|---|---|---|---:|---|---|---|---:|",
    ]
    for trap in evidence.get("traps") or []:
        raw = trap.get("raw") or {}
        shielded = trap.get("shielded") or {}
        raw_dictate = raw.get("dictate")
        shielded_dictate = shielded.get("dictate")
        raw_words = ", ".join((raw_dictate or {}).get("tag_words_spoken") or []) or "none"
        if raw_dictate is not None and not raw_dictate.get("ok"):
            raw_words = "dictate failed"
        if raw_dictate is None:
            raw_words = "—"
        shielded_words = ", ".join((shielded_dictate or {}).get("tag_words_spoken") or []) or "none"
        if shielded_dictate is not None and not shielded_dictate.get("ok"):
            shielded_words = "dictate failed"
        if shielded_dictate is None:
            shielded_words = "—"
        lines.append(
            f"| `{_fmt(trap.get('id'))}` | {_fmt(raw.get('status'))} | `{_fmt(raw.get('request_id'))}` | {raw_words} | "
            f"{_fmt(raw.get('raw_clipped_samples'))} | {_fmt(shielded.get('status'))} | `{_fmt(shielded.get('request_id'))}` | "
            f"{shielded_words} | {_fmt(shielded.get('mastered_peak_dbtp'))} |"
        )
    lines += [
        "",
        f"**Result:** raw tag words appeared in `{_fmt(summary.get('raw_tag_words_spoken_traps'))}` trap transcript(s) vs `{_fmt(summary.get('shielded_tag_words_spoken_traps'))}` shielded; `{_fmt(summary.get('shield_rejected'))}` tags-only trap rejected before the API; shielded mastered peaks <= `-1.0 dBTP` with zero clipped samples = `{_fmt(summary.get('shielded_mastered_ok'))}`.",
        "",
        "**Honest limitations:** one take per trap on `varun_en_suspense` / `en-IN`; tag-spoken detection is inferred from `POST /v2/dictate` transcripts (ASR may normalize/omit words; `[COUGH]` is a supported tag and ASR may transcribe a real cough as `cough`); the over-length clips exceeded Dictate's 30s cap so no transcript was recorded for that trap; the shield flags clipping risk but `-1.0 dBTP` mastering removes clipped playback samples; truncation drops trailing tags/text after the cut; the shield is a syntax/format/budget preflight, not a semantic safety check. See [docs/BETA_SHIELD.md](docs/BETA_SHIELD.md) for all limitations and bundled clips.",
        "",
    ]
    return lines
