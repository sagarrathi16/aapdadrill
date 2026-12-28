"""Sarvam TTS client for "Sarvam's latest TTS model" and Bulbul v4 Flash."""
from __future__ import annotations

import asyncio
import base64
import re
import time
from typing import Any

import httpx

from backend import audio_dsp
from backend.config import FLASH_MODEL_ID, FLASH_MODEL_LABEL, PUBLIC_MODEL_LABEL, get_settings
from backend.tts_shield import shield_tts_text

TAG_RE = re.compile(r"<[^>]+>|\[[A-Z]+\]")
MAX_CHARS_HARD = 420
MAX_CHARS_CHUNK = 360


class LiveUnavailableError(RuntimeError):
    pass


def tags_used(text: str) -> list[str]:
    return TAG_RE.findall(text or "")


def chunk_text(text: str, max_chars: int = MAX_CHARS_CHUNK) -> list[str]:
    """Split text into <= max_chars chunks on sentence/newline boundaries."""
    text = (text or "").strip()
    if len(text) <= max_chars:
        return [text] if text else []
    parts = re.split(r"(?<=[.!?।\n])\s+", text)
    chunks: list[str] = []
    current = ""
    for part in parts:
        if not part:
            continue
        if len(part) > max_chars:
            if current:
                chunks.append(current)
                current = ""
            for i in range(0, len(part), max_chars):
                chunks.append(part[i : i + max_chars])
            continue
        trial = f"{current} {part}".strip()
        if len(trial) <= max_chars:
            current = trial
        else:
            if current:
                chunks.append(current)
            current = part
    if current:
        chunks.append(current)
    return chunks


class SarvamTTS:
    def __init__(
        self,
        settings=None,
        client: httpx.AsyncClient | None = None,
        semaphore: asyncio.Semaphore | None = None,
    ):
        self.settings = settings or get_settings()
        self._own_client = client is None
        self.client = client or httpx.AsyncClient(
            base_url=self.settings.sarvam_base_url,
            headers={"api-subscription-key": self.settings.sarvam_api_key},
            timeout=httpx.Timeout(self.settings.tts_timeout_s, connect=20.0),
        )
        self.semaphore = semaphore or asyncio.Semaphore(self.settings.tts_concurrency)

    async def aclose(self) -> None:
        if self._own_client:
            await self.client.aclose()

    async def synthesize(
        self,
        *,
        text: str,
        language_code: str,
        speaker: str,
        model_slot: str = "latest_tts",
        pace: float = 1.0,
        loudness: float = 1.0,
        temperature: float = 0.6,
    ) -> dict[str, Any]:
        if not self.settings.use_live:
            raise LiveUnavailableError("Live Sarvam credentials are not configured")
        shield = shield_tts_text(text, max_chars=MAX_CHARS_HARD, model_slot=model_slot)
        if not shield.ok:
            reason = ", ".join(shield.warnings) or "empty"
            raise ValueError(f"TTS text rejected by shield: {reason}")
        clean_text = shield.text
        model = self.settings.sarvam_tts_model if model_slot == "latest_tts" else FLASH_MODEL_ID
        payload = {
            "text": clean_text,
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
            "ok": False,
            "model_slot": model_slot,
            "model_label": PUBLIC_MODEL_LABEL if model_slot == "latest_tts" else FLASH_MODEL_LABEL,
            "speaker": speaker,
            "language_code": language_code,
            "prompt_text": clean_text,
            "tags_used": tags_used(clean_text),
            "shield": shield.to_dict(),
        }
        async with self.semaphore:
            start = time.perf_counter()
            try:
                resp = await self.client.post("/text-to-speech", json=payload)
                latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
            except Exception as exc:  # noqa: BLE001
                record["error"] = self.settings.sanitize(f"{type(exc).__name__}: {exc}")
                return record
        record["status"] = resp.status_code
        record["latency_ms"] = latency_ms
        record["ttfa_ms"] = latency_ms
        if resp.status_code != 200:
            record["error"] = self.settings.sanitize(resp.text[:400])
            return record
        try:
            body = resp.json()
            raw_wav = base64.b64decode((body.get("audios") or [])[0])
        except Exception as exc:  # noqa: BLE001
            record["error"] = self.settings.sanitize(f"Invalid TTS response: {exc}")
            return record
        try:
            mastered_wav, analysis, master_info = audio_dsp.master_wav_bytes(raw_wav)
        except Exception as exc:  # noqa: BLE001
            record["error"] = self.settings.sanitize(f"DSP error: {exc}")
            return record
        record.update(
            {
                "ok": True,
                "request_id": body.get("request_id") or getattr(resp, "headers", {}).get("x-request-id"),
                "warnings": body.get("warnings") or [],
                "raw_wav": raw_wav,
                "mastered_wav": mastered_wav,
                "analysis": analysis,
                "master_info": master_info,
            }
        )
        return record

    async def probe_stream(self) -> dict[str, Any]:
        if not self.settings.use_live:
            return {"ok": False, "stream_enabled": False, "error": "live credentials unavailable"}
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
            return {
                "ok": resp.status_code == 200,
                "status": resp.status_code,
                "stream_enabled": resp.status_code == 200,
                "latency_ms": round((time.perf_counter() - start) * 1000.0, 1),
                "content_type": resp.headers.get("content-type"),
                "bytes": len(resp.content),
                "error": self.settings.sanitize(resp.text[:300]) if resp.status_code != 200 else None,
            }
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "stream_enabled": False, "error": self.settings.sanitize(str(exc))}
