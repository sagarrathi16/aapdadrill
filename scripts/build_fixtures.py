#!/usr/bin/env python3
"""Build bundled fixtures from the live spike results.

Copies selected mastered WAVs into data/fixtures/audio/ and writes
data/fixtures/drills.json + data/fixtures/posters.json. All confidential
preview identifiers are stripped/sanitized.
"""
from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import FLASH_MODEL_LABEL, PUBLIC_MODEL_LABEL, get_settings  # noqa: E402
from backend.drills import DRILLS  # noqa: E402
from backend.sarvam_extract import (  # noqa: E402
    build_negation_warnings,
    normalize_extract_result,
    parse_extract_regions,
)


def _load_json(path: Path) -> Any:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _audio_entry(record: dict[str, Any], drill_id: str, lang: str, kind: str, source: str) -> dict[str, Any] | None:
    if not record or not record.get("ok"):
        return None
    mastered_rel = record.get("mastered_wav")
    if not mastered_rel:
        return None
    src = ROOT / mastered_rel
    if not src.is_file():
        return None
    dest_name = f"{drill_id}_{lang}_{kind}.wav"
    dest = ROOT / "data" / "fixtures" / "audio" / dest_name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return {
        "file": f"audio/{dest_name}",
        "url": f"/api/audio/fixtures/audio/{dest_name}",
        "source": source,
        "model_label": PUBLIC_MODEL_LABEL if source == "latest_tts" else FLASH_MODEL_LABEL,
        "speaker": record.get("speaker"),
        "language_code": lang,
        "request_id": record.get("request_id"),
        "warnings": record.get("warnings") or [],
        "duration_s": record.get("duration_s"),
        "raw_peak_dbfs": record.get("raw_peak_dbfs"),
        "raw_clipped_samples": record.get("raw_clipped_samples"),
        "raw_clipped_runs": record.get("raw_clipped_runs"),
        "max_clipped_run": record.get("max_clipped_run"),
        "true_peak_dbtp": record.get("true_peak_dbtp"),
        "mastered_peak_dbtp": record.get("mastered_peak_dbtp"),
        "mastered_lufs": record.get("mastered_lufs"),
        "cough_detected": record.get("cough_detected"),
        "cough_evidence": record.get("cough_evidence") or [],
        "duration_delta_s": record.get("duration_delta_s"),
        "latency_ms": record.get("latency_ms"),
        "tags_used": record.get("tags_used") or [],
        "prompt_text": record.get("prompt_text"),
    }


def _pick_best_panic(
    candidates: list[dict[str, Any]],
    lang: str,
    tag_prefix: str | None = None,
) -> dict[str, Any] | None:
    matching = [c for c in candidates if c.get("ok") and c.get("language_code") == lang]
    if tag_prefix:
        matching = [c for c in matching if str(c.get("tag") or "").startswith(tag_prefix)]
    if not matching:
        return None

    def score(rec: dict[str, Any]) -> tuple:
        return (
            1 if rec.get("cough_detected") else 0,
            float(rec.get("duration_delta_s") or 0.0),
            int(rec.get("cough_count") or 0),
            float(rec.get("duration_s") or 0.0),
        )

    return max(matching, key=score)


def build_drills_fixture(results: dict[str, Any], settings) -> dict[str, Any]:
    spike_a_takes = (results.get("spike_a") or {}).get("takes") or []
    fixture_synth = results.get("fixture_synthesis") or {}
    flash_records = fixture_synth.get("flash") or []
    dispatcher_records = fixture_synth.get("dispatcher") or []
    extra_panic_records = fixture_synth.get("panic") or []
    drills_out: dict[str, Any] = {}
    for drill in DRILLS:
        audio_by_lang: dict[str, Any] = {}
        for lang in drill.languages:
            voice = drill.voices[lang]
            if drill.id == "grease-fire":
                panic_rec = _pick_best_panic(spike_a_takes, lang, tag_prefix="spike_a_")
            else:
                panic_rec = _pick_best_panic(
                    extra_panic_records, lang, tag_prefix=f"fixture_{drill.id}_{lang}_panic"
                )
            flash_rec = next(
                (r for r in flash_records if r.get("tag") == f"fixture_{drill.id}_{lang}_flash"),
                None,
            )
            dispatcher_rec = next(
                (r for r in dispatcher_records if r.get("tag") == f"fixture_{drill.id}_{lang}_dispatcher"),
                None,
            )
            entry: dict[str, Any] = {}
            if panic_rec:
                audio = _audio_entry(panic_rec, drill.id, lang, "panic", "latest_tts")
                if audio:
                    entry["panic"] = audio
            if flash_rec:
                audio = _audio_entry(flash_rec, drill.id, lang, "flash", "bulbul_v4_flash")
                if audio:
                    entry["flash"] = audio
            if dispatcher_rec:
                audio = _audio_entry(dispatcher_rec, drill.id, lang, "dispatcher", "latest_tts")
                if audio:
                    entry["dispatcher"] = audio
            if entry:
                audio_by_lang[lang] = entry
        drills_out[drill.id] = {"audio": audio_by_lang}

    extract_records = []
    for rec in results.get("extract") or []:
        cleaned = {k: v for k, v in rec.items() if k not in {"results", "annotations"}}
        extract_records.append(cleaned)

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model_label": PUBLIC_MODEL_LABEL,
        "flash_model_label": FLASH_MODEL_LABEL,
        "drills": drills_out,
        "probe": results.get("probe") or {},
        "spike_a": results.get("spike_a") or {},
        "spike_b": results.get("spike_b") or {},
        "fixture_synthesis": fixture_synth,
        "dictate": results.get("dictate") or [],
        "prism": results.get("prism") or [],
        "extract": extract_records,
        "mayura": results.get("mayura") or [],
        "decision": results.get("decision") or {},
    }
    return json.loads(settings.sanitize(json.dumps(payload, ensure_ascii=False)))


def build_posters_fixture(results: dict[str, Any], settings) -> list[dict[str, Any]]:
    layout = _load_json(ROOT / "data" / "fixtures" / "posters" / "poster_layout.json") or []
    layout_by_slug = {item.get("slug"): item for item in layout if isinstance(item, dict)}
    posters: list[dict[str, Any]] = []
    for rec in results.get("extract") or []:
        slug = rec.get("slug")
        base = layout_by_slug.get(slug) or {}
        res_body = rec.get("results") or {}
        result = res_body.get("result") or {}
        annotations = res_body.get("annotations")
        normalized = normalize_extract_result(result)
        regions = parse_extract_regions(annotations, result)
        if not regions:
            regions = base.get("bbox_regions") or []
        hazards = normalized["hazards"] or base.get("hazards") or []
        dos = normalized["critical_dos"] or base.get("critical_dos") or []
        donts = normalized["critical_donts"] or base.get("critical_donts") or []
        posters.append(
            {
                "slug": slug,
                "title": normalized["title"] or base.get("title") or "Safety Poster",
                "image": base.get("image") or f"posters/{slug}.png",
                "hazards": hazards,
                "critical_dos": dos,
                "critical_donts": donts,
                "bbox_regions": regions,
                "negation_warnings": build_negation_warnings(hazards, dos, donts),
                "extract_meta": {
                    "source": "document_ai_extract",
                    "model": "sarvam-vision-v1",
                    "job_id": rec.get("job_id"),
                    "status": rec.get("status"),
                    "elapsed_s": rec.get("elapsed_s"),
                },
            }
        )
    if not posters:
        for item in layout:
            hazards = item.get("hazards") or []
            dos = item.get("critical_dos") or []
            donts = item.get("critical_donts") or []
            posters.append(
                {
                    "slug": item.get("slug"),
                    "title": item.get("title"),
                    "image": item.get("image"),
                    "hazards": hazards,
                    "critical_dos": dos,
                    "critical_donts": donts,
                    "bbox_regions": item.get("bbox_regions") or [],
                    "negation_warnings": build_negation_warnings(hazards, dos, donts),
                    "extract_meta": {"source": "offline_layout_fixture"},
                }
            )
    return json.loads(settings.sanitize(json.dumps(posters, ensure_ascii=False)))


def main() -> int:
    settings = get_settings()
    results_path = ROOT / "tmp" / "spike" / "results.json"
    if not results_path.is_file():
        print(f"ERROR: {results_path} not found. Run scripts/spike_beta_aapdadrill.py first.", file=sys.stderr)
        return 2
    results = json.loads(results_path.read_text(encoding="utf-8"))
    drills_fixture = build_drills_fixture(results, settings)
    posters_fixture = build_posters_fixture(results, settings)
    fixtures_dir = settings.fixtures_dir
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    (fixtures_dir / "drills.json").write_text(
        json.dumps(drills_fixture, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (fixtures_dir / "posters.json").write_text(
        json.dumps(posters_fixture, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    audio_files = sorted((fixtures_dir / "audio").glob("*.wav"))
    print(f"Wrote {fixtures_dir / 'drills.json'} and {fixtures_dir / 'posters.json'}")
    print(f"Audio fixtures: {len(audio_files)} WAV files")
    for drill_id, entry in drills_fixture["drills"].items():
        langs = sorted(entry["audio"].keys())
        print(f"  {drill_id}: {len(langs)} languages ({', '.join(langs)})")
    print(f"Poster fixtures: {len(posters_fixture)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
