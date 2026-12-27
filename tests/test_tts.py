from __future__ import annotations

import asyncio
import base64
import json
from dataclasses import replace

import httpx
import numpy as np

from backend import audio_dsp
from backend.config import get_settings
from backend.sarvam_debrief import SarvamDebrief
from backend.sarvam_tts import SarvamTTS, chunk_text, tags_used


def _live_settings():
    return replace(
        get_settings(),
        sarvam_api_key="test-key",
        sarvam_tts_model="test-model-secret-xyz",
        force_offline=False,
    )


def _loud_wav_b64() -> str:
    sr = 24000
    t = np.arange(sr // 2) / sr
    samples = np.sin(2 * np.pi * 440 * t).astype(np.float32)
    samples[1000:1010] = 1.0
    return base64.b64encode(audio_dsp.write_wav_bytes(samples, sr)).decode("ascii")


def test_chunk_text_respects_360_char_limit():
    text = " ".join(["This is a long emergency instruction sentence."] * 30)
    chunks = chunk_text(text, max_chars=360)
    assert len(chunks) > 1
    assert all(len(chunk) <= 360 for chunk in chunks)
    assert " ".join(chunks).split() == text.split()


def test_tags_used_extracts_emotion_and_sound_tags():
    text = "<shout>Help!</shout> [COUGH] <fear>What do I do?!</fear>"
    assert tags_used(text) == ["<shout>", "</shout>", "[COUGH]", "<fear>", "</fear>"]


def test_synthesize_sends_configured_model_and_masters_audio():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        captured["payload"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(200, json={"request_id": "req-tts-1", "audios": [_loud_wav_b64()]})

    transport = httpx.MockTransport(handler)
    settings = _live_settings()

    async def run():
        async with httpx.AsyncClient(transport=transport, base_url="https://api.sarvam.ai") as client:
            tts = SarvamTTS(settings=settings, client=client)
            return await tts.synthesize(
                text="<shout>Help!</shout> [COUGH] <fear>What do I do?!</fear>",
                language_code="en-IN",
                speaker="varun_en_suspense",
            )

    result = asyncio.run(run())
    assert captured["path"] == "/text-to-speech"
    payload = captured["payload"]
    assert payload["model"] == settings.sarvam_tts_model
    assert payload["speech_sample_rate"] == 24000
    assert payload["output_audio_codec"] == "wav"
    assert payload["speaker"] == "varun_en_suspense"
    assert payload["language_code"] == "en-IN"
    assert result["ok"] is True
    assert result["request_id"] == "req-tts-1"
    assert result["master_info"]["mastered_peak_dbtp"] <= -0.9
    assert result["analysis"]["raw_clipped_samples"] >= 10


def test_synthesize_error_is_sanitized():
    settings = _live_settings()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": {"message": f"invalid model {settings.sarvam_tts_model}"}})

    transport = httpx.MockTransport(handler)

    async def run():
        async with httpx.AsyncClient(transport=transport, base_url="https://api.sarvam.ai") as client:
            tts = SarvamTTS(settings=settings, client=client)
            return await tts.synthesize(text="Hello", language_code="en-IN", speaker="varun_en_suspense")

    result = asyncio.run(run())
    assert result["ok"] is False
    assert settings.sarvam_tts_model not in result["error"]
    assert "[REDACTED]" in result["error"]


def test_debrief_audio_url_matches_cache_path_and_data_url_on_vercel(tmp_path):
    sr = 24000
    wav = audio_dsp.write_wav_bytes(np.sin(2 * np.pi * 440 * np.arange(sr // 4) / sr).astype(np.float32), sr)

    async def fake_flash_tts(text, language_code, speaker=None):
        return {"mastered_wav": wav, "ttfa_ms": 12.5}

    settings = replace(_live_settings(), is_vercel=True)
    debrief = SarvamDebrief(settings=settings)
    debrief.flash_tts = fake_flash_tts  # type: ignore[method-assign]

    result = asyncio.run(
        debrief.generate_debrief(
            english_text="Safe call.",
            language_code="en-IN",
            speaker="aparna_en_edtech",
            cache_dir=tmp_path,
        )
    )
    assert result["audio_url"].startswith("/api/audio/cache/debrief/")
    filename = result["audio_url"].rsplit("/", 1)[-1]
    assert (tmp_path / "debrief" / filename).is_file()
    assert result["audio_data_url"].startswith("data:audio/wav;base64,")

    local_settings = replace(_live_settings(), is_vercel=False)
    local_debrief = SarvamDebrief(settings=local_settings)
    local_debrief.flash_tts = fake_flash_tts  # type: ignore[method-assign]
    local_result = asyncio.run(
        local_debrief.generate_debrief(
            english_text="Safe call.",
            language_code="en-IN",
            speaker="aparna_en_edtech",
            cache_dir=tmp_path,
        )
    )
    assert local_result["audio_data_url"] is None


def test_audio_endpoint_serves_debrief_cache_path(live_client):
    cache_dir = live_client.app.state.settings.cache_dir / "debrief"
    cache_dir.mkdir(parents=True, exist_ok=True)
    wav = audio_dsp.write_wav_bytes(np.zeros(2400, dtype=np.float32), 24000)
    (cache_dir / "coach.wav").write_bytes(wav)

    ok = live_client.get("/api/audio/cache/debrief/coach.wav")
    assert ok.status_code == 200
    assert ok.headers["content-type"].startswith("audio/wav")
    assert ok.content == wav

    wrong = live_client.get("/api/audio/cache/coach.wav")
    assert wrong.status_code == 404
