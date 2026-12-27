"""Mayura translation + Bulbul v4 Flash fast debrief (non-fatal after verdict commit)."""
from __future__ import annotations

import base64
import hashlib
import time
from pathlib import Path
from typing import Any

import httpx

from backend.config import (
    FLASH_MODEL_ID,
    MAYURA_LANGUAGES,
    MAYURA_MODEL_ID,
    get_settings,
)
from backend.sop_engine import validate_mayura_language

DEFAULT_FLASH_SPEAKERS = {
    "en-IN": "aparna_en_edtech",
    "hi-IN": "sanchita_hi_edtech",
    "bn-IN": "arnab_bn_conversation",
    "ta-IN": "gokul_ta_narration",
    "te-IN": "kavitha_te_narration",
    "gu-IN": "bhavik_gu_conversation",
    "kn-IN": "chaitra_kn_narration",
    "ml-IN": "shubh_enhi_ads",
    "mr-IN": "ishita_mr_conversational",
    "pa-IN": "anand_pa_conversation",
    "od-IN": "shubh_enhi_ads",
}


class DebriefUnavailableError(RuntimeError):
    pass


class SarvamDebrief:
    def __init__(self, settings=None, client: httpx.AsyncClient | None = None):
        self.settings = settings or get_settings()
        self._own_client = client is None
        self.client = client or httpx.AsyncClient(
            base_url=self.settings.sarvam_base_url,
            headers={"api-subscription-key": self.settings.sarvam_api_key},
            timeout=httpx.Timeout(60.0, connect=20.0),
        )

    async def aclose(self) -> None:
        if self._own_client:
            await self.client.aclose()

    async def translate(
        self,
        text: str,
        source_language_code: str = "en-IN",
        target_language_code: str = "hi-IN",
        mode: str = "modern-colloquial",
    ) -> dict[str, Any]:
        validate_mayura_language(target_language_code)
        if source_language_code != "auto":
            validate_mayura_language(source_language_code)
        if not self.settings.use_live:
            raise DebriefUnavailableError("Live Sarvam credentials are not configured")
        payload = {
            "input": text[:1000],
            "source_language_code": source_language_code,
            "target_language_code": target_language_code,
            "model": MAYURA_MODEL_ID,
            "mode": mode,
        }
        start = time.perf_counter()
        try:
            resp = await self.client.post("/translate", json=payload)
            latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
        except Exception as exc:  # noqa: BLE001
            raise DebriefUnavailableError(self.settings.sanitize(str(exc))) from exc
        if resp.status_code != 200:
            raise DebriefUnavailableError(
                f"Mayura HTTP {resp.status_code}: {self.settings.sanitize(resp.text[:300])}"
            )
        body = resp.json()
        translated = body.get("translated_text") or body.get("translation") or body.get("output") or ""
        return {
            "ok": True,
            "translated_text": translated,
            "latency_ms": latency_ms,
            "request_id": body.get("request_id"),
            "target_language_code": target_language_code,
        }

    async def flash_tts(
        self,
        text: str,
        language_code: str,
        speaker: str | None = None,
    ) -> dict[str, Any]:
        if not self.settings.use_live:
            raise DebriefUnavailableError("Live Sarvam credentials are not configured")
        from backend.sarvam_tts import SarvamTTS

        tts = SarvamTTS(settings=self.settings, client=self.client)
        result = await tts.synthesize(
            text=text,
            language_code=language_code,
            speaker=speaker or DEFAULT_FLASH_SPEAKERS.get(language_code, "shubh_enhi_ads"),
            model_slot="bulbul_v4_flash",
            pace=1.0,
            loudness=1.0,
            temperature=0.6,
        )
        if not result.get("ok"):
            raise DebriefUnavailableError(result.get("error") or "Flash TTS failed")
        return result

    async def generate_debrief(
        self,
        *,
        english_text: str,
        language_code: str,
        speaker: str | None = None,
        cache_dir: Path | None = None,
        local_text: str | None = None,
    ) -> dict[str, Any]:
        """Translate + synthesize a calm debrief. Never raises; returns error field on failure."""
        settings = self.settings
        text = local_text or english_text
        translated = False
        translate_error: str | None = None
        if language_code != "en-IN" and settings.use_live:
            try:
                tr = await self.translate(english_text, "en-IN", language_code)
                if tr.get("translated_text"):
                    text = tr["translated_text"]
                    translated = True
            except Exception as exc:  # noqa: BLE001
                translate_error = settings.sanitize(str(exc))
        audio_url: str | None = None
        audio_data_url: str | None = None
        ttfa_ms: float | None = None
        tts_error: str | None = None
        if settings.use_live:
            try:
                tts = await self.flash_tts(text, language_code, speaker)
                ttfa_ms = tts.get("ttfa_ms")
                cache_root = Path(cache_dir or settings.cache_dir) / "debrief"
                cache_root.mkdir(parents=True, exist_ok=True)
                digest = hashlib.sha256(f"{language_code}|{speaker}|{text}".encode("utf-8")).hexdigest()[:20]
                path = cache_root / f"{digest}.wav"
                path.write_bytes(tts["mastered_wav"])
                audio_url = f"/api/audio/cache/debrief/{path.name}"
                if settings.is_vercel:
                    encoded = base64.b64encode(tts["mastered_wav"]).decode("ascii")
                    audio_data_url = f"data:audio/wav;base64,{encoded}"
            except Exception as exc:  # noqa: BLE001
                tts_error = settings.sanitize(str(exc))
        return {
            "text": text,
            "audio_url": audio_url,
            "audio_data_url": audio_data_url,
            "translated": translated,
            "ttfa_ms": ttfa_ms,
            "translate_error": translate_error,
            "tts_error": tts_error,
            "language_code": language_code,
            "model_label": "Bulbul v4 Flash",
        }


def supported_mayura_languages() -> list[str]:
    return list(MAYURA_LANGUAGES)
