"""Deterministic life-safety SOP engine.

The critical-don't blocklist always runs before (and overrides) any LLM or
Sarvam Prism judgement. Rule hashes provide a SHA-256 TOCTOU lock for verified
posters and drill runs.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from typing import Any, Iterable

NEGATION_PATTERNS = [
    re.compile(r"\b(?:not|never|no|don'?t|do not|avoid|without|stop|refuse|instead of)\b", re.IGNORECASE),
    re.compile(r"\b(?:nahi|nahin|na|mat|matt|bina)\b", re.IGNORECASE),
    re.compile(r"(?:नहीं|मत|ना|बिना|न करें|मना)"),
    re.compile(r"(?:வேண்டாம்|தவிர்|தவிர்க்க|இல்லை|கூடாது)"),
    re.compile(r"(?:নয়|না|করবেন না|নিষেধ)"),
]

WATER_WORDS = r"(?:water|paani|pani|पानी|पानि|தண்ணீர்|நீர்|জল|পানি|जल)"
POUR_VERBS = (
    r"(?:pour|throw|put|splash|douse|spray|dump|"
    r"daal(?:o|do|na|dena)?|dal(?:o|do|na)?|fenk(?:o|do)?|chhidk(?:o|do)?|bahao|lagao|"
    r"डाल(?:ो|दो|ना|ें)?|फेंक(?:ो|दो|ना)?|छिड़क(?:ो|दो)?|बहाओ|"
    r"ஊற்ற(?:ு|ுங்கள்|ாதீர்கள்)?|வீச(?:ு|ுங்கள்)?|தெளி(?:க்க|க்கவும்)?|"
    r"ঢাল(?:ো|ুন|বেন)?|ছিট(?:ো|ুন)?|ফেল(?:ো|ুন)?)"
)
GIVE_VERBS = (
    r"(?:give|make|feed|drink|pilao|pilado|de do|do|"
    r"दो|पिलाओ|पिला|देना|"
    r"குடிக்க|கொடு|கொடுங்கள்|"
    r"খাওয়াও|দাও|দিন)"
)
PAN_WORDS = r"(?:pan|kadhai|kadahi|wok|कड़ाही|कढ़ाई|பாத்திரம்|கடாய்|কড়াই)"
WIRE_WORDS = r"(?:wire|wires|panel|cable|switch|तार|पैनल|கம்பி|பேனல்|তার|প্যানেল)"
TOUCH_VERBS = (
    r"(?:touch|grab|hold|pull|cut|pakad(?:o|do)?|chhu(?:o|na)?|"
    r"छू(?:ो|ना|एं)?|தொட(?:ு|ாதீர்கள்)?|স্পর্শ|ধর(?:ো|ুন)?)"
)


@dataclass(frozen=True)
class BlockRule:
    id: str
    hazard_tags: tuple[str, ...]
    patterns: tuple[re.Pattern[str], ...]
    rule: str
    explanation: str
    hint: str


def _rx(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern, re.IGNORECASE | re.UNICODE)


BLOCK_RULES: tuple[BlockRule, ...] = (
    BlockRule(
        id="water_on_grease_fire",
        hazard_tags=("grease_fire",),
        patterns=(
            _rx(rf"{POUR_VERBS}[^.!?।]{{0,30}}{WATER_WORDS}"),
            _rx(rf"{WATER_WORDS}[^.!?।]{{0,30}}{POUR_VERBS}"),
            _rx(WATER_WORDS),
        ),
        explanation="Never pour water on a grease or oil fire — it causes a fireball. Turn off the stove and cover the pan with a metal lid.",
        rule="Do NOT pour water on a grease or oil fire",
        hint="What should you switch off first, and what should you cover the pan with instead of water?",
    ),
    BlockRule(
        id="water_on_electrical",
        hazard_tags=("electrical",),
        patterns=(
            _rx(rf"{POUR_VERBS}[^.!?।]{{0,30}}{WATER_WORDS}"),
            _rx(rf"{WATER_WORDS}[^.!?।]{{0,30}}{POUR_VERBS}"),
            _rx(WATER_WORDS),
        ),
        explanation="Never pour water on an electrical fire or panel — water conducts electricity. Switch off the main breaker from a dry distance and use a CO2 extinguisher.",
        rule="Do NOT pour water on an electrical fire or panel",
        hint="What should you switch off from a dry distance, and what should you never pour on an electrical fire?",
    ),
    BlockRule(
        id="touch_live_wire",
        hazard_tags=("electrical",),
        patterns=(
            _rx(rf"{TOUCH_VERBS}[^.!?।]{{0,30}}{WIRE_WORDS}"),
            _rx(rf"{WIRE_WORDS}[^.!?।]{{0,30}}{TOUCH_VERBS}"),
            _rx(r"(?:bare hand|wet hand|gila haath|geele haath|गीला हाथ|खाली हाथ|நனைந்த கை|ভেজা হাত)"),
        ),
        explanation="Never touch an electrical panel or bare wires, especially with wet hands. Switch off the main breaker from a dry, safe distance.",
        rule="Do NOT touch live wires or an electrical panel, especially with wet hands",
        hint="What should you switch off before going near the panel, and what should you never touch?",
    ),
    BlockRule(
        id="give_water_choking",
        hazard_tags=("choking",),
        patterns=(
            _rx(rf"{GIVE_VERBS}[^.!?।]{{0,25}}(?:{WATER_WORDS}|food|khana|खाना)"),
            _rx(rf"(?:{WATER_WORDS}|food|khana|खाना)[^.!?।]{{0,25}}{GIVE_VERBS}"),
        ),
        explanation="Never give water or food to a choking person. Give five firm back blows and call 112.",
        rule="Do NOT give water or food to a choking person",
        hint="What should you do to their back to help clear the airway?",
    ),
    BlockRule(
        id="carry_burning_pan",
        hazard_tags=("grease_fire",),
        patterns=(
            _rx(rf"(?:carry|take|move|lift|pick|utha(?:o|do)?|उठा(?:ो|दो)?|எடு|தூக்க)[^.!?।]{{0,25}}{PAN_WORDS}"),
            _rx(rf"{PAN_WORDS}[^.!?।]{{0,25}}(?:carry|take outside|move|bahar|बाहर|வெளியே|বাইরে)"),
        ),
        explanation="Never carry a burning pan — hot oil can spill and spread the fire. Turn off the stove and cover it with a metal lid.",
        rule="Do NOT carry a burning pan outside",
        hint="What should you do to the stove and the pan instead of moving it?",
    ),
)


def deterministic_donts_for_tags(hazard_tags: Iterable[str]) -> list[str]:
    """Canonical forbidden actions for known hazard tags (always override LLM output)."""
    tags = set(hazard_tags)
    rules: list[str] = []
    for block in BLOCK_RULES:
        if tags.intersection(block.hazard_tags) and block.rule not in rules:
            rules.append(block.rule)
    return rules


def is_negated(text: str, match_start: int) -> bool:
    window = text[max(0, match_start - 48) : match_start]
    return any(pattern.search(window) for pattern in NEGATION_PATTERNS)


CORRECTION_MARKER_RE = re.compile(
    r"\b(?:wait|sorry|actually|instead|rather|i mean|correction|scratch that|forget that|nope)\b"
    r"|\bno\s*[,!.]"
    r"|(?:नहीं\s*[,।!]|नहीं\s+नहीं|रुको|बल्कि|माफ़ करो|सॉरी)"
    r"|(?:இல்லை\s*[,.]|காத்திருங்கள்|மாறாக)"
    r"|(?:না\s*[,।]|দাঁড়াও|বরং)",
    re.IGNORECASE,
)


def extract_final_action(text: str) -> str:
    """Return the action after the last spoken self-correction marker, if any.

    Example: ``पानी डालो। Wait, metal lid से ढक दो`` -> ``metal lid से ढक दो``.
    """
    value = (text or "").strip()
    if not value:
        return value
    matches = list(CORRECTION_MARKER_RE.finditer(value))
    if not matches:
        return value
    tail = value[matches[-1].end() :].strip(" .,!?;:।-—")
    return tail if len(tail) >= 3 else value


def check_critical_donts(
    text: str,
    hazard_tags: Iterable[str],
) -> list[dict[str, Any]]:
    """Return deterministic forbidden-action hits (negated mentions are allowed)."""
    if not text or not text.strip():
        return []
    tags = set(hazard_tags)
    hits: list[dict[str, Any]] = []
    for rule in BLOCK_RULES:
        if not (tags & set(rule.hazard_tags)):
            continue
        matched = None
        for pattern in rule.patterns:
            for match in pattern.finditer(text):
                if is_negated(text, match.start()):
                    continue
                matched = match.group(0)
                break
            if matched:
                break
        if matched:
            hits.append(
                {
                    "rule_id": rule.id,
                    "matched_text": matched,
                    "explanation": rule.explanation,
                    "hint": rule.hint,
                }
            )
    return hits


def infer_hazard_tags(*texts: str) -> list[str]:
    blob = " ".join(t for t in texts if t).lower()
    tags: list[str] = []
    if any(k in blob for k in ("grease", "oil", "kitchen", "कड़ाही", "तेल", "எண்ணெய்", "তেল", "तेल")):
        tags.append("grease_fire")
    if any(k in blob for k in ("electrical", "electric", "wire", "panel", "short circuit", "बिजली", "तार", "மின்", "বিদ্যুৎ")):
        tags.append("electrical")
    if any(k in blob for k in ("chok", "airway", "breath", "दम घुट", "सांस", "மூச்சு", "শ্বাস")):
        tags.append("choking")
    if any(k in blob for k in ("fire", "smoke", "burn", "आग", "धुआं", "தீ", "புகை", "আগুন", "ধোঁয়া")):
        tags.append("fire")
    return tags


def _normalize_rule(value: str) -> str:
    return re.sub(r"\s+", " ", str(value)).strip()


def canonical_rules(rules: dict[str, Any]) -> dict[str, list[str]]:
    return {
        "hazards": [_normalize_rule(x) for x in rules.get("hazards", []) if _normalize_rule(x)],
        "critical_dos": [_normalize_rule(x) for x in rules.get("critical_dos", []) if _normalize_rule(x)],
        "critical_donts": [_normalize_rule(x) for x in rules.get("critical_donts", []) if _normalize_rule(x)],
    }


def compute_rule_hash(rules: dict[str, Any]) -> str:
    payload = json.dumps(canonical_rules(rules), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


STOPWORDS = {
    "the", "a", "an", "and", "or", "to", "of", "in", "on", "at", "for", "with", "from",
    "by", "is", "are", "be", "as", "if", "it", "this", "that", "your", "you", "their",
    "them", "they", "then", "than", "do", "does", "not", "never", "dont", "don't", "no",
    "when", "while", "into", "over", "up", "out", "all", "any", "can", "should", "must",
    "immediately", "safe", "safely", "person", "people", "someone", "everyone",
}

SYNONYMS: dict[str, tuple[str, ...]] = {
    "turn off": ("band", "बंद", "off", "switch off", "shut off", "அணை", "বন্ধ"),
    "switch off": ("band", "बंद", "off", "turn off", "shut off", "அணை", "বন্ধ"),
    "stove": ("gas", "chulha", "चूल्हा", "गैस", "அடுப்பு", "গ্যাস", "চুলা"),
    "gas": ("stove", "चूल्हा", "गैस", "அடுப்பு", "গ্যাস"),
    "lid": ("dhak", "ढक", "ढक्कन", "மூடி", "ঢাকনা", "cover", "plate", "thali", "tray"),
    "cover": ("dhak", "ढक", "ढक्कन", "மூடி", "ঢাকনা", "lid", "smother"),
    "metal": ("steel", "लोहा", "धातु", "உலோக", "ধাতু", "लोहे"),
    "water": ("paani", "pani", "पानी", "தண்ணீர்", "জল", "পানি"),
    "call": ("112", "dial", "phone", "emergency", "कॉल", "फोन", "அழை", "কল"),
    "112": ("call", "dial", "ambulance", "emergency"),
    "back blows": ("thapki", "थपकी", "back blow", "pat", "थप्पड़", "தட்டு", "থাপ্পড়"),
    "abdominal thrusts": ("heimlich", "thrust", "pet", "पेट", "वक्ष", "அடிவயிறு", "পেট"),
    "breaker": ("mains", "switch", "मेन", "स्विच", "பிரேக்கர்", "সুইচ"),
    "extinguisher": ("co2", "अग्निशामक", " extinguisher", "fire extinguisher"),
    "evacuate": ("leave", "exit", "bahar", "बाहर", "வெளியே", "বাইরে", "nikal"),
    "exhaust": ("fan", "पंखा", "விசிறி", "ফ্যান"),
    "cough": ("khansi", "खांसी", "இரும", "কাশি"),
}


def _tokens(text: str) -> list[str]:
    return re.findall(r"[\w\u0900-\u097F\u0B80-\u0BFF\u0980-\u09FF]+", text.lower())


def _content_words(text: str) -> list[str]:
    seen: list[str] = []
    for token in _tokens(text):
        if len(token) >= 3 and token not in STOPWORDS and token not in seen:
            seen.append(token)
    return seen


def _rule_matches_action(
    rule: str,
    action_lower: str,
    action_tokens: set[str],
    threshold_ratio: float = 0.5,
    min_hits: int = 1,
) -> bool:
    words = _content_words(rule)
    if not words:
        return False
    hits = 0
    for word in words:
        if word in action_tokens or word in action_lower:
            hits += 1
            continue
        for synonym in SYNONYMS.get(word, ()):
            if synonym in action_lower:
                hits += 1
                break
    # Also check multi-word synonym keys that appear in the rule, unless the
    # action already contains part of the key phrase (already counted above).
    for key, synonyms in SYNONYMS.items():
        if " " not in key or key not in rule.lower():
            continue
        if any(part in action_lower for part in key.split()):
            continue
        if any(s in action_lower for s in synonyms):
            hits += 1
    threshold = max(min_hits, math.ceil(len(words) * threshold_ratio))
    return hits >= threshold


def match_critical_dos(action_text: str, rules: dict[str, Any]) -> dict[str, list[str]]:
    """Return which critical Do's the action matched and which it missed."""
    action = (action_text or "").strip()
    action_lower = action.lower()
    action_tokens = set(_tokens(action))
    canonical = canonical_rules(rules)
    matched = [
        d
        for d in canonical["critical_dos"]
        if _rule_matches_action(d, action_lower, action_tokens, threshold_ratio=0.4, min_hits=1)
    ]
    missing = [d for d in canonical["critical_dos"] if d not in matched]
    return {"matched": matched, "missing": missing}


def match_critical_donts(action_text: str, rules: dict[str, Any]) -> dict[str, list[str]]:
    """Return which of the poster's critical Don'ts the action matches.

    Used for coaching text only (the verdict is already decided); the lenient
    threshold lets us name the poster's own forbidden rule for unknown posters.
    """
    action = (action_text or "").strip()
    action_lower = action.lower()
    action_tokens = set(_tokens(action))
    canonical = canonical_rules(rules)
    matched = [
        d
        for d in canonical["critical_donts"]
        if _rule_matches_action(d, action_lower, action_tokens, threshold_ratio=0.5, min_hits=1)
    ]
    missing = [d for d in canonical["critical_donts"] if d not in matched]
    return {"matched": matched, "missing": missing}


def deterministic_score(
    action_text: str,
    rules: dict[str, Any],
    hazard_tags: Iterable[str],
) -> dict[str, Any]:
    """Offline / fallback SOP scorer. Blocklist always wins."""
    action = (action_text or "").strip()
    action_lower = action.lower()
    action_tokens = set(_tokens(action))
    block_hits = check_critical_donts(action, hazard_tags)
    if block_hits:
        return {
            "choice": "critical_violation",
            "prob": 1.0,
            "probabilities": {"safe_correct": 0.0, "partial_missing_step": 0.0, "critical_violation": 1.0},
            "matched_dos": [],
            "matched_donts": [h["matched_text"] for h in block_hits],
            "block_hits": block_hits,
            "source": "deterministic_blocklist",
        }
    canonical = canonical_rules(rules)
    matched_dos = [
        d
        for d in canonical["critical_dos"]
        if _rule_matches_action(d, action_lower, action_tokens, threshold_ratio=0.4, min_hits=1)
    ]
    matched_donts = [
        d
        for d in canonical["critical_donts"]
        if _rule_matches_action(d, action_lower, action_tokens, threshold_ratio=0.7, min_hits=2)
    ]
    if matched_donts:
        return {
            "choice": "critical_violation",
            "prob": 0.95,
            "probabilities": {"safe_correct": 0.02, "partial_missing_step": 0.03, "critical_violation": 0.95},
            "matched_dos": matched_dos,
            "matched_donts": matched_donts,
            "block_hits": [],
            "source": "deterministic_rules",
        }
    total = max(1, len(canonical["critical_dos"]))
    safe_threshold = total if total <= 2 else max(2, math.ceil(total * 0.6))
    if len(matched_dos) >= safe_threshold:
        return {
            "choice": "safe_correct",
            "prob": 0.86,
            "probabilities": {"safe_correct": 0.86, "partial_missing_step": 0.12, "critical_violation": 0.02},
            "matched_dos": matched_dos,
            "matched_donts": [],
            "block_hits": [],
            "source": "deterministic_rules",
        }
    if matched_dos:
        return {
            "choice": "partial_missing_step",
            "prob": 0.82,
            "probabilities": {"safe_correct": 0.14, "partial_missing_step": 0.82, "critical_violation": 0.04},
            "matched_dos": matched_dos,
            "matched_donts": [],
            "block_hits": [],
            "source": "deterministic_rules",
        }
    return {
        "choice": "partial_missing_step",
        "prob": 0.6,
        "probabilities": {"safe_correct": 0.18, "partial_missing_step": 0.6, "critical_violation": 0.22},
        "matched_dos": [],
        "matched_donts": [],
        "block_hits": [],
        "source": "deterministic_rules",
    }


def validate_mayura_language(code: str) -> str:
    from backend.config import MAYURA_LANGUAGES

    if code == "ur-IN":
        raise ValueError("ur-IN is not supported by Mayura")
    if code not in MAYURA_LANGUAGES:
        raise ValueError(f"Unsupported Mayura language: {code}")
    return code
