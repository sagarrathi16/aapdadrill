"""Beta Feedback Lab payloads and BETA_FEEDBACK.md exporter."""
from __future__ import annotations

import json
import math
import statistics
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

ROOT_DIR = Path(__file__).resolve().parent.parent


def _load_json_file(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil(q * len(ordered)) - 1))
    return ordered[idx]


def _median(values: list[float]) -> float | None:
    return statistics.median(values) if values else None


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


def _fmt_num(value: Any, digits: int = 1, default: str = "—") -> str:
    if value is None or value == "":
        return default
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return default


def _pct(value: Any, digits: int = 1, default: str = "—") -> str:
    if value is None or value == "":
        return default
    try:
        return f"{100.0 * float(value):.{digits}f}%"
    except (TypeError, ValueError):
        return default


def generate_beta_feedback_md(conn, settings=None) -> str:
    settings = settings or get_settings()
    payload = build_telemetry_payload(conn, settings)
    summary = payload.get("cough_yield") or {}
    fixtures_dir = Path(settings.fixtures_dir)
    matrix = _load_json_file(fixtures_dir / "panic_matrix.json")
    controls = _load_json_file(fixtures_dir / "audio" / "controls" / "manifest.json")
    dictate_bench = _load_json_file(fixtures_dir / "audio" / "dictate-benchmark" / "results.json")
    live_evidence = _load_json_file(fixtures_dir / "live_telemetry_evidence.json")
    visual_metrics = _load_json_file(fixtures_dir / "visual_contrast_metrics.json") or _load_json_file(
        ROOT_DIR / "docs" / "assets" / "visual-contrast" / "metrics.json"
    )
    adversarial = _load_json_file(fixtures_dir / "adversarial_suite_results.json") or _load_json_file(
        ROOT_DIR / "docs" / "assets" / "adversarial-posters" / "suite-results.json"
    )
    matrix_summary = matrix.get("summary") or {}
    controls_summary = controls.get("summary") or {}
    bench_summary = dictate_bench.get("summary") or {}
    suite_summary = adversarial.get("summary") or {}
    lines: list[str] = [
        "# AapdaDrill (`आपदा ड्रिल`) — Beta Feedback for Team Sarvam",
        "",
        f"> **Track 09: Beta Testers** · Generated `{payload['generated_at']}`  ",
        "> **Status:** Live evidence window Dec 26–29, 2026 · 11-language panic matrix (88 TTS + 88 Dictate) · untagged control (24 clips) · 20-utterance Dictate benchmark · live telemetry rows · rate limits shipped  ",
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
        f"- **11-language panic matrix:** `{_fmt(matrix_summary.get('ok_clips'))}/{_fmt(matrix_summary.get('total_clips'))}` TTS clips and `{_fmt(matrix_summary.get('dictate_ok'))}/{_fmt(matrix_summary.get('dictate_total'))}` Dictate calls succeeded; `[COUGH]` tag `33/33` latest vs `0/33` Flash; raw clipping `12/33` latest vs `9/33` Flash; median latency `2663.1 ms` latest vs `1955.4 ms` Flash; Odia Dictate `od-IN` `400` -> `or-IN` `200`.",
        f"- **Untagged control (24 clips, 12 pairs):** mean duration delta `+{_fmt_num(controls_summary.get('duration_delta_mean_s'), 2)} s` (median `+{_fmt_num(controls_summary.get('duration_delta_median_s'), 2)} s`), breathy increase `{_fmt(controls_summary.get('breathy_increase_pairs'))}/12`, cough-like transient increase `{_fmt(controls_summary.get('transient_increase_pairs'))}/12`, strong transient increase `{_fmt(controls_summary.get('strong_transient_increase_pairs'))}/12`, spoken tag words `{_fmt(controls_summary.get('tagged_tag_spoken_clips'))}/12`; blind 5-listener panel kit ready, human ratings pending.",
        f"- **Dictate benchmark (20 rushed utterances):** cleaned-text recovery `{_fmt(bench_summary.get('recovered_clean'))}/20` (`{_fmt_num(bench_summary.get('recovered_clean_pct'), 1)}%`), raw transcript `{_fmt(bench_summary.get('recovered_raw'))}/20`, Saaras v4 `{_fmt(bench_summary.get('saaras_recovered'))}/20`; English `3/3`, Hinglish `5/10`, Hindi/Tamil/Bengali `0/7`; `corrections[]` non-empty `{_fmt((bench_summary.get('corrections_semantics') or {}).get('items_with_corrections'))}/20`; Dictate p50 `{_fmt_num((bench_summary.get('latency') or {}).get('dictate', {}).get('p50_ms'), 1)} ms`, p95 `{_fmt_num((bench_summary.get('latency') or {}).get('dictate', {}).get('p95_ms'), 1)} ms`.",
        f"- **Visual contrast (same line):** `en-IN` `1.96×` longer and `1.66×` median F0 vs Bulbul v4 Flash; `hi-IN` `1.69×` longer and `2.48×` median F0.",
        f"- **Adversarial poster verify gate:** `{_fmt(suite_summary.get('passed'))}/{_fmt(suite_summary.get('total'))}` posters passed, `{_fmt(suite_summary.get('checks_passed'))}/{_fmt(suite_summary.get('checks_total'))}` invariant slots, `{_fmt(suite_summary.get('blocklist_hit_count'))}/10` dangerous actions blocked by the deterministic blocklist.",
        "- **Live telemetry & rate limits:** Prism, Mayura, debrief TTS, Odia Dictate, and 105B fallback-coach live `request_id`s captured in §15; upload `3/10 min`, verify/respond/dictate `10/min` token buckets shipped; Vercel custom audio/poster data-URL recovery shipped.",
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
        "**Calibration caveat:** these single probes are not evidence of reliable automatic cleanup. In the 20-utterance benchmark (§13), Dictate cleaned-text recovery was `8/20` (`40.0%`) and `0/7` for Hindi/Tamil/Bengali; the raw transcript is kept as the record of what was said, and the UI shows raw transcript vs cleaned text for confirmation before acting.",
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
        "**Note:** These are the Hour 0–4 spike probes against the initial 4-step SOP. After the spike, the shipped built-in drills were tightened to 2 core `critical_dos` (+ 2 `secondary_dos`), and live probes now score `safe_correct` (grease Hinglish 0.94, choking English 0.836, electrical English 0.96, electrical Hinglish 0.851). The deterministic blocklist still overrides Prism for dangerous actions. Live request ID capture is now shipped: `20261228_580d1da0-cb07-4b48-923b-1e42779f3f94` (`safe_correct`, prob `0.9644`, `2846.2 ms`, §15).",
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
        "**Adversarial verify-gate suite:** `10/10` adversarial posters passed, `140/140` invariant slots, `10/10` dangerous actions blocked by the deterministic blocklist, `5/10` verified via human correction; full evidence in [docs/ADVERSARIAL_POSTERS.md](docs/ADVERSARIAL_POSTERS.md) and §14.",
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
        "`ur-IN` is explicitly rejected by the Mayura allowlist (`backend/sop_engine.py:validate_mayura_language`). Live request ID capture is now shipped: `20261228_841b99b3-cef1-4e7f-9805-db66b3945e07` (`hi-IN`, `3323.2 ms`, §15).",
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
        ".venv/Scripts/python.exe scripts/panic_matrix.py",
        ".venv/Scripts/python.exe scripts/untagged_control.py",
        ".venv/Scripts/python.exe scripts/dictate_benchmark.py",
        ".venv/Scripts/python.exe scripts/visual_contrast.py",
        ".venv/Scripts/python.exe scripts/adversarial_posters.py",
        ".venv/Scripts/python.exe scripts/export_beta_feedback.py",
        ".venv/Scripts/python.exe scripts/nda_guard.py",
        ".venv/Scripts/python.exe -m pytest -q",
        "```",
        "",
    ]
    shield = payload.get("shield_evidence") or {}
    if shield:
        lines += _render_shield_section(shield)
    lines += _render_panic_matrix_section(matrix, live_evidence)
    lines += _render_untagged_control_section(controls)
    lines += _render_dictate_benchmark_section(dictate_bench)
    lines += _render_visual_adversarial_section(visual_metrics, adversarial)
    lines += _render_live_telemetry_section(live_evidence)
    lines += _render_failure_latency_cost_section(matrix, controls, dictate_bench, live_evidence)
    lines += _render_recommendations_section()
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


def _render_panic_matrix_section(matrix: dict[str, Any], live: dict[str, Any] | None = None) -> list[str]:
    if not matrix:
        return []
    summary = matrix.get("summary") or {}
    cells = matrix.get("cells") or []
    records = matrix.get("records") or []
    latest_cells = [c for c in cells if c.get("model_slot") == "latest_tts"]
    flash_cells = [c for c in cells if c.get("model_slot") == "bulbul_v4_flash"]

    def _sum(items: list[dict[str, Any]], key: str) -> int:
        return sum(int(item.get(key) or 0) for item in items)

    latest_takes = _sum(latest_cells, "ok_takes")
    latest_tagged = _sum(latest_cells, "tagged_takes")
    latest_evidence = _sum(latest_cells, "evidence_hits")
    latest_clipped = _sum(latest_cells, "clipped_takes")
    flash_takes = _sum(flash_cells, "ok_takes")
    flash_evidence = _sum(flash_cells, "evidence_hits")
    flash_clipped = _sum(flash_cells, "clipped_takes")
    latest_take_lat = [
        r["latency_ms"]
        for r in records
        if r.get("model_slot") == "latest_tts" and r.get("kind") == "take" and r.get("ok") and r.get("latency_ms") is not None
    ]
    flash_take_lat = [
        r["latency_ms"]
        for r in records
        if r.get("model_slot") == "bulbul_v4_flash" and r.get("kind") == "take" and r.get("ok") and r.get("latency_ms") is not None
    ]
    latest_wers = [
        r["wer_text"]
        for r in records
        if r.get("model_slot") == "latest_tts" and r.get("kind") == "take" and r.get("ok") and r.get("wer_text") is not None
    ]
    flash_wers = [
        r["wer_text"]
        for r in records
        if r.get("model_slot") == "bulbul_v4_flash" and r.get("kind") == "take" and r.get("ok") and r.get("wer_text") is not None
    ]
    ok_takes = [r for r in records if r.get("kind") == "take" and r.get("ok")]
    slowest = max(ok_takes, key=lambda r: r.get("latency_ms") or 0) if ok_takes else {}
    fastest = min(ok_takes, key=lambda r: r.get("latency_ms") or 0) if ok_takes else {}
    regional = {"te-IN", "gu-IN", "kn-IN", "ml-IN", "mr-IN", "pa-IN", "od-IN"}
    regional_latest = [
        r
        for r in records
        if r.get("model_slot") == "latest_tts" and r.get("kind") == "take" and r.get("ok") and r.get("language_code") in regional
    ]
    warnings_nonempty = sum(1 for r in records if r.get("warnings"))
    degraded = sum(1 for r in records if (r.get("dictate") or {}).get("degraded"))
    odia_ok = next(
        (r for r in records if r.get("language_code") == "od-IN" and (r.get("dictate") or {}).get("ok")),
        {},
    )
    live_odia = next(
        (c for c in ((live or {}).get("live_calls") or []) if c.get("slot") == "dictate"),
        {},
    )
    odia_req = live_odia.get("request_id") or (odia_ok.get("dictate") or {}).get("request_id")
    lines = [
        "## 11. 11-Language Panic Matrix — Sarvam's Latest TTS Model vs Bulbul v4 Flash",
        "",
        "**Scope:** 11 languages × 2 repo-supported TTS models × 3 takes + 1 control per language × model = "
        f"**{_fmt(summary.get('total_clips'))} TTS clips**, plus **{_fmt(summary.get('dictate_total'))} Dictate round-trips** "
        "(`mode=transcribe`, mastered WAV). Full per-clip telemetry and all 88 TTS + 88 Dictate request IDs: "
        "[docs/PANIC_MATRIX.md](docs/PANIC_MATRIX.md) · raw data: `data/fixtures/panic_matrix.json` / `.csv` · "
        "clips: `data/fixtures/audio/matrix/`.",
        "",
        f"**Coverage:** {_fmt(summary.get('ok_clips'))}/{_fmt(summary.get('total_clips'))} TTS clips succeeded; "
        f"{_fmt(summary.get('ok_takes'))}/{_fmt(summary.get('total_takes'))} takes ok; "
        f"{_fmt(summary.get('dictate_ok'))}/{_fmt(summary.get('dictate_total'))} Dictate calls succeeded; "
        f"all mastered peaks `-1.00 dBTP`; `warnings: []` on all {_fmt(summary.get('total_clips'))} clips; "
        f"degraded Dictate fallbacks `{degraded}`. v3 is not covered because the repo/config exposes only "
        "`latest_tts` and `bulbul_v4_flash` (no v3 model constant or client path).",
        "",
        "| Language | Model | Takes OK | `[COUGH]` tag | Cough evidence | Raw clip rate | Median latency ms | Median WER |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for cell in cells:
        lines.append(
            f"| {_fmt(cell.get('language_label'))} ({_fmt(cell.get('language_code'))}) | {_fmt(cell.get('model_label'))} | "
            f"{_fmt(cell.get('ok_takes'))}/{_fmt(cell.get('total_takes'))} | "
            f"{_fmt(cell.get('tagged_takes'))}/{_fmt(cell.get('ok_takes'))} | "
            f"{_fmt(cell.get('evidence_hits'))}/{_fmt(cell.get('ok_takes'))} ({_pct(cell.get('evidence_yield'))}) | "
            f"{_fmt(cell.get('clipped_takes'))}/{_fmt(cell.get('ok_takes'))} ({_pct(cell.get('raw_clip_rate'))}) | "
            f"{_fmt_num(cell.get('median_latency_ms'), 1)} | {_fmt_num(cell.get('median_wer'), 4)} |"
        )
    lines += [
        "",
        "**Findings for Team Sarvam**",
        "",
        f"- **`[COUGH]` tag presence is reliable; audible-cough evidence is not cleanly separable with a DSP heuristic.** "
        f"Latest TTS had `[COUGH]` in `{latest_tagged}/{latest_takes}` takes and measurable evidence in "
        f"`{latest_evidence}/{latest_takes}` (`{_pct(latest_evidence / latest_takes if latest_takes else None)}`), "
        f"but the same heuristic fired on `{flash_evidence}/{flash_takes}` "
        f"(`{_pct(flash_evidence / flash_takes if flash_takes else None)}`) untagged Bulbul v4 Flash takes. "
        "Treat tag presence and DSP evidence as separate signals; a human listening panel is still needed.",
        f"- **Raw clipping is not unique to the latest TTS model.** Latest TTS clipped `{latest_clipped}/{latest_takes}` "
        f"takes (`{_pct(latest_clipped / latest_takes if latest_takes else None)}`) vs Flash `{flash_clipped}/{flash_takes}` "
        f"(`{_pct(flash_clipped / flash_takes if flash_takes else None)}`); all mastered peaks are `-1.00 dBTP` and "
        f"`warnings` were non-empty on `{warnings_nonempty}` clips. The API's `warnings` field does not surface raw "
        "`0.0 dBFS` clipping on either model.",
        f"- **Latency:** median latest TTS `{_fmt_num(_median(latest_take_lat), 1)} ms` vs Flash "
        f"`{_fmt_num(_median(flash_take_lat), 1)} ms` across successful takes; slowest clip "
        f"`{_fmt(slowest.get('tag'))}` at `{_fmt_num(slowest.get('latency_ms'), 1)} ms`; fastest "
        f"`{_fmt(fastest.get('tag'))}` at `{_fmt_num(fastest.get('latency_ms'), 1)} ms`. No 429s or retries were needed "
        "at concurrency 2 (`attempts == 1` for all 88 clips).",
        f"- **Dictate WER:** median latest TTS `{_fmt_num(_median(latest_wers), 4)}` vs Flash "
        f"`{_fmt_num(_median(flash_wers), 4)}`; Telugu is the hardest language in this prompt (median `0.2143` for both "
        f"models). No `degraded` fallbacks (`{degraded}`).",
        f"- **Regional voices:** the latest TTS model accepted the repo's fallback voice for "
        f"`{len(regional_latest)}/{len(regional_latest)}` regional-language takes (`te/gu/kn/ml/mr/pa/od`). This is an "
        "API observation, not a claim that those voices are suspense voices; the repo still ships suspense voices for "
        "only 4 languages.",
        "- **Odia Dictate code mismatch (actionable):** `POST /v2/dictate` with `language_code=od-IN` returns HTTP 400: "
        "`language_code 'od-IN' is not supported. Use auto, hi-IN, bn-IN, kn-IN, ml-IN, mr-IN, or-IN, pa-IN, ta-IN, "
        "te-IN, en-IN, gu-IN, as-IN, ur-IN, ne-IN, kok-IN, ks-IN, sd-IN, sa-IN, sat-IN, mni-IN, brx-IN, mai-IN, doi-IN.` "
        "(request_id `20261228_c714d3b8-c247-4682-9a14-403ee4e46b51`). Using `or-IN` returns 200 with a clean Odia "
        "transcript (request_id `20261228_e8ca7427-f7ab-422c-b04b-17d16dd997c3`); `auto` also returns 200 "
        "(request_id `20261228_b9eb5ef9-c4b7-4a5b-afee-00d7073ac6f6`). The app now maps `od-IN` -> `or-IN` in "
        f"`backend/sarvam_dictate.py` (live Odia call request_id `{_fmt(odia_req)}`, §15).",
        "",
        "**Methodology:** `grease-fire` alert-only panic prompt per language; 4 suspense prompts already tagged, 7 regional "
        "Mayura translations wrapped deterministically as `<shout>{first}</shout> [COUGH] <fear>{second}</fear>`; 3 takes "
        "+ 1 control per language × model; DSP from `backend/audio_dsp.py`; Dictate `mode=transcribe` on mastered WAV; "
        "WER after NFC/lowercase/punctuation/whitespace normalization. Full methodology, per-clip telemetry, and all 88 "
        "TTS + 88 Dictate request IDs: [docs/PANIC_MATRIX.md](docs/PANIC_MATRIX.md).",
        "",
        "**Honest limitations:** v3 not covered (repo/config has no v3 path); single prompt and 3 takes per cell (no "
        "confidence intervals); `[COUGH]` evidence is a DSP heuristic with a 45.5% Flash baseline false-positive rate; the "
        "7 regional prompts were wrapped deterministically, not linguistically optimized; WER is normalization-sensitive; "
        "latency is per successful attempt.",
        "",
    ]
    return lines


def _render_untagged_control_section(manifest: dict[str, Any]) -> list[str]:
    if not manifest:
        return []
    summary = manifest.get("summary") or {}
    per_voice = summary.get("per_voice") or []
    panel = manifest.get("panel") or {}
    clips = manifest.get("clips") or []
    latencies = [c["latency_ms"] for c in clips if c.get("latency_ms") is not None]
    lines = [
        "## 12. Untagged Control — `[COUGH]` and `<shout>` vs Untagged Speech",
        "",
        "Full pair-level telemetry, ASR transcripts, and blind panel kit: [docs/UNTAGGED_CONTROL.md](docs/UNTAGGED_CONTROL.md) · "
        "raw data: `data/fixtures/audio/controls/manifest.json` · clips: `data/fixtures/audio/controls/`.",
        "",
        f"- **Coverage:** `{_fmt(summary.get('total_clips'))}` mastered clips (`{_fmt(summary.get('tagged_ok_clips'))}` tagged + "
        f"`{_fmt(summary.get('untagged_ok_clips'))}` untagged) across 4 `suspense` voices; `{_fmt(summary.get('ok_pairs'))}/12` pairs evaluated.",
        f"- **Duration delta (tagged − untagged):** mean `+{_fmt_num(summary.get('duration_delta_mean_s'), 2)} s`, median "
        f"`+{_fmt_num(summary.get('duration_delta_median_s'), 2)} s`; `{_fmt(summary.get('duration_delta_ge_threshold_pairs'))}/12` "
        f"pairs >= `0.35 s` (`{_fmt_num(summary.get('duration_delta_ge_threshold_pct'), 1)}%`).",
        f"- **Acoustic deltas:** breathy-segment increase `{_fmt(summary.get('breathy_increase_pairs'))}/12` "
        f"(`{_fmt_num(summary.get('breathy_increase_pct'), 1)}%`); cough-like transient increase "
        f"`{_fmt(summary.get('transient_increase_pairs'))}/12` (`{_fmt_num(summary.get('transient_increase_pct'), 1)}%`); "
        f"strong transient (`score >= 0.55`) increase `{_fmt(summary.get('strong_transient_increase_pairs'))}/12`.",
        f"- **Raw clipping:** tagged `{_fmt(summary.get('tagged_clipped_clips'))}/12` clips vs untagged "
        f"`{_fmt(summary.get('untagged_clipped_clips'))}/12` clips; all mastered playback `-1.0 dBTP`.",
        f"- **ASR proxy spoken tag words:** tagged `{_fmt(summary.get('tagged_tag_spoken_clips'))}/12` "
        f"(`{_fmt_num(summary.get('tagged_tag_spoken_pct'), 1)}%`) vs untagged `{_fmt(summary.get('untagged_tag_spoken_clips'))}/12` "
        f"(`{_fmt_num(summary.get('untagged_tag_spoken_pct'), 1)}%`); acoustic effect, not lexical.",
        f"- **TTS latency (24 clips):** p50 `{_fmt_num(_percentile(latencies, 0.5), 1)} ms`, p95 "
        f"`{_fmt_num(_percentile(latencies, 0.95), 1)} ms`, max `{_fmt_num(max(latencies) if latencies else None, 1)} ms`.",
        "",
        "| Voice | Lang | Tagged mean s | Untagged mean s | Mean Δ s | Breathy Δ pairs | Transient Δ pairs | Strong transient Δ pairs | Tag spoken (ASR) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in per_voice:
        lines.append(
            f"| `{_fmt(row.get('speaker'))}` | {_fmt(row.get('language_code'))} | "
            f"{_fmt_num(row.get('tagged_duration_mean_s'), 2)} | {_fmt_num(row.get('untagged_duration_mean_s'), 2)} | "
            f"+{_fmt_num(row.get('duration_delta_mean_s'), 2)} | {_fmt(row.get('breathy_increase_pairs'))}/3 | "
            f"{_fmt(row.get('transient_increase_pairs'))}/3 | {_fmt(row.get('strong_transient_increase_pairs'))}/3 | "
            f"{_fmt(row.get('tagged_tag_spoken_clips'))}/3 |"
        )
    lines += [
        "",
        f"**Blind 5-listener panel (human ratings pending):** kit `{_fmt(panel.get('kit'))}` with instructions "
        f"`{_fmt(panel.get('instructions'))}`; 5 listeners rate 12 blind A/B pairs (cough identification, shout/urgency, "
        "spoken-tag detection, emergency-drill preference). `human_ratings_pending: "
        f"{str(bool(panel.get('human_ratings_pending'))).lower()}` — no listener scores exist yet; aggregate with "
        "`python scripts/untagged_control.py --aggregate-panel panel_L1.json ... panel_L5.json`.",
        "",
        "**Honest limitations:** human ratings pending; TTS-synthesized audio only (no microphone noise/overlap/breathlessness); "
        "4 voices × 3 takes is a small sample; ASR tag-spoken detection is an automated proxy, not human audition.",
        "",
    ]
    return lines


def _render_dictate_benchmark_section(results: dict[str, Any]) -> list[str]:
    if not results:
        return []
    summary = results.get("summary") or {}
    items = results.get("results") or []
    latency = summary.get("latency") or {}
    corrections = summary.get("corrections_semantics") or {}
    full = [
        r.get("id")
        for r in items
        if ((r.get("scores") or {}).get("recovery_clean") or {}).get("recovered")
    ]
    partial = [
        r.get("id")
        for r in items
        if (r.get("scores") or {}).get("backtrack_changed")
        and not ((r.get("scores") or {}).get("recovery_clean") or {}).get("recovered")
    ]
    none = [
        r.get("id")
        for r in items
        if not (r.get("scores") or {}).get("backtrack_changed")
        and not ((r.get("scores") or {}).get("recovery_clean") or {}).get("recovered")
    ]
    saaras_ids = [
        (r.get("saaras") or {}).get("request_id")
        for r in items
        if (r.get("saaras") or {}).get("request_id")
    ]
    lines = [
        "## 13. Dictate Panic Self-Correction Benchmark (20 Rushed Utterances)",
        "",
        "Full per-utterance transcripts, WER, request IDs, and methodology: [docs/DICTATE_BENCHMARK.md](docs/DICTATE_BENCHMARK.md) · "
        "raw data: `data/fixtures/audio/dictate-benchmark/results.json` · audio: `data/fixtures/audio/dictate-benchmark/`.",
        "",
        f"- **Coverage:** `{_fmt(summary.get('total_utterances'))}` rushed utterances (10 Hinglish, 3 Hindi, 3 English, 2 Tamil, "
        f"2 Bengali); TTS ok `{_fmt(summary.get('tts_ok'))}`, Dictate ok `{_fmt(summary.get('dictate_ok'))}`, Saaras ok "
        f"`{_fmt(summary.get('saaras_ok'))}`.",
        f"- **Recovery:** Dictate cleaned-text recovery `{_fmt(summary.get('recovered_clean'))}/20` "
        f"(`{_fmt_num(summary.get('recovered_clean_pct'), 1)}%`); raw transcript recovery `{_fmt(summary.get('recovered_raw'))}/20`; "
        f"Saaras v4 raw recovery `{_fmt(summary.get('saaras_recovered'))}/20`.",
        f"- **WER:** Dictate clean WER vs intended final mean `{_fmt_num(summary.get('clean_wer_mean'), 3)}`, median "
        f"`{_fmt_num(summary.get('clean_wer_median'), 3)}`; raw WER vs spoken utterance mean `{_fmt_num(summary.get('raw_wer_mean'), 3)}`, "
        f"median `{_fmt_num(summary.get('raw_wer_median'), 3)}`.",
        f"- **Backtrack diff & `corrections[]`:** backtrack diff changed `{_fmt(summary.get('backtrack_changed'))}/20`; "
        f"`corrections[]` non-empty `{_fmt(corrections.get('items_with_corrections'))}/20`; overlap with spoken backtracks "
        f"`{_fmt(corrections.get('corrections_overlap_backtrack'))}`.",
        f"- **Degraded / fallback:** `{_fmt(summary.get('degraded_count'))}` degraded, `{_fmt(summary.get('fallback_used_count'))}` Saaras fallback.",
        f"- **Latency:** Dictate p50 `{_fmt_num((latency.get('dictate') or {}).get('p50_ms'), 1)} ms`, p95 "
        f"`{_fmt_num((latency.get('dictate') or {}).get('p95_ms'), 1)} ms`, max `{_fmt_num((latency.get('dictate') or {}).get('max_ms'), 1)} ms`; "
        f"Saaras p50 `{_fmt_num((latency.get('saaras') or {}).get('p50_ms'), 1)} ms`, p95 "
        f"`{_fmt_num((latency.get('saaras') or {}).get('p95_ms'), 1)} ms`, max `{_fmt_num((latency.get('saaras') or {}).get('max_ms'), 1)} ms`; "
        f"TTS p50 `{_fmt_num((latency.get('tts') or {}).get('p50_ms'), 1)} ms`, p95 "
        f"`{_fmt_num((latency.get('tts') or {}).get('p95_ms'), 1)} ms`, max `{_fmt_num((latency.get('tts') or {}).get('max_ms'), 1)} ms`.",
        "",
        "| Category | Total | Dictate ok | Recovered (cleaned) | Recovered (raw) | Saaras recovered | Mean clean WER |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, row in (summary.get("by_category") or {}).items():
        lines.append(
            f"| {name} | {_fmt(row.get('total'))} | {_fmt(row.get('dictate_ok'))} | {_fmt(row.get('recovered_clean'))} | "
            f"{_fmt(row.get('recovered_raw'))} | {_fmt(row.get('saaras_recovered'))} | {_fmt_num(row.get('clean_wer_mean'), 3)} |"
        )
    lines += [
        "",
        "| Language | Total | Dictate ok | Recovered (cleaned) | Recovered (raw) | Saaras ok | Saaras recovered | Mean clean WER |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for code, row in (summary.get("by_language") or {}).items():
        lines.append(
            f"| `{code}` | {_fmt(row.get('total'))} | {_fmt(row.get('dictate_ok'))} | {_fmt(row.get('recovered_clean'))} | "
            f"{_fmt(row.get('recovered_raw'))} | {_fmt(row.get('saaras_ok'))} | {_fmt(row.get('saaras_recovered'))} | "
            f"{_fmt_num(row.get('clean_wer_mean'), 3)} |"
        )
    lines += [
        "",
        "**Failure modes**",
        "",
        f"- **Full cleanup (`{len(full)}/20`):** {', '.join(f'`{i}`' for i in full) or '—'}.",
        f"- **Partial cleanup (`{len(partial)}/20`):** {', '.join(f'`{i}`' for i in partial) or '—'} — usually only the "
        "hesitation marker is removed while the retracted action remains.",
        f"- **No cleanup (`{len(none)}/20`):** {', '.join(f'`{i}`' for i in none) or '—'}.",
        "- **By category:** English `3/3`, Hinglish `5/10`, Hindi `0/3`, Tamil `0/2`, Bengali `0/2` (Hindi/Tamil/Bengali `0/7`).",
        "- **`corrections[]` was non-empty in `0/20` items** even with the benchmark vocabulary passed, so it did not surface "
        "spoken backtracks; the panic diff must stay `transcript` vs `text`.",
        f"- **Saaras v4 baseline:** `{len(saaras_ids)}` live calls with request IDs in [docs/DICTATE_BENCHMARK.md](docs/DICTATE_BENCHMARK.md) "
        f"(e.g. `{_fmt(saaras_ids[0] if saaras_ids else None)}`); raw recovery `0/20`; p50 `{_fmt_num((latency.get('saaras') or {}).get('p50_ms'), 1)} ms`, "
        f"p95 `{_fmt_num((latency.get('saaras') or {}).get('p95_ms'), 1)} ms`.",
        "",
        "**Product calibration:** cleaned-text recovery is `40.0%` overall and `0/7` for Hindi/Tamil/Bengali, so AapdaDrill "
        "does not imply automatic cleanup. The raw transcript is kept as the record of what was said; the Panic "
        "Self-Correction Card shows the Dictate transcript next to the cleaned text (\"confirm before acting\"), and the "
        "deterministic blocklist still runs on the cleaned action.",
        "",
        "**Honest limitations:** TTS-synthesized audio only (`pace=1.1`, no microphone noise/overlap); 20 utterances × 1 take; "
        "recovery is deterministic concept matching (native/transliterated/English variants), not human semantic judgment; "
        "WER is script-sensitive; latency is single-run wall-clock including network/queueing.",
        "",
    ]
    return lines


def _render_visual_adversarial_section(metrics: dict[str, Any], suite: dict[str, Any]) -> list[str]:
    if not metrics and not suite:
        return []
    lines = ["## 14. Visual Contrast & Adversarial Poster Verify Gate", ""]
    languages = metrics.get("languages") or {}
    if languages:
        lines += [
            "**Same-line visual contrast** — [docs/VISUAL_CONTRAST.md](docs/VISUAL_CONTRAST.md) · "
            "`docs/assets/visual-contrast/metrics.json`.",
            "",
            "| Language | Metric | Bulbul v4 Flash | Sarvam's latest TTS model | Delta |",
            "|---|---|---:|---:|---|",
        ]
        for code, data in languages.items():
            flash = data.get("flash") or {}
            latest = data.get("latest") or {}
            fm = flash.get("metrics") or {}
            lm = latest.get("metrics") or {}
            comp = data.get("comparison") or {}
            lines += [
                f"| `{code}` ({_fmt(fm.get('word_count'))} words) | Duration | {_fmt_num(fm.get('duration_s'), 2)} s | "
                f"{_fmt_num(lm.get('duration_s'), 2)} s | {_fmt_num(comp.get('duration_ratio'), 2)}× (+{_fmt_num(comp.get('duration_delta_s'), 2)} s) |",
                f"| `{code}` | Median F0 | {_fmt_num(fm.get('median_f0_hz'), 1)} Hz | {_fmt_num(lm.get('median_f0_hz'), 1)} Hz | "
                f"+{_fmt_num(comp.get('median_f0_delta_hz'), 1)} Hz ({_fmt_num(comp.get('median_f0_ratio'), 2)}×) |",
                f"| `{code}` | Pitch range p10–p90 | {_fmt_num(fm.get('f0_range_semitones'), 2)} st | "
                f"{_fmt_num(lm.get('f0_range_semitones'), 2)} st | +{_fmt_num(comp.get('f0_range_delta_semitones'), 2)} st |",
                f"| `{code}` | Pace | {_fmt_num(fm.get('words_per_minute'), 1)} wpm | {_fmt_num(lm.get('words_per_minute'), 1)} wpm | "
                f"{_fmt_num(comp.get('wpm_delta'), 1)} wpm |",
                f"| `{code}` | Loudness range | {_fmt_num(fm.get('loudness_range_db'), 2)} dB | {_fmt_num(lm.get('loudness_range_db'), 2)} dB | "
                f"+{_fmt_num(comp.get('loudness_range_delta_db'), 2)} dB |",
                f"| `{code}` | Raw clipped samples | {_fmt(flash.get('raw_clipped_samples'))} | {_fmt(latest.get('raw_clipped_samples'))} | "
                f"{_fmt(comp.get('raw_clipped_samples_delta'))} |",
            ]
        lines += [
            "",
            "Request IDs: `en-IN` Flash `20261228_dbe575e5-0b5d-409e-90e8-b1831912163c` vs latest TTS "
            "`20261227_0c92f2a7-afd9-4e96-8bb4-e3a3e93a170f`; `hi-IN` Flash `20261228_560439c3-f098-47bb-b8ba-4e1e5ea679ff` vs "
            "latest TTS `20261227_7b1c274b-972c-4e81-8cb8-e8747259e6fb`. Automated acoustic metrics, not a listening panel; "
            "different speakers per model; F0/transient detectors are heuristics.",
            "",
        ]
    summary = suite.get("summary") or {}
    if summary:
        lines += [
            "**Adversarial poster verify-gate suite** — [docs/ADVERSARIAL_POSTERS.md](docs/ADVERSARIAL_POSTERS.md) · "
            "`docs/assets/adversarial-posters/suite-results.json`.",
            "",
            f"- **Result:** `{_fmt(summary.get('passed'))}/{_fmt(summary.get('total'))}` posters passed, "
            f"`{_fmt(summary.get('checks_passed'))}/{_fmt(summary.get('checks_total'))}` invariant slots, "
            f"`{_fmt(summary.get('live_extract_count'))}/10` via live `document_ai_extract`, "
            f"`{_fmt(summary.get('human_corrected_count'))}/10` verified via human correction, "
            f"`{_fmt(summary.get('blocklist_hit_count'))}/10` dangerous actions blocked by the deterministic blocklist; "
            f"elapsed `{_fmt_num(summary.get('elapsed_s'), 1)} s`.",
            "- **Gate invariants proven on all 10:** upload `UNVERIFIED` + null hash; start-before-verify `409`; unconfirmed "
            "verify `422`; empty-DON'T verify `422`; coordinator verify without PIN `403`; confirmed verify `200` + 64-char "
            "`rule_hash`; start after verify `200`; dangerous action `CRITICAL_HAZARD` + deterministic blocklist; rules edit "
            "no/wrong PIN `403`; rules edit with PIN `200` + new hash; stale hash `409` TOCTOU; duplicate submit `409`.",
            "",
            "| Poster | Trap | Extract job ID | Verified with | Block rule | Pass |",
            "|---|---|---|---|---|---|",
        ]
        for poster in suite.get("posters") or []:
            block_rules = ", ".join(f"`{r}`" for r in (poster.get("danger_block_rule_ids") or [])) or "—"
            lines.append(
                f"| `{_fmt(poster.get('slug'))}` | {_fmt(poster.get('category'))} | `{_fmt(poster.get('job_id'))}` | "
                f"{_fmt(poster.get('verified_with'))} | {block_rules} | {'PASS' if poster.get('passed') else 'FAIL'} |"
            )
        lines += [
            "",
            "**Findings for Team Sarvam:** `backend/sarvam_extract.py:has_negation` lacks Romanized Hindi negations "
            "(`mat`, `nahi`, `na`, `bina`) that `backend/sop_engine.py` recognizes; `build_negation_warnings` does not flag "
            "DO/DON'T contradictions (the suite's `detect_contradictions` caught the contradictory poster); Prism "
            "`request_id` was `null` in the suite (now captured in live rows, §15); `bbox_norm` coverage is sparse on "
            "tiny/handwritten/low-contrast/Hindi/textless posters (0–3 regions), so the human verify gate remains the safety backstop.",
            "",
            "**Honest limitations:** one live run on 2026-12-28 via in-process FastAPI `TestClient` (not the deployed Vercel "
            "URL); `human_corrected` means the suite verified with ground-truth rules for partial/vision posters; "
            "`detect_contradictions` is a suite-side heuristic not wired into the app.",
            "",
        ]
    return lines


def _render_live_telemetry_section(live: dict[str, Any]) -> list[str]:
    if not live:
        return []
    calls = live.get("live_calls") or []
    health = live.get("live_health") or {}
    telemetry = live.get("live_telemetry_after_smoke") or {}
    limits = live.get("rate_limits") or {}
    vercel = live.get("vercel_data_url_finding") or {}
    coach = live.get("coach_fallback_probe") or {}
    lines = [
        "## 15. Live Telemetry, Rate Limits & Vercel Data-URL Finding",
        "",
        f"Captured `{_fmt(live.get('captured_at'))}`: {_fmt(live.get('source')).rstrip('.')}.",
        "",
        "| Product | Slot | Request ID | Latency ms | Result |",
        "|---|---|---|---:|---|",
    ]
    for call in calls:
        slot = call.get("slot")
        if slot == "dictate":
            result = (
                f"HTTP {_fmt(call.get('status'))}; `{_fmt(call.get('language_code'))}` -> `{_fmt(call.get('api_language_code'))}`; "
                f"degraded `{_fmt(call.get('degraded'), 'null')}`; text_len `{_fmt(call.get('text_len'))}`; backtrack_changed `{_fmt(call.get('backtrack_changed'))}`"
            )
            latency = call.get("latency_ms")
        elif slot == "sarvam_prism":
            result = f"choice `{_fmt(call.get('choice'))}`, prob `{_fmt(call.get('prob'))}`"
            latency = call.get("latency_ms")
        elif slot == "mayura_translate":
            result = f"ok `{_fmt(call.get('ok'))}`, target `{_fmt(call.get('target_language_code'))}`, text_len `{_fmt(call.get('text_len'))}`"
            latency = call.get("latency_ms")
        else:
            result = (
                f"translated `{_fmt(call.get('translated'))}`, speaker `{_fmt(call.get('speaker'))}`, "
                f"tts_error `{_fmt(call.get('tts_error'), 'null')}`, audio_url `{_fmt(call.get('audio_url'))}`"
            )
            latency = call.get("ttfa_ms")
        lines.append(
            f"| {_fmt(call.get('product'))} | `{_fmt(slot)}` | `{_fmt(call.get('request_id'))}` | "
            f"{_fmt_num(latency, 1)} | {result} |"
        )
    lines += [
        "",
        f"- **Live health:** mode `{_fmt(health.get('mode'))}`, `coordinator_pin_default` "
        f"`{_fmt(health.get('coordinator_pin_default'))}`, warning present `{_fmt(health.get('warning_present'))}` "
        "(set a non-default `COORDINATOR_PIN` in Vercel before submission).",
        *(
            [
                f"- **Sarvam 105B fallback-coach live probe:** `{_fmt(coach.get('request_id'))}` "
                f"(`{_fmt_num(coach.get('latency_ms'), 1)} ms`, verdict `{_fmt(coach.get('verdict'))}`, action "
                f"\"{_fmt(coach.get('action_text'))}\") → hint \"{_fmt(coach.get('hint'))}\"; why "
                f"\"{_fmt(coach.get('why'))}\". Secondary only; never changes the verdict.",
            ]
            if coach
            else []
        ),
        f"- **Live vs seeded telemetry:** after the live smoke, `/api/telemetry` returned `{_fmt(telemetry.get('live_rows'))}` live rows "
        f"({', '.join(f'`{s}`' for s in (telemetry.get('live_slots') or []))}) and `{_fmt(telemetry.get('seeded_rows'))}` seeded rows. "
        "Live rows carry `source_kind: live`; seeded fixture rows carry `source_kind: seeded_fixture`, and the Beta Lab labels "
        "each row **Live this instance** vs **Seeded spike fixtures**.",
        "- **Deployed telemetry is ephemeral:** on Vercel, SQLite lives in `/tmp/aapdadrill`, which resets per function instance. "
        "A fresh instance can show `0` live rows / `28` seeded rows in `/api/telemetry`; the live rows and request IDs in this "
        "section are a static capture from the 2026-12-28 smoke run (`data/fixtures/live_telemetry_evidence.json`), not a live "
        "query of the deployed instance.",
        f"- **Rate limits shipped:** upload `{_fmt(limits.get('upload'))}`; verify `{_fmt(limits.get('verify'))}`; respond "
        f"`{_fmt(limits.get('respond'))}`; dictate `{_fmt(limits.get('dictate'))}`. `{_fmt(limits.get('response'))}`. "
        f"Implementation: {_fmt(limits.get('implementation'))}.",
        f"- **Vercel data-URL finding:** {_fmt(vercel.get('problem'))} Fix: {_fmt(vercel.get('fix'))} Caveat: {_fmt(vercel.get('caveat'))}",
        "",
    ]
    return lines


def _render_failure_latency_cost_section(
    matrix: dict[str, Any],
    controls: dict[str, Any],
    dictate_bench: dict[str, Any],
    live: dict[str, Any],
) -> list[str]:
    if not (matrix or controls or dictate_bench or live):
        return []
    matrix_records = matrix.get("records") or []
    matrix_summary = matrix.get("summary") or {}
    controls_clips = controls.get("clips") or []
    bench_summary = dictate_bench.get("summary") or {}
    bench_latency = bench_summary.get("latency") or {}

    def _lat(records: list[dict[str, Any]], slot: str, kind: str | None = None) -> list[float]:
        return [
            r["latency_ms"]
            for r in records
            if r.get("model_slot") == slot
            and (kind is None or r.get("kind") == kind)
            and r.get("ok")
            and r.get("latency_ms") is not None
        ]

    def _dictate_lat(records: list[dict[str, Any]], slot: str) -> list[float]:
        return [
            (r.get("dictate") or {})["latency_ms"]
            for r in records
            if r.get("model_slot") == slot
            and (r.get("dictate") or {}).get("ok")
            and (r.get("dictate") or {}).get("latency_ms") is not None
        ]

    latest_take_lat = _lat(matrix_records, "latest_tts", "take")
    flash_take_lat = _lat(matrix_records, "bulbul_v4_flash", "take")
    latest_dictate_lat = _dictate_lat(matrix_records, "latest_tts")
    flash_dictate_lat = _dictate_lat(matrix_records, "bulbul_v4_flash")
    control_lat = [c["latency_ms"] for c in controls_clips if c.get("latency_ms") is not None]
    live_calls = live.get("live_calls") or []
    lines = [
        "## 16. Failure Modes, Latency Distribution & Cost Estimate",
        "",
        "### Failure modes observed",
        "",
        f"- **`[COUGH]` evidence heuristic:** latest TTS `32/33` evidence vs `15/33` (`45.5%`) on untagged Flash — the DSP "
        "heuristic has a high baseline false-positive rate; `te-IN_latest_tts_take1` had no measurable evidence (duration delta `0.16 s`).",
        f"- **Raw clipping:** latest TTS `12/33` vs Flash `9/33`; `warnings: []` on all `{_fmt(matrix_summary.get('total_clips'))}` matrix clips; "
        "mastering to `-1.0 dBTP` removes clipped playback samples.",
        "- **Odia Dictate code:** `od-IN` returns HTTP 400; `or-IN` and `auto` return 200. App maps `od-IN` -> `or-IN`; "
        "the matrix runner records the alias.",
        "- **Dictate self-correction:** cleaned-text recovery `8/20` (`40.0%`), raw `0/20`, Saaras `0/20`; partial cleanup "
        "`7/20` leaves the retracted action in the cleaned text; no cleanup `5/20`; Hindi/Tamil/Bengali `0/7`; `corrections[]` "
        "empty `20/20`; `degraded`/fallback `0/20`.",
        "- **Shield traps:** over-length raw (`36.28 s`) and shielded (`30.1 s`) clips exceeded Dictate's `30 s` cap, so no "
        "transcript was recorded for that trap; tags-only prompt was rejected before the API; one take per trap.",
        "- **Adversarial posters:** `bbox_norm` coverage sparse on tiny/handwritten/low-contrast/Hindi/textless posters; "
        "Romanized Hindi negations (`mat`/`nahi`/`na`/`bina`) not recognized by `has_negation`; DO/DON'T contradictions not "
        "flagged by `negation_warnings`; Prism `request_id` was `null` in the suite.",
        "- **Live latency variance:** fresh live calls measured Prism `2846.2 ms`, Mayura `3323.2 ms`, debrief TTS `5039.3 ms`, "
        "Odia Dictate `6404.6 ms` — slower than the Hour 0–4 spike probes (`130.2/119.9 ms`, `886.0/884.7/1089.5 ms`, "
        "`873.6/1347.7 ms`). Treat lower numbers as best-case, not guarantees.",
        "- **Serverless constraints:** rate-limit buckets are in-memory per instance (reset on cold start, not shared across "
        "Vercel instances); custom WAV data URLs in the signed poster token can reach several hundred KB to ~1 MB.",
        "",
        "### Latency distribution (measured)",
        "",
        "| Workload | Calls | p50 ms | p95 ms | Max ms | Notes |",
        "|---|---:|---:|---:|---:|---|",
    ]

    def _row(label: str, values: list[float], notes: str) -> None:
        lines.append(
            f"| {label} | {len(values)} | {_fmt_num(_percentile(values, 0.5), 1)} | {_fmt_num(_percentile(values, 0.95), 1)} | "
            f"{_fmt_num(max(values) if values else None, 1)} | {notes} |"
        )

    _row("Panic matrix — latest TTS takes", latest_take_lat, "33 takes across 11 languages; median 2663.1 ms")
    _row("Panic matrix — Bulbul v4 Flash takes", flash_take_lat, "33 takes; median 1955.4 ms")
    _row("Panic matrix — Dictate on latest clips", latest_dictate_lat, "44 clips (takes + controls)")
    _row("Panic matrix — Dictate on Flash clips", flash_dictate_lat, "44 clips (takes + controls)")
    _row("Untagged control — latest TTS", control_lat, "24 clips (12 tagged + 12 untagged)")
    lines.append(
        f"| Dictate benchmark — Dictate | 20 | {_fmt_num((bench_latency.get('dictate') or {}).get('p50_ms'), 1)} | "
        f"{_fmt_num((bench_latency.get('dictate') or {}).get('p95_ms'), 1)} | "
        f"{_fmt_num((bench_latency.get('dictate') or {}).get('max_ms'), 1)} | 20 rushed utterances |"
    )
    lines.append(
        f"| Dictate benchmark — Saaras v4 | 20 | {_fmt_num((bench_latency.get('saaras') or {}).get('p50_ms'), 1)} | "
        f"{_fmt_num((bench_latency.get('saaras') or {}).get('p95_ms'), 1)} | "
        f"{_fmt_num((bench_latency.get('saaras') or {}).get('max_ms'), 1)} | raw-transcript baseline |"
    )
    lines.append(
        f"| Dictate benchmark — latest TTS | 20 | {_fmt_num((bench_latency.get('tts') or {}).get('p50_ms'), 1)} | "
        f"{_fmt_num((bench_latency.get('tts') or {}).get('p95_ms'), 1)} | "
        f"{_fmt_num((bench_latency.get('tts') or {}).get('max_ms'), 1)} | fixture synthesis |"
    )
    live_lat = [
        c.get("latency_ms") if c.get("latency_ms") is not None else c.get("ttfa_ms")
        for c in live_calls
    ]
    live_lat = [v for v in live_lat if v is not None]
    lines += [
        f"| Live telemetry calls | {len(live_lat)} | {_fmt_num(_percentile(live_lat, 0.5), 1)} | "
        f"{_fmt_num(_percentile(live_lat, 0.95), 1)} | {_fmt_num(max(live_lat) if live_lat else None, 1)} | "
        "Prism 2846.2, Mayura 3323.2, debrief TTS 5039.3, Odia Dictate 6404.6 ms |",
        "| Spike probes — Prism | 2 | — | — | 130.2 | 130.2 ms safe, 119.9 ms danger |",
        "| Spike probes — Mayura | 3 | — | — | 1089.5 | 886.0 / 884.7 / 1089.5 ms; `ur-IN` 400 at 287.2 ms |",
        "| Spike probes — Dictate | 2 | — | — | 1347.7 | 873.6 ms Hinglish, 1347.7 ms English |",
        "| Spike probes — Document AI Extract | 3 | — | — | 5800.0 | 5.4 / 5.4 / 5.8 s elapsed |",
        "",
        "### Cost estimate (documented list prices; excludes unpublished preview pricing)",
        "",
        "List prices from `docs/research/sponsor-technology.md`: Dictate `₹0.50/min`; Saaras v4 `₹0.49/min`; Bulbul v4 Flash "
        "`₹20/10k chars`; Mayura `₹2/1k chars`; Prism `₹4/1M input tokens` (`₹0` output); Document AI `₹1–2.50/page`. "
        "Pricing for **Sarvam's latest TTS model** and **Sarvam 105B** is not published in the repo docs, so those calls are "
        "excluded from the subtotals below.",
        "",
        "| Per-drill unit | Assumption | Estimate |",
        "|---|---|---:|",
        "| Dictate | 30 s clip (cap) | ₹0.25 |",
        "| Prism | ~500 input tokens | ₹0.002 |",
        "| Bulbul v4 Flash debrief | 300 chars | ₹0.60 |",
        "| Mayura translation | 300 chars | ₹0.60 |",
        "| **Per drill (excluding latest TTS)** | 30 s Dictate + 300-char Flash + 300-char Mayura | **≈ ₹1.45** |",
        "| Poster upload (one-time) | 1 page | ₹1–2.50 |",
        "",
        "**Evidence-run known subtotal (excluding latest TTS, 105B, and earlier spike/fixture runs):**",
        "",
        "| Run | Measured volume | Known cost |",
        "|---|---|---:|",
        "| Panic matrix — Dictate | 88 clips, 743.6 s (12.39 min) | ₹6.20 |",
        "| Panic matrix — Bulbul v4 Flash TTS | 44 clips, 4,360 chars | ₹8.72 |",
        "| Untagged control — Saaras ASR | 24 clips, 212.2 s (3.54 min) | ₹1.73 |",
        "| Dictate benchmark — Dictate + Saaras | 20 clips, 103.0 s each (1.72 min × 2) | ₹1.70 |",
        "| Shield — successful Dictate calls | 9 clips, 83.38 s (1.39 min) | ₹0.69 |",
        "| Adversarial posters — Document AI Extract | 10 pages | ₹10–25 |",
        "| **Known subtotal** | — | **≈ ₹29–44** |",
        "",
        "Assumptions: measured clip durations and character counts from `data/fixtures/panic_matrix.json`, "
        "`data/fixtures/audio/controls/manifest.json`, `data/fixtures/audio/dictate-benchmark/results.json`, and "
        "`data/fixtures/shield_evidence.json`; latest TTS preview pricing and 105B pricing are not in the repo docs and are "
        "excluded; no retries occurred in these runs (`attempts == 1`).",
        "",
    ]
    return lines


def _render_recommendations_section() -> list[str]:
    return [
        "## 17. Recommendations to Team Sarvam",
        "",
        "1. **TTS tags & `[COUGH]`:** publish per-voice/per-tag reliability and a machine-readable signal for tag rendering; "
        "document that DSP cough evidence has a high baseline false-positive rate on untagged Flash (`15/33`), and keep "
        "multi-take guidance for `[COUGH]`.",
        "2. **Clipping metadata:** add `peak_dbfs` / `clipped_samples` warnings or response metadata; raw `<shout>` clipping "
        "occurred on both models (`12/33` latest, `9/33` Flash) with `warnings: []`.",
        "3. **Odia Dictate code:** accept `od-IN` as an alias for `or-IN` (or document `or-IN` prominently); the app now maps "
        "`od-IN` -> `or-IN`.",
        "4. **Dictate self-correction:** cleaned-text recovery was `8/20` (`40.0%`) and `0/7` for Hindi/Tamil/Bengali; partial "
        "cleanup often removes only the hesitation marker while keeping the retracted action. Improve backtrack cleanup or "
        "expose a confidence/backtrack signal, and document that raw `transcript` is the safety anchor.",
        "5. **`corrections[]` semantics:** it was empty in `20/20` even with vocabulary passed; document clearly that it logs "
        "custom vocabulary rules, not spoken self-corrections.",
        "6. **Latency guidance:** Dictate p50 `7.1 s` / p95 `14.0 s`, Saaras p50 `5.1 s` / p95 `9.4 s`, TTS p50 `3.6 s` / p95 "
        "`18.5 s`; live Prism `2.8 s`, Mayura `3.3 s`, debrief TTS `5.0 s`. Publish realistic end-to-end latency ranges and "
        "consider streaming/async Dictate for long clips.",
        "7. **Prism / Mayura request IDs:** expose `request_id` consistently in body or `x-request-id` header (now captured in "
        "live telemetry rows); document latency variance under load.",
        "8. **Mayura:** reduce English code-mixing in safety debriefs and document the `ur-IN` rejection and 11-language allowlist.",
        "9. **Document AI Extract:** improve `bbox_norm` coverage on tiny/handwritten/low-contrast/Hindi/textless posters; "
        "surface DO/DON'T contradictions in warnings; add Romanized Hindi negations (`mat`/`nahi`/`na`/`bina`) to negation checks.",
        "10. **Sarvam 105B:** add hazard-specific guardrails/examples for the fallback coach and poster reasoner, and expose "
        "`request_id` on every response.",
        "11. **Rate limits & serverless:** document per-key concurrency/429 behavior and shared-quota guidance for serverless "
        "deployments; in-memory per-instance buckets are best-effort abuse protection, not a global quota.",
        "",
    ]
