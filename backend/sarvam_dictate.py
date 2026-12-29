"""Sarvam Dictate client with Saaras v4 degraded fallback and panic backtrack diff.

The panic self-correction diff is computed strictly between ``transcript``
(raw ASR output) and ``text`` (finished text). ``corrections[]`` only lists
custom vocabulary overrides and is never used for backtrack detection.
"""
from __future__ import annotations

import difflib
import json
import re
import time
from typing import Any

import httpx

from backend import audio_dsp
from backend.config import DICTATE_MODEL_ID, SAARAS_MODEL_ID, get_settings

MAX_CLIP_SECONDS = 30.0
MAX_CLIP_BYTES = 10_000_000
DICTATE_PATH = "/v2/dictate"
SAARAS_PATH = "/speech-to-text"

# The app uses od-IN for Odia everywhere; Dictate's API expects or-IN.
DICTATE_LANGUAGE_ALIASES = {"od-in": "or-IN"}


def dictate_language_code(language_code: str) -> str:
    """Map app language codes to the codes accepted by Dictate/Saaras."""
    code = (language_code or "").strip()
    if not code:
        return code
    return DICTATE_LANGUAGE_ALIASES.get(code.lower(), code)


class ClipTooLongError(ValueError):
    pass


class DictateUnavailableError(RuntimeError):
    pass


def compute_backtrack_diff(transcript: str, text: str) -> dict[str, Any]:
    """Word-level diff between raw transcript and cleaned text."""
    raw_words = re.findall(r"\S+", transcript or "")
    clean_words = re.findall(r"\S+", text or "")
    matcher = difflib.SequenceMatcher(a=raw_words, b=clean_words, autojunk=False)
    ops: list[dict[str, Any]] = []
    removed: list[str] = []
    added: list[str] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            ops.append({"type": "equal", "raw": raw_words[i1:i2], "cleaned": clean_words[j1:j2]})
        elif tag == "replace":
            ops.append({"type": "replace", "raw": raw_words[i1:i2], "cleaned": clean_words[j1:j2]})
            removed.extend(raw_words[i1:i2])
            added.extend(clean_words[j1:j2])
        elif tag == "delete":
            ops.append({"type": "delete", "raw": raw_words[i1:i2], "cleaned": []})
            removed.extend(raw_words[i1:i2])
        elif tag == "insert":
            ops.append({"type": "insert", "raw": [], "cleaned": clean_words[j1:j2]})
            added.extend(clean_words[j1:j2])
    changed = bool(removed or added)
    summary = ""
    if changed:
        removed_text = " ".join(removed)
        added_text = " ".join(added)
        if removed_text and added_text:
            summary = f"Removed: {removed_text} -> Added: {added_text}"
        elif removed_text:
            summary = f"Removed: {removed_text}"
        else:
            summary = f"Added: {added_text}"
    return {
        "raw_transcript": transcript or "",
        "cleaned_text": text or "",
        "ops": ops,
        "removed_words": removed,
        "added_words": added,
        "removed_count": len(removed),
        "added_count": len(added),
        "changed": changed,
        "summary": summary,
    }


def validate_clip(audio_bytes: bytes, filename: str = "clip.wav", duration_ms: int | None = None) -> float | None:
    """Enforce Dictate's <=30s / <=10MB clip limits. Returns WAV duration if known."""
    if not audio_bytes:
        raise ValueError("Empty audio clip")
    if len(audio_bytes) > MAX_CLIP_BYTES:
        raise ClipTooLongError("Audio clip exceeds 10 MB Dictate limit")
    duration: float | None = None
    if filename.lower().endswith(".wav") or audio_bytes[:4] == b"RIFF":
        try:
            duration = audio_dsp.wav_duration_s(audio_bytes)
        except Exception:
            duration = None
    if duration is not None and duration > MAX_CLIP_SECONDS:
        raise ClipTooLongError(f"Audio clip is {duration:.1f}s; Dictate accepts <= {MAX_CLIP_SECONDS:.0f}s")
    if duration_ms is not None and duration_ms > int(MAX_CLIP_SECONDS * 1000):
        raise ClipTooLongError("Audio clip duration exceeds 30s Dictate limit")
    return duration


def _headers(api_key: str) -> dict[str, str]:
    return {"api-subscription-key": api_key}


def _mime_for(filename: str) -> str:
    lower = filename.lower()
    if lower.endswith(".wav"):
        return "audio/wav"
    if lower.endswith(".mp3"):
        return "audio/mpeg"
    if lower.endswith(".webm"):
        return "audio/webm"
    if lower.endswith(".ogg") or lower.endswith(".opus"):
        return "audio/ogg"
    if lower.endswith(".m4a") or lower.endswith(".mp4"):
        return "audio/mp4"
    return "application/octet-stream"


async def _saaras_fallback(
    client: httpx.AsyncClient,
    audio_bytes: bytes,
    filename: str,
    language_code: str,
    mode: str,
) -> dict[str, Any]:
    api_language = dictate_language_code(language_code)
    data: dict[str, str] = {"model": SAARAS_MODEL_ID, "mode": mode}
    if api_language and api_language != "auto":
        data["language_code"] = api_language
    files = {"file": (filename, audio_bytes, _mime_for(filename))}
    resp = await client.post(SAARAS_PATH, data=data, files=files)
    if resp.status_code != 200:
        raise DictateUnavailableError(f"Saaras fallback failed with HTTP {resp.status_code}")
    body = resp.json()
    transcript = body.get("transcript") or ""
    return {
        "transcript": transcript,
        "text": transcript,
        "degraded": "saaras_fallback",
        "fallback_used": SAARAS_MODEL_ID,
        "corrections": [],
        "request_id": body.get("request_id") or getattr(resp, "headers", {}).get("x-request-id"),
        "language_code": body.get("language_code") or api_language,
        "raw": body,
    }


async def dictate_audio(
    audio_bytes: bytes,
    filename: str = "clip.wav",
    language_code: str = "hi-IN",
    mode: str = "codemix",
    vocabulary: list[dict[str, Any]] | None = None,
    duration_ms: int | None = None,
    client: httpx.AsyncClient | None = None,
    api_key: str | None = None,
    settings=None,
) -> dict[str, Any]:
    """Call POST /v2/dictate (exact, no trailing slash) and fall back to Saaras v4 if degraded."""
    validate_clip(audio_bytes, filename, duration_ms)
    settings = settings or get_settings()
    key = api_key if api_key is not None else settings.sarvam_api_key
    if not key:
        raise DictateUnavailableError("SARVAM_API_KEY is not configured")
    own_client = client is None
    if client is None:
        client = httpx.AsyncClient(
            base_url=settings.sarvam_base_url,
            headers=_headers(key),
            timeout=httpx.Timeout(settings.tts_timeout_s, connect=20.0),
        )
    try:
        started = time.perf_counter()
        api_language = dictate_language_code(language_code)
        data: dict[str, str] = {
            "language_code": api_language,
            "mode": mode,
            "model": DICTATE_MODEL_ID,
        }
        if vocabulary:
            data["vocabulary"] = json.dumps(vocabulary, ensure_ascii=False)
        files = {"file": (filename, audio_bytes, _mime_for(filename))}
        resp = await client.post(DICTATE_PATH, data=data, files=files)
        if resp.status_code != 200:
            raise DictateUnavailableError(f"Dictate failed with HTTP {resp.status_code}")
        body = resp.json()
        transcript = body.get("transcript") or ""
        text = body.get("text") or transcript
        degraded = body.get("degraded")
        request_id = body.get("request_id") or getattr(resp, "headers", {}).get("x-request-id")
        result: dict[str, Any] = {
            "transcript": transcript,
            "text": text,
            "degraded": degraded,
            "fallback_used": None,
            "corrections": body.get("corrections") or [],
            "request_id": request_id,
            "language_code": language_code,
            "api_language_code": api_language,
            "provider_language_code": body.get("language_code"),
            "usage": body.get("usage") or {},
            "raw": body,
        }
        if degraded is not None:
            fallback = await _saaras_fallback(client, audio_bytes, filename, language_code, mode)
            result.update(
                {
                    "transcript": fallback["transcript"],
                    "text": fallback["text"],
                    "degraded": degraded,
                    "fallback_used": SAARAS_MODEL_ID,
                    "fallback_request_id": fallback["request_id"],
                }
            )
        result["backtrack_diff"] = compute_backtrack_diff(result["transcript"], result["text"])
        result["latency_ms"] = round((time.perf_counter() - started) * 1000.0, 1)
        return result
    finally:
        if own_client:
            await client.aclose()
