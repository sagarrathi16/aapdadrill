"""Regenerate alert-only panic clips (no spoken solution) + emergency alert tone.

- 4 Beta suspense languages (hi/en/ta/bn): 3 takes each with Sarvam's latest TTS
  model, pick the best take with a detected cough.
- 7 Flash fallback languages (te/gu/kn/ml/mr/pa/od): Mayura formal translation of
  the alert-only prompt + Bulbul v4 Flash.
- Adds a procedural two-tone emergency alert tone at data/fixtures/audio/alert_siren.wav.

Updates data/fixtures/drills.json and data/fixtures/language_packs.json.
"""
from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend import audio_dsp  # noqa: E402
from backend.config import FLASH_MODEL_LABEL, PUBLIC_MODEL_LABEL, get_settings  # noqa: E402
from backend.drills import DRILLS  # noqa: E402
from backend.sarvam_debrief import DEFAULT_FLASH_SPEAKERS, SarvamDebrief  # noqa: E402
from backend.sarvam_tts import SarvamTTS  # noqa: E402

SUSPENSE_VOICES = {
    "varun_en_suspense",
    "mukul_hi_suspense",
    "aravind_ta_suspense",
    "bimal_bn_suspense",
}
TAG_RE = re.compile(r"<[^>]+>|\[[A-Z]+\]")


def strip_tags(text: str) -> str:
    return re.sub(r"\s+", " ", TAG_RE.sub(" ", text)).strip()


def audio_entry(record: dict, drill_id: str, lang: str, source: str) -> dict:
    analysis = record.get("analysis") or {}
    master = record.get("master_info") or {}
    return {
        "file": f"audio/{drill_id}_{lang}_panic.wav",
        "url": f"/api/audio/fixtures/audio/{drill_id}_{lang}_panic.wav",
        "source": source,
        "model_label": PUBLIC_MODEL_LABEL if source == "latest_tts" else FLASH_MODEL_LABEL,
        "speaker": record.get("speaker"),
        "language_code": lang,
        "request_id": record.get("request_id"),
        "warnings": record.get("warnings") or [],
        "duration_s": analysis.get("duration_s"),
        "raw_peak_dbfs": analysis.get("raw_peak_dbfs"),
        "raw_clipped_samples": analysis.get("raw_clipped_samples"),
        "raw_clipped_runs": analysis.get("raw_clipped_runs"),
        "max_clipped_run": analysis.get("max_clipped_run"),
        "true_peak_dbtp": analysis.get("true_peak_dbtp"),
        "mastered_peak_dbtp": master.get("mastered_peak_dbtp"),
        "mastered_lufs": master.get("mastered_lufs"),
        "cough_detected": analysis.get("cough_detected"),
        "cough_evidence": ["cough_transients"] if analysis.get("cough_detected") else [],
        "duration_delta_s": None,
        "latency_ms": record.get("latency_ms"),
        "tags_used": record.get("tags_used") or [],
        "prompt_text": record.get("prompt_text"),
    }


def make_siren(path: Path) -> dict:
    sr = 24000
    duration = 2.0
    t = np.arange(int(sr * duration)) / sr
    freq = np.where((np.floor(t / 0.25) % 2) == 0, 880.0, 660.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / sr
    wave = 0.6 * np.sin(phase)
    fade = int(sr * 0.015)
    wave[:fade] *= np.linspace(0.0, 1.0, fade)
    wave[-fade:] *= np.linspace(1.0, 0.0, fade)
    raw = audio_dsp.write_wav_bytes(wave.astype(np.float32), sr)
    mastered, analysis, master = audio_dsp.master_wav_bytes(raw)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(mastered)
    return {
        "file": "audio/alert_siren.wav",
        "url": "/api/audio/fixtures/audio/alert_siren.wav",
        "source": "procedural_siren",
        "model_label": "Emergency alert tone",
        "duration_s": analysis.get("duration_s"),
        "mastered_peak_dbtp": master.get("mastered_peak_dbtp"),
        "mastered_lufs": master.get("mastered_lufs"),
    }


def pick_best(records: list[dict]) -> dict:
    def score(rec: dict) -> tuple:
        analysis = rec.get("analysis") or {}
        return (
            1 if analysis.get("cough_detected") else 0,
            int(analysis.get("cough_count") or 0),
            float(analysis.get("duration_s") or 0.0),
        )

    return max(records, key=score)


async def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    settings = get_settings()
    if not settings.use_live:
        print("ERROR: live Sarvam credentials are not configured", file=sys.stderr)
        return 2

    fixtures_dir = settings.fixtures_dir
    drills_path = fixtures_dir / "drills.json"
    packs_path = fixtures_dir / "language_packs.json"
    drills_fixture = json.loads(drills_path.read_text(encoding="utf-8"))
    packs = json.loads(packs_path.read_text(encoding="utf-8")) if packs_path.is_file() else {}

    siren = make_siren(fixtures_dir / "audio" / "alert_siren.wav")
    drills_fixture["alert"] = siren
    print(f"[alert] procedural siren written ({siren['duration_s']}s)", flush=True)

    debrief = SarvamDebrief(settings=settings)
    tts = SarvamTTS(settings=settings)
    translate_sem = asyncio.Semaphore(6)

    async def translate(text: str, lang: str) -> str:
        async with translate_sem:
            res = await debrief.translate(text, "en-IN", lang, mode="formal")
            return (res.get("translated_text") or "").strip()

    try:
        for drill in DRILLS:
            audio_map = drills_fixture["drills"][drill.id].setdefault("audio", {})
            pack = packs.setdefault(drill.id, {})
            for lang in drill.languages:
                voice = drill.voices.get(lang)
                if voice is None:
                    continue
                alert_prompt = drill.alert_prompts.get(lang) or drill.alert_prompts.get("en-IN") or ""
                if not alert_prompt:
                    continue
                if voice.suspense in SUSPENSE_VOICES:
                    print(f"[{drill.id}] {lang}: 3 suspense takes...", flush=True)
                    takes = await asyncio.gather(
                        *[
                            tts.synthesize(
                                text=alert_prompt,
                                language_code=lang,
                                speaker=voice.suspense,
                                model_slot="latest_tts",
                            )
                            for _ in range(3)
                        ]
                    )
                    ok = [r for r in takes if r.get("ok")]
                    if not ok:
                        print(f"  ERROR {lang}: {takes[0].get('error')}", flush=True)
                        continue
                    best = pick_best(ok)
                    dest = fixtures_dir / "audio" / f"{drill.id}_{lang}_panic.wav"
                    dest.write_bytes(best["mastered_wav"])
                    audio_map.setdefault(lang, {})["panic"] = audio_entry(best, drill.id, lang, "latest_tts")
                    print(
                        f"[{drill.id}] {lang}: done (cough={bool((best.get('analysis') or {}).get('cough_detected'))}, "
                        f"dur={(best.get('analysis') or {}).get('duration_s')}s)",
                        flush=True,
                    )
                else:
                    print(f"[{drill.id}] {lang}: translating alert-only prompt...", flush=True)
                    source_text = strip_tags(drill.alert_prompts.get("en-IN") or alert_prompt)
                    translated = await translate(source_text, lang)
                    if not translated:
                        print(f"  ERROR {lang}: empty translation", flush=True)
                        continue
                    speaker = voice.flash or DEFAULT_FLASH_SPEAKERS[lang]
                    res = await tts.synthesize(
                        text=translated,
                        language_code=lang,
                        speaker=speaker,
                        model_slot="bulbul_v4_flash",
                    )
                    if not res.get("ok"):
                        print(f"  ERROR {lang}: {res.get('error')}", flush=True)
                        continue
                    dest = fixtures_dir / "audio" / f"{drill.id}_{lang}_panic.wav"
                    dest.write_bytes(res["mastered_wav"])
                    audio_map.setdefault(lang, {})["panic"] = audio_entry(res, drill.id, lang, "bulbul_v4_flash")
                    pack.setdefault(lang, {})["panic_prompt"] = translated
                    print(f"[{drill.id}] {lang}: done (flash)", flush=True)

        drills_path.write_text(json.dumps(drills_fixture, ensure_ascii=False, indent=2), encoding="utf-8")
        packs_path.write_text(json.dumps(packs, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Wrote {drills_path} and {packs_path}")
    finally:
        await debrief.aclose()
        await tts.aclose()
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
