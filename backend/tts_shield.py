"""Deterministic, sub-millisecond preflight shield for TTS text.

Sarvam's latest TTS model supports eight closing emotion tags
(``<happy>``, ``<sad>``, ``<angry>``, ``<fear>``, ``<confused>``, ``<lust>``,
``<whisper>``, ``<shout>`` with matching ``</tag>``) and four non-closing sound
tags (``[LAUGH]``, ``[CRY]``, ``[SIGH]``, ``[COUGH]``). Bulbul v4 Flash
supports zero emotion/sound tags.

``shield_tts_text`` sanitizes raw TTS text before synthesis:

- strips SSML/HTML markup, unknown ``<...>`` tags, and unknown ``[BRACKET]``
  tags while preserving the supported expressive tags;
- normalizes supported tag casing and whitespace (including NBSP, zero-width,
  control characters, and newlines);
- balances closing emotion tags, flattens nested/stacked tags, and collapses
  duplicate sound tags;
- enforces a hard character budget (default 420, the repo ceiling) by
  truncating on a sentence/word boundary and closing any open emotion tag;
- flags risky inputs (``unknown_tag``, ``ssml_stripped``, ``stacked_tags``,
  ``unbalanced_tag``, ``tags_only``, ``over_length``, ``clipping_risk``).

No LLM, no network, and no heavy imports are used in the hot path; typical
latency is well under 1 ms.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass
from typing import Any

EMOTION_TAGS: tuple[str, ...] = (
    "happy",
    "sad",
    "angry",
    "fear",
    "confused",
    "lust",
    "whisper",
    "shout",
)
SOUND_TAGS: tuple[str, ...] = ("LAUGH", "CRY", "SIGH", "COUGH")
SUPPORTED_TAGS: tuple[str, ...] = (
    tuple(f"<{name}>" for name in EMOTION_TAGS)
    + tuple(f"</{name}>" for name in EMOTION_TAGS)
    + tuple(f"[{name}]" for name in SOUND_TAGS)
)
DEFAULT_MAX_CHARS = 420
FLASH_MODEL_SLOT = "bulbul_v4_flash"

WARNING_ORDER: tuple[str, ...] = (
    "empty",
    "tags_only",
    "unknown_tag",
    "ssml_stripped",
    "stacked_tags",
    "unbalanced_tag",
    "case_normalized",
    "whitespace_normalized",
    "over_length",
    "tags_stripped_for_flash",
    "clipping_risk",
)

_SSML_NAMES = frozenset(
    {
        "speak",
        "break",
        "prosody",
        "emphasis",
        "phoneme",
        "say-as",
        "sub",
        "voice",
        "p",
        "s",
        "lang",
        "audio",
        "mark",
        "lexicon",
        "metadata",
        "mstts",
        "bookmark",
        "div",
        "span",
        "br",
        "script",
        "style",
        "html",
        "body",
        "head",
        "xml",
        "w",
        "token",
        "desc",
        "par",
        "seq",
        "em",
        "strong",
        "b",
        "i",
        "u",
    }
)

_TOKEN_RE = re.compile(
    r"(?P<comment><!--.*?-->|<!\[CDATA\[.*?\]\]>|<\?.*?\?>)"
    r"|(?P<script><\s*(?P<script_name>script|style)\b[^>]*>.*?<\s*/\s*(?P=script_name)\s*>)"
    r"|(?P<angle><[^<>]*>)"
    r"|(?P<bracket>\[[A-Za-z][A-Za-z0-9 _-]{0,24}\])",
    re.DOTALL | re.IGNORECASE,
)
_ANGLE_TAG_RE = re.compile(r"^<\s*(?P<close>/?)\s*(?P<name>[A-Za-z][A-Za-z0-9-]*)(?P<rest>[^<>]*)>$")
_ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060\ufeff]")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WS_RE = re.compile(r"\s+")
_WS_ISSUE_RE = re.compile(r"[\t\n\r\u00a0\u200b-\u200f\u202f\u3000]|\s{2,}")
_TAG_RE = re.compile(r"<[^>]+>|\[[A-Z]+\]")
_SPEAKABLE_RE = re.compile(r"[\W_]+", re.UNICODE)
_SENTENCE_END = ".!?।"


@dataclass(frozen=True)
class ShieldResult:
    """Result of a TTS preflight shield pass."""

    text: str
    ok: bool
    changed: bool
    warnings: tuple[str, ...]
    removed_tags: tuple[str, ...]
    kept_tags: tuple[str, ...]
    clipping_risk: str
    clipping_reasons: tuple[str, ...]
    original_chars: int
    final_chars: int
    elapsed_us: float
    model_slot: str
    max_chars: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "ok": self.ok,
            "changed": self.changed,
            "warnings": list(self.warnings),
            "removed_tags": list(self.removed_tags),
            "kept_tags": list(self.kept_tags),
            "clipping_risk": self.clipping_risk,
            "clipping_reasons": list(self.clipping_reasons),
            "original_chars": self.original_chars,
            "final_chars": self.final_chars,
            "elapsed_us": round(self.elapsed_us, 2),
            "model_slot": self.model_slot,
            "max_chars": self.max_chars,
        }


def is_supported_tag(tag: str) -> bool:
    """Return True when ``tag`` is one of the supported expressive tags."""
    return tag in SUPPORTED_TAGS


def _clean_text_segment(segment: str) -> str:
    segment = _ZERO_WIDTH_RE.sub("", segment)
    segment = _CONTROL_RE.sub("", segment)
    return _WS_RE.sub(" ", segment)


def _parse_angle_tag(raw_tag: str) -> tuple[str, str]:
    match = _ANGLE_TAG_RE.match(raw_tag)
    if not match:
        return "unknown", raw_tag
    name = match.group("name").lower()
    close = match.group("close") == "/"
    rest = match.group("rest").strip()
    if name in EMOTION_TAGS and rest == "":
        return ("close" if close else "open"), name
    if name in _SSML_NAMES:
        return "ssml", raw_tag
    return "unknown", raw_tag


def _tokenize(raw: str) -> tuple[list[tuple[str, str]], bool]:
    tokens: list[tuple[str, str]] = []
    case_normalized = False
    pos = 0
    for match in _TOKEN_RE.finditer(raw):
        if match.start() > pos:
            tokens.append(("text", _clean_text_segment(raw[pos : match.start()])))
        if match.group("comment") is not None or match.group("script") is not None:
            tokens.append(("ssml", match.group(0)))
        elif match.group("angle") is not None:
            angle = match.group("angle")
            kind, value = _parse_angle_tag(angle)
            if kind == "open":
                canonical = f"<{value}>"
                if angle != canonical:
                    case_normalized = True
            elif kind == "close":
                canonical = f"</{value}>"
                if angle != canonical:
                    case_normalized = True
            tokens.append((kind, value))
        else:
            bracket = match.group("bracket")
            inner = bracket[1:-1]
            upper = inner.upper()
            if upper in SOUND_TAGS:
                canonical = f"[{upper}]"
                if bracket != canonical:
                    case_normalized = True
                tokens.append(("sound", upper))
            elif inner.isupper() or inner.islower():
                tokens.append(("unknown", bracket))
            else:
                tokens.append(("text", _clean_text_segment(bracket)))
        pos = match.end()
    if pos < len(raw):
        tokens.append(("text", _clean_text_segment(raw[pos:])))
    return tokens, case_normalized


def _clipping_risk(text: str) -> tuple[str, tuple[str, ...]]:
    tags = _TAG_RE.findall(text)
    speakable = _TAG_RE.sub(" ", text)
    shout_count = sum(1 for tag in tags if tag == "<shout>")
    has_cough = "[COUGH]" in tags
    exclaims = speakable.count("!")
    words = re.findall(r"[A-Za-z]+", speakable)
    caps = sum(1 for word in words if len(word) >= 3 and word.isupper())
    caps_ratio = caps / len(words) if words else 0.0
    score = 0
    reasons: list[str] = []
    if shout_count:
        score += 2
        reasons.append("shout_tag")
    if exclaims >= 2:
        score += 1
        reasons.append("multiple_exclamations")
    if exclaims >= 4:
        score += 1
        reasons.append("high_exclamation_density")
    if len(words) >= 3 and caps_ratio >= 0.5:
        score += 1
        reasons.append("all_caps_text")
    if shout_count and has_cough:
        score += 1
        reasons.append("cough_with_shout")
    if len(text) > 200:
        score += 1
        reasons.append("long_prompt")
    level = "high" if score >= 4 else "medium" if score >= 2 else "low"
    return level, tuple(reasons)


def _cut_text(segment: str, available: int) -> str:
    if available <= 0:
        return ""
    candidate = segment[:available]
    boundary = max(candidate.rfind(mark) for mark in _SENTENCE_END)
    if boundary >= int(available * 0.5):
        return candidate[: boundary + 1].rstrip()
    space = candidate.rfind(" ")
    if space >= int(available * 0.5):
        return candidate[:space].rstrip()
    return candidate.rstrip()


def _truncate_balanced(text: str, max_chars: int) -> str:
    tokens, _ = _tokenize(text)
    parts: list[str] = []
    length = 0
    open_name: str | None = None
    for kind, value in tokens:
        if kind == "open":
            tag = f"<{value}>"
            reserve = len(f"</{value}>") if open_name is None else 0
            if length + len(tag) + reserve > max_chars:
                break
            parts.append(tag)
            length += len(tag)
            if open_name is None:
                open_name = value
        elif kind == "close":
            tag = f"</{value}>"
            if length + len(tag) > max_chars:
                break
            parts.append(tag)
            length += len(tag)
            if open_name == value:
                open_name = None
        elif kind == "sound":
            tag = f"[{value}]"
            if length + len(tag) > max_chars:
                break
            parts.append(tag)
            length += len(tag)
        elif kind == "text":
            reserve = len(f"</{open_name}>") if open_name else 0
            available = max_chars - length - reserve
            if available <= 0:
                break
            if len(value) <= available:
                parts.append(value)
                length += len(value)
            else:
                cut = _cut_text(value, available)
                if cut:
                    parts.append(cut)
                    length += len(cut)
                break
    if open_name:
        closing = f"</{open_name}>"
        if length + len(closing) <= max_chars:
            parts.append(closing)
    truncated = "".join(parts)
    truncated = re.sub(r" {2,}", " ", truncated)
    truncated = re.sub(r" +</", "</", truncated)
    return truncated.strip()


def shield_tts_text(
    text: str | None,
    *,
    max_chars: int = DEFAULT_MAX_CHARS,
    model_slot: str = "latest_tts",
    allow_tags: bool | None = None,
) -> ShieldResult:
    """Sanitize raw TTS text and flag risky inputs.

    Args:
        text: Raw prompt text that would be sent to the TTS API.
        max_chars: Hard character ceiling including tags (default 420).
        model_slot: ``"latest_tts"`` (expressive tags allowed) or
            ``"bulbul_v4_flash"`` (tags stripped; Flash supports none).
        allow_tags: Optional explicit override for expressive-tag support.

    Returns:
        A :class:`ShieldResult` with sanitized ``text``, ``ok`` flag,
        warning codes, removed/kept tags, clipping-risk assessment, and
        measured latency.
    """
    started = time.perf_counter()
    if max_chars < 1:
        raise ValueError("max_chars must be >= 1")
    raw = "" if text is None else str(text)
    if allow_tags is None:
        allow_tags = model_slot != FLASH_MODEL_SLOT

    warnings: set[str] = set()
    removed_tags: list[str] = []
    kept_tags: list[str] = []
    parts: list[str] = []
    last_kind = "start"
    last_text_ends_space = False
    emotion_stack: list[str] = []
    pending_sounds: list[str] = []

    def emit_text(segment: str) -> None:
        nonlocal last_kind, last_text_ends_space
        if not segment:
            return
        if last_kind == "start":
            segment = segment.lstrip(" ")
        elif last_kind == "open":
            segment = segment.lstrip(" ")
        if not segment:
            return
        if last_kind in ("close", "sound") and not segment.startswith(" "):
            parts.append(" ")
        parts.append(segment)
        last_kind = "text"
        last_text_ends_space = segment.endswith(" ")

    def emit_tag(tag: str, kind: str) -> None:
        nonlocal last_kind, last_text_ends_space
        if kind == "close":
            if last_kind == "text" and last_text_ends_space and parts:
                parts[-1] = parts[-1].rstrip(" ")
                if not parts[-1]:
                    parts.pop()
            parts.append(tag)
            last_kind = "close"
            last_text_ends_space = False
            return
        if last_kind in ("text", "close", "sound"):
            if not (last_kind == "text" and last_text_ends_space):
                parts.append(" ")
        parts.append(tag)
        last_kind = kind
        last_text_ends_space = False

    def ends_with_sound(tag: str) -> bool:
        for part in reversed(parts):
            if part.strip() == "":
                continue
            return part == tag
        return False

    tokens, case_normalized = _tokenize(raw)
    if case_normalized:
        warnings.add("case_normalized")
    for kind, value in tokens:
        if kind == "text":
            emit_text(value)
        elif kind in ("unknown", "ssml"):
            removed_tags.append(value)
            warnings.add("unknown_tag")
            if kind == "ssml":
                warnings.add("ssml_stripped")
        elif kind == "sound":
            tag = f"[{value}]"
            if not allow_tags:
                removed_tags.append(tag)
                warnings.add("tags_stripped_for_flash")
                continue
            if emotion_stack:
                warnings.add("stacked_tags")
                if not pending_sounds or pending_sounds[-1] != value:
                    pending_sounds.append(value)
                continue
            if last_kind == "sound":
                warnings.add("stacked_tags")
                if parts and parts[-1] == tag:
                    continue
            if last_kind == "text" and last_text_ends_space and ends_with_sound(tag):
                warnings.add("stacked_tags")
                continue
            emit_tag(tag, "sound")
            kept_tags.append(tag)
        elif kind == "open":
            tag = f"<{value}>"
            if not allow_tags:
                removed_tags.append(tag)
                warnings.add("tags_stripped_for_flash")
                continue
            if emotion_stack:
                warnings.add("stacked_tags")
                emotion_stack.append(value)
                continue
            emotion_stack.append(value)
            emit_tag(tag, "open")
            kept_tags.append(tag)
        elif kind == "close":
            tag = f"</{value}>"
            if not allow_tags:
                removed_tags.append(tag)
                warnings.add("tags_stripped_for_flash")
                continue
            if not emotion_stack:
                removed_tags.append(tag)
                warnings.add("unbalanced_tag")
                continue
            open_name = emotion_stack.pop()
            if open_name != value:
                warnings.add("unbalanced_tag")
            if emotion_stack:
                continue
            emit_tag(f"</{open_name}>", "close")
            kept_tags.append(f"</{open_name}>")
            for sound in pending_sounds:
                sound_tag = f"[{sound}]"
                if last_kind == "sound" and parts and parts[-1] == sound_tag:
                    continue
                emit_tag(sound_tag, "sound")
                kept_tags.append(sound_tag)
            pending_sounds.clear()

    if emotion_stack:
        warnings.add("unbalanced_tag")
        outer = emotion_stack[0]
        emit_tag(f"</{outer}>", "close")
        kept_tags.append(f"</{outer}>")
        emotion_stack.clear()
    for sound in pending_sounds:
        sound_tag = f"[{sound}]"
        if last_kind == "sound" and parts and parts[-1] == sound_tag:
            continue
        emit_tag(sound_tag, "sound")
        kept_tags.append(sound_tag)
    pending_sounds.clear()

    sanitized = "".join(parts)
    sanitized = re.sub(r" {2,}", " ", sanitized)
    sanitized = re.sub(r" +</", "</", sanitized)
    sanitized = re.sub(r"(<[a-z]+>) +", r"\1", sanitized)
    sanitized = sanitized.strip()

    if _WS_ISSUE_RE.search(raw) or raw != raw.strip():
        if sanitized != raw:
            warnings.add("whitespace_normalized")

    over_length = len(sanitized) > max_chars
    if over_length:
        sanitized = _truncate_balanced(sanitized, max_chars)
        warnings.add("over_length")

    speakable = _TAG_RE.sub("", sanitized)
    speakable_chars = len(_SPEAKABLE_RE.sub("", speakable))
    ok = speakable_chars > 0
    if not ok:
        if _TAG_RE.search(raw) or _TAG_RE.search(sanitized):
            warnings.add("tags_only")
        else:
            warnings.add("empty")
        sanitized = ""

    clipping_risk, clipping_reasons = _clipping_risk(sanitized)
    if clipping_risk != "low":
        warnings.add("clipping_risk")

    ordered_warnings = tuple(w for w in WARNING_ORDER if w in warnings)
    elapsed_us = (time.perf_counter() - started) * 1_000_000.0
    return ShieldResult(
        text=sanitized,
        ok=ok,
        changed=sanitized != raw,
        warnings=ordered_warnings,
        removed_tags=tuple(removed_tags),
        kept_tags=tuple(kept_tags),
        clipping_risk=clipping_risk,
        clipping_reasons=clipping_reasons,
        original_chars=len(raw),
        final_chars=len(sanitized),
        elapsed_us=elapsed_us,
        model_slot=model_slot,
        max_chars=max_chars,
    )
