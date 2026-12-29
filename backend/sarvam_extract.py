"""Document AI Extract client (sarvam-vision-v1) + captured poster fixtures."""
from __future__ import annotations

import asyncio
import json
import re
import time
from pathlib import Path
from typing import Any

import httpx

from backend.config import VISION_MODEL_ID, get_settings

TERMINAL_STATUSES = {"completed", "partially_completed", "failed", "rejected"}
EXTRACT_PATH = "/doc-ai/v1/job/extract"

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

VISION_INFER_SCHEMA = {
    "type": "object",
    "properties": {
        "poster_title": {
            "type": "string",
            "description": "A short descriptive title for the hazard shown, even if no title is printed.",
        },
        "scene_description": {
            "type": "string",
            "description": "Describe the scene, objects, people, actions, and symbols visible in the image, even if there is no text.",
        },
        "hazards": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Hazards visible in the image, even if not printed as text.",
        },
        "critical_dos": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Safe actions implied by the image, even if not printed as text.",
        },
        "critical_donts": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Forbidden actions implied by the image; start each with Do NOT or Never.",
        },
    },
    "required": ["hazards", "critical_dos", "critical_donts"],
}

NEGATION_RE = re.compile(
    r"\b(?:not|never|no|don'?t|do not|avoid|forbid|prohibit|without)\b"
    r"|(?:नहीं|मत|ना|वर्जित|बिना|न करें)"
    r"|(?:வேண்டாம்|தவிர்|தவிர்க்க|கூடாது)"
    r"|(?:নয়|না|নিষেধ|করবেন না)",
    re.IGNORECASE,
)


class ExtractUnavailableError(RuntimeError):
    pass


def has_negation(text: str) -> bool:
    return bool(NEGATION_RE.search(text or ""))


def build_negation_warnings(
    hazards: list[str], critical_dos: list[str], critical_donts: list[str]
) -> list[dict[str, Any]]:
    warnings: list[dict[str, Any]] = []
    for idx, item in enumerate(critical_dos):
        if has_negation(item):
            warnings.append(
                {
                    "field": "critical_dos",
                    "index": idx,
                    "text": item,
                    "reason": "A DO rule contains negation wording; verify polarity before starting a drill.",
                }
            )
    for idx, item in enumerate(critical_donts):
        if not has_negation(item):
            warnings.append(
                {
                    "field": "critical_donts",
                    "index": idx,
                    "text": item,
                    "reason": "A DON'T rule is missing an explicit NOT/NEVER negation; verify polarity before starting a drill.",
                }
            )
    return warnings


def _as_text_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, list):
        out: list[str] = []
        for item in value:
            if isinstance(item, str) and item.strip():
                out.append(item.strip())
            elif isinstance(item, dict):
                text = item.get("value") or item.get("text") or item.get("name")
                if isinstance(text, str) and text.strip():
                    out.append(text.strip())
        return out
    if isinstance(value, dict):
        text = value.get("value") or value.get("text")
        if isinstance(text, str) and text.strip():
            return [text.strip()]
    return []


def normalize_extract_result(result: Any) -> dict[str, Any]:
    if not isinstance(result, dict):
        return {"title": "Uploaded Safety Poster", "hazards": [], "critical_dos": [], "critical_donts": []}
    title = result.get("poster_title") or result.get("title") or "Uploaded Safety Poster"
    if isinstance(title, dict):
        title = title.get("value") or title.get("text") or "Uploaded Safety Poster"
    return {
        "title": str(title).strip() or "Uploaded Safety Poster",
        "hazards": _as_text_list(result.get("hazards")),
        "critical_dos": _as_text_list(result.get("critical_dos")),
        "critical_donts": _as_text_list(result.get("critical_donts")),
    }


def _normalize_bbox(bbox: Any) -> list[float] | None:
    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        return None
    try:
        vals = [float(v) for v in bbox]
    except (TypeError, ValueError):
        return None
    x0, y0, x1, y1 = vals
    if x1 < x0 or y1 < y0:
        return None
    # Corner format [x0, y0, x1, y1] is the canonical fixture format.
    if x1 <= 1.05 and y1 <= 1.05:
        return [round(max(0.0, x0), 4), round(max(0.0, y0), 4), round(min(1.0, x1), 4), round(min(1.0, y1), 4)]
    return None


def parse_extract_regions(annotations: Any, result: Any) -> list[dict[str, Any]]:
    regions: list[dict[str, Any]] = []
    result_map = result if isinstance(result, dict) else {}

    def walk(node: Any, path: str) -> None:
        if isinstance(node, dict):
            sources = node.get("sources")
            if isinstance(sources, list) and sources:
                for src in sources:
                    if not isinstance(src, dict):
                        continue
                    bbox = _normalize_bbox(src.get("bbox_norm") or src.get("bbox"))
                    if bbox is None:
                        continue
                    field = path.split(".")[0].split("[")[0] if path else "field"
                    text = node.get("value") or node.get("text") or ""
                    index_match = re.search(r"\[(\d+)\]", path)
                    if not text and index_match:
                        idx = int(index_match.group(1))
                        items = result_map.get(field)
                        if isinstance(items, list) and 0 <= idx < len(items) and isinstance(items[idx], str):
                            text = items[idx]
                    regions.append(
                        {
                            "field": field,
                            "path": path,
                            "bbox_norm": bbox,
                            "confidence": node.get("confidence"),
                            "text": text,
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


def load_poster_fixtures(fixtures_dir: Path) -> list[dict[str, Any]]:
    fixtures_dir = Path(fixtures_dir)
    for candidate in (fixtures_dir / "posters.json", fixtures_dir / "posters" / "poster_layout.json"):
        if candidate.is_file():
            try:
                data = json.loads(candidate.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    return data
            except (OSError, ValueError):
                continue
    return []


def pick_fixture_poster(
    fixtures_dir: Path,
    filename: str | None = None,
    index: int = 0,
) -> dict[str, Any]:
    fixtures = load_poster_fixtures(fixtures_dir)
    if not fixtures:
        return {
            "slug": "grease_fire_poster",
            "title": "Hostel Kitchen Grease Fire",
            "image": "posters/grease_fire_poster.png",
            "hazards": ["Burning oil in pan", "Heavy kitchen smoke"],
            "critical_dos": ["Turn off the stove and gas knob immediately", "Cover the pan with a metal lid or metal tray"],
            "critical_donts": ["Do NOT pour water on a grease or oil fire"],
            "bbox_regions": [],
            "extract_meta": {"source": "builtin_fallback"},
        }
    chosen = None
    if filename:
        lower = filename.lower()
        for item in fixtures:
            slug = str(item.get("slug") or item.get("id") or "").lower()
            if slug and (slug in lower or lower.split(".")[0] in slug):
                chosen = item
                break
        if chosen is None:
            for keyword, slug_hint in (
                ("grease", "grease"),
                ("oil", "grease"),
                ("kitchen", "grease"),
                ("chok", "choking"),
                ("first", "choking"),
                ("electric", "electrical"),
                ("wire", "electrical"),
                ("panel", "electrical"),
            ):
                if keyword in lower:
                    for item in fixtures:
                        if slug_hint in str(item.get("slug") or item.get("id") or "").lower():
                            chosen = item
                            break
                if chosen is not None:
                    break
    if chosen is None:
        chosen = fixtures[index % len(fixtures)]
    return chosen


class SarvamExtract:
    def __init__(self, settings=None, client: httpx.AsyncClient | None = None):
        self.settings = settings or get_settings()
        self._own_client = client is None
        self.client = client or httpx.AsyncClient(
            base_url=self.settings.sarvam_base_url,
            headers={"api-subscription-key": self.settings.sarvam_api_key},
            timeout=httpx.Timeout(120.0, connect=20.0),
        )

    async def aclose(self) -> None:
        if self._own_client:
            await self.client.aclose()

    async def _run_job(
        self,
        data: dict[str, Any],
        files: list[tuple[str, tuple[str, bytes, str]]],
    ) -> tuple[str, str, float, int, dict[str, Any], str | None]:
        start = time.perf_counter()
        try:
            resp = await self.client.post(EXTRACT_PATH, data=data, files=files)
        except Exception as exc:  # noqa: BLE001
            raise ExtractUnavailableError(self.settings.sanitize(str(exc))) from exc
        if resp.status_code not in (200, 201, 202):
            raise ExtractUnavailableError(
                f"Extract HTTP {resp.status_code}: {self.settings.sanitize(resp.text[:300])}"
            )
        job = resp.json()
        job_id = job.get("job_id")
        if not job_id:
            raise ExtractUnavailableError("Extract response missing job_id")
        request_id = job.get("request_id") or getattr(resp, "headers", {}).get("x-request-id")
        status = job.get("status") or "pending"
        poll_interval = max(5.0, self.settings.extract_poll_interval_s)
        polls = 0
        for _ in range(24):
            if status in TERMINAL_STATUSES:
                break
            await asyncio.sleep(poll_interval)
            polls += 1
            try:
                st_resp = await self.client.get(f"/doc-ai/v1/job/{job_id}/status")
            except Exception:  # noqa: BLE001
                continue
            if st_resp.status_code != 200:
                continue
            status = st_resp.json().get("status") or status
        elapsed_s = round(time.perf_counter() - start, 1)
        if status not in {"completed", "partially_completed"}:
            raise ExtractUnavailableError(f"Extract job ended with status {status}")
        res_resp = await self.client.get(f"/doc-ai/v1/job/{job_id}/results")
        if res_resp.status_code != 200:
            raise ExtractUnavailableError(f"Extract results HTTP {res_resp.status_code}")
        return job_id, status, elapsed_s, polls, res_resp.json(), request_id

    def _file_parts(self, image_bytes: bytes, filename: str) -> list[tuple[str, tuple[str, bytes, str]]]:
        mime = "application/pdf" if filename.lower().endswith(".pdf") else "image/png"
        if filename.lower().endswith((".jpg", ".jpeg")):
            mime = "image/jpeg"
        return [("file", (filename, image_bytes, mime))]

    async def extract(
        self,
        image_bytes: bytes,
        filename: str = "poster.png",
        language: str = "en-IN",
    ) -> dict[str, Any]:
        if not self.settings.use_live:
            raise ExtractUnavailableError("Live Sarvam credentials are not configured")
        data = {
            "schema": json.dumps(EXTRACT_SCHEMA, ensure_ascii=False),
            "language": language,
            "model": VISION_MODEL_ID,
            "mode": "basic",
            "output_format": "json",
        }
        job_id, status, elapsed_s, polls, body, request_id = await self._run_job(
            data, self._file_parts(image_bytes, filename)
        )
        normalized = normalize_extract_result(body.get("result"))
        regions = parse_extract_regions(body.get("annotations"), body.get("result"))
        warnings = build_negation_warnings(
            normalized["hazards"], normalized["critical_dos"], normalized["critical_donts"]
        )
        return {
            "ok": True,
            "job_id": job_id,
            "request_id": request_id or job_id,
            "status": status,
            "elapsed_s": elapsed_s,
            "polls": polls,
            "title": normalized["title"],
            "hazards": normalized["hazards"],
            "critical_dos": normalized["critical_dos"],
            "critical_donts": normalized["critical_donts"],
            "bbox_regions": regions,
            "negation_warnings": warnings,
            "raw_result": body.get("result"),
            "raw_annotations": body.get("annotations"),
            "extract_meta": {
                "source": "document_ai_extract",
                "model": VISION_MODEL_ID,
                "job_id": job_id,
                "request_id": request_id or job_id,
                "status": status,
                "elapsed_s": elapsed_s,
            },
        }

    async def infer_from_image(
        self,
        image_bytes: bytes,
        filename: str = "poster.png",
        language: str = "en-IN",
    ) -> dict[str, Any]:
        """Second vision pass for posters with no readable text: infer rules from the image."""
        if not self.settings.use_live:
            raise ExtractUnavailableError("Live Sarvam credentials are not configured")
        data = {
            "schema": json.dumps(VISION_INFER_SCHEMA, ensure_ascii=False),
            "language": language,
            "model": VISION_MODEL_ID,
            "mode": "basic",
            "output_format": "json",
        }
        job_id, status, elapsed_s, polls, body, request_id = await self._run_job(
            data, self._file_parts(image_bytes, filename)
        )
        result = body.get("result") if isinstance(body.get("result"), dict) else {}
        hazards = _as_text_list(result.get("hazards"))
        dos = _as_text_list(result.get("critical_dos"))
        donts = _as_text_list(result.get("critical_donts"))
        title = result.get("poster_title") or result.get("title") or ""
        if isinstance(title, dict):
            title = title.get("value") or title.get("text") or ""
        title = str(title or "").strip()
        if not title:
            title = hazards[0].strip().capitalize() if hazards else "Uploaded Safety Poster"
        scene = result.get("scene_description") or ""
        if isinstance(scene, dict):
            scene = scene.get("value") or scene.get("text") or ""
        regions = parse_extract_regions(body.get("annotations"), result)
        warnings = build_negation_warnings(hazards, dos, donts)
        return {
            "ok": True,
            "job_id": job_id,
            "request_id": request_id or job_id,
            "status": status,
            "elapsed_s": elapsed_s,
            "polls": polls,
            "title": title,
            "scene_description": str(scene or "").strip(),
            "hazards": hazards,
            "critical_dos": dos,
            "critical_donts": donts,
            "bbox_regions": regions,
            "negation_warnings": warnings,
            "raw_result": result,
            "raw_annotations": body.get("annotations"),
            "extract_meta": {
                "source": "document_ai_vision_infer",
                "model": VISION_MODEL_ID,
                "job_id": job_id,
                "request_id": request_id or job_id,
                "status": status,
                "elapsed_s": elapsed_s,
            },
        }
