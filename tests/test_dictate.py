from __future__ import annotations

import asyncio
import json

import httpx
import numpy as np
import pytest

from backend import audio_dsp
from backend.config import get_settings
from backend.sarvam_dictate import (
    DICTATE_PATH,
    ClipTooLongError,
    compute_backtrack_diff,
    dictate_audio,
    dictate_language_code,
    validate_clip,
)


def _wav(seconds: float = 1.0, sr: int = 24000) -> bytes:
    samples = np.zeros(int(sr * seconds), dtype=np.float32)
    return audio_dsp.write_wav_bytes(samples, sr)


def test_dictate_path_has_no_trailing_slash():
    assert DICTATE_PATH == "/v2/dictate"
    assert not DICTATE_PATH.endswith("/")


def test_compute_backtrack_diff_uses_transcript_and_text():
    transcript = "पानी डालो। नहीं नहीं, wait। Metal lid से ढक दो और stove बंद करो।"
    text = "पानी डालो। Wait, metal lid से ढक दो और stove बंद करो।"
    diff = compute_backtrack_diff(transcript, text)
    assert diff["changed"] is True
    assert diff["removed_count"] > 0
    assert "नहीं" in " ".join(diff["removed_words"])
    assert diff["raw_transcript"] == transcript
    assert diff["cleaned_text"] == text


def test_validate_clip_rejects_over_30_seconds_and_oversize():
    with pytest.raises(ClipTooLongError):
        validate_clip(_wav(31.0), "long.wav")
    with pytest.raises(ClipTooLongError):
        validate_clip(b"x" * 10_000_001, "big.wav")
    assert validate_clip(_wav(2.0), "ok.wav") == pytest.approx(2.0, abs=0.05)


def test_dictate_audio_calls_exact_path_and_parses_diff():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        captured["method"] = request.method
        return httpx.Response(
            200,
            json={
                "request_id": "req-dictate-1",
                "transcript": "paani daalo nahi wait metal lid se dhak do",
                "text": "metal lid se dhak do",
                "degraded": None,
                "corrections": [{"heard": "metal lead", "wrote": "metal lid", "source": "vocabulary"}],
                "usage": {"audio_duration_s": 2.0},
            },
        )

    transport = httpx.MockTransport(handler)
    settings = get_settings()
    async def run():
        async with httpx.AsyncClient(transport=transport, base_url="https://api.sarvam.ai") as client:
            return await dictate_audio(
                _wav(2.0),
                "clip.wav",
                "hi-IN",
                mode="codemix",
                vocabulary=[{"word": "metal lid", "sounds_like": ["metal lead"]}],
                client=client,
                api_key="test-key",
                settings=settings,
            )

    result = asyncio.run(run())
    assert captured["path"] == "/v2/dictate"
    assert captured["method"] == "POST"
    assert result["transcript"].startswith("paani daalo")
    assert result["text"] == "metal lid se dhak do"
    assert result["degraded"] is None
    assert result["backtrack_diff"]["changed"] is True
    assert result["corrections"][0]["heard"] == "metal lead"
    assert isinstance(result["latency_ms"], float)
    assert result["latency_ms"] >= 0.0


def test_dictate_language_code_maps_odia_to_or_in():
    assert dictate_language_code("od-IN") == "or-IN"
    assert dictate_language_code("OD-IN") == "or-IN"
    assert dictate_language_code("or-IN") == "or-IN"
    assert dictate_language_code("hi-IN") == "hi-IN"
    assert dictate_language_code("auto") == "auto"


def test_dictate_audio_sends_or_in_for_odia_and_keeps_app_code():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        captured["body"] = request.content
        return httpx.Response(
            200,
            json={
                "request_id": "req-odia-1",
                "transcript": "ପାଣି ଢାଳନ୍ତୁ ନାହିଁ",
                "text": "ପାଣି ଢାଳନ୍ତୁ ନାହିଁ",
                "degraded": None,
                "corrections": [],
            },
        )

    transport = httpx.MockTransport(handler)
    settings = get_settings()

    async def run():
        async with httpx.AsyncClient(transport=transport, base_url="https://api.sarvam.ai") as client:
            return await dictate_audio(
                _wav(1.0),
                "clip.wav",
                "od-IN",
                client=client,
                api_key="test-key",
                settings=settings,
            )

    result = asyncio.run(run())
    assert captured["path"] == "/v2/dictate"
    assert b"or-IN" in captured["body"]
    assert b"od-IN" not in captured["body"]
    assert result["language_code"] == "od-IN"
    assert result["api_language_code"] == "or-IN"
    assert result["request_id"] == "req-odia-1"


def test_dictate_degraded_falls_back_to_saaras_v4():
    paths = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        if request.url.path == "/v2/dictate":
            return httpx.Response(
                200,
                json={
                    "request_id": "req-degraded",
                    "transcript": "paani daalo",
                    "text": "paani daalo",
                    "degraded": "finishing_timeout",
                    "corrections": [],
                },
            )
        if request.url.path == "/speech-to-text":
            return httpx.Response(200, json={"request_id": "req-saaras", "transcript": "paani daalo"})
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    settings = get_settings()

    async def run():
        async with httpx.AsyncClient(transport=transport, base_url="https://api.sarvam.ai") as client:
            return await dictate_audio(
                _wav(1.0),
                "clip.wav",
                "hi-IN",
                client=client,
                api_key="test-key",
                settings=settings,
            )

    result = asyncio.run(run())
    assert paths == ["/v2/dictate", "/speech-to-text"]
    assert result["degraded"] == "finishing_timeout"
    assert result["fallback_used"] == "saaras:v4"
    assert result["text"] == "paani daalo"


def test_dictate_degraded_fallback_maps_odia_language_code():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v2/dictate":
            return httpx.Response(
                200,
                json={
                    "request_id": "req-odia-degraded",
                    "transcript": "ପାଣି",
                    "text": "ପାଣି",
                    "degraded": "finishing_timeout",
                    "corrections": [],
                },
            )
        if request.url.path == "/speech-to-text":
            captured["fallback_body"] = request.content
            return httpx.Response(200, json={"request_id": "req-saaras-odia", "transcript": "ପାଣି"})
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    settings = get_settings()

    async def run():
        async with httpx.AsyncClient(transport=transport, base_url="https://api.sarvam.ai") as client:
            return await dictate_audio(
                _wav(1.0),
                "clip.wav",
                "od-IN",
                client=client,
                api_key="test-key",
                settings=settings,
            )

    result = asyncio.run(run())
    assert b"or-IN" in captured["fallback_body"]
    assert b"od-IN" not in captured["fallback_body"]
    assert result["fallback_used"] == "saaras:v4"
    assert result["fallback_request_id"] == "req-saaras-odia"
