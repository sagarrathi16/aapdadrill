"""FastAPI backend for AapdaDrill (<= 2 runtime units: this server + static SPA)."""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import uuid
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend import __version__, db, feedback
from backend.config import (
    DISCLAIMER,
    FLASH_MODEL_LABEL,
    MAYURA_LANGUAGES,
    PUBLIC_MODEL_LABEL,
    SUSPENSE_VOICES,
    Settings,
    get_settings,
)
from backend.rate_limit import RateLimiter, enforce_rate_limit
from backend.drills import DRILLS, get_drill
from backend.feedback_coach import apply_ai_feedback, build_feedback
from backend.sarvam_coach import SarvamCoach
from backend.sarvam_debrief import DEFAULT_FLASH_SPEAKERS, SarvamDebrief
from backend.sarvam_dictate import ClipTooLongError, compute_backtrack_diff, dictate_audio
from backend.sarvam_extract import (
    ExtractUnavailableError,
    SarvamExtract,
    build_negation_warnings,
    has_negation,
    pick_fixture_poster,
)
from backend.sarvam_prism import SarvamPrism, evaluate_action
from backend.sarvam_reasoner import (
    SarvamRuleReasoner,
    merge_reasoned_rules,
    poster_text_from_extract,
)
from backend.sarvam_tts import SarvamTTS
from backend.sop_engine import compute_rule_hash, infer_hazard_tags
from backend.tts_shield import shield_tts_text
from backend.tokens import sign_state, verify_state

DICTATE_VOCAB = [
    {"word": "metal lid", "sounds_like": ["metal lead", "metal lid", "metal leed"]},
    {"word": "stove", "sounds_like": ["stov", "gas stove"]},
    {"word": "112", "sounds_like": ["one one two", "one twelve"]},
]


class VerifyBody(BaseModel):
    hazards: list[str] = []
    critical_dos: list[str] = []
    critical_donts: list[str] = []
    verified_by: str = "trainee"
    coordinator_pin: str | None = None
    confirmed: bool = False
    language_code: str | None = None
    poster_token: str | None = None


class RulesBody(BaseModel):
    hazards: list[str] = []
    critical_dos: list[str] = []
    critical_donts: list[str] = []
    coordinator_pin: str | None = None
    poster_token: str | None = None


class StartBody(BaseModel):
    session_id: str | None = None
    language_code: str | None = None
    poster_token: str | None = None


class TimeoutBody(BaseModel):
    rule_hash: str
    run_token: str | None = None
    poster_token: str | None = None
    language_code: str | None = None


def _resolve_session(conn, request: Request, body_sid: str | None = None) -> str:
    sid = body_sid or request.headers.get("x-session-id")
    if sid:
        row = conn.execute("SELECT id FROM sessions WHERE id = ?", (sid,)).fetchone()
        if row:
            return sid
    return db.create_session(conn)


def _poster_public(poster: dict[str, Any]) -> dict[str, Any]:
    data = dict(poster)
    data["image_url"] = f"/api/posters/{poster['id']}/image" if poster.get("source_image_url") else None
    data["image_data_url"] = (poster.get("extract_meta") or {}).get("image_thumb_data_url")
    data["negation_warnings"] = poster.get("negation_warnings") or []
    data["audio"] = poster.get("audio") or {}
    data["reasoned_rules"] = (poster.get("extract_meta") or {}).get("reasoned_rules") or None
    return data


def _poster_thumbnail_data_url(image_bytes: bytes, max_side: int = 320) -> str | None:
    """Small JPEG thumbnail carried in the signed poster token for cross-instance recovery."""
    try:
        from PIL import Image

        with Image.open(BytesIO(image_bytes)) as image:
            rgb = image.convert("RGB")
            rgb.thumbnail((max_side, max_side))
            buffer = BytesIO()
            rgb.save(buffer, format="JPEG", quality=60, optimize=True)
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        return f"data:image/jpeg;base64,{encoded}"
    except Exception:  # noqa: BLE001
        return None


def _poster_token(settings: Settings, poster: dict[str, Any]) -> str:
    return sign_state(settings, "poster", poster)


def _run_token(settings: Settings, run: dict[str, Any]) -> str:
    return sign_state(settings, "run", run)


def _recover_poster(
    conn, settings: Settings, poster_id: str, token: str | None
) -> dict[str, Any] | None:
    poster = db.get_poster(conn, poster_id)
    payload = verify_state(settings, "poster", token)
    if payload and payload.get("id") == poster_id:
        if poster is None:
            return db.import_poster(conn, payload)
        if (payload.get("updated_at") or "") > (poster.get("updated_at") or ""):
            fields = {
                key: payload[key]
                for key in (
                    "title",
                    "language_code",
                    "status",
                    "hazards",
                    "critical_dos",
                    "critical_donts",
                    "bbox_regions",
                    "negation_warnings",
                    "rule_hash",
                    "verified_by",
                    "extract_meta",
                    "audio",
                    "source_image_url",
                )
                if key in payload
            }
            return db.update_poster(conn, poster_id, **fields)
    return poster


def _recover_run(conn, settings: Settings, run_id: str, token: str | None) -> dict[str, Any] | None:
    run = db.get_run(conn, run_id)
    if run is not None:
        return run
    payload = verify_state(settings, "run", token)
    if not payload or payload.get("id") != run_id:
        return None
    return db.import_run(conn, payload)


def _drill_audio(settings: Settings, drill_id: str) -> dict[str, Any]:
    fixtures = feedback.load_drill_fixtures(settings.fixtures_dir)
    drills = fixtures.get("drills") or {}
    entry = drills.get(drill_id) or {}
    return entry.get("audio") or {}


def _alert_audio(settings: Settings) -> dict[str, Any]:
    fixtures = feedback.load_drill_fixtures(settings.fixtures_dir)
    return fixtures.get("alert") or {}


def _public_drill(drill, settings: Settings) -> dict[str, Any]:
    data = drill.to_public_dict()
    data["audio"] = _drill_audio(settings, drill.id)
    data["alert"] = _alert_audio(settings)
    data["disclaimer"] = DISCLAIMER
    return data


def _most_descriptive_hazard(hazards: list[str]) -> str:
    items = [str(h).strip() for h in hazards if str(h).strip()]
    if not items:
        return ""
    return max(items, key=lambda h: (len(h.split()), len(h)))


def _custom_panic_text(poster: dict[str, Any]) -> str:
    hazard = _most_descriptive_hazard(poster.get("hazards") or []) or poster.get("title") or "Emergency"
    prefix = "<shout>Help! "
    suffix = "!</shout> [COUGH] <fear>What do I do?!</fear>"
    budget = max(1, 360 - len(prefix) - len(suffix))
    hazard = shield_tts_text(hazard, max_chars=budget).text or "Emergency"
    raw = f"{prefix}{hazard}{suffix}"
    shielded = shield_tts_text(raw, max_chars=360)
    return shielded.text or raw[:360]


def _custom_dispatcher_text(poster: dict[str, Any]) -> str:
    dos = [str(d).strip().rstrip(".") for d in (poster.get("critical_dos") or []) if str(d).strip()]
    donts = [str(d).strip().rstrip(".") for d in (poster.get("critical_donts") or []) if str(d).strip()]
    if not dos:
        dos = ["Follow the safety poster"]
    text = "Stay calm. " + ". ".join(dos[:3]) + "."
    if donts:
        text += f" {donts[0]}."
    return text[:360]


def _has_usable_extract(result: dict[str, Any]) -> bool:
    if result.get("hazards") or result.get("critical_dos") or result.get("critical_donts"):
        return True
    return bool(poster_text_from_extract(result.get("raw_result"), result.get("raw_annotations")))


def _seed_telemetry_from_fixtures(conn, settings: Settings) -> None:
    if db.count_rows(conn, "beta_telemetry") > 0:
        return
    fixtures = feedback.load_drill_fixtures(settings.fixtures_dir)
    if not fixtures:
        return
    for take in (fixtures.get("spike_a") or {}).get("takes", []):
        db.insert_telemetry(
            conn,
            model_slot="latest_tts",
            speaker_id=take.get("speaker"),
            language_code=take.get("language_code"),
            prompt_text=take.get("prompt_text"),
            tags_used=",".join(take.get("tags_used") or []),
            attempt_num=int(str(take.get("tag", "")).split("take")[-1]) if "take" in str(take.get("tag", "")) else None,
            cough_audible_detected=1 if take.get("cough_detected") else 0,
            raw_peak_dbfs=take.get("raw_peak_dbfs"),
            raw_clipped_samples=take.get("raw_clipped_samples"),
            mastered_lufs=take.get("mastered_lufs"),
            mastered_peak_dbtp=take.get("mastered_peak_dbtp"),
            ttfa_ms=take.get("latency_ms"),
            request_id=take.get("request_id"),
            warnings_json=take.get("warnings") or [],
            extra_json={
                "source_kind": "seeded_fixture",
                "cough_evidence": take.get("cough_evidence"),
                "duration_delta_s": take.get("duration_delta_s"),
                "max_clipped_run": take.get("max_clipped_run"),
                "true_peak_dbtp": take.get("true_peak_dbtp"),
            },
        )
    for rec in (fixtures.get("fixture_synthesis") or {}).get("flash", []):
        db.insert_telemetry(
            conn,
            model_slot="bulbul_v4_flash",
            speaker_id=rec.get("speaker"),
            language_code=rec.get("language_code"),
            prompt_text=rec.get("prompt_text"),
            tags_used="",
            raw_peak_dbfs=rec.get("raw_peak_dbfs"),
            raw_clipped_samples=rec.get("raw_clipped_samples"),
            mastered_lufs=rec.get("mastered_lufs"),
            mastered_peak_dbtp=rec.get("mastered_peak_dbtp"),
            ttfa_ms=rec.get("latency_ms"),
            request_id=rec.get("request_id"),
            warnings_json=rec.get("warnings") or [],
            extra_json={"source_kind": "seeded_fixture", "tag": rec.get("tag")},
        )
    for rec in fixtures.get("dictate") or []:
        db.insert_telemetry(
            conn,
            model_slot="dictate",
            language_code=rec.get("language_code"),
            prompt_text=rec.get("transcript"),
            tags_used="",
            dictate_degraded=str(rec.get("degraded")) if rec.get("degraded") is not None else None,
            request_id=rec.get("request_id"),
            extra_json={
                "source_kind": "seeded_fixture",
                "tag": rec.get("tag"),
                "cleaned_text": rec.get("text"),
                "backtrack_summary": (rec.get("backtrack_diff") or {}).get("summary"),
                "latency_ms": rec.get("latency_ms"),
            },
        )
    for rec in fixtures.get("prism") or []:
        db.insert_telemetry(
            conn,
            model_slot="sarvam_prism",
            prompt_text=rec.get("tag"),
            tags_used="",
            ttfa_ms=rec.get("latency_ms"),
            request_id=rec.get("request_id"),
            extra_json={
                "source_kind": "seeded_fixture",
                "choice": rec.get("choice"),
                "probabilities": rec.get("probabilities"),
            },
        )
    for rec in fixtures.get("extract") or []:
        db.insert_telemetry(
            conn,
            model_slot="document_ai_extract",
            prompt_text=rec.get("slug"),
            tags_used="",
            ttfa_ms=(rec.get("elapsed_s") or 0) * 1000.0,
            request_id=rec.get("job_id"),
            extra_json={
                "source_kind": "seeded_fixture",
                "status": rec.get("status"),
                "regions": len(rec.get("parsed_regions") or []),
            },
        )


def _clip_telemetry(res: dict[str, Any]) -> dict[str, Any]:
    analysis = res.get("analysis") or {}
    master_info = res.get("master_info") or {}
    return {
        "raw_clipped_samples": analysis.get("raw_clipped_samples"),
        "raw_clipped_runs": analysis.get("raw_clipped_runs"),
        "max_clipped_run": analysis.get("max_clipped_run"),
        "raw_peak_dbfs": analysis.get("raw_peak_dbfs"),
        "true_peak_dbtp": analysis.get("true_peak_dbtp"),
        "mastered_peak_dbtp": master_info.get("mastered_peak_dbtp"),
        "mastered_lufs": master_info.get("mastered_lufs"),
        "cough_detected": analysis.get("cough_detected"),
    }


async def _synthesize_custom_audio(app: FastAPI, poster: dict[str, Any]) -> dict[str, Any]:
    settings: Settings = app.state.settings
    panic_text = _custom_panic_text(poster)
    dispatcher_text = _custom_dispatcher_text(poster)
    lang = poster.get("language_code") or "en-IN"
    suspense_speaker = SUSPENSE_VOICES.get(lang, "varun_en_suspense")
    dispatcher_speaker = DEFAULT_FLASH_SPEAKERS.get(lang, "aparna_en_edtech")
    result: dict[str, Any] = {
        "panic_text": panic_text,
        "dispatcher_text": dispatcher_text,
        "panic_url": None,
        "dispatcher_url": None,
        "panic_data_url": None,
        "dispatcher_data_url": None,
        "panic_speaker": suspense_speaker,
        "dispatcher_speaker": dispatcher_speaker,
        "panic_prompt_text": panic_text,
        "dispatcher_prompt_text": dispatcher_text,
        "source": "browser_speech_fallback",
        "rule_hash": poster.get("rule_hash"),
    }
    if not settings.use_live:
        return result
    try:
        panic_res, dispatcher_res = await asyncio.gather(
            app.state.tts.synthesize(
                text=panic_text,
                language_code=lang,
                speaker=suspense_speaker,
                model_slot="latest_tts",
            ),
            app.state.tts.synthesize(
                text=dispatcher_text,
                language_code=lang,
                speaker=dispatcher_speaker,
                model_slot="latest_tts",
            ),
        )
        cache_dir = settings.cache_dir / "custom"
        cache_dir.mkdir(parents=True, exist_ok=True)
        if panic_res.get("ok"):
            path = cache_dir / f"{poster['id']}_panic.wav"
            path.write_bytes(panic_res["mastered_wav"])
            result["panic_url"] = f"/api/audio/cache/custom/{path.name}"
            result["panic_request_id"] = panic_res.get("request_id")
            result["panic_warnings"] = panic_res.get("warnings") or []
            result["panic_tags_used"] = panic_res.get("tags_used") or []
            result["panic_ttfa_ms"] = panic_res.get("ttfa_ms")
            result["panic_telemetry"] = _clip_telemetry(panic_res)
            if settings.is_vercel:
                encoded = base64.b64encode(panic_res["mastered_wav"]).decode("ascii")
                result["panic_data_url"] = f"data:audio/wav;base64,{encoded}"
            if panic_res.get("shield"):
                result["panic_shield"] = panic_res["shield"]
        else:
            result["panic_error"] = panic_res.get("error")
        if dispatcher_res.get("ok"):
            path = cache_dir / f"{poster['id']}_dispatcher.wav"
            path.write_bytes(dispatcher_res["mastered_wav"])
            result["dispatcher_url"] = f"/api/audio/cache/custom/{path.name}"
            result["dispatcher_request_id"] = dispatcher_res.get("request_id")
            result["dispatcher_warnings"] = dispatcher_res.get("warnings") or []
            result["dispatcher_tags_used"] = dispatcher_res.get("tags_used") or []
            result["dispatcher_ttfa_ms"] = dispatcher_res.get("ttfa_ms")
            result["dispatcher_telemetry"] = _clip_telemetry(dispatcher_res)
            if settings.is_vercel:
                encoded = base64.b64encode(dispatcher_res["mastered_wav"]).decode("ascii")
                result["dispatcher_data_url"] = f"data:audio/wav;base64,{encoded}"
            if dispatcher_res.get("shield"):
                result["dispatcher_shield"] = dispatcher_res["shield"]
        else:
            result["dispatcher_error"] = dispatcher_res.get("error")
        if result["panic_url"] or result["dispatcher_url"]:
            result["source"] = "latest_tts"
    except Exception as exc:  # noqa: BLE001
        result["error"] = settings.sanitize(str(exc))
    return result


def _insert_custom_audio_telemetry(
    conn, settings: Settings, poster: dict[str, Any], audio: dict[str, Any]
) -> None:
    if not settings.use_live:
        return
    lang = poster.get("language_code") or "en-IN"
    for clip in ("panic", "dispatcher"):
        request_id = audio.get(f"{clip}_request_id")
        error = audio.get(f"{clip}_error")
        telemetry = audio.get(f"{clip}_telemetry") or {}
        if not request_id and not error:
            continue
        db.insert_telemetry(
            conn,
            model_slot="latest_tts",
            speaker_id=audio.get(f"{clip}_speaker"),
            language_code=lang,
            prompt_text=(audio.get(f"{clip}_prompt_text") or "")[:500],
            tags_used=",".join(audio.get(f"{clip}_tags_used") or []),
            raw_peak_dbfs=telemetry.get("raw_peak_dbfs"),
            raw_clipped_samples=telemetry.get("raw_clipped_samples"),
            mastered_lufs=telemetry.get("mastered_lufs"),
            mastered_peak_dbtp=telemetry.get("mastered_peak_dbtp"),
            ttfa_ms=audio.get(f"{clip}_ttfa_ms"),
            request_id=request_id,
            warnings_json=audio.get(f"{clip}_warnings") or [],
            extra_json={
                "source_kind": "live",
                "clip": clip,
                "poster_id": poster.get("id"),
                "rule_hash": poster.get("rule_hash"),
                "cough_detected": telemetry.get("cough_detected"),
                "raw_clipped_runs": telemetry.get("raw_clipped_runs"),
                "max_clipped_run": telemetry.get("max_clipped_run"),
                "true_peak_dbtp": telemetry.get("true_peak_dbtp"),
                "error": error,
            },
        )


def _insert_debrief_telemetry(
    conn,
    settings: Settings,
    *,
    language_code: str,
    source_text: str,
    debrief: dict[str, Any],
) -> None:
    if not settings.use_live:
        return
    if debrief.get("translate_attempted"):
        db.insert_telemetry(
            conn,
            model_slot="mayura_translate",
            language_code=language_code,
            prompt_text=(source_text or "")[:500],
            ttfa_ms=debrief.get("translate_latency_ms"),
            request_id=debrief.get("translate_request_id"),
            extra_json={
                "source_kind": "live",
                "target": language_code,
                "source_language": "en-IN",
                "translated": bool(debrief.get("translated")),
                "error": debrief.get("translate_error"),
            },
        )
    if debrief.get("tts_attempted"):
        analysis = debrief.get("tts_analysis") or {}
        master_info = debrief.get("tts_master_info") or {}
        db.insert_telemetry(
            conn,
            model_slot="bulbul_v4_flash",
            speaker_id=debrief.get("speaker"),
            language_code=language_code,
            prompt_text=(debrief.get("text") or source_text or "")[:500],
            raw_peak_dbfs=analysis.get("raw_peak_dbfs"),
            raw_clipped_samples=analysis.get("raw_clipped_samples"),
            mastered_lufs=master_info.get("mastered_lufs"),
            mastered_peak_dbtp=master_info.get("mastered_peak_dbtp"),
            ttfa_ms=debrief.get("ttfa_ms"),
            request_id=debrief.get("tts_request_id"),
            warnings_json=debrief.get("tts_warnings") or [],
            extra_json={
                "source_kind": "live",
                "text_hash": debrief.get("text_hash"),
                "translated": bool(debrief.get("translated")),
                "error": debrief.get("tts_error"),
                "raw_clipped_runs": analysis.get("raw_clipped_runs"),
                "max_clipped_run": analysis.get("max_clipped_run"),
                "true_peak_dbtp": analysis.get("true_peak_dbtp"),
            },
        )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db.init_db(settings.db_path)
        settings.cache_dir.mkdir(parents=True, exist_ok=True)
        settings.uploads_dir.mkdir(parents=True, exist_ok=True)
        if settings.coordinator_pin_is_default:
            logging.getLogger("aapdadrill").warning(
                "COORDINATOR_PIN is using the public demo default; set a private COORDINATOR_PIN before production."
            )
        shared_client: httpx.AsyncClient | None = None
        if settings.use_live:
            shared_client = httpx.AsyncClient(
                base_url=settings.sarvam_base_url,
                headers={"api-subscription-key": settings.sarvam_api_key},
                timeout=httpx.Timeout(settings.tts_timeout_s, connect=20.0),
            )
        tts_semaphore = asyncio.Semaphore(max(1, settings.tts_concurrency))
        app.state.settings = settings
        app.state.shared_client = shared_client
        app.state.tts_semaphore = tts_semaphore
        app.state.rate_limiter = RateLimiter()
        app.state.tts = SarvamTTS(settings=settings, client=shared_client, semaphore=tts_semaphore)
        app.state.prism = SarvamPrism(settings=settings, client=shared_client)
        app.state.extract = SarvamExtract(settings=settings, client=shared_client)
        app.state.debrief = SarvamDebrief(
            settings=settings, client=shared_client, tts_semaphore=tts_semaphore
        )
        app.state.coach = SarvamCoach(settings=settings, client=shared_client)
        app.state.reasoner = SarvamRuleReasoner(settings=settings, client=shared_client)
        conn = db.connect(settings.db_path)
        try:
            _seed_telemetry_from_fixtures(conn, settings)
        finally:
            conn.close()
        try:
            yield
        finally:
            for service in (
                app.state.tts,
                app.state.prism,
                app.state.extract,
                app.state.debrief,
                app.state.coach,
                app.state.reasoner,
            ):
                try:
                    await service.aclose()
                except Exception:  # noqa: BLE001
                    pass
            if shared_client is not None:
                await shared_client.aclose()

    app = FastAPI(title="AapdaDrill", version=__version__, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "version": __version__,
            **settings.public_config(),
            "warnings": settings.security_warnings(),
        }

    @app.get("/api/config")
    def config() -> dict[str, Any]:
        return settings.public_config()

    @app.get("/api/drills")
    def list_drills() -> dict[str, Any]:
        return {
            "drills": [_public_drill(d, settings) for d in DRILLS],
            "model_label": PUBLIC_MODEL_LABEL,
            "flash_model_label": FLASH_MODEL_LABEL,
            "disclaimer": DISCLAIMER,
        }

    @app.get("/api/drills/{drill_id}")
    def get_drill_endpoint(drill_id: str) -> dict[str, Any]:
        drill = get_drill(drill_id)
        if drill is None:
            raise HTTPException(status_code=404, detail="Drill not found")
        return _public_drill(drill, settings)

    @app.post("/api/sessions/new")
    async def new_session(request: Request) -> dict[str, Any]:
        body: dict[str, Any] = {}
        try:
            body = await request.json()
        except Exception:  # noqa: BLE001
            body = {}
        previous = body.get("previous_session_id") or request.headers.get("x-session-id")
        conn = db.connect(settings.db_path)
        try:
            sid = db.create_session(conn, rotated_from=previous)
            db.insert_audit(
                conn,
                session_id=sid,
                actor_role="trainee",
                event_type="SESSION_ROTATED",
                prev_state=previous,
                new_state=sid,
                detail={"rotated_from": previous},
            )
            return {
                "session_id": sid,
                "rotated_from": previous,
                "audit_count": db.count_rows(conn, "drill_audit"),
                "telemetry_count": db.count_rows(conn, "beta_telemetry"),
            }
        finally:
            conn.close()

    @app.post("/api/posters/upload")
    async def upload_poster(
        request: Request,
        file: UploadFile = File(...),
        language_code: str = Form("en-IN"),
        session_id: str | None = Form(None),
    ) -> dict[str, Any]:
        enforce_rate_limit(
            app.state.rate_limiter,
            request,
            "upload",
            capacity=settings.upload_limit_per_10min,
            window_seconds=600,
        )
        data = await file.read()
        if not data:
            raise HTTPException(status_code=400, detail="Empty file")
        if len(data) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="File too large (max 10 MB)")
        filename = file.filename or "poster.png"
        conn = db.connect(settings.db_path)
        try:
            sid = _resolve_session(conn, request, session_id)
            poster_id = uuid.uuid4().hex
            extract_result: dict[str, Any] | None = None
            extract_error: str | None = None
            if settings.use_live:
                try:
                    extract_result = await app.state.extract.extract(data, filename, language_code)
                except Exception as exc:  # noqa: BLE001
                    extract_error = settings.sanitize(str(exc))
            used_live_extract = extract_result is not None
            if extract_result is None:
                fixture = pick_fixture_poster(settings.fixtures_dir, filename)
                fixture_image = settings.fixtures_dir / str(fixture.get("image") or "")
                image_bytes = data
                ext = Path(filename).suffix or ".png"
                image_matches_fixture = False
                if fixture_image.is_file():
                    try:
                        image_matches_fixture = fixture_image.read_bytes() == data
                    except OSError:
                        image_matches_fixture = False
                hazards = list(fixture.get("hazards") or [])
                dos = list(fixture.get("critical_dos") or [])
                donts = list(fixture.get("critical_donts") or [])
                extract_result = {
                    "title": fixture.get("title") or "Uploaded Safety Poster",
                    "hazards": hazards,
                    "critical_dos": dos,
                    "critical_donts": donts,
                    "bbox_regions": (fixture.get("bbox_regions") or []) if image_matches_fixture else [],
                    "negation_warnings": build_negation_warnings(hazards, dos, donts),
                    "extract_meta": {
                        "source": "offline_fixture",
                        "fixture_slug": fixture.get("slug"),
                        "image_matches_fixture": image_matches_fixture,
                        "bbox_note": (
                            None
                            if image_matches_fixture
                            else "Offline demo: pre-audited rules for this poster type; highlight boxes hidden because the uploaded image differs from the bundled sample."
                        ),
                        "live_error": extract_error,
                    },
                }
            else:
                image_bytes = data
                ext = Path(filename).suffix or ".png"
            used_vision_infer = False
            if used_live_extract and not _has_usable_extract(extract_result):
                try:
                    vision = await app.state.extract.infer_from_image(data, filename, language_code)
                    if vision.get("hazards") or vision.get("critical_dos") or vision.get("critical_donts"):
                        vision["extract_meta"] = {
                            **(vision.get("extract_meta") or {}),
                            "first_pass": extract_result.get("extract_meta") or {},
                        }
                        extract_result = vision
                        used_vision_infer = True
                except Exception as exc:  # noqa: BLE001
                    meta = dict(extract_result.get("extract_meta") or {})
                    meta["vision_infer_error"] = settings.sanitize(str(exc))
                    extract_result["extract_meta"] = meta
            extracted_dos = list(extract_result.get("critical_dos") or [])
            extracted_donts = list(extract_result.get("critical_donts") or [])
            needs_reasoning = used_vision_infer or (
                not extracted_dos
                or not extracted_donts
                or any(not has_negation(item) for item in extracted_donts)
                or any(has_negation(item) for item in extracted_dos)
                or len(extracted_dos) + len(extracted_donts) < 3
            )
            if used_live_extract and needs_reasoning:
                meta = dict(extract_result.get("extract_meta") or {})
                if settings.use_live:
                    try:
                        reasoned = await app.state.reasoner.infer_rules(
                            title=str(extract_result.get("title") or "Uploaded Safety Poster"),
                            hazards=list(extract_result.get("hazards") or []),
                            critical_dos=list(extract_result.get("critical_dos") or []),
                            critical_donts=list(extract_result.get("critical_donts") or []),
                            poster_text=poster_text_from_extract(
                                extract_result.get("raw_result"),
                                extract_result.get("raw_annotations"),
                            ),
                            language_code=language_code,
                        )
                        merged = merge_reasoned_rules(extract_result, reasoned)
                        extract_result["hazards"] = merged["hazards"]
                        extract_result["critical_dos"] = merged["critical_dos"]
                        extract_result["critical_donts"] = merged["critical_donts"]
                        extract_result["negation_warnings"] = build_negation_warnings(
                            merged["hazards"], merged["critical_dos"], merged["critical_donts"]
                        )
                        meta["reasoned_rules"] = {
                            "source": reasoned.get("source"),
                            "model": reasoned.get("model"),
                            "request_id": reasoned.get("request_id"),
                            "latency_ms": reasoned.get("latency_ms"),
                            "hints": merged["hints"],
                            "added_hazards": merged["added_hazards"],
                            "added_dos": merged["added_dos"],
                            "added_donts": merged["added_donts"],
                        }
                        db.insert_telemetry(
                            conn,
                            model_slot="poster_rule_reasoner",
                            language_code=language_code,
                            prompt_text=str(extract_result.get("title") or "")[:500],
                            ttfa_ms=reasoned.get("latency_ms"),
                            request_id=reasoned.get("request_id"),
                            extra_json={
                                "source_kind": "live",
                                "added_hazards": merged["added_hazards"],
                                "added_dos": merged["added_dos"],
                                "added_donts": merged["added_donts"],
                                "hints": len(merged["hints"]),
                                "usage": reasoned.get("usage"),
                            },
                        )
                    except Exception as exc:  # noqa: BLE001
                        meta["reasoning_error"] = settings.sanitize(str(exc))
                else:
                    meta["reasoning_error"] = "Live Sarvam credentials are not configured"
                extract_result["extract_meta"] = meta
            if (extract_result.get("title") or "Uploaded Safety Poster") == "Uploaded Safety Poster":
                best_hazard = _most_descriptive_hazard(extract_result.get("hazards") or [])
                if best_hazard:
                    extract_result["title"] = best_hazard[0].upper() + best_hazard[1:]
            thumb = _poster_thumbnail_data_url(image_bytes)
            if thumb:
                meta = dict(extract_result.get("extract_meta") or {})
                meta["image_thumb_data_url"] = thumb
                extract_result["extract_meta"] = meta
            if used_live_extract:
                meta = extract_result.get("extract_meta") or {}
                db.insert_telemetry(
                    conn,
                    model_slot="document_ai_extract",
                    language_code=language_code,
                    prompt_text=filename[:500],
                    ttfa_ms=(extract_result.get("elapsed_s") or 0) * 1000.0
                    if extract_result.get("elapsed_s") is not None
                    else None,
                    request_id=extract_result.get("request_id")
                    or extract_result.get("job_id")
                    or meta.get("job_id"),
                    extra_json={
                        "source_kind": "live",
                        "source": meta.get("source"),
                        "job_id": extract_result.get("job_id") or meta.get("job_id"),
                        "elapsed_s": extract_result.get("elapsed_s"),
                        "regions": len(extract_result.get("bbox_regions") or []),
                        "status": extract_result.get("status") or meta.get("status"),
                        "polls": extract_result.get("polls"),
                    },
                )
                first_pass = meta.get("first_pass")
                if used_vision_infer and isinstance(first_pass, dict):
                    db.insert_telemetry(
                        conn,
                        model_slot="document_ai_extract",
                        language_code=language_code,
                        prompt_text=filename[:500],
                        ttfa_ms=(first_pass.get("elapsed_s") or 0) * 1000.0
                        if first_pass.get("elapsed_s") is not None
                        else None,
                        request_id=first_pass.get("request_id") or first_pass.get("job_id"),
                        extra_json={
                            "source_kind": "live",
                            "source": first_pass.get("source") or "document_ai_extract",
                            "job_id": first_pass.get("job_id"),
                            "elapsed_s": first_pass.get("elapsed_s"),
                            "regions": 0,
                            "status": first_pass.get("status"),
                            "first_pass": True,
                        },
                    )
            settings.uploads_dir.mkdir(parents=True, exist_ok=True)
            image_path = settings.uploads_dir / f"{poster_id}{ext}"
            image_path.write_bytes(image_bytes)
            poster = db.insert_poster(
                conn,
                {
                    "id": poster_id,
                    "session_id": sid,
                    "title": extract_result.get("title") or "Uploaded Safety Poster",
                    "language_code": language_code,
                    "source_image_url": f"/api/posters/{poster_id}/image",
                    "source_filename": filename,
                    "status": "UNVERIFIED",
                    "hazards": extract_result.get("hazards") or [],
                    "critical_dos": extract_result.get("critical_dos") or [],
                    "critical_donts": extract_result.get("critical_donts") or [],
                    "bbox_regions": extract_result.get("bbox_regions") or [],
                    "negation_warnings": extract_result.get("negation_warnings") or [],
                    "rule_hash": None,
                    "verified_by": None,
                    "extract_meta": extract_result.get("extract_meta") or {},
                    "audio": {},
                },
            )
            db.insert_audit(
                conn,
                poster_id=poster_id,
                session_id=sid,
                actor_role="trainee",
                event_type="POSTER_UPLOADED",
                prev_state=None,
                new_state="UNVERIFIED",
                detail={
                    "source": (extract_result.get("extract_meta") or {}).get("source"),
                    "reasoned_rules": bool((extract_result.get("extract_meta") or {}).get("reasoned_rules")),
                },
            )
            return {
                "poster": _poster_public(poster),
                "session_id": sid,
                "poster_token": _poster_token(settings, poster),
            }
        finally:
            conn.close()

    @app.get("/api/posters/{poster_id}")
    def get_poster(poster_id: str, token: str | None = None) -> dict[str, Any]:
        conn = db.connect(settings.db_path)
        try:
            poster = _recover_poster(conn, settings, poster_id, token)
            if poster is None:
                raise HTTPException(status_code=404, detail="Poster not found")
            return {"poster": _poster_public(poster), "poster_token": _poster_token(settings, poster)}
        finally:
            conn.close()

    @app.get("/api/posters/{poster_id}/image")
    def get_poster_image(poster_id: str) -> FileResponse:
        for candidate in settings.uploads_dir.glob(f"{poster_id}.*"):
            if candidate.is_file():
                return FileResponse(candidate)
        raise HTTPException(status_code=404, detail="Poster image not found")

    @app.post("/api/posters/{poster_id}/verify")
    async def verify_poster(poster_id: str, request: Request, body: VerifyBody) -> dict[str, Any]:
        enforce_rate_limit(
            app.state.rate_limiter,
            request,
            "verify",
            capacity=settings.rate_limit_per_minute,
            window_seconds=60,
        )
        if not body.confirmed:
            raise HTTPException(status_code=422, detail="Explicit confirmation of verified SOP rules is required")
        if body.verified_by == "coordinator":
            if not body.coordinator_pin or body.coordinator_pin != settings.coordinator_pin:
                raise HTTPException(status_code=403, detail="Coordinator PIN required to verify as coordinator")
        hazards = [h.strip() for h in body.hazards if h.strip()]
        dos = [d.strip() for d in body.critical_dos if d.strip()]
        donts = [d.strip() for d in body.critical_donts if d.strip()]
        if not dos or not donts:
            raise HTTPException(status_code=422, detail="At least one critical DO and one critical DON'T are required")
        conn = db.connect(settings.db_path)
        try:
            poster = _recover_poster(conn, settings, poster_id, body.poster_token)
            if poster is None:
                raise HTTPException(status_code=404, detail="Poster not found")
            rule_hash = compute_rule_hash({"hazards": hazards, "critical_dos": dos, "critical_donts": donts})
            warnings = build_negation_warnings(hazards, dos, donts)
            updated = db.update_poster(
                conn,
                poster_id,
                hazards=hazards,
                critical_dos=dos,
                critical_donts=donts,
                negation_warnings=warnings,
                status="VERIFIED",
                rule_hash=rule_hash,
                verified_by=body.verified_by,
                language_code=body.language_code or poster.get("language_code") or "en-IN",
            )
            db.insert_audit(
                conn,
                poster_id=poster_id,
                session_id=poster.get("session_id"),
                actor_role=body.verified_by,
                event_type="POSTER_VERIFIED",
                rule_hash_checked=rule_hash,
                prev_state=poster.get("status"),
                new_state="VERIFIED",
                detail={"verified_by": body.verified_by, "negation_warnings": len(warnings)},
            )
            audio = await _synthesize_custom_audio(app, updated)
            updated = db.update_poster(conn, poster_id, audio=audio)
            _insert_custom_audio_telemetry(conn, settings, updated, audio)
            return {
                "poster": _poster_public(updated),
                "audio": audio,
                "rule_hash": rule_hash,
                "poster_token": _poster_token(settings, updated),
            }
        finally:
            conn.close()

    @app.post("/api/posters/{poster_id}/rules")
    async def update_poster_rules(poster_id: str, body: RulesBody) -> dict[str, Any]:
        if not body.coordinator_pin or body.coordinator_pin != settings.coordinator_pin:
            raise HTTPException(status_code=403, detail="Coordinator PIN required to edit SOP rules")
        hazards = [h.strip() for h in body.hazards if h.strip()]
        dos = [d.strip() for d in body.critical_dos if d.strip()]
        donts = [d.strip() for d in body.critical_donts if d.strip()]
        if not dos or not donts:
            raise HTTPException(status_code=422, detail="At least one critical DO and one critical DON'T are required")
        conn = db.connect(settings.db_path)
        try:
            poster = _recover_poster(conn, settings, poster_id, body.poster_token)
            if poster is None:
                raise HTTPException(status_code=404, detail="Poster not found")
            new_hash = compute_rule_hash({"hazards": hazards, "critical_dos": dos, "critical_donts": donts})
            warnings = build_negation_warnings(hazards, dos, donts)
            updated = db.update_poster(
                conn,
                poster_id,
                hazards=hazards,
                critical_dos=dos,
                critical_donts=donts,
                negation_warnings=warnings,
                status="VERIFIED",
                rule_hash=new_hash,
                verified_by="coordinator",
            )
            db.insert_audit(
                conn,
                poster_id=poster_id,
                session_id=poster.get("session_id"),
                actor_role="coordinator",
                event_type="COORDINATOR_RULES_UPDATED",
                rule_hash_checked=new_hash,
                prev_state=poster.get("rule_hash"),
                new_state=new_hash,
                detail={"prev_rule_hash": poster.get("rule_hash"), "new_rule_hash": new_hash},
            )
            audio = await _synthesize_custom_audio(app, updated)
            updated = db.update_poster(conn, poster_id, audio=audio)
            _insert_custom_audio_telemetry(conn, settings, updated, audio)
            return {
                "poster": _poster_public(updated),
                "audio": audio,
                "rule_hash": new_hash,
                "poster_token": _poster_token(settings, updated),
            }
        finally:
            conn.close()

    @app.post("/api/drills/{drill_id}/start")
    async def start_drill(drill_id: str, request: Request, body: StartBody | None = None) -> dict[str, Any]:
        body = body or StartBody()
        drill = get_drill(drill_id)
        if drill is None:
            raise HTTPException(status_code=404, detail="Drill not found")
        conn = db.connect(settings.db_path)
        try:
            sid = _resolve_session(conn, request, body.session_id)
            rule_hash = drill.rule_hash
            run = db.create_run(conn, session_id=sid, drill_id=drill.id, rule_hash_at_start=rule_hash)
            db.insert_audit(
                conn,
                run_id=run["id"],
                session_id=sid,
                actor_role="trainee",
                event_type="DRILL_STARTED",
                rule_hash_checked=rule_hash,
                prev_state=None,
                new_state="IN_PROGRESS",
                detail={"drill_id": drill.id},
            )
            return {
                "run_id": run["id"],
                "rule_hash": rule_hash,
                "session_id": sid,
                "drill": _public_drill(drill, settings),
                "run_token": _run_token(settings, run),
                "disclaimer": DISCLAIMER,
            }
        finally:
            conn.close()

    @app.post("/api/posters/{poster_id}/start")
    async def start_poster_drill(poster_id: str, request: Request, body: StartBody | None = None) -> dict[str, Any]:
        body = body or StartBody()
        conn = db.connect(settings.db_path)
        try:
            poster = _recover_poster(conn, settings, poster_id, body.poster_token)
            if poster is None:
                raise HTTPException(status_code=404, detail="Poster not found")
            if poster.get("status") != "VERIFIED" or not poster.get("rule_hash"):
                raise HTTPException(
                    status_code=409,
                    detail="Poster SOP is UNVERIFIED. Confirm safety rules before starting a drill.",
                )
            current_hash = compute_rule_hash(
                {
                    "hazards": poster.get("hazards") or [],
                    "critical_dos": poster.get("critical_dos") or [],
                    "critical_donts": poster.get("critical_donts") or [],
                }
            )
            if current_hash != poster["rule_hash"]:
                raise HTTPException(status_code=409, detail="Poster SOP rule_hash is stale. Re-verify the rules.")
            sid = _resolve_session(conn, request, body.session_id)
            run = db.create_run(
                conn,
                session_id=sid,
                poster_id=poster_id,
                rule_hash_at_start=poster["rule_hash"],
            )
            db.insert_audit(
                conn,
                run_id=run["id"],
                poster_id=poster_id,
                session_id=sid,
                actor_role="trainee",
                event_type="DRILL_STARTED",
                rule_hash_checked=poster["rule_hash"],
                prev_state="VERIFIED",
                new_state="IN_PROGRESS",
                detail={"poster_id": poster_id},
            )
            audio = poster.get("audio") or {}
            if audio.get("rule_hash") != poster["rule_hash"]:
                audio = {}
            return {
                "run_id": run["id"],
                "rule_hash": poster["rule_hash"],
                "session_id": sid,
                "poster": _poster_public({**poster, "audio": audio}),
                "audio": audio,
                "panic_text": audio.get("panic_text") or _custom_panic_text(poster),
                "dispatcher_text": audio.get("dispatcher_text") or _custom_dispatcher_text(poster),
                "run_token": _run_token(settings, run),
                "poster_token": _poster_token(settings, {**poster, "audio": audio}),
                "disclaimer": DISCLAIMER,
            }
        finally:
            conn.close()

    async def _parse_respond_request(request: Request) -> dict[str, Any]:
        content_type = request.headers.get("content-type", "")
        if content_type.startswith("multipart/form-data"):
            form = await request.form()
            audio_file = form.get("audio")
            audio_bytes = None
            filename = "clip.webm"
            if audio_file is not None and hasattr(audio_file, "read"):
                audio_bytes = await audio_file.read()
                filename = getattr(audio_file, "filename", None) or "clip.webm"
            duration_raw = form.get("duration_ms")
            return {
                "rule_hash": str(form.get("rule_hash") or ""),
                "action_text": str(form.get("action_text") or ""),
                "raw_transcript": str(form.get("raw_transcript") or ""),
                "response_time_ms": int(form.get("response_time_ms") or 0),
                "mode": str(form.get("mode") or ""),
                "language_code": str(form.get("language_code") or "hi-IN"),
                "audio_bytes": audio_bytes,
                "filename": filename,
                "duration_ms": int(duration_raw) if duration_raw else None,
                "run_token": str(form.get("run_token") or "") or None,
                "poster_token": str(form.get("poster_token") or "") or None,
            }
        body = await request.json()
        return {
            "rule_hash": str(body.get("rule_hash") or ""),
            "action_text": str(body.get("action_text") or ""),
            "raw_transcript": str(body.get("raw_transcript") or ""),
            "response_time_ms": int(body.get("response_time_ms") or 0),
            "mode": str(body.get("mode") or ""),
            "language_code": str(body.get("language_code") or "hi-IN"),
            "audio_bytes": None,
            "filename": "clip.wav",
            "duration_ms": body.get("duration_ms"),
            "run_token": body.get("run_token"),
            "poster_token": body.get("poster_token"),
        }

    @app.post("/api/drills/{run_id}/respond")
    async def respond(run_id: str, request: Request) -> dict[str, Any]:
        enforce_rate_limit(
            app.state.rate_limiter,
            request,
            "respond",
            capacity=settings.rate_limit_per_minute,
            window_seconds=60,
        )
        payload = await _parse_respond_request(request)
        if payload.get("audio_bytes"):
            enforce_rate_limit(
                app.state.rate_limiter,
                request,
                "dictate",
                capacity=settings.rate_limit_per_minute,
                window_seconds=60,
            )
        conn = db.connect(settings.db_path)
        try:
            run = _recover_run(conn, settings, run_id, payload.get("run_token"))
            if run is None:
                raise HTTPException(status_code=404, detail="Run not found")
            if run.get("submitted_at"):
                raise HTTPException(status_code=409, detail="This drill turn was already submitted")
            poster: dict[str, Any] | None = None
            drill = None
            if run.get("poster_id"):
                poster = _recover_poster(conn, settings, run["poster_id"], payload.get("poster_token"))
                if poster is None:
                    raise HTTPException(status_code=404, detail="Poster not found")
                if poster.get("status") != "VERIFIED" or not poster.get("rule_hash"):
                    raise HTTPException(status_code=409, detail="Poster SOP is UNVERIFIED")
                reasoned = (poster.get("extract_meta") or {}).get("reasoned_rules") or {}
                rules = {
                    "hazards": poster.get("hazards") or [],
                    "critical_dos": poster.get("critical_dos") or [],
                    "critical_donts": poster.get("critical_donts") or [],
                    "hints": reasoned.get("hints") or [],
                }
                current_hash = compute_rule_hash(rules)
                hazard_tags = infer_hazard_tags(
                    *(list(rules["hazards"]) + [poster.get("title") or ""] + list(rules["critical_dos"]) + list(rules["critical_donts"]))
                )
            else:
                drill = get_drill(run.get("drill_id") or "")
                if drill is None:
                    raise HTTPException(status_code=404, detail="Drill not found")
                rules = drill.rules
                current_hash = drill.rule_hash
                hazard_tags = list(drill.hazard_tags)
            if payload["rule_hash"] != run["rule_hash_at_start"] or current_hash != run["rule_hash_at_start"]:
                raise HTTPException(
                    status_code=409,
                    detail="Stale SOP rule_hash (TOCTOU). Restart the drill with the verified rules.",
                )
            raw = payload["raw_transcript"] or payload["action_text"]
            cleaned = payload["action_text"] or payload["raw_transcript"]
            diff = compute_backtrack_diff(raw, cleaned)
            dictate_meta: dict[str, Any] | None = None
            if payload["audio_bytes"] and settings.use_live:
                try:
                    dict_res = await dictate_audio(
                        payload["audio_bytes"],
                        payload["filename"],
                        payload["language_code"],
                        mode="codemix",
                        vocabulary=DICTATE_VOCAB,
                        duration_ms=payload["duration_ms"],
                        client=app.state.shared_client,
                        api_key=settings.sarvam_api_key,
                    )
                    raw = dict_res["transcript"]
                    cleaned = dict_res["text"]
                    diff = dict_res["backtrack_diff"]
                    dictate_meta = {
                        "degraded": dict_res.get("degraded"),
                        "fallback_used": dict_res.get("fallback_used"),
                        "request_id": dict_res.get("request_id"),
                        "fallback_request_id": dict_res.get("fallback_request_id"),
                        "corrections": dict_res.get("corrections"),
                        "language_code": dict_res.get("language_code"),
                        "api_language_code": dict_res.get("api_language_code"),
                        "latency_ms": dict_res.get("latency_ms"),
                    }
                except ClipTooLongError as exc:
                    raise HTTPException(status_code=413, detail=str(exc)) from exc
                except Exception as exc:  # noqa: BLE001
                    if not settings.offline_fallback:
                        raise HTTPException(status_code=502, detail=f"Dictate failed: {settings.sanitize(str(exc))}") from exc
                    dictate_meta = {"error": settings.sanitize(str(exc)), "fallback": "client_transcript"}
            if not cleaned.strip():
                raise HTTPException(status_code=422, detail="No action captured. Hold Push-to-Call or tap a SOP action card.")
            eval_result = await evaluate_action(
                rules=rules,
                action_text=cleaned,
                raw_transcript=raw,
                hazard_tags=hazard_tags,
                prism=app.state.prism if settings.use_live else None,
                settings=settings,
            )
            verdict = eval_result["verdict"]
            feedback = build_feedback(
                verdict=verdict,
                rules=rules,
                final_action_text=eval_result.get("final_action_text") or cleaned,
                block_hits=eval_result.get("block_hits") or [],
                drill_id=drill.id if drill is not None else None,
                is_custom=poster is not None,
            )
            coach_meta: dict[str, Any] = {"source": "deterministic"}
            ai_telemetry: dict[str, Any] | None = None
            needs_coach = bool(settings.use_live) and (
                (verdict in {"SAFE_CORRECT", "PARTIAL"} and not feedback["matched_steps"])
                or (
                    verdict == "CRITICAL_HAZARD"
                    and not feedback["matched_donts"]
                    and not (eval_result.get("block_hits") or [])
                )
            )
            if needs_coach:
                try:
                    ai = await app.state.coach.coach(
                        rules=rules,
                        action_text=eval_result.get("final_action_text") or cleaned,
                        verdict=verdict,
                        block_hits=eval_result.get("block_hits") or [],
                        deterministic_hint=feedback["hint"],
                        language_code=payload["language_code"],
                    )
                    feedback = apply_ai_feedback(feedback, ai, rules, verdict)
                    coach_meta = {
                        "source": "sarvam_105b_coach",
                        "request_id": ai.get("request_id"),
                        "latency_ms": ai.get("latency_ms"),
                        "model": ai.get("model"),
                    }
                    ai_telemetry = {
                        "model_slot": "coach_fallback",
                        "language_code": payload["language_code"],
                        "prompt_text": (eval_result.get("final_action_text") or cleaned)[:500],
                        "request_id": ai.get("request_id"),
                        "ttfa_ms": ai.get("latency_ms"),
                        "extra_json": {
                            "source_kind": "live",
                            "verdict": verdict,
                            "hint": feedback["hint"],
                            "why": ai.get("why"),
                            "matched_steps": feedback["matched_steps"],
                            "missing_steps": feedback["missing_steps"],
                            "usage": ai.get("usage"),
                        },
                    }
                except Exception as exc:  # noqa: BLE001
                    coach_meta = {"source": "deterministic", "error": settings.sanitize(str(exc))}
            feedback = {**feedback, "coach": coach_meta, "source": coach_meta.get("source", "deterministic")}
            debrief_text = feedback["spoken_text"]
            update_fields = {
                "response_time_ms": payload["response_time_ms"],
                "raw_transcript": raw,
                "cleaned_text": cleaned,
                "backtrack_diff": diff,
                "action_chosen": eval_result.get("final_action_text") or cleaned,
                "deterministic_block_hit": 1 if eval_result.get("deterministic_block_hit") else 0,
                "prism_choice": eval_result.get("prism_choice") or eval_result.get("choice"),
                "prism_prob": eval_result.get("prism_prob") if eval_result.get("prism_prob") is not None else eval_result.get("prob"),
                "verdict": verdict,
                "mode_used": "LIVE" if settings.use_live else "OFFLINE_FALLBACK",
                "debrief_text": debrief_text,
            }
            try:
                db.submit_run_atomic(
                    conn,
                    run_id=run_id,
                    expected_rule_hash=payload["rule_hash"],
                    current_rule_hash=current_hash,
                    update_fields=update_fields,
                    audit={
                        "poster_id": run.get("poster_id"),
                        "session_id": run.get("session_id"),
                        "actor_role": "trainee",
                        "event_type": "DRILL_SUBMITTED",
                        "prev_state": "IN_PROGRESS",
                        "new_state": verdict,
                        "detail": {
                            "source": eval_result.get("source"),
                            "deterministic_block_hit": bool(eval_result.get("deterministic_block_hit")),
                            "prism_choice": eval_result.get("prism_choice"),
                            "overridden_prism_choice": eval_result.get("overridden_prism_choice"),
                            "coach": coach_meta,
                        },
                    },
                )
            except db.ConflictError as exc:
                raise HTTPException(status_code=409, detail=str(exc)) from exc
            prism_attempted = bool(settings.use_live) and (
                eval_result.get("prism_latency_ms") is not None or bool(eval_result.get("prism_error"))
            )
            if prism_attempted:
                db.insert_telemetry(
                    conn,
                    model_slot="sarvam_prism",
                    language_code=payload["language_code"],
                    prompt_text=(eval_result.get("final_action_text") or cleaned)[:500],
                    tags_used="",
                    ttfa_ms=eval_result.get("prism_latency_ms"),
                    request_id=eval_result.get("prism_request_id"),
                    extra_json={
                        "source_kind": "live",
                        "choice": eval_result.get("choice"),
                        "raw_choice": eval_result.get("prism_choice"),
                        "prob": eval_result.get("prism_prob"),
                        "probabilities": eval_result.get("probabilities") or {},
                        "thresholded": eval_result.get("thresholded"),
                        "source": eval_result.get("source"),
                        "deterministic_block_hit": bool(eval_result.get("deterministic_block_hit")),
                        "overridden_choice": eval_result.get("overridden_prism_choice"),
                        "error": eval_result.get("prism_error"),
                    },
                )
            if dictate_meta:
                db.insert_telemetry(
                    conn,
                    model_slot="dictate",
                    language_code=payload["language_code"],
                    prompt_text=raw,
                    tags_used="",
                    dictate_degraded=str(dictate_meta.get("degraded")) if dictate_meta.get("degraded") is not None else None,
                    request_id=dictate_meta.get("request_id"),
                    extra_json={**dictate_meta, "source_kind": "live"},
                )
            if ai_telemetry:
                db.insert_telemetry(conn, **ai_telemetry)
            debrief: dict[str, Any] = {
                "text": debrief_text,
                "audio_url": None,
                "translated": False,
                "ttfa_ms": None,
            }
            try:
                if drill is not None:
                    voice_set = drill.voices.get(payload["language_code"]) or drill.voices.get("en-IN")
                    speaker = voice_set.debrief if voice_set else None
                else:
                    speaker = None
                debrief = await app.state.debrief.generate_debrief(
                    english_text=feedback["spoken_text"],
                    language_code=payload["language_code"],
                    speaker=speaker,
                    cache_dir=settings.cache_dir,
                    local_text=feedback["spoken_text"],
                )
                if debrief.get("audio_url") or debrief.get("text"):
                    conn.execute(
                        "UPDATE drill_runs SET debrief_text = ?, debrief_audio_url = ? WHERE id = ?",
                        (debrief.get("text") or debrief_text, debrief.get("audio_url"), run_id),
                    )
            except Exception as exc:  # noqa: BLE001
                debrief["error"] = settings.sanitize(str(exc))
            _insert_debrief_telemetry(
                conn,
                settings,
                language_code=payload["language_code"],
                source_text=feedback["spoken_text"],
                debrief=debrief,
            )
            feedback = {
                **feedback,
                "text": debrief.get("text") or feedback["spoken_text"],
                "audio_url": debrief.get("audio_url"),
                "audio_data_url": debrief.get("audio_data_url"),
                "translated": bool(debrief.get("translated")),
                "ttfa_ms": debrief.get("ttfa_ms"),
                "language_code": payload["language_code"],
            }
            return {
                "run_id": run_id,
                "verdict": verdict,
                "choice": eval_result.get("choice"),
                "prob": eval_result.get("prob"),
                "source": eval_result.get("source"),
                "deterministic_block_hit": bool(eval_result.get("deterministic_block_hit")),
                "block_hits": eval_result.get("block_hits") or [],
                "raw_transcript": raw,
                "cleaned_text": cleaned,
                "final_action_text": eval_result.get("final_action_text") or cleaned,
                "backtrack_diff": diff,
                "debrief": debrief,
                "feedback": feedback,
                "prism": {
                    "choice": eval_result.get("prism_choice"),
                    "prob": eval_result.get("prism_prob"),
                    "latency_ms": eval_result.get("prism_latency_ms"),
                    "request_id": eval_result.get("prism_request_id"),
                    "overridden_choice": eval_result.get("overridden_prism_choice"),
                    "error": eval_result.get("prism_error"),
                },
                "dictate": dictate_meta,
                "rule_hash": current_hash,
                "mode_used": "LIVE" if settings.use_live else "OFFLINE_FALLBACK",
                "disclaimer": DISCLAIMER,
            }
        finally:
            conn.close()

    @app.post("/api/drills/{run_id}/timeout")
    async def timeout_drill(run_id: str, body: TimeoutBody) -> dict[str, Any]:
        conn = db.connect(settings.db_path)
        try:
            run = _recover_run(conn, settings, run_id, body.run_token)
            if run is None:
                raise HTTPException(status_code=404, detail="Run not found")
            if run.get("submitted_at"):
                raise HTTPException(status_code=409, detail="This drill turn was already submitted")
            drill = None
            poster = None
            if run.get("poster_id"):
                poster = _recover_poster(conn, settings, run["poster_id"], body.poster_token)
                if poster is None:
                    raise HTTPException(status_code=404, detail="Poster not found")
                reasoned = (poster.get("extract_meta") or {}).get("reasoned_rules") or {}
                rules = {
                    "hazards": poster.get("hazards") or [],
                    "critical_dos": poster.get("critical_dos") or [],
                    "critical_donts": poster.get("critical_donts") or [],
                    "hints": reasoned.get("hints") or [],
                }
                current_hash = compute_rule_hash(rules)
                feedback = build_feedback(
                    verdict="TIMED_OUT",
                    rules=rules,
                    final_action_text="",
                    block_hits=[],
                    drill_id=None,
                    is_custom=True,
                )
            else:
                drill = get_drill(run.get("drill_id") or "")
                if drill is None:
                    raise HTTPException(status_code=404, detail="Drill not found")
                rules = drill.rules
                current_hash = drill.rule_hash
                feedback = build_feedback(
                    verdict="TIMED_OUT",
                    rules=rules,
                    final_action_text="",
                    block_hits=[],
                    drill_id=drill.id,
                    is_custom=False,
                )
            debrief_text = feedback["spoken_text"]
            try:
                updated = db.mark_timeout_atomic(
                    conn,
                    run_id=run_id,
                    expected_rule_hash=body.rule_hash,
                    current_rule_hash=current_hash,
                    debrief_text=debrief_text,
                )
            except db.ConflictError as exc:
                raise HTTPException(status_code=409, detail=str(exc)) from exc
            language_code = body.language_code or "en-IN"
            debrief: dict[str, Any] = {
                "text": debrief_text,
                "audio_url": None,
                "translated": False,
                "ttfa_ms": None,
            }
            try:
                speaker = None
                if drill is not None:
                    voice_set = drill.voices.get(language_code) or drill.voices.get("en-IN")
                    speaker = voice_set.debrief if voice_set else None
                debrief = await app.state.debrief.generate_debrief(
                    english_text=feedback["spoken_text"],
                    language_code=language_code,
                    speaker=speaker,
                    cache_dir=settings.cache_dir,
                    local_text=feedback["spoken_text"],
                )
            except Exception as exc:  # noqa: BLE001
                debrief["error"] = settings.sanitize(str(exc))
            _insert_debrief_telemetry(
                conn,
                settings,
                language_code=language_code,
                source_text=feedback["spoken_text"],
                debrief=debrief,
            )
            feedback = {
                **feedback,
                "text": debrief.get("text") or feedback["spoken_text"],
                "audio_url": debrief.get("audio_url"),
                "audio_data_url": debrief.get("audio_data_url"),
                "translated": bool(debrief.get("translated")),
                "ttfa_ms": debrief.get("ttfa_ms"),
                "language_code": language_code,
                "source": "deterministic",
                "coach": {"source": "deterministic"},
            }
            return {
                "run_id": run_id,
                "verdict": "TIMED_OUT",
                "debrief": debrief,
                "feedback": feedback,
                "rule_hash": current_hash,
                "run": updated,
            }
        finally:
            conn.close()

    @app.get("/api/telemetry")
    def telemetry() -> dict[str, Any]:
        conn = db.connect(settings.db_path)
        try:
            return feedback.build_telemetry_payload(conn, settings)
        finally:
            conn.close()

    @app.get("/api/beta-feedback.md")
    def beta_feedback_md() -> PlainTextResponse:
        conn = db.connect(settings.db_path)
        try:
            return PlainTextResponse(
                feedback.generate_beta_feedback_md(conn, settings),
                media_type="text/markdown; charset=utf-8",
            )
        finally:
            conn.close()

    @app.get("/api/audit")
    def audit() -> dict[str, Any]:
        conn = db.connect(settings.db_path)
        try:
            return {"rows": db.list_audit(conn, limit=200)}
        finally:
            conn.close()

    @app.get("/api/runs")
    def runs() -> dict[str, Any]:
        conn = db.connect(settings.db_path)
        try:
            return {"rows": db.list_runs(conn, limit=100)}
        finally:
            conn.close()

    @app.get("/api/audio/{path:path}")
    def audio_file(path: str) -> FileResponse:
        if path.startswith("fixtures/"):
            base = settings.fixtures_dir.resolve()
            candidate = (settings.fixtures_dir / path[len("fixtures/") :]).resolve()
        elif path.startswith("cache/"):
            base = settings.cache_dir.resolve()
            candidate = (settings.cache_dir / path[len("cache/") :]).resolve()
        else:
            raise HTTPException(status_code=404, detail="Audio not found")
        try:
            candidate.relative_to(base)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail="Audio not found") from exc
        if not candidate.is_file():
            raise HTTPException(status_code=404, detail="Audio not found")
        return FileResponse(candidate, media_type="audio/wav")

    if settings.is_vercel and settings.frontend_dist.is_dir():
        app.frontend("/", directory=str(settings.frontend_dist), fallback="index.html", check_dir=False)
    elif settings.frontend_dist.is_dir():
        assets_dir = settings.frontend_dist / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/{full_path:path}")
        async def spa(full_path: str):
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="Not found")
            candidate = (settings.frontend_dist / full_path).resolve()
            try:
                candidate.relative_to(settings.frontend_dist.resolve())
            except ValueError:
                candidate = settings.frontend_dist / "index.html"
            if full_path and candidate.is_file():
                return FileResponse(candidate)
            index = settings.frontend_dist / "index.html"
            if index.is_file():
                return FileResponse(index)
            raise HTTPException(status_code=404, detail="Frontend not built")
    else:

        @app.get("/")
        async def root_placeholder() -> JSONResponse:
            return JSONResponse(
                {
                    "name": "AapdaDrill",
                    "status": "frontend not built yet",
                    "api": "/api/health",
                    "model_label": PUBLIC_MODEL_LABEL,
                }
            )

    return app


app = create_app()
