"""Runtime configuration for AapdaDrill.

Secrets (SARVAM_API_KEY, SARVAM_TTS_MODEL, SARVAM_PREVIEW_DOCS_HOST) are read
only from the process environment / untracked local .env and are never emitted
to clients, logs, fixtures, or public reports.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env", override=False)

IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))

PUBLIC_MODEL_LABEL = "Sarvam's latest TTS model"
FLASH_MODEL_LABEL = "Bulbul v4 Flash"
FLASH_MODEL_ID = "bulbul:v4-flash"
PRISM_MODEL_ID = "sarvam-prism"
VISION_MODEL_ID = "sarvam-vision-v1"
DICTATE_MODEL_ID = "dictate-v1-2026-11-05"
MAYURA_MODEL_ID = "mayura:v1"
SAARAS_MODEL_ID = "saaras:v4"
COACH_MODEL_ID = "sarvam-105b-conversations"

MAYURA_LANGUAGES: tuple[str, ...] = (
    "hi-IN",
    "bn-IN",
    "ta-IN",
    "te-IN",
    "gu-IN",
    "kn-IN",
    "ml-IN",
    "mr-IN",
    "pa-IN",
    "od-IN",
    "en-IN",
)

LANGUAGE_LABELS: dict[str, str] = {
    "en-IN": "English",
    "hi-IN": "हिन्दी",
    "bn-IN": "বাংলা",
    "ta-IN": "தமிழ்",
    "te-IN": "తెలుగు",
    "gu-IN": "ગુજરાતી",
    "kn-IN": "ಕನ್ನಡ",
    "ml-IN": "മലയാളം",
    "mr-IN": "मराठी",
    "pa-IN": "ਪੰਜਾਬੀ",
    "od-IN": "ଓଡ଼ିଆ",
}

SUSPENSE_VOICES: dict[str, str] = {
    "en-IN": "varun_en_suspense",
    "hi-IN": "mukul_hi_suspense",
    "ta-IN": "aravind_ta_suspense",
    "bn-IN": "bimal_bn_suspense",
}

REGIONAL_SUSPENSE_GAPS: tuple[str, ...] = (
    "gu-IN",
    "mr-IN",
    "te-IN",
    "kn-IN",
    "pa-IN",
    "ml-IN",
    "od-IN",
)

DISCLAIMER = (
    "Training simulation only — never treats real injuries or overrides certified "
    "local emergency instructions. Dial 112 in any real emergency."
)

DEFAULT_COORDINATOR_PIN = "demo-pin-2026"


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    sarvam_api_key: str = field(repr=False)
    sarvam_tts_model: str = field(repr=False)
    sarvam_preview_docs_host: str = field(repr=False)
    sarvam_base_url: str
    offline_fallback: bool
    force_offline: bool
    coordinator_pin: str
    db_path: Path
    fixtures_dir: Path
    cache_dir: Path
    uploads_dir: Path
    frontend_dist: Path
    extract_poll_interval_s: float
    tts_timeout_s: float
    tts_concurrency: int
    is_vercel: bool = False
    rate_limit_per_minute: int = 10
    upload_limit_per_10min: int = 3

    @property
    def live_enabled(self) -> bool:
        return bool(self.sarvam_api_key and self.sarvam_tts_model)

    @property
    def coordinator_pin_is_default(self) -> bool:
        return self.coordinator_pin == DEFAULT_COORDINATOR_PIN

    def security_warnings(self) -> list[str]:
        warnings: list[str] = []
        if self.coordinator_pin_is_default:
            warnings.append(
                "COORDINATOR_PIN is using the public demo default; set a private COORDINATOR_PIN before production."
            )
        return warnings

    @property
    def use_live(self) -> bool:
        return self.live_enabled and not self.force_offline

    def sanitize(self, text: object) -> str:
        """Remove any confidential secret values from text before storing/returning."""
        value = "" if text is None else str(text)
        for secret in (self.sarvam_tts_model, self.sarvam_preview_docs_host, self.sarvam_api_key):
            if secret and len(secret) >= 4:
                value = value.replace(secret, "[REDACTED]")
                value = value.replace(secret.lower(), "[REDACTED]")
        return value

    def public_config(self) -> dict:
        return {
            "live_enabled": self.use_live,
            "credentials_configured": self.live_enabled,
            "offline_fallback": self.offline_fallback,
            "mode": "LIVE" if self.use_live else "OFFLINE_FALLBACK",
            "model_label": PUBLIC_MODEL_LABEL,
            "flash_model_label": FLASH_MODEL_LABEL,
            "mayura_languages": list(MAYURA_LANGUAGES),
            "language_labels": LANGUAGE_LABELS,
            "suspense_voices": SUSPENSE_VOICES,
            "regional_suspense_gaps": list(REGIONAL_SUSPENSE_GAPS),
            "disclaimer": DISCLAIMER,
            "coordinator_pin_required": True,
            "coordinator_pin_default": self.coordinator_pin_is_default,
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    root = ROOT_DIR
    if IS_VERCEL:
        runtime_dir = Path("/tmp/aapdadrill")
        default_db = runtime_dir / "aapdadrill.db"
        default_cache = runtime_dir / "cache"
        default_uploads = runtime_dir / "uploads"
    else:
        default_db = root / "data" / "aapdadrill.db"
        default_cache = root / "data" / "cache"
        default_uploads = root / "data" / "uploads"
    return Settings(
        sarvam_api_key=os.environ.get("SARVAM_API_KEY", "").strip(),
        sarvam_tts_model=os.environ.get("SARVAM_TTS_MODEL", "").strip(),
        sarvam_preview_docs_host=os.environ.get("SARVAM_PREVIEW_DOCS_HOST", "").strip(),
        sarvam_base_url=os.environ.get("SARVAM_BASE_URL", "https://api.sarvam.ai").rstrip("/"),
        offline_fallback=_env_bool("AAPDA_OFFLINE_FALLBACK", True),
        force_offline=_env_bool("AAPDA_FORCE_OFFLINE", False),
        coordinator_pin=os.environ.get("COORDINATOR_PIN", DEFAULT_COORDINATOR_PIN),
        db_path=Path(os.environ.get("AAPDA_DB_PATH", str(default_db))),
        fixtures_dir=Path(os.environ.get("AAPDA_FIXTURES_DIR", str(root / "data" / "fixtures"))),
        cache_dir=Path(os.environ.get("AAPDA_CACHE_DIR", str(default_cache))),
        uploads_dir=Path(os.environ.get("AAPDA_UPLOADS_DIR", str(default_uploads))),
        frontend_dist=Path(os.environ.get("AAPDA_FRONTEND_DIST", str(root / "frontend" / "dist"))),
        extract_poll_interval_s=float(os.environ.get("AAPDA_EXTRACT_POLL_S", "5")),
        tts_timeout_s=float(os.environ.get("AAPDA_TTS_TIMEOUT_S", "90")),
        tts_concurrency=int(os.environ.get("AAPDA_TTS_CONCURRENCY", "2")),
        is_vercel=IS_VERCEL,
        rate_limit_per_minute=int(os.environ.get("AAPDA_RATE_LIMIT_PER_MIN", "10")),
        upload_limit_per_10min=int(os.environ.get("AAPDA_UPLOAD_LIMIT_PER_10MIN", "3")),
    )
