"""Signed stateless state tokens.

Vercel Functions keep ``/tmp`` per instance, so a run or poster created on one
instance may be missing on the next request. These HMAC-signed tokens let the
client carry the non-secret run/poster snapshot and let any instance recover
it without a shared database.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
from typing import Any


def _secret(settings: Any) -> bytes:
    material = settings.sarvam_api_key or "aapdadrill-local-dev"
    return hashlib.sha256(f"aapdadrill-state-v1:{material}".encode()).digest()


def _b64e(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64d(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def sign_state(settings: Any, kind: str, payload: dict[str, Any]) -> str:
    body = _b64e(
        json.dumps({"k": kind, "p": payload}, separators=(",", ":"), ensure_ascii=False).encode()
    )
    sig = _b64e(hmac.new(_secret(settings), body.encode(), hashlib.sha256).digest())
    return f"{body}.{sig}"


def verify_state(settings: Any, kind: str, token: str | None) -> dict[str, Any] | None:
    if not token or "." not in token:
        return None
    body, sig = token.rsplit(".", 1)
    expected = _b64e(hmac.new(_secret(settings), body.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(sig, expected):
        return None
    try:
        data = json.loads(_b64d(body))
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(data, dict) or data.get("k") != kind or not isinstance(data.get("p"), dict):
        return None
    return data["p"]
