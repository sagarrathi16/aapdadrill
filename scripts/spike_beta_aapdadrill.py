#!/usr/bin/env python3
"""Hour 0-4 live physics spike for AapdaDrill (Spike A) + Sukhan backup (Spike B).

Runs provisioning probes, 12 multi-take AapdaDrill panic clips across hi/en/ta/bn
suspense voices, Flash baselines, Dictate/Prism/Extract/Mayura probes, and 12
Sukhan couplet clips. Saves sanitized telemetry and mastered fixture candidates.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import re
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
from backend.config import (  # noqa: E402
    DICTATE_MODEL_ID,
    FLASH_MODEL_ID,
    FLASH_MODEL_LABEL,
    MAYURA_MODEL_ID,
    PRISM_MODEL_ID,
    PUBLIC_MODEL_LABEL,
    SAARAS_MODEL_ID,
    VISION_MODEL_ID,
    get_settings,
)
from backend.drills import DRILLS, get_drill  # noqa: E402
from backend.sarvam_dictate import compute_backtrack_diff  # noqa: E402
from backend.sop_engine import check_critical_donts, compute_rule_hash  # noqa: E402

TAG_RE = re.compile(r"<[^>]+>|\[[A-Z]+\]")
TERMINAL_EXTRACT = {"completed", "partially_completed", "failed", "rejected"}

EXTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "poster_title": {"type": "string", "description": "Title printed on the safety poster"},
        "hazards": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Hazards shown on the poster",
        },
        "critical_dos": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Safe actions the poster tells people to do",
        },
        "critical_donts": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Forbidden actions the poster warns NOT to do; preserve negation words like NOT or NEVER",
        },
    },
}

SPIKE_A_VOICES = [
    ("varun_en_suspense", "en-IN"),
    ("mukul_hi_suspense", "hi-IN"),
    ("aravind_ta_suspense", "ta-IN"),
    ("bimal_bn_suspense", "bn-IN"),
]

SUKHAN_CLIPS = [
    {
        "id": "sukhan_hi_1",
        "language_code": "hi-IN",
        "speaker": "ratan_hi_latenight_warm",
        "text": "<whisper>सुनो...</whisper> फ़िराक़ की तरह तसव्वुर में कोई चाँद निकला है,\nतुम्हारे होंठों पे एक नया सवाल निकला है। [SIGH] ... क्या तुमने सुना?",
    },
    {
        "id": "sukhan_hi_2",
        "language_code": "hi-IN",
        "speaker": "ratan_hi_latenight_warm",
        "text": "रात की खामोशी में... एक धीमी साँस,\n<whisper>दिल ने कहा—ठहरो,</whisper> फिर चल पड़े हम। [SIGH] ... कहाँ जाना है?",
    },
    {
        "id": "sukhan_mr_1",
        "language_code": "mr-IN",
        "speaker": "mrunal_mr_narration",
        "text": "<whisper>थांबा...</whisper> शब्दांच्या मागे एक श्वास आहे,\nआणि श्वासाच्या मागे एक कथा. [SIGH] ... ऐकता का?",
    },
    {
        "id": "sukhan_pa_1",
        "language_code": "pa-IN",
        "speaker": "harpreet_pa_narration",
        "text": "<whisper>ਸੁਣੋ...</whisper> ਚੁੱਪ ਦੇ ਪਿੱਛੇ ਇੱਕ ਸਾਹ ਹੈ,\nਅਤੇ ਸਾਹ ਦੇ ਪਿੱਛੇ ਇੱਕ ਕਹਾਣੀ। [SIGH] ... ਸੁਣਦੇ ਹੋ?",
    },
]

DICTATE_VOCAB = [
    {"word": "metal lid", "sounds_like": ["metal lead", "metal lid", "metal leed"]},
    {"word": "stove", "sounds_like": ["stov", "gas stove"]},
    {"word": "112", "sounds_like": ["one one two", "one twelve"]},
]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def tags_used(text: str) -> list[str]:
    return TAG_RE.findall(text or "")


def silence_gaps(samples, sample_rate: int, threshold_db: float = -45.0, min_ms: float = 80.0) -> list[dict[str, float]]:
    import numpy as np

    frame_len = max(16, int(0.02 * sample_rate))
    hop = max(8, int(0.01 * sample_rate))
    if samples.size < frame_len:
        return []
    count = 1 + (samples.size - frame_len) // hop
    rms = []
    for i in range(count):
        seg = samples[i * hop : i * hop + frame_len]
        rms.append(float((seg.astype("float64") ** 2).mean()) ** 0.5)
    db = 20.0 * np.log10(np.maximum(np.array(rms), 1e-9))
    silent = db < threshold_db
    gaps: list[dict[str, float]] = []
    start = None
    for i, flag in enumerate(silent):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            dur_ms = (i - start) * hop / sample_rate * 1000.0
            if dur_ms >= min_ms:
                gaps.append({"start_s": round(start * hop / sample_rate, 3), "duration_ms": round(dur_ms, 1)})
            start = None
    if start is not None:
        dur_ms = (len(silent) - start) * hop / sample_rate * 1000.0
        if dur_ms >= min_ms:
            gaps.append({"start_s": round(start * hop / sample_rate, 3), "duration_ms": round(dur_ms, 1)})
    return gaps


class SpikeRunner:
    def __init__(self, settings, out_dir: Path):
        self.settings = settings
        self.out_dir = out_dir
        self.raw_dir = out_dir / "raw"
        self.mastered_dir = out_dir / "mastered"
        self.extract_dir = out_dir / "extract"
        for d in (self.raw_dir, self.mastered_dir, self.extract_dir):
            d.mkdir(parents=True, exist_ok=True)
        self.client = httpx.AsyncClient(
            base_url=settings.sarvam_base_url,
            headers={"api-subscription-key": settings.sarvam_api_key},
            timeout=httpx.Timeout(settings.tts_timeout_s, connect=20.0),
        )
        self.sem = asyncio.Semaphore(settings.tts_concurrency)

    async def aclose(self) -> None:
        await self.client.aclose()

    def sanitize(self, value: Any) -> Any:
        if isinstance(value, str):
            return self.settings.sanitize(value)
        if isinstance(value, dict):
            return {k: self.sanitize(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self.sanitize(v) for v in value]
        return value

    async def tts(
        self,
        *,
        tag: str,
        text: str,
        language_code: str,
        speaker: str,
        model_slot: str = "latest_tts",
        pace: float = 1.0,
        loudness: float = 1.0,
        temperature: float = 0.6,
        save: bool = True,
    ) -> dict[str, Any]:
        model = self.settings.sarvam_tts_model if model_slot == "latest_tts" else FLASH_MODEL_ID
        payload = {
            "text": text,
            "language_code": language_code,
            "speaker": speaker,
            "model": model,
            "speech_sample_rate": 24000,
            "output_audio_codec": "wav",
            "pace": pace,
            "loudness": loudness,
            "temperature": temperature,
        }
        record: dict[str, Any] = {
            "tag": tag,
            "model_slot": model_slot,
            "model_label": PUBLIC_MODEL_LABEL if model_slot == "latest_tts" else FLASH_MODEL_LABEL,
            "speaker": speaker,
            "language_code": language_code,
            "prompt_text": text,
            "tags_used": tags_used(text),
            "ok": False,
        }
        async with self.sem:
            start = time.perf_counter()
            try:
                resp = await self.client.post("/text-to-speech", json=payload)
                latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
            except Exception as exc:  # noqa: BLE001
                record["error"] = self.sanitize(f"{type(exc).__name__}: {exc}")
                return record
        record["status"] = resp.status_code
        record["latency_ms"] = latency_ms
        record["ttfa_ms"] = latency_ms
        if resp.status_code != 200:
            record["error"] = self.sanitize(resp.text[:500])
            return record
        try:
            body = resp.json()
        except Exception:  # noqa: BLE001
            record["error"] = "non-JSON response"
            return record
        audios = body.get("audios") or []
        if not audios:
            record["error"] = "response missing audios"
            return record
        raw_wav = base64.b64decode(audios[0])
        warnings = body.get("warnings")
        if warnings is None:
            warnings = []
        header_warnings = {k: v for k, v in resp.headers.items() if "warn" in k.lower()}
        try:
            mastered_wav, analysis, master_info = audio_dsp.master_wav_bytes(raw_wav)
        except Exception as exc:  # noqa: BLE001
            record["error"] = self.sanitize(f"DSP error: {type(exc).__name__}: {exc}")
            return record
        record.update(
            {
                "ok": True,
                "request_id": body.get("request_id"),
                "warnings": warnings,
                "header_warnings": header_warnings,
                "analysis": analysis,
                "master_info": master_info,
                "raw_bytes": len(raw_wav),
                "mastered_bytes": len(mastered_wav),
            }
        )
        if save:
            raw_path = self.raw_dir / f"{tag}.wav"
            mastered_path = self.mastered_dir / f"{tag}.wav"
            raw_path.write_bytes(raw_wav)
            mastered_path.write_bytes(mastered_wav)
            record["raw_wav"] = str(raw_path.relative_to(ROOT))
            record["mastered_wav"] = str(mastered_path.relative_to(ROOT))
        return record

    async def probe_stream(self) -> dict[str, Any]:
        payload = {
            "text": "Emergency drill audio stream probe.",
            "language_code": "en-IN",
            "speaker": "varun_en_suspense",
            "model": self.settings.sarvam_tts_model,
            "speech_sample_rate": 24000,
        }
        start = time.perf_counter()
        try:
            resp = await self.client.post("/text-to-speech/stream", json=payload)
            latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
            return {
                "status": resp.status_code,
                "latency_ms": latency_ms,
                "content_type": resp.headers.get("content-type"),
                "bytes": len(resp.content),
                "stream_enabled": resp.status_code == 200,
                "error": self.sanitize(resp.text[:300]) if resp.status_code != 200 else None,
            }
        except Exception as exc:  # noqa: BLE001
            return {"status": None, "error": self.sanitize(f"{type(exc).__name__}: {exc}")}

    async def dictate(
        self,
        *,
        tag: str,
        audio_bytes: bytes,
        filename: str,
        language_code: str,
        mode: str = "codemix",
        vocabulary: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        data: dict[str, str] = {
            "language_code": language_code,
            "mode": mode,
            "model": DICTATE_MODEL_ID,
        }
        if vocabulary:
            data["vocabulary"] = json.dumps(vocabulary, ensure_ascii=False)
        files = {"file": (filename, audio_bytes, "audio/wav")}
        start = time.perf_counter()
        try:
            resp = await self.client.post("/v2/dictate", data=data, files=files)
            latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
        except Exception as exc:  # noqa: BLE001
            return {"tag": tag, "ok": False, "error": self.sanitize(f"{type(exc).__name__}: {exc}")}
        record: dict[str, Any] = {
            "tag": tag,
            "status": resp.status_code,
            "latency_ms": latency_ms,
            "ok": resp.status_code == 200,
        }
        if resp.status_code != 200:
            record["error"] = self.sanitize(resp.text[:500])
            return record
        body = resp.json()
        transcript = body.get("transcript") or ""
        text = body.get("text") or transcript
        degraded = body.get("degraded")
        record.update(
            {
                "request_id": body.get("request_id") or resp.headers.get("x-request-id"),
                "transcript": transcript,
                "text": text,
                "degraded": degraded,
                "corrections": body.get("corrections") or [],
                "usage": body.get("usage") or {},
                "backtrack_diff": compute_backtrack_diff(transcript, text),
            }
        )
        if degraded is not None:
            fallback_data = {"model": SAARAS_MODEL_ID, "mode": mode, "language_code": language_code}
            try:
                fb = await self.client.post("/speech-to-text", data=fallback_data, files=files)
                record["saaras_fallback_status"] = fb.status_code
                if fb.status_code == 200:
                    fb_body = fb.json()
                    record["saaras_transcript"] = fb_body.get("transcript") or ""
                    record["saaras_request_id"] = fb_body.get("request_id")
            except Exception as exc:  # noqa: BLE001
                record["saaras_fallback_error"] = self.sanitize(str(exc))
        return record

    async def prism(self, *, tag: str, state: dict[str, Any], action: str) -> dict[str, Any]:
        payload = {
            "model": PRISM_MODEL_ID,
            "state": state,
            "questions": {
                "sop_compliance": {
                    "type": "choice",
                    "instructions": (
                        "Choose how well the user's emergency action follows the safety SOP rules. "
                        "critical_violation means it does something explicitly forbidden or dangerous. "
                        "partial_missing_step means it is on the right track but misses a critical step. "
                        "safe_correct means it follows the critical dos and avoids all critical donts."
                    ),
                    "criteria": {
                        "safe_correct": "The action follows the critical dos and avoids every critical don't.",
                        "partial_missing_step": "The action is safe but misses one or more critical steps.",
                        "critical_violation": "The action does something explicitly forbidden or dangerous.",
                    },
                }
            },
        }
        start = time.perf_counter()
        try:
            resp = await self.client.post("/v2/systemone", json=payload)
            latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
        except Exception as exc:  # noqa: BLE001
            return {"tag": tag, "ok": False, "error": self.sanitize(f"{type(exc).__name__}: {exc}")}
        record: dict[str, Any] = {"tag": tag, "status": resp.status_code, "latency_ms": latency_ms, "ok": resp.status_code == 200}
        if resp.status_code != 200:
            record["error"] = self.sanitize(resp.text[:500])
            return record
        body = resp.json()
        answer = (body.get("answers") or {}).get("sop_compliance") or {}
        record.update(
            {
                "answer": answer,
                "choice": answer.get("choice"),
                "probabilities": answer.get("probabilities"),
                "confidence": answer.get("confidence"),
                "usage": body.get("usage"),
            }
        )
        return record

    async def extract(self, *, slug: str, image_path: Path, language: str = "en-IN") -> dict[str, Any]:
        image_bytes = image_path.read_bytes()
        files = [("file", (image_path.name, image_bytes, "image/png"))]
        data = {
            "schema": json.dumps(EXTRACT_SCHEMA, ensure_ascii=False),
            "language": language,
            "model": VISION_MODEL_ID,
            "mode": "basic",
            "output_format": "json",
        }
        start = time.perf_counter()
        try:
            resp = await self.client.post("/doc-ai/v1/job/extract", data=data, files=files)
        except Exception as exc:  # noqa: BLE001
            return {"slug": slug, "ok": False, "error": self.sanitize(f"{type(exc).__name__}: {exc}")}
        if resp.status_code not in (200, 201, 202):
            return {"slug": slug, "ok": False, "status": resp.status_code, "error": self.sanitize(resp.text[:500])}
        job = resp.json()
        job_id = job.get("job_id")
        record: dict[str, Any] = {
            "slug": slug,
            "ok": False,
            "job_id": job_id,
            "submit_status": resp.status_code,
            "submit_response": job,
            "polls": [],
        }
        poll_interval = max(5.0, self.settings.extract_poll_interval_s)
        status = job.get("status") or "pending"
        for _ in range(24):
            await asyncio.sleep(poll_interval)
            try:
                st_resp = await self.client.get(f"/doc-ai/v1/job/{job_id}/status")
            except Exception as exc:  # noqa: BLE001
                record["polls"].append({"error": self.sanitize(str(exc))})
                continue
            if st_resp.status_code != 200:
                record["polls"].append({"status_code": st_resp.status_code, "body": self.sanitize(st_resp.text[:200])})
                continue
            st_body = st_resp.json()
            status = st_body.get("status") or status
            record["polls"].append({"status": status, "elapsed_s": round(time.perf_counter() - start, 1)})
            if status in TERMINAL_EXTRACT:
                break
        record["status"] = status
        record["elapsed_s"] = round(time.perf_counter() - start, 1)
        if status in {"completed", "partially_completed"}:
            try:
                res_resp = await self.client.get(f"/doc-ai/v1/job/{job_id}/results")
                if res_resp.status_code == 200:
                    res_body = res_resp.json()
                    record["results"] = res_body
                    record["ok"] = True
                else:
                    record["error"] = self.sanitize(res_resp.text[:500])
            except Exception as exc:  # noqa: BLE001
                record["error"] = self.sanitize(f"{type(exc).__name__}: {exc}")
        else:
            record["error"] = f"Extract job ended with status {status}"
        (self.extract_dir / f"{slug}.json").write_text(
            json.dumps(self.sanitize(record), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return record

    async def translate(self, *, text: str, source: str, target: str) -> dict[str, Any]:
        payload = {
            "input": text,
            "source_language_code": source,
            "target_language_code": target,
            "model": MAYURA_MODEL_ID,
            "mode": "modern-colloquial",
        }
        start = time.perf_counter()
        try:
            resp = await self.client.post("/translate", json=payload)
            latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
        except Exception as exc:  # noqa: BLE001
            return {"target": target, "ok": False, "error": self.sanitize(f"{type(exc).__name__}: {exc}")}
        record: dict[str, Any] = {"target": target, "status": resp.status_code, "latency_ms": latency_ms, "ok": resp.status_code == 200}
        if resp.status_code == 200:
            body = resp.json()
            record["translated_text"] = body.get("translated_text") or body.get("translation") or body.get("output") or ""
            record["raw"] = body
        else:
            record["error"] = self.sanitize(resp.text[:300])
        return record


def parse_extract_regions(annotations: Any, result: Any) -> list[dict[str, Any]]:
    regions: list[dict[str, Any]] = []

    def walk(node: Any, path: str) -> None:
        if isinstance(node, dict):
            sources = node.get("sources")
            if isinstance(sources, list) and sources:
                for src in sources:
                    if not isinstance(src, dict):
                        continue
                    bbox = src.get("bbox_norm") or src.get("bbox")
                    if isinstance(bbox, list) and len(bbox) == 4:
                        regions.append(
                            {
                                "field": path,
                                "bbox_norm": bbox,
                                "confidence": node.get("confidence"),
                                "text": node.get("value") or node.get("text") or "",
                                "page_num": src.get("page_num"),
                            }
                        )
            for key, value in node.items():
                walk(value, f"{path}.{key}" if path else str(key))
        elif isinstance(node, list):
            for idx, item in enumerate(node):
                walk(item, f"{path}[{idx}]")

    walk(annotations, "")
    return regions


def summarize_analysis(record: dict[str, Any]) -> dict[str, Any]:
    analysis = record.get("analysis") or {}
    master = record.get("master_info") or {}
    return {
        "ok": record.get("ok"),
        "status": record.get("status"),
        "latency_ms": record.get("latency_ms"),
        "request_id": record.get("request_id"),
        "warnings": record.get("warnings"),
        "cough_detected": analysis.get("cough_detected"),
        "cough_count": analysis.get("cough_count"),
        "cough_transients": analysis.get("cough_transients"),
        "raw_peak_dbfs": analysis.get("raw_peak_dbfs"),
        "raw_clipped_samples": analysis.get("raw_clipped_samples"),
        "raw_clipped_runs": analysis.get("raw_clipped_runs"),
        "max_clipped_run": analysis.get("max_clipped_run"),
        "true_peak_dbtp": analysis.get("true_peak_dbtp"),
        "mastered_peak_dbtp": master.get("mastered_peak_dbtp"),
        "mastered_lufs": master.get("mastered_lufs"),
        "duration_s": analysis.get("duration_s"),
        "speech_ratio": analysis.get("speech_ratio"),
        "error": record.get("error"),
    }


async def run_spike(args: argparse.Namespace) -> int:
    settings = get_settings()
    if not settings.live_enabled:
        print("ERROR: SARVAM_API_KEY and SARVAM_TTS_MODEL are required for the live spike.", file=sys.stderr)
        return 2
    out_dir = ROOT / "tmp" / "spike"
    out_dir.mkdir(parents=True, exist_ok=True)
    runner = SpikeRunner(settings, out_dir)
    results: dict[str, Any] = {
        "generated_at": now_iso(),
        "model_label": PUBLIC_MODEL_LABEL,
        "flash_model_label": FLASH_MODEL_LABEL,
        "probe": {},
        "spike_a": {},
        "fixture_synthesis": {},
        "dictate": [],
        "prism": [],
        "extract": [],
        "mayura": [],
        "spike_b": {},
    }
    try:
        print("[1/8] Provisioning probe + /stream probe...")
        grease = get_drill("grease-fire")
        assert grease is not None
        probe = await runner.tts(
            tag="probe_latest_tts",
            text="Emergency drill audio check. Stay calm and follow the safety poster.",
            language_code="en-IN",
            speaker="varun_en_suspense",
            save=True,
        )
        stream = await runner.probe_stream()
        results["probe"] = {"tts": summarize_analysis(probe), "stream": stream}
        print(f"  TTS status={probe.get('status')} ok={probe.get('ok')} latency={probe.get('latency_ms')}ms; stream={stream.get('status')}")

        print("[2/8] Spike A: 12 multi-take AapdaDrill panic clips + per-voice controls + [COUGH] calibration...")
        spike_a_tasks = []
        for speaker, lang in SPIKE_A_VOICES:
            prompt = grease.panic_prompts[lang]
            for take in range(1, 4):
                spike_a_tasks.append(
                    runner.tts(
                        tag=f"spike_a_{lang}_{speaker}_take{take}",
                        text=prompt,
                        language_code=lang,
                        speaker=speaker,
                        model_slot="latest_tts",
                        loudness=1.0,
                        pace=1.0,
                        temperature=0.6,
                    )
                )
        control_tasks = []
        cough_only_tasks = []
        short_cal_tasks = []
        for speaker, lang in SPIKE_A_VOICES:
            control_prompt = grease.panic_prompts[lang].replace("[COUGH]", "")
            control_tasks.append(
                runner.tts(
                    tag=f"spike_a_control_{lang}_no_cough",
                    text=control_prompt,
                    language_code=lang,
                    speaker=speaker,
                    model_slot="latest_tts",
                    loudness=1.0,
                    pace=1.0,
                    temperature=0.6,
                )
            )
            cough_only_tasks.append(
                runner.tts(
                    tag=f"spike_a_coughonly_{lang}",
                    text="[COUGH]",
                    language_code=lang,
                    speaker=speaker,
                    model_slot="latest_tts",
                    loudness=1.0,
                    pace=1.0,
                    temperature=0.6,
                )
            )
            short_cal_tasks.append(
                runner.tts(
                    tag=f"spike_a_short_with_{lang}",
                    text="<shout>Help! Fire in the kitchen!</shout> [COUGH] <fear>What do I do?!</fear>",
                    language_code=lang,
                    speaker=speaker,
                    model_slot="latest_tts",
                    loudness=1.0,
                    pace=1.0,
                    temperature=0.6,
                )
            )
            short_cal_tasks.append(
                runner.tts(
                    tag=f"spike_a_short_without_{lang}",
                    text="<shout>Help! Fire in the kitchen!</shout> <fear>What do I do?!</fear>",
                    language_code=lang,
                    speaker=speaker,
                    model_slot="latest_tts",
                    loudness=1.0,
                    pace=1.0,
                    temperature=0.6,
                )
            )
        spike_a_records = await asyncio.gather(*spike_a_tasks)
        control_records = await asyncio.gather(*control_tasks)
        cough_only_records = await asyncio.gather(*cough_only_tasks)
        short_cal_records = await asyncio.gather(*short_cal_tasks)
        controls_by_lang = {r.get("language_code"): r for r in control_records}
        takes = []
        for rec in spike_a_records:
            lang = rec.get("language_code")
            control = controls_by_lang.get(lang) or {}
            control_analysis = control.get("analysis") or {}
            take_analysis = rec.get("analysis") or {}
            duration_delta = None
            breathy_take: list[dict[str, float]] = []
            breathy_control: list[dict[str, float]] = []
            if rec.get("ok") and rec.get("raw_wav"):
                take_samples, sr = audio_dsp.read_wav_bytes((ROOT / rec["raw_wav"]).read_bytes())
                breathy_take = audio_dsp.breathy_segments(take_samples, sr)
            if control.get("ok") and control.get("raw_wav"):
                control_samples, sr = audio_dsp.read_wav_bytes((ROOT / control["raw_wav"]).read_bytes())
                breathy_control = audio_dsp.breathy_segments(control_samples, sr)
            if rec.get("ok") and control.get("ok"):
                duration_delta = round(
                    float(take_analysis.get("duration_s") or 0.0) - float(control_analysis.get("duration_s") or 0.0), 2
                )
            evidence: list[str] = []
            if duration_delta is not None and duration_delta >= 0.35:
                evidence.append("duration_delta_vs_control")
            if len(breathy_take) > len(breathy_control):
                evidence.append("breathy_segments_vs_control")
            if (take_analysis.get("cough_count") or 0) > (control_analysis.get("cough_count") or 0):
                evidence.append("transient_count_vs_control")
            takes.append(
                {
                    "tag": rec.get("tag"),
                    "speaker": rec.get("speaker"),
                    "language_code": lang,
                    "prompt_text": rec.get("prompt_text"),
                    "tags_used": rec.get("tags_used"),
                    "raw_wav": rec.get("raw_wav"),
                    "mastered_wav": rec.get("mastered_wav"),
                    "control_duration_s": control_analysis.get("duration_s"),
                    "duration_delta_s": duration_delta,
                    "breathy_segments_take": breathy_take,
                    "breathy_segments_control": breathy_control,
                    "cough_evidence": evidence,
                    "cough_detected": bool(evidence),
                    **summarize_analysis(rec),
                }
            )
        ok_takes = [t for t in takes if t["ok"]]
        cough_hits = [t for t in ok_takes if t.get("cough_detected")]
        yield_rate = round(len(cough_hits) / len(takes), 3) if takes else 0.0
        delta_hits = [t for t in ok_takes if (t.get("duration_delta_s") or 0.0) >= 0.35]
        breathy_hits = [t for t in ok_takes if len(t.get("breathy_segments_take") or []) > len(t.get("breathy_segments_control") or [])]
        clipped_takes = [t for t in ok_takes if (t.get("raw_clipped_samples") or 0) > 0]
        mastered_ok = all((t.get("mastered_peak_dbtp") or 0.0) <= -0.9 for t in ok_takes) if ok_takes else False
        short_cal = []
        for speaker, lang in SPIKE_A_VOICES:
            with_rec = next((r for r in short_cal_records if r.get("tag") == f"spike_a_short_with_{lang}"), {})
            without_rec = next((r for r in short_cal_records if r.get("tag") == f"spike_a_short_without_{lang}"), {})
            with_dur = (with_rec.get("analysis") or {}).get("duration_s")
            without_dur = (without_rec.get("analysis") or {}).get("duration_s")
            short_cal.append(
                {
                    "language_code": lang,
                    "speaker": speaker,
                    "with_cough_duration_s": with_dur,
                    "without_cough_duration_s": without_dur,
                    "delta_s": round(float(with_dur or 0.0) - float(without_dur or 0.0), 2) if with_dur and without_dur else None,
                    "with_cough_request_id": with_rec.get("request_id"),
                    "without_cough_request_id": without_rec.get("request_id"),
                }
            )
        results["spike_a"] = {
            "takes": takes,
            "controls": [
                summarize_analysis(r) | {"tag": r.get("tag"), "speaker": r.get("speaker"), "language_code": r.get("language_code"), "raw_wav": r.get("raw_wav"), "mastered_wav": r.get("mastered_wav")}
                for r in control_records
            ],
            "cough_only": [
                summarize_analysis(r) | {"tag": r.get("tag"), "speaker": r.get("speaker"), "language_code": r.get("language_code"), "raw_wav": r.get("raw_wav"), "mastered_wav": r.get("mastered_wav")}
                for r in cough_only_records
            ],
            "short_calibration": short_cal,
            "summary": {
                "total_takes": len(takes),
                "ok_takes": len(ok_takes),
                "cough_hits": len(cough_hits),
                "cough_yield": yield_rate,
                "cough_yield_pct": round(yield_rate * 100.0, 1),
                "duration_delta_hits": len(delta_hits),
                "duration_delta_yield_pct": round(len(delta_hits) / max(1, len(ok_takes)) * 100.0, 1),
                "breathy_segment_hits": len(breathy_hits),
                "clipped_takes": len(clipped_takes),
                "max_raw_clipped_samples": max((t.get("raw_clipped_samples") or 0 for t in ok_takes), default=0),
                "mastered_ok": mastered_ok,
                "cough_only_durations_s": [
                    (r.get("analysis") or {}).get("duration_s") for r in cough_only_records if r.get("ok")
                ],
                "short_calibration_deltas_s": [c["delta_s"] for c in short_cal],
            },
        }
        print(
            f"  cough yield = {len(cough_hits)}/{len(takes)} ({yield_rate*100:.1f}%), "
            f"duration-delta hits={len(delta_hits)}/{len(ok_takes)}, clipped takes={len(clipped_takes)}, mastered_ok={mastered_ok}"
        )

        print("[3/8] Flash baselines + dispatcher cues + remaining drill fixtures...")
        flash_tasks = []
        dispatcher_tasks = []
        for drill in DRILLS:
            for lang in drill.languages:
                voice = drill.voices[lang]
                flash_tasks.append(
                    runner.tts(
                        tag=f"fixture_{drill.id}_{lang}_flash",
                        text=drill.flash_prompts[lang],
                        language_code=lang,
                        speaker=voice.flash,
                        model_slot="bulbul_v4_flash",
                        loudness=1.0,
                        pace=1.0,
                        temperature=0.6,
                    )
                )
                dispatcher_tasks.append(
                    runner.tts(
                        tag=f"fixture_{drill.id}_{lang}_dispatcher",
                        text=drill.dispatcher_cues[lang],
                        language_code=lang,
                        speaker=voice.dispatcher,
                        model_slot="latest_tts",
                        loudness=1.0,
                        pace=1.0,
                        temperature=0.6,
                    )
                )
        flash_records = await asyncio.gather(*flash_tasks)
        dispatcher_records = await asyncio.gather(*dispatcher_tasks)

        # Single-take fixture synthesis for drills not covered by Spike A.
        fixture_panic_tasks = []
        covered = {("grease-fire", lang) for _, lang in SPIKE_A_VOICES}
        for drill in DRILLS:
            for lang in drill.languages:
                if (drill.id, lang) in covered:
                    continue
                voice = drill.voices[lang]
                for take in (1, 2):
                    fixture_panic_tasks.append(
                        runner.tts(
                            tag=f"fixture_{drill.id}_{lang}_panic_take{take}",
                            text=drill.panic_prompts[lang],
                            language_code=lang,
                            speaker=voice.suspense,
                            model_slot="latest_tts",
                            loudness=1.0,
                            pace=1.0,
                            temperature=0.6,
                        )
                    )
        fixture_panic_records = await asyncio.gather(*fixture_panic_tasks)
        results["fixture_synthesis"] = {
            "flash": [summarize_analysis(r) | {"tag": r.get("tag"), "speaker": r.get("speaker"), "language_code": r.get("language_code"), "raw_wav": r.get("raw_wav"), "mastered_wav": r.get("mastered_wav")} for r in flash_records],
            "dispatcher": [summarize_analysis(r) | {"tag": r.get("tag"), "speaker": r.get("speaker"), "language_code": r.get("language_code"), "raw_wav": r.get("raw_wav"), "mastered_wav": r.get("mastered_wav")} for r in dispatcher_records],
            "panic": [summarize_analysis(r) | {"tag": r.get("tag"), "speaker": r.get("speaker"), "language_code": r.get("language_code"), "raw_wav": r.get("raw_wav"), "mastered_wav": r.get("mastered_wav")} for r in fixture_panic_records],
        }
        print(f"  flash={len(flash_records)} dispatcher={len(dispatcher_records)} extra panic={len(fixture_panic_records)}")

        print("[4/8] Dictate probe (hurried Hinglish + English panic clips)...")
        # Synthesize a hurried Hinglish panic line for Dictate.
        hinglish_prompt = "<shout>Paani daalo... nahi nahi wait!</shout> <fear>Metal lid se dhak do aur stove band karo!</fear>"
        hinglish_tts = await runner.tts(
            tag="dictate_probe_hinglish_source",
            text=hinglish_prompt,
            language_code="hi-IN",
            speaker="mukul_hi_suspense",
            model_slot="latest_tts",
            loudness=1.0,
            pace=1.0,
            temperature=0.6,
        )
        en_source = next((r for r in spike_a_records if r.get("ok") and r.get("language_code") == "en-IN"), None)
        dictate_records = []
        if hinglish_tts.get("ok"):
            hinglish_wav = (ROOT / hinglish_tts["mastered_wav"]).read_bytes()
            dictate_records.append(
                await runner.dictate(
                    tag="dictate_hinglish_panic",
                    audio_bytes=hinglish_wav,
                    filename="hinglish_panic.wav",
                    language_code="hi-IN",
                    mode="codemix",
                    vocabulary=DICTATE_VOCAB,
                )
            )
        if en_source and en_source.get("mastered_wav"):
            en_wav = (ROOT / en_source["mastered_wav"]).read_bytes()
            dictate_records.append(
                await runner.dictate(
                    tag="dictate_english_panic",
                    audio_bytes=en_wav,
                    filename="english_panic.wav",
                    language_code="en-IN",
                    mode="transcribe",
                    vocabulary=DICTATE_VOCAB,
                )
            )
        results["dictate"] = dictate_records
        for rec in dictate_records:
            print(f"  dictate {rec.get('tag')}: status={rec.get('status')} degraded={rec.get('degraded')} transcript={str(rec.get('transcript'))[:60]!r}")

        print("[5/8] Prism probe (safe + dangerous actions)...")
        safe_action = "Turn off the stove and cover the pan with a metal lid"
        danger_action = "Pour water on the burning oil pan"
        prism_state_safe = {
            "sop_rules": grease.rules,
            "user_cleaned_action": safe_action,
            "raw_backtrack": "paani daalo nahi wait metal lid se dhak do aur stove band karo",
        }
        prism_state_danger = {
            "sop_rules": grease.rules,
            "user_cleaned_action": danger_action,
            "raw_backtrack": danger_action,
        }
        prism_records = await asyncio.gather(
            runner.prism(tag="prism_safe_action", state=prism_state_safe, action=safe_action),
            runner.prism(tag="prism_danger_action", state=prism_state_danger, action=danger_action),
        )
        results["prism"] = prism_records
        for rec in prism_records:
            print(f"  prism {rec.get('tag')}: status={rec.get('status')} choice={rec.get('choice')} probs={rec.get('probabilities')} latency={rec.get('latency_ms')}ms")

        print("[6/8] Document AI Extract probe (3 safety posters, poll >=5s)...")
        poster_dir = ROOT / "data" / "fixtures" / "posters"
        poster_slugs = ["grease_fire_poster", "choking_poster", "electrical_panel_poster"]
        extract_records = await asyncio.gather(
            *[
                runner.extract(slug=slug, image_path=poster_dir / f"{slug}.png", language="en-IN")
                for slug in poster_slugs
                if (poster_dir / f"{slug}.png").is_file()
            ]
        )
        for rec in extract_records:
            if rec.get("ok"):
                res_body = rec.get("results") or {}
                rec["parsed_regions"] = parse_extract_regions(res_body.get("annotations"), res_body.get("result"))
                rec["result"] = res_body.get("result")
                rec["annotations"] = res_body.get("annotations")
            print(f"  extract {rec.get('slug')}: ok={rec.get('ok')} status={rec.get('status')} elapsed={rec.get('elapsed_s')}s regions={len(rec.get('parsed_regions') or [])}")
        results["extract"] = extract_records

        print("[7/8] Mayura translate probe (hi/ta/bn + ur-IN rejection)...")
        debrief_en = grease.debrief_text("SAFE_CORRECT", "en-IN")
        mayura_records = await asyncio.gather(
            runner.translate(text=debrief_en, source="en-IN", target="hi-IN"),
            runner.translate(text=debrief_en, source="en-IN", target="ta-IN"),
            runner.translate(text=debrief_en, source="en-IN", target="bn-IN"),
            runner.translate(text=debrief_en, source="en-IN", target="ur-IN"),
        )
        results["mayura"] = mayura_records
        for rec in mayura_records:
            print(f"  mayura -> {rec.get('target')}: status={rec.get('status')} ok={rec.get('ok')}")

        print("[8/8] Spike B: 12 Sukhan couplet clips (4 couplets x 3 takes)...")
        spike_b_tasks = []
        for clip in SUKHAN_CLIPS:
            for take in range(1, 4):
                spike_b_tasks.append(
                    runner.tts(
                        tag=f"spike_b_{clip['id']}_take{take}",
                        text=clip["text"],
                        language_code=clip["language_code"],
                        speaker=clip["speaker"],
                        model_slot="latest_tts",
                        loudness=1.0,
                        pace=1.0,
                        temperature=0.6,
                    )
                )
        spike_b_records = await asyncio.gather(*spike_b_tasks)
        spike_b_takes = []
        for rec in spike_b_records:
            item = {
                "tag": rec.get("tag"),
                "speaker": rec.get("speaker"),
                "language_code": rec.get("language_code"),
                "prompt_text": rec.get("prompt_text"),
                "tags_used": rec.get("tags_used"),
                "raw_wav": rec.get("raw_wav"),
                "mastered_wav": rec.get("mastered_wav"),
                **summarize_analysis(rec),
            }
            if rec.get("ok") and rec.get("mastered_wav"):
                samples, sr = audio_dsp.read_wav_bytes((ROOT / rec["mastered_wav"]).read_bytes())
                item["silence_gaps"] = silence_gaps(samples, sr)
            spike_b_takes.append(item)
        results["spike_b"] = {
            "takes": spike_b_takes,
            "summary": {
                "total_takes": len(spike_b_takes),
                "ok_takes": sum(1 for t in spike_b_takes if t.get("ok")),
                "mean_gap_ms": round(
                    sum(g["duration_ms"] for t in spike_b_takes for g in t.get("silence_gaps", []))
                    / max(1, sum(len(t.get("silence_gaps", [])) for t in spike_b_takes)),
                    1,
                ),
            },
        }
        print(f"  Spike B ok={results['spike_b']['summary']['ok_takes']}/{len(spike_b_takes)}")

        # Pivot decision.
        spike_a_summary = results["spike_a"]["summary"]
        dictate_ok = any(r.get("ok") and (r.get("transcript") or r.get("text")) for r in results["dictate"])
        prism_ok = all(r.get("ok") and r.get("choice") for r in results["prism"])
        extract_ok = any(r.get("ok") for r in results["extract"])
        mayura_ok = any(r.get("ok") for r in results["mayura"] if r.get("target") != "ur-IN")
        ur_rejected = all(not r.get("ok") for r in results["mayura"] if r.get("target") == "ur-IN")
        cough_pass = spike_a_summary["cough_yield"] >= 0.5
        shout_pass = spike_a_summary["mastered_ok"] and spike_a_summary["ok_takes"] >= 10
        decision = "LOCK_AAPDADRILL" if (cough_pass and shout_pass and dictate_ok and prism_ok and extract_ok and mayura_ok) else "PIVOT_TO_SUKHAN"
        results["decision"] = {
            "decision": decision,
            "gates": {
                "cough_yield_ge_50pct": cough_pass,
                "shout_mastered_ok": shout_pass,
                "dictate_ok": dictate_ok,
                "prism_ok": prism_ok,
                "extract_ok": extract_ok,
                "mayura_ok": mayura_ok,
                "mayura_ur_rejected": ur_rejected,
            },
            "spike_a_summary": spike_a_summary,
            "spike_b_summary": results["spike_b"]["summary"],
        }
        print(f"DECISION: {decision} | gates={results['decision']['gates']}")

        sanitized = runner.sanitize(results)
        (out_dir / "results.json").write_text(json.dumps(sanitized, ensure_ascii=False, indent=2), encoding="utf-8")
        write_summary_markdown(sanitized, out_dir / "summary.md")
        write_spike_doc(sanitized, ROOT / "docs" / "spike-results.md")
        print(f"Wrote {out_dir / 'results.json'} and docs/spike-results.md")
        return 0 if decision == "LOCK_AAPDADRILL" else 3
    finally:
        await runner.aclose()


def _fmt(value: Any, default: str = "—") -> str:
    if value is None:
        return default
    return str(value)


def write_summary_markdown(results: dict[str, Any], path: Path) -> None:
    lines = [
        "# AapdaDrill Hour 0–4 Spike Summary",
        "",
        f"Generated: {results.get('generated_at')}",
        "",
        f"**Decision:** `{results['decision']['decision']}`",
        "",
        "## Gates",
        "",
    ]
    for key, value in results["decision"]["gates"].items():
        lines.append(f"- `{key}`: **{value}**")
    lines += [
        "",
        "## Spike A — `[COUGH]` Multi-Take Yield",
        "",
        "| Voice | Lang | Take | Cough | Count | Raw Peak dBFS | Clipped | Mastered dBTP | Latency ms | Request ID |",
        "|---|---|---:|---|---:|---:|---:|---:|---:|---|",
    ]
    for t in results["spike_a"]["takes"]:
        lines.append(
            f"| {t.get('speaker')} | {t.get('language_code')} | {str(t.get('tag','')).split('take')[-1]} | "
            f"{t.get('cough_detected')} | {t.get('cough_count')} | {t.get('raw_peak_dbfs')} | "
            f"{t.get('raw_clipped_samples')} | {t.get('mastered_peak_dbtp')} | {t.get('latency_ms')} | `{t.get('request_id')}` |"
        )
    summary = results["spike_a"]["summary"]
    lines += [
        "",
        f"Cough tag presence yield: {summary['cough_hits']}/{summary['total_takes']} ({summary['cough_yield_pct']}%); "
        f"duration-delta hits: {summary['duration_delta_hits']}/{summary['ok_takes']}; "
        f"isolated [COUGH] durations: {summary['cough_only_durations_s']} s; "
        f"short calibration deltas: {summary['short_calibration_deltas_s']} s",
        "",
        "## Dictate",
        "",
    ]
    for d in results.get("dictate", []):
        lines.append(f"- `{d.get('tag')}`: status={d.get('status')} degraded={d.get('degraded')} transcript=`{d.get('transcript')}` -> text=`{d.get('text')}`")
    lines += ["", "## Prism", ""]
    for p in results.get("prism", []):
        lines.append(f"- `{p.get('tag')}`: choice={p.get('choice')} probs={p.get('probabilities')} latency={p.get('latency_ms')}ms")
    lines += ["", "## Extract", ""]
    for e in results.get("extract", []):
        lines.append(f"- `{e.get('slug')}`: ok={e.get('ok')} status={e.get('status')} elapsed={e.get('elapsed_s')}s regions={len(e.get('parsed_regions') or [])}")
    lines += ["", "## Mayura", ""]
    for m in results.get("mayura", []):
        lines.append(f"- -> `{m.get('target')}`: status={m.get('status')} ok={m.get('ok')}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_spike_doc(results: dict[str, Any], path: Path) -> None:
    summary = results["spike_a"]["summary"]
    lines = [
        "# Hour 0–4 Live Physics Spike — AapdaDrill vs Sukhan Backup",
        "",
        f"> Generated: {results.get('generated_at')} · Public model label: **\"{PUBLIC_MODEL_LABEL}\"** · Flash baseline: **{FLASH_MODEL_LABEL}**",
        "",
        "## Decision",
        "",
        f"**`{results['decision']['decision']}`**",
        "",
        "| Gate | Result |",
        "|---|---|",
    ]
    for key, value in results["decision"]["gates"].items():
        lines.append(f"| `{key}` | **{value}** |")
    lines += [
        "",
        "## Provisioning & Stream Probe",
        "",
        f"- `POST /text-to-speech`: status `{results['probe']['tts'].get('status')}`, latency `{results['probe']['tts'].get('latency_ms')} ms`, request_id `{results['probe']['tts'].get('request_id')}`",
        f"- `POST /text-to-speech/stream`: status `{results['probe']['stream'].get('status')}`, stream_enabled `{results['probe']['stream'].get('stream_enabled')}`",
        "",
        "## Spike A — `[COUGH]` Multi-Take Yield (`hi/en/ta/bn` suspense voices)",
        "",
        f"- **Cough tag presence yield:** `{summary['cough_hits']}/{summary['total_takes']}` (`{summary['cough_yield_pct']}%`)",
        f"- **Duration-delta evidence (take vs no-`[COUGH]` control >= 0.35s):** `{summary['duration_delta_hits']}/{summary['ok_takes']}` (`{summary['duration_delta_yield_pct']}%`)",
        f"- **Breathy-segment evidence (take > control):** `{summary['breathy_segment_hits']}/{summary['ok_takes']}`",
        f"- **Isolated `[COUGH]` clip durations:** `{summary['cough_only_durations_s']}` s",
        f"- **Short-prompt calibration deltas (with - without `[COUGH]`):** `{summary['short_calibration_deltas_s']}` s",
        f"- **Raw clipping:** `{summary['clipped_takes']}` takes had raw `0.0 dBFS` clipped samples; max `{summary['max_raw_clipped_samples']}` samples",
        f"- **Mastered playback:** all mastered peaks <= `-1.0 dBTP` = `{summary['mastered_ok']}`",
        "",
        "| Voice | Lang | Take | Cough | Evidence | Duration Δ s | Raw Peak dBFS | Clipped | Max Run | Mastered dBTP | LUFS | Latency ms | Request ID | Warnings |",
        "|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for t in results["spike_a"]["takes"]:
        take = str(t.get("tag", "")).split("take")[-1]
        evidence = ", ".join(t.get("cough_evidence") or [])
        lines.append(
            f"| `{t.get('speaker')}` | {t.get('language_code')} | {take} | {t.get('cough_detected')} | {evidence} | "
            f"{t.get('duration_delta_s')} | {t.get('raw_peak_dbfs')} | {t.get('raw_clipped_samples')} | {t.get('max_clipped_run')} | "
            f"{t.get('mastered_peak_dbtp')} | {t.get('mastered_lufs')} | {t.get('latency_ms')} | `{t.get('request_id')}` | `{t.get('warnings')}` |"
        )
    lines += [
        "",
        "> **Methodology:** `[COUGH]` tag presence is measured by comparing each take against a no-`[COUGH]` control synthesized with the same voice and prompt (duration delta + breathy-segment count), plus isolated `[COUGH]` calibration clips and short with/without prompts. This is an automated acoustic check; raw and mastered WAVs are saved under `tmp/spike/` for human audition. In full prompts the cough often renders as a softer breathy burst rather than a loud isolated cough.",
        "",
        "### Per-voice controls and isolated `[COUGH]` clips",
        "",
        "| Clip | Speaker | Lang | Duration s | Raw Peak dBFS | Clipped | Request ID |",
        "|---|---|---|---:|---:|---:|---|",
    ]
    for c in results["spike_a"].get("controls", []) + results["spike_a"].get("cough_only", []):
        lines.append(
            f"| `{c.get('tag')}` | `{c.get('speaker')}` | {c.get('language_code')} | {c.get('duration_s')} | "
            f"{c.get('raw_peak_dbfs')} | {c.get('raw_clipped_samples')} | `{c.get('request_id')}` |"
        )
    lines += [
        "",
        "### Short-prompt calibration (`<shout>Help! Fire in the kitchen!</shout> [COUGH] <fear>What do I do?!</fear>`)",
        "",
        "| Lang | Speaker | With `[COUGH]` s | Without `[COUGH]` s | Delta s |",
        "|---|---|---:|---:|---:|",
    ]
    for c in results["spike_a"].get("short_calibration", []):
        lines.append(
            f"| {c.get('language_code')} | `{c.get('speaker')}` | {c.get('with_cough_duration_s')} | {c.get('without_cough_duration_s')} | {c.get('delta_s')} |"
        )
    lines += [
        "",
        "## Dictate Probe (`POST /v2/dictate`, exact path, no trailing slash)",
        "",
    ]
    for d in results.get("dictate", []):
        diff = d.get("backtrack_diff") or {}
        lines.append(
            f"- **{d.get('tag')}**: status `{d.get('status')}`, degraded `{d.get('degraded')}`, request_id `{d.get('request_id')}`  \n"
            f"  - raw `transcript`: `{d.get('transcript')}`  \n"
            f"  - cleaned `text`: `{d.get('text')}`  \n"
            f"  - backtrack diff: `{diff.get('summary')}`"
        )
    lines += ["", "## Sarvam Prism Probe (`POST /v2/systemone`, `sarvam-prism`)", ""]
    for p in results.get("prism", []):
        lines.append(
            f"- **{p.get('tag')}**: status `{p.get('status')}`, choice `{p.get('choice')}`, probabilities `{p.get('probabilities')}`, latency `{p.get('latency_ms')} ms`"
        )
    lines += ["", "## Document AI Extract Probe (`sarvam-vision-v1`, poll >= 5s)", ""]
    for e in results.get("extract", []):
        lines.append(
            f"- **{e.get('slug')}**: ok `{e.get('ok')}`, status `{e.get('status')}`, elapsed `{e.get('elapsed_s')} s`, job `{e.get('job_id')}`, parsed regions `{len(e.get('parsed_regions') or [])}`"
        )
    lines += ["", "## Mayura Probe (`mayura:v1`)", ""]
    for m in results.get("mayura", []):
        lines.append(f"- target `{m.get('target')}`: status `{m.get('status')}`, ok `{m.get('ok')}`")
    lines += [
        "",
        "## Spike B — Sukhan Backup Readiness (`12` couplet clips)",
        "",
        f"- ok takes: `{results['spike_b']['summary']['ok_takes']}/{results['spike_b']['summary']['total_takes']}`",
        f"- mean detected silence gap: `{results['spike_b']['summary']['mean_gap_ms']} ms`",
        "",
        "| Clip | Speaker | Lang | Take | Duration s | Gaps | Mastered dBTP | Request ID |",
        "|---|---|---|---:|---:|---:|---:|---|",
    ]
    for t in results["spike_b"]["takes"]:
        take = str(t.get("tag", "")).split("take")[-1]
        gaps = ", ".join(f"{g['duration_ms']}ms" for g in t.get("silence_gaps", [])[:8])
        lines.append(
            f"| `{t.get('tag')}` | `{t.get('speaker')}` | {t.get('language_code')} | {take} | {t.get('duration_s')} | {gaps} | {t.get('mastered_peak_dbtp')} | `{t.get('request_id')}` |"
        )
    lines += [
        "",
        "## Reproducibility",
        "",
        "```bash",
        ".venv/Scripts/python.exe scripts/make_posters.py",
        ".venv/Scripts/python.exe scripts/spike_beta_aapdadrill.py",
        ".venv/Scripts/python.exe scripts/nda_guard.py",
        "```",
        "",
        "Confidential preview identifiers are never written to this document; only public label **\"Sarvam's latest TTS model\"** is used.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Hour 0-4 AapdaDrill + Sukhan live spike.")
    parser.add_argument("--out", default=None, help="Optional output directory override")
    args = parser.parse_args()
    return asyncio.run(run_spike(args))


if __name__ == "__main__":
    sys.exit(main())
