#!/usr/bin/env python3
"""Visual emotional contrast artifact for AapdaDrill.

Compares the same alert line rendered by Bulbul v4 Flash (calm baseline) and
Sarvam's latest TTS model (``<shout>`` + ``[COUGH]`` + ``<fear>``) using
waveform, spectrogram, loudness, pitch (F0), pace, and raw-clipping metrics.
Renders a static comparison panel and a 15-second animated GIF under
``docs/assets/visual-contrast/``.

Only public model labels are written to artifacts. Confidential preview
identifiers are never read into or emitted by this script.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import math
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend import audio_dsp  # noqa: E402
from backend.config import (  # noqa: E402
    FLASH_MODEL_ID,
    FLASH_MODEL_LABEL,
    PUBLIC_MODEL_LABEL,
    get_settings,
)

OUT_DIR = ROOT / "docs" / "assets" / "visual-contrast"
AUDIO_DIR = OUT_DIR / "audio"
FIXTURES_DIR = ROOT / "data" / "fixtures"
DRILLS_FIXTURE = FIXTURES_DIR / "drills.json"

TAG_RE = re.compile(r"<[^>]+>|\[[A-Z]+\]")
WORD_RE = re.compile(r"[\w\u0900-\u097F\u0B80-\u0BFF\u0980-\u09FF']+")

PALETTE = {
    "bg": "#FAF7F0",
    "card": "#FFFFFF",
    "ink": "#1B2430",
    "muted": "#5B6472",
    "grid": "#E4DED2",
    "border": "#D9D2C3",
    "flash": "#0E8F7E",
    "flash_soft": "#D7F0EA",
    "latest": "#D92D3A",
    "latest_soft": "#FBE0E2",
    "accent": "#F5C518",
    "accent_soft": "#FFF3C4",
}

FONT_CANDIDATES = {
    "sans": [
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ],
    "sans_bold": [
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ],
    "mono": [
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/cour.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ],
    "indic": [
        "C:/Windows/Fonts/Nirmala.ttc",
        "C:/Windows/Fonts/mangal.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
    ],
}

SPECTROGRAM_STOPS = [
    (0.00, (11, 16, 32)),
    (0.22, (27, 42, 107)),
    (0.45, (122, 46, 142)),
    (0.68, (217, 45, 58)),
    (0.86, (245, 197, 24)),
    (1.00, (255, 247, 214)),
]


# ---------------------------------------------------------------------------
# Pure signal / metric functions
# ---------------------------------------------------------------------------


def strip_tts_tags(text: str) -> str:
    """Remove TTS control tags and collapse whitespace to recover spoken words."""
    cleaned = TAG_RE.sub(" ", text or "")
    return re.sub(r"\s+", " ", cleaned).strip()


def word_count(text: str) -> int:
    return sum(1 for token in WORD_RE.findall(text or "") if any(ch.isalnum() for ch in token))


def frame_signal(samples: np.ndarray, frame_len: int, hop: int) -> np.ndarray:
    arr = np.asarray(samples, dtype=np.float32)
    if arr.size < frame_len or frame_len <= 0 or hop <= 0:
        return np.empty((0, frame_len), dtype=np.float32)
    count = 1 + (arr.size - frame_len) // hop
    idx = np.arange(count)[:, None] * hop + np.arange(frame_len)[None, :]
    return arr[idx]


def rms_envelope_db(
    samples: np.ndarray,
    sample_rate: int,
    frame_ms: float = 20.0,
    hop_ms: float = 10.0,
) -> tuple[np.ndarray, np.ndarray]:
    frame_len = max(16, int(sample_rate * frame_ms / 1000.0))
    hop = max(8, int(sample_rate * hop_ms / 1000.0))
    frames = frame_signal(samples, frame_len, hop)
    if frames.shape[0] == 0:
        return np.array([], dtype=np.float64), np.array([], dtype=np.float64)
    rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1) + 1e-12)
    db = 20.0 * np.log10(rms + 1e-9)
    times = (np.arange(frames.shape[0]) * hop + frame_len / 2.0) / sample_rate
    return times, db


def speech_segments(
    samples: np.ndarray,
    sample_rate: int,
    threshold_db: float = -40.0,
    min_silence_ms: float = 120.0,
    min_speech_ms: float = 60.0,
) -> list[tuple[float, float]]:
    """Return merged (start_s, end_s) speech regions from the RMS envelope."""
    _, db = rms_envelope_db(samples, sample_rate, frame_ms=20.0, hop_ms=10.0)
    if db.size == 0:
        return []
    hop_s = 0.01
    active = db >= threshold_db
    raw: list[list[int]] = []
    start: int | None = None
    for i, flag in enumerate(active):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            raw.append([start, i])
            start = None
    if start is not None:
        raw.append([start, int(active.size)])
    merged: list[list[int]] = []
    for seg in raw:
        if merged and (seg[0] - merged[-1][1]) * hop_s * 1000.0 < min_silence_ms:
            merged[-1][1] = seg[1]
        else:
            merged.append(seg)
    out: list[tuple[float, float]] = []
    for s, e in merged:
        if (e - s) * hop_s * 1000.0 >= min_speech_ms:
            out.append((round(s * hop_s, 3), round(e * hop_s, 3)))
    return out


def pace_metrics(samples: np.ndarray, sample_rate: int, text: str) -> dict[str, Any]:
    arr = np.asarray(samples, dtype=np.float32)
    duration_s = float(arr.size) / float(sample_rate) if sample_rate else 0.0
    segments = speech_segments(arr, sample_rate)
    speech_time = sum(e - s for s, e in segments)
    pauses = [round(s2 - e1, 3) for (_, e1), (s2, _) in zip(segments, segments[1:]) if s2 - e1 >= 0.15]
    words = word_count(text)
    return {
        "duration_s": round(duration_s, 3),
        "speech_time_s": round(speech_time, 3),
        "speech_ratio": round(speech_time / duration_s, 3) if duration_s else 0.0,
        "pause_count": len(pauses),
        "pause_ratio": round(sum(pauses) / duration_s, 3) if duration_s else 0.0,
        "longest_pause_s": max(pauses) if pauses else 0.0,
        "onset_latency_s": segments[0][0] if segments else None,
        "word_count": words,
        "words_per_minute": round(words / (duration_s / 60.0), 1) if duration_s else 0.0,
        "articulation_rate_wpm": round(words / (speech_time / 60.0), 1) if speech_time else 0.0,
    }


def estimate_f0_track(
    samples: np.ndarray,
    sample_rate: int,
    fmin: float = 60.0,
    fmax: float = 500.0,
    frame_ms: float = 40.0,
    hop_ms: float = 10.0,
    yin_threshold: float = 0.15,
    unvoiced_threshold: float = 0.35,
    rms_floor_db: float = -45.0,
) -> tuple[np.ndarray, np.ndarray]:
    """YIN-style F0 tracker (pure NumPy). Returns (times_s, f0_hz); 0 = unvoiced."""
    arr = np.asarray(samples, dtype=np.float64)
    frame_len = max(64, int(sample_rate * frame_ms / 1000.0))
    hop = max(8, int(sample_rate * hop_ms / 1000.0))
    frames = frame_signal(arr, frame_len, hop)
    if frames.shape[0] == 0:
        return np.array([], dtype=np.float64), np.array([], dtype=np.float64)
    min_lag = max(2, int(sample_rate / fmax))
    max_lag = min(frame_len // 2, int(sample_rate / fmin))
    n_fft = 1
    while n_fft < 2 * frame_len:
        n_fft *= 2
    times: list[float] = []
    f0s: list[float] = []
    for i in range(frames.shape[0]):
        frame = frames[i].astype(np.float64)
        rms = math.sqrt(float(np.mean(frame**2)) + 1e-12)
        db = 20.0 * math.log10(rms + 1e-9)
        t = (i * hop + frame_len / 2.0) / sample_rate
        times.append(t)
        if db < rms_floor_db or max_lag <= min_lag:
            f0s.append(0.0)
            continue
        x = frame - frame.mean()
        if float(np.dot(x, x)) <= 1e-12:
            f0s.append(0.0)
            continue
        spec = np.fft.rfft(x, n=n_fft)
        ac = np.fft.irfft(spec * np.conj(spec), n=n_fft)[:frame_len]
        sq = x * x
        cum = np.concatenate(([0.0], np.cumsum(sq)))
        taus = np.arange(1, max_lag + 1)
        e0 = cum[frame_len - taus]
        et = cum[frame_len] - cum[taus]
        diff = np.maximum(e0 + et - 2.0 * ac[taus], 0.0)
        cmnd = np.ones(max_lag + 1, dtype=np.float64)
        running = 0.0
        for tau in range(1, max_lag + 1):
            running += float(diff[tau - 1])
            cmnd[tau] = float(diff[tau - 1]) * tau / running if running > 1e-12 else 1.0
        region = cmnd[min_lag : max_lag + 1]
        if region.size == 0:
            f0s.append(0.0)
            continue
        chosen: int | None = None
        for j in range(1, region.size - 1):
            if region[j] < yin_threshold and region[j] <= region[j - 1] and region[j] <= region[j + 1]:
                chosen = j
                break
        if chosen is None:
            j = int(np.argmin(region))
            if region[j] <= unvoiced_threshold:
                chosen = j
        if chosen is None:
            f0s.append(0.0)
            continue
        lag = float(min_lag + chosen)
        if 0 < chosen < region.size - 1:
            y0, y1, y2 = float(region[chosen - 1]), float(region[chosen]), float(region[chosen + 1])
            denom = y0 - 2.0 * y1 + y2
            if abs(denom) > 1e-12:
                lag += 0.5 * (y0 - y2) / denom
        f0 = sample_rate / lag if lag > 0 else 0.0
        f0s.append(float(f0) if fmin <= f0 <= fmax else 0.0)
    return np.array(times, dtype=np.float64), np.array(f0s, dtype=np.float64)


def pitch_metrics(f0: np.ndarray) -> dict[str, Any]:
    arr = np.asarray(f0, dtype=np.float64)
    voiced = arr[arr > 0]
    if voiced.size == 0:
        return {
            "voiced_ratio": 0.0,
            "median_f0_hz": None,
            "mean_f0_hz": None,
            "f0_p10_hz": None,
            "f0_p90_hz": None,
            "f0_range_semitones": None,
            "f0_std_semitones": None,
        }
    median = float(np.median(voiced))
    p10, p90 = (float(v) for v in np.percentile(voiced, [10, 90]))
    semitones = 12.0 * np.log2(voiced / median)
    return {
        "voiced_ratio": round(float(voiced.size / max(1, arr.size)), 3),
        "median_f0_hz": round(median, 1),
        "mean_f0_hz": round(float(np.mean(voiced)), 1),
        "f0_p10_hz": round(p10, 1),
        "f0_p90_hz": round(p90, 1),
        "f0_range_semitones": round(float(12.0 * math.log2(max(p90, 1e-6) / max(p10, 1e-6))), 2),
        "f0_std_semitones": round(float(np.std(semitones)), 2),
    }


def spectral_metrics(
    samples: np.ndarray,
    sample_rate: int,
    frame_ms: float = 40.0,
    hop_ms: float = 20.0,
    high_freq_hz: float = 4000.0,
) -> dict[str, Any]:
    arr = np.asarray(samples, dtype=np.float64)
    frame_len = max(64, int(sample_rate * frame_ms / 1000.0))
    hop = max(32, int(sample_rate * hop_ms / 1000.0))
    frames = frame_signal(arr, frame_len, hop)
    empty = {
        "spectral_centroid_hz": 0.0,
        "spectral_flatness": 0.0,
        "high_freq_ratio": 0.0,
        "zero_crossing_rate": 0.0,
    }
    if frames.shape[0] == 0:
        return empty
    window = np.hanning(frame_len)
    freqs = np.fft.rfftfreq(frame_len, d=1.0 / sample_rate)
    centroids: list[float] = []
    flatness: list[float] = []
    hf_ratios: list[float] = []
    zcrs: list[float] = []
    for frame in frames:
        f = frame.astype(np.float64)
        rms = math.sqrt(float(np.mean(f**2)) + 1e-12)
        if 20.0 * math.log10(rms + 1e-9) < -45.0:
            continue
        spec = np.abs(np.fft.rfft(f * window)) ** 2 + 1e-12
        total = float(np.sum(spec))
        centroids.append(float(np.sum(freqs * spec) / total))
        flatness.append(float(np.exp(np.mean(np.log(spec))) / np.mean(spec)))
        hf_ratios.append(float(np.sum(spec[freqs >= high_freq_hz]) / total))
        zcrs.append(float(np.mean(np.abs(np.diff(np.signbit(f))))))
    if not centroids:
        return empty
    return {
        "spectral_centroid_hz": round(float(np.mean(centroids)), 1),
        "spectral_flatness": round(float(np.mean(flatness)), 4),
        "high_freq_ratio": round(float(np.mean(hf_ratios)), 4),
        "zero_crossing_rate": round(float(np.mean(zcrs)), 4),
    }


def dynamics_metrics(db: np.ndarray) -> dict[str, Any]:
    arr = np.asarray(db, dtype=np.float64)
    if arr.size == 0:
        return {"dynamics_std_db": 0.0, "loudness_range_db": 0.0, "peak_rms_db": -120.0}
    active = arr[arr > -60.0]
    if active.size == 0:
        active = arr
    p10, p95 = (float(v) for v in np.percentile(active, [10, 95]))
    return {
        "dynamics_std_db": round(float(np.std(active)), 2),
        "loudness_range_db": round(p95 - p10, 2),
        "peak_rms_db": round(float(np.max(arr)), 2),
    }


def analyze_clip(samples: np.ndarray, sample_rate: int, text: str) -> dict[str, Any]:
    """Compute loudness, pitch, pace, spectral, dynamics, and clipping metrics."""
    arr = np.asarray(samples, dtype=np.float32)
    base = audio_dsp.analyze_pcm(arr, sample_rate)
    times, db = rms_envelope_db(arr, sample_rate)
    _, f0 = estimate_f0_track(arr, sample_rate)
    pace = pace_metrics(arr, sample_rate, text)
    pitch = pitch_metrics(f0)
    spectral = spectral_metrics(arr, sample_rate)
    dynamics = dynamics_metrics(db)
    rms = float(np.sqrt(np.mean(arr.astype(np.float64) ** 2))) if arr.size else 0.0
    return {
        "sample_rate": base["sample_rate"],
        "duration_s": base["duration_s"],
        "lufs": round(float(audio_dsp.approx_lufs(arr, sample_rate)), 2),
        "rms_dbfs": round(20.0 * math.log10(max(rms, 1e-9)), 2),
        "peak_dbfs": base["raw_peak_dbfs"],
        "true_peak_dbtp": base["true_peak_dbtp"],
        "clipped_samples": base["raw_clipped_samples"],
        "clipped_runs": base["raw_clipped_runs"],
        "max_clipped_run": base["max_clipped_run"],
        "cough_count": base["cough_count"],
        "cough_detected": base["cough_detected"],
        "speech_ratio": base["speech_ratio"],
        **pace,
        **pitch,
        **spectral,
        **dynamics,
    }


def comparison_summary(flash: dict[str, Any], latest: dict[str, Any]) -> dict[str, Any]:
    def delta(key: str) -> float | None:
        a, b = flash.get(key), latest.get(key)
        if a is None or b is None:
            return None
        return round(float(b) - float(a), 2)

    def ratio(key: str) -> float | None:
        a, b = flash.get(key), latest.get(key)
        if not a or b is None:
            return None
        return round(float(b) / float(a), 2)

    return {
        "duration_delta_s": delta("duration_s"),
        "duration_ratio": ratio("duration_s"),
        "median_f0_delta_hz": delta("median_f0_hz"),
        "median_f0_ratio": ratio("median_f0_hz"),
        "f0_range_delta_semitones": delta("f0_range_semitones"),
        "wpm_delta": delta("words_per_minute"),
        "wpm_ratio": ratio("words_per_minute"),
        "lufs_delta": delta("lufs"),
        "loudness_range_delta_db": delta("loudness_range_db"),
        "clipped_samples_delta": delta("clipped_samples"),
        "cough_count_delta": delta("cough_count"),
    }


def stft_magnitude_db(
    samples: np.ndarray,
    sample_rate: int,
    nperseg: int = 512,
    hop: int = 128,
    max_freq_hz: float = 8000.0,
) -> np.ndarray:
    """Return a (freq_bins, time_frames) dB spectrogram normalized to 0 dB max."""
    arr = np.asarray(samples, dtype=np.float64)
    if arr.size < nperseg:
        arr = np.pad(arr, (0, nperseg - arr.size))
    window = np.hanning(nperseg)
    count = 1 + (arr.size - nperseg) // hop
    frames = np.lib.stride_tricks.sliding_window_view(arr, nperseg)[::hop][:count]
    spec = np.abs(np.fft.rfft(frames * window, axis=1)) ** 2
    freqs = np.fft.rfftfreq(nperseg, d=1.0 / sample_rate)
    spec = spec[:, freqs <= max_freq_hz]
    db = 10.0 * np.log10(spec + 1e-12)
    db = db - float(np.max(db))
    db = np.clip(db, -70.0, 0.0)
    return db.T


def colormap_rgb(values: np.ndarray, stops: list[tuple[float, tuple[int, int, int]]] | None = None) -> np.ndarray:
    """Map normalized [0, 1] values to an RGB uint8 array using linear stops."""
    stops = stops or SPECTROGRAM_STOPS
    v = np.clip(np.asarray(values, dtype=np.float64), 0.0, 1.0)
    positions = np.array([s[0] for s in stops], dtype=np.float64)
    colors = np.array([s[1] for s in stops], dtype=np.float64)
    out = np.empty(v.shape + (3,), dtype=np.uint8)
    for channel in range(3):
        out[..., channel] = np.round(np.interp(v, positions, colors[:, channel])).astype(np.uint8)
    return out


def bbox_norm_to_pixels(
    bbox_norm: list[float], width: int, height: int, pad: float = 0.0
) -> tuple[int, int, int, int]:
    x0, y0, x1, y1 = (float(v) for v in bbox_norm)
    x0 = max(0.0, min(1.0, x0 - pad))
    y0 = max(0.0, min(1.0, y0 - pad))
    x1 = max(0.0, min(1.0, x1 + pad))
    y1 = max(0.0, min(1.0, y1 + pad))
    return (
        int(round(x0 * width)),
        int(round(y0 * height)),
        int(round(x1 * width)),
        int(round(y1 * height)),
    )


# ---------------------------------------------------------------------------
# Fixture / live clip selection
# ---------------------------------------------------------------------------


def load_drills_fixture(path: Path = DRILLS_FIXTURE) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def fixture_clip_specs(
    fixtures: dict[str, Any], drill_id: str = "grease-fire", language_code: str = "en-IN"
) -> dict[str, dict[str, Any]]:
    audio = fixtures["drills"][drill_id]["audio"][language_code]
    return {"latest": audio["panic"], "flash": audio["flash"]}


def same_line_flash_meta_path(drill_id: str, language_code: str, audio_dir: Path = AUDIO_DIR) -> Path:
    return audio_dir / f"{drill_id}_{language_code}_flash_same_line.json"


def load_cached_flash_same_line(
    drill_id: str, language_code: str, audio_dir: Path = AUDIO_DIR
) -> dict[str, Any] | None:
    meta_path = same_line_flash_meta_path(drill_id, language_code, audio_dir)
    wav_path = audio_dir / f"{drill_id}_{language_code}_flash_same_line.wav"
    if not meta_path.is_file() or not wav_path.is_file():
        return None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    meta["mastered_path"] = wav_path
    raw_name = meta.get("raw_file")
    if raw_name and (audio_dir / raw_name).is_file():
        meta["raw_path"] = audio_dir / raw_name
    return meta


async def fetch_flash_same_line(
    settings,
    *,
    text: str,
    language_code: str,
    speaker: str,
    drill_id: str,
    audio_dir: Path = AUDIO_DIR,
) -> dict[str, Any]:
    """Synthesize the same spoken line with Bulbul v4 Flash and cache raw + mastered WAVs."""
    import httpx

    audio_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "text": text,
        "language_code": language_code,
        "speaker": speaker,
        "model": FLASH_MODEL_ID,
        "speech_sample_rate": 24000,
        "output_audio_codec": "wav",
        "pace": 1.0,
        "loudness": 1.0,
        "temperature": 0.6,
    }
    start = time.perf_counter()
    async with httpx.AsyncClient(
        base_url=settings.sarvam_base_url,
        headers={"api-subscription-key": settings.sarvam_api_key},
        timeout=httpx.Timeout(settings.tts_timeout_s, connect=20.0),
    ) as client:
        resp = await client.post("/text-to-speech", json=payload)
    latency_ms = round((time.perf_counter() - start) * 1000.0, 1)
    if resp.status_code != 200:
        raise RuntimeError(settings.sanitize(f"Flash TTS HTTP {resp.status_code}: {resp.text[:200]}"))
    body = resp.json()
    audios = body.get("audios") or []
    if not audios:
        raise RuntimeError("Flash TTS response missing audios")
    raw_wav = base64.b64decode(audios[0])
    mastered_wav, analysis, master_info = audio_dsp.master_wav_bytes(raw_wav)
    raw_path = audio_dir / f"{drill_id}_{language_code}_flash_same_line_raw.wav"
    mastered_path = audio_dir / f"{drill_id}_{language_code}_flash_same_line.wav"
    raw_path.write_bytes(raw_wav)
    mastered_path.write_bytes(mastered_wav)
    meta = {
        "drill_id": drill_id,
        "language_code": language_code,
        "speaker": speaker,
        "model_label": FLASH_MODEL_LABEL,
        "prompt_text": text,
        "request_id": body.get("request_id"),
        "warnings": body.get("warnings") or [],
        "latency_ms": latency_ms,
        "raw_file": raw_path.name,
        "mastered_file": mastered_path.name,
        "raw_analysis": analysis,
        "master_info": master_info,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }
    same_line_flash_meta_path(drill_id, language_code, audio_dir).write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    meta["mastered_path"] = mastered_path
    meta["raw_path"] = raw_path
    return meta


def build_clip_bundle(
    *,
    key: str,
    label: str,
    model_label: str,
    speaker: str,
    language_code: str,
    wav_path: Path,
    request_id: str | None,
    prompt_text: str,
    raw_peak_dbfs: float | None,
    raw_clipped_samples: int | None,
    raw_true_peak_dbtp: float | None,
    mastered_peak_dbtp: float | None,
    source: str,
    color: str,
    soft_color: str,
) -> dict[str, Any]:
    samples, sample_rate = audio_dsp.read_wav_bytes(Path(wav_path).read_bytes())
    spoken_text = strip_tts_tags(prompt_text)
    metrics = analyze_clip(samples, sample_rate, spoken_text)
    return {
        "key": key,
        "label": label,
        "model_label": model_label,
        "speaker": speaker,
        "language_code": language_code,
        "wav_path": str(Path(wav_path)),
        "request_id": request_id,
        "prompt_text": prompt_text,
        "spoken_text": spoken_text,
        "raw_peak_dbfs": raw_peak_dbfs,
        "raw_clipped_samples": raw_clipped_samples,
        "raw_true_peak_dbtp": raw_true_peak_dbtp,
        "mastered_peak_dbtp": mastered_peak_dbtp,
        "source": source,
        "color": color,
        "soft_color": soft_color,
        "samples": samples,
        "sample_rate": sample_rate,
        "metrics": metrics,
    }


def build_language_bundle(
    *,
    fixtures: dict[str, Any],
    drill_id: str,
    language_code: str,
    flash_same_line: dict[str, Any] | None,
    audio_dir: Path = AUDIO_DIR,
) -> dict[str, Any]:
    specs = fixture_clip_specs(fixtures, drill_id, language_code)
    latest_spec = specs["latest"]
    latest_wav = FIXTURES_DIR / latest_spec["file"]
    latest_bundle = build_clip_bundle(
        key="latest",
        label="Sarvam's latest TTS model",
        model_label=PUBLIC_MODEL_LABEL,
        speaker=latest_spec.get("speaker") or "",
        language_code=language_code,
        wav_path=latest_wav,
        request_id=latest_spec.get("request_id"),
        prompt_text=latest_spec.get("prompt_text") or "",
        raw_peak_dbfs=latest_spec.get("raw_peak_dbfs"),
        raw_clipped_samples=latest_spec.get("raw_clipped_samples"),
        raw_true_peak_dbtp=latest_spec.get("true_peak_dbtp"),
        mastered_peak_dbtp=latest_spec.get("mastered_peak_dbtp"),
        source="fixture_same_line",
        color=PALETTE["latest"],
        soft_color=PALETTE["latest_soft"],
    )
    if flash_same_line is not None:
        raw_analysis = flash_same_line.get("raw_analysis") or {}
        master_info = flash_same_line.get("master_info") or {}
        flash_bundle = build_clip_bundle(
            key="flash",
            label="Bulbul v4 Flash",
            model_label=FLASH_MODEL_LABEL,
            speaker=flash_same_line.get("speaker") or "",
            language_code=language_code,
            wav_path=Path(flash_same_line["mastered_path"]),
            request_id=flash_same_line.get("request_id"),
            prompt_text=flash_same_line.get("prompt_text") or latest_bundle["spoken_text"],
            raw_peak_dbfs=raw_analysis.get("raw_peak_dbfs"),
            raw_clipped_samples=raw_analysis.get("raw_clipped_samples"),
            raw_true_peak_dbtp=raw_analysis.get("true_peak_dbtp"),
            mastered_peak_dbtp=master_info.get("mastered_peak_dbtp"),
            source="live_same_line",
            color=PALETTE["flash"],
            soft_color=PALETTE["flash_soft"],
        )
    else:
        flash_spec = specs["flash"]
        flash_bundle = build_clip_bundle(
            key="flash",
            label="Bulbul v4 Flash",
            model_label=FLASH_MODEL_LABEL,
            speaker=flash_spec.get("speaker") or "",
            language_code=language_code,
            wav_path=FIXTURES_DIR / flash_spec["file"],
            request_id=flash_spec.get("request_id"),
            prompt_text=flash_spec.get("prompt_text") or "",
            raw_peak_dbfs=flash_spec.get("raw_peak_dbfs"),
            raw_clipped_samples=flash_spec.get("raw_clipped_samples"),
            raw_true_peak_dbtp=flash_spec.get("true_peak_dbtp"),
            mastered_peak_dbtp=flash_spec.get("mastered_peak_dbtp"),
            source="fixture_paraphrase",
            color=PALETTE["flash"],
            soft_color=PALETTE["flash_soft"],
        )
    summary = comparison_summary(flash_bundle["metrics"], latest_bundle["metrics"])
    summary["raw_clipped_samples_delta"] = (latest_bundle.get("raw_clipped_samples") or 0) - (
        flash_bundle.get("raw_clipped_samples") or 0
    )
    return {
        "drill_id": drill_id,
        "language_code": language_code,
        "flash": flash_bundle,
        "latest": latest_bundle,
        "comparison": summary,
    }


# ---------------------------------------------------------------------------
# PIL rendering helpers
# ---------------------------------------------------------------------------


def load_font(size: int, style: str = "sans") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in FONT_CANDIDATES.get(style, FONT_CANDIDATES["sans"]):
        if Path(candidate).is_file():
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                continue
    return ImageFont.load_default()


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    words = str(text).split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        box = draw.textbbox((0, 0), trial, font=font)
        if box[2] - box[0] <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_pill(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    font,
    fill: str,
    ink: str,
    pad_x: int = 14,
    pad_y: int = 7,
) -> tuple[int, int, int, int]:
    box = draw.textbbox((0, 0), text, font=font)
    w = box[2] - box[0] + pad_x * 2
    h = box[3] - box[1] + pad_y * 2
    x, y = xy
    draw.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=fill)
    draw.text((x + pad_x, y + pad_y - box[1]), text, font=font, fill=ink)
    return (x, y, x + w, y + h)


def draw_waveform(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    samples: np.ndarray,
    sample_rate: int,
    color: str,
    soft_color: str,
    segments: list[tuple[float, float]],
    cough_times: list[float],
    duration_s: float,
) -> None:
    x0, y0, x1, y1 = box
    w = x1 - x0
    h = y1 - y0
    mid = (y0 + y1) // 2
    draw.rectangle([x0, y0, x1, y1], fill="#FCFAF5", outline=PALETTE["grid"])
    for start, end in segments:
        sx0 = x0 + int(start / max(duration_s, 1e-6) * w)
        sx1 = x0 + int(end / max(duration_s, 1e-6) * w)
        draw.rectangle([sx0, y0 + 1, sx1, y1 - 1], fill=soft_color)
    draw.line([x0, mid, x1, mid], fill=PALETTE["grid"], width=1)
    arr = np.asarray(samples, dtype=np.float32)
    if arr.size:
        cols = max(1, w - 2)
        edges = np.linspace(0, arr.size, cols + 1).astype(int)
        peak = max(float(np.max(np.abs(arr))), 1e-6)
        for i in range(cols):
            chunk = arr[edges[i] : max(edges[i] + 1, edges[i + 1])]
            if chunk.size == 0:
                continue
            lo = float(np.min(chunk)) / peak
            hi = float(np.max(chunk)) / peak
            py0 = mid - int(hi * (h * 0.44))
            py1 = mid - int(lo * (h * 0.44))
            draw.line([x0 + 1 + i, py0, x0 + 1 + i, max(py1, py0 + 1)], fill=color, width=1)
    for t in cough_times:
        cx = x0 + int(t / max(duration_s, 1e-6) * w)
        draw.polygon([(cx, y0 + 4), (cx - 6, y0 + 16), (cx + 6, y0 + 16)], fill=PALETTE["accent"])
    ticks = max(1, int(math.ceil(duration_s)))
    for sec in range(0, ticks + 1):
        tx = x0 + int(sec / max(duration_s, 1e-6) * w)
        if tx > x1:
            continue
        draw.line([tx, y1 - 6, tx, y1], fill=PALETTE["muted"], width=1)
        draw.text((tx + 3, y1 - 20), f"{sec}s", font=load_font(13), fill=PALETTE["muted"])


def draw_spectrogram(
    image: Image.Image,
    box: tuple[int, int, int, int],
    samples: np.ndarray,
    sample_rate: int,
    max_freq_hz: float = 8000.0,
) -> None:
    x0, y0, x1, y1 = box
    w = x1 - x0
    h = y1 - y0
    db = stft_magnitude_db(samples, sample_rate, nperseg=512, hop=128, max_freq_hz=max_freq_hz)
    norm = np.clip((db + 70.0) / 70.0, 0.0, 1.0)
    rgb = colormap_rgb(norm[::-1, :])
    spec_img = Image.fromarray(rgb, mode="RGB").resize((w, h), Image.BILINEAR)
    image.paste(spec_img, (x0, y0))
    draw = ImageDraw.Draw(image)
    draw.rectangle([x0, y0, x1, y1], outline=PALETTE["grid"])
    for khz in (0, 2, 4, 6, 8):
        if khz * 1000 > max_freq_hz:
            continue
        ty = y1 - int(khz * 1000 / max_freq_hz * h)
        draw.line([x0, ty, x0 + 6, ty], fill="#FFFFFF", width=1)
        draw.text((x0 + 9, max(y0, ty - 8)), f"{khz}k", font=load_font(12), fill="#FFFFFF")


def draw_f0_contour(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    times: np.ndarray,
    f0: np.ndarray,
    color: str,
    median_f0: float | None,
    duration_s: float,
) -> None:
    x0, y0, x1, y1 = box
    w = x1 - x0
    h = y1 - y0
    draw.rectangle([x0, y0, x1, y1], fill="#FCFAF5", outline=PALETTE["grid"])
    fmin, fmax = 60.0, 450.0
    for hz in (100, 200, 300, 400):
        gy = y1 - int((hz - fmin) / (fmax - fmin) * h)
        draw.line([x0, gy, x1, gy], fill=PALETTE["grid"], width=1)
        draw.rectangle([x0 + 2, gy - 14, x0 + 34, gy - 1], fill="#FCFAF5")
        draw.text((x0 + 4, gy - 14), f"{hz}", font=load_font(11), fill=PALETTE["muted"])
    if median_f0:
        my = y1 - int((median_f0 - fmin) / (fmax - fmin) * h)
        for dx in range(x0, x1, 12):
            draw.line([dx, my, min(dx + 6, x1), my], fill=color, width=1)
    points: list[tuple[int, int]] = []
    for t, hz in zip(times, f0):
        if hz <= 0:
            if len(points) >= 2:
                draw.line(points, fill=color, width=3)
            points = []
            continue
        px = x0 + int(min(1.0, t / max(duration_s, 1e-6)) * w)
        py = y1 - int(max(0.0, min(1.0, (hz - fmin) / (fmax - fmin))) * h)
        points.append((px, py))
    if len(points) >= 2:
        draw.line(points, fill=color, width=3)


def draw_metric_rows(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    rows: list[tuple[str, str]],
    accent: str,
) -> None:
    x0, y0, x1, y1 = box
    draw.rounded_rectangle([x0, y0, x1, y1], radius=14, fill="#FCFAF5", outline=PALETTE["grid"])
    draw.rectangle([x0, y0 + 14, x0 + 5, y1 - 14], fill=accent)
    label_font = load_font(14)
    value_font = load_font(16, "sans_bold")
    row_h = max(20, (y1 - y0 - 16) // max(1, len(rows)))
    for i, (label, value) in enumerate(rows):
        ry = y0 + 10 + i * row_h
        draw.text((x0 + 18, ry), label, font=label_font, fill=PALETTE["muted"])
        vbox = draw.textbbox((0, 0), value, font=value_font)
        draw.text((x1 - 14 - (vbox[2] - vbox[0]), ry - 1), value, font=value_font, fill=PALETTE["ink"])


def _fmt(value: Any, suffix: str = "", digits: int = 1) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}{suffix}"
    return f"{value}{suffix}"


def metric_rows_for_clip(clip: dict[str, Any]) -> list[tuple[str, str]]:
    m = clip["metrics"]
    raw_clip = clip.get("raw_clipped_samples")
    raw_peak = clip.get("raw_peak_dbfs")
    return [
        ("Duration", _fmt(m.get("duration_s"), " s", 2)),
        ("Integrated loudness", _fmt(m.get("lufs"), " LUFS", 1)),
        ("Median pitch (F0)", _fmt(m.get("median_f0_hz"), " Hz", 0)),
        ("Pitch range p10–p90", _fmt(m.get("f0_range_semitones"), " st", 1)),
        ("Pitch variation", _fmt(m.get("f0_std_semitones"), " st", 1)),
        ("Pace", _fmt(m.get("words_per_minute"), " wpm", 0)),
        ("Pauses ≥150 ms", _fmt(m.get("pause_count"), "", 0)),
        ("Loudness range", _fmt(m.get("loudness_range_db"), " dB", 1)),
        ("Raw clipped samples", f"{raw_clip if raw_clip is not None else '—'} (peak {_fmt(raw_peak, ' dBFS', 1)})"),
        ("Cough transients", _fmt(m.get("cough_count"), "", 0)),
    ]


def render_panel(
    bundle: dict[str, Any],
    out_path: Path,
    *,
    title: str = "Same line, two voices: calm Flash vs panic TTS",
    subtitle: str | None = None,
    indic_subtitle: bool = False,
) -> Path:
    """Render a 2000x1300 static comparison panel."""
    W, H = 2000, 1300
    img = Image.new("RGB", (W, H), hex_rgb(PALETTE["bg"]))
    draw = ImageDraw.Draw(img)
    flash = bundle["flash"]
    latest = bundle["latest"]
    comp = bundle["comparison"]

    # Header
    draw_pill(draw, (44, 30), "AAPDADRILL · VISUAL CONTRAST", load_font(16, "sans_bold"), PALETTE["accent"], PALETTE["ink"])
    draw.text((44, 72), title, font=load_font(42, "sans_bold"), fill=PALETTE["ink"])
    if subtitle is None:
        subtitle = f"Grease-fire alert, {bundle['language_code']} — “{latest['spoken_text']}”"
    sub_font = load_font(20, "indic" if indic_subtitle else "sans")
    sub_lines = wrap_text(draw, subtitle, sub_font, W - 120)
    sy = 128
    for line in sub_lines[:2]:
        draw.text((44, sy), line, font=sub_font, fill=PALETTE["muted"])
        sy += 28
    draw.text((W - 430, 34), "Training simulation only — Dial 112", font=load_font(16, "sans_bold"), fill=PALETTE["muted"])

    card_top = 196
    card_h = 408
    for idx, clip in enumerate((flash, latest)):
        top = card_top + idx * (card_h + 18)
        draw.rounded_rectangle([36, top, W - 36, top + card_h], radius=22, fill=hex_rgb(PALETTE["card"]), outline=hex_rgb(PALETTE["border"]), width=2)
        color = clip["color"]
        soft = clip["soft_color"]
        # Card header
        badge_text = (
            "BULBUL V4 FLASH · CALM BASELINE"
            if clip["key"] == "flash"
            else "SARVAM'S LATEST TTS MODEL · <shout> + [COUGH] + <fear>"
        )
        draw_pill(draw, (58, top + 18), badge_text, load_font(16, "sans_bold"), color, "#FFFFFF")
        meta = f"{clip['speaker']} · {clip['language_code']} · request_id {clip['request_id'] or '—'}"
        draw.text((58, top + 58), meta, font=load_font(15, "mono"), fill=PALETTE["muted"])
        # Waveform
        wf_box = (58, top + 92, 560, top + 330)
        draw.text((58, top + 78), "WAVEFORM · ▲ cough-like transient (heuristic)", font=load_font(13, "sans_bold"), fill=PALETTE["muted"])
        segments = speech_segments(clip["samples"], clip["sample_rate"])
        cough_times = [t["time_s"] for t in audio_dsp.detect_cough_transients(clip["samples"], clip["sample_rate"])]
        draw_waveform(draw, wf_box, clip["samples"], clip["sample_rate"], color, soft, segments, cough_times, clip["metrics"]["duration_s"])
        # Spectrogram
        spec_box = (590, top + 92, 1110, top + 330)
        draw.text((590, top + 78), "SPECTROGRAM (0–8 kHz)", font=load_font(13, "sans_bold"), fill=PALETTE["muted"])
        draw_spectrogram(img, spec_box, clip["samples"], clip["sample_rate"])
        draw = ImageDraw.Draw(img)
        # F0
        f0_box = (1140, top + 92, 1500, top + 330)
        draw.text((1140, top + 78), "PITCH (F0, Hz)", font=load_font(13, "sans_bold"), fill=PALETTE["muted"])
        f0_times, f0 = estimate_f0_track(clip["samples"], clip["sample_rate"])
        draw_f0_contour(draw, f0_box, f0_times, f0, color, clip["metrics"].get("median_f0_hz"), clip["metrics"]["duration_s"])
        # Metrics
        draw.text((1530, top + 78), "MEASURED", font=load_font(13, "sans_bold"), fill=PALETTE["muted"])
        draw_metric_rows(draw, (1530, top + 92, W - 58, top + 330), metric_rows_for_clip(clip), color)
        # Clipping strip
        strip_y = top + 348
        draw.rounded_rectangle([58, strip_y, W - 58, strip_y + 42], radius=12, fill="#FCFAF5", outline=PALETTE["grid"])
        clip_text = (
            f"Raw clipping: {clip.get('raw_clipped_samples')} sample(s) at peak {_fmt(clip.get('raw_peak_dbfs'), ' dBFS', 1)}"
            f" · true peak {_fmt(clip.get('raw_true_peak_dbtp'), ' dBTP', 2)}"
            f" → mastered {_fmt(clip.get('mastered_peak_dbtp'), ' dBTP', 1)}"
        )
        draw.text((76, strip_y + 11), clip_text, font=load_font(16, "sans_bold"), fill=PALETTE["ink"])
        draw.text((W - 330, strip_y + 11), f"source: {clip['source']}", font=load_font(14, "mono"), fill=PALETTE["muted"])

    # Bottom comparison section
    bottom_top = card_top + 2 * (card_h + 18) + 6
    draw.rounded_rectangle([36, bottom_top, W - 36, H - 24], radius=22, fill=hex_rgb(PALETTE["card"]), outline=hex_rgb(PALETTE["border"]), width=2)
    draw.text((58, bottom_top + 14), "SAME WORDS, DIFFERENT DELIVERY", font=load_font(17, "sans_bold"), fill=PALETTE["ink"])

    fm, lm = flash["metrics"], latest["metrics"]
    bars = [
        ("Duration (s)", fm.get("duration_s"), lm.get("duration_s"), 2),
        ("Median F0 (Hz)", fm.get("median_f0_hz"), lm.get("median_f0_hz"), 0),
        ("Pitch range (st)", fm.get("f0_range_semitones"), lm.get("f0_range_semitones"), 1),
        ("Pace (wpm)", fm.get("words_per_minute"), lm.get("words_per_minute"), 0),
        ("Loudness range (dB)", fm.get("loudness_range_db"), lm.get("loudness_range_db"), 1),
        ("Raw clipped samples", flash.get("raw_clipped_samples"), latest.get("raw_clipped_samples"), 0),
    ]
    bx0 = 58
    by0 = bottom_top + 46
    cell_w = 300
    cell_h = 74
    for i, (label, fv, lv, digits) in enumerate(bars):
        col = i % 3
        row = i // 3
        cx = bx0 + col * (cell_w + 16)
        cy = by0 + row * (cell_h + 8)
        draw.text((cx, cy), label, font=load_font(14, "sans_bold"), fill=PALETTE["muted"])
        max_v = max(float(fv or 0.0), float(lv or 0.0), 1e-6)
        bar_w = cell_w - 92
        for j, (val, color, tag) in enumerate(((fv, PALETTE["flash"], "Flash"), (lv, PALETTE["latest"], "Latest"))):
            ry = cy + 20 + j * 20
            draw.text((cx, ry - 2), tag, font=load_font(12), fill=color)
            draw.rounded_rectangle([cx + 52, ry, cx + 52 + bar_w, ry + 13], radius=6, fill="#F1ECE2")
            fill_w = int(bar_w * (float(val or 0.0) / max_v))
            if fill_w > 0:
                draw.rounded_rectangle([cx + 52, ry, cx + 52 + max(6, fill_w), ry + 13], radius=6, fill=hex_rgb(color))
            draw.text((cx + 52 + bar_w + 8, ry - 2), _fmt(val, "", digits), font=load_font(12, "sans_bold"), fill=PALETTE["ink"])

    # Read-this bullets
    rx = 1010
    ry = bottom_top + 46
    draw.text((rx, ry), "WHAT THE NUMBERS SAY", font=load_font(14, "sans_bold"), fill=PALETTE["muted"])
    bullets: list[str] = []
    if comp.get("duration_ratio"):
        bullets.append(f"Same {latest['metrics']['word_count']} words: latest TTS takes {comp['duration_ratio']:.2f}× longer ({latest['metrics']['duration_s']:.2f}s vs {flash['metrics']['duration_s']:.2f}s).")
    if comp.get("median_f0_delta_hz") is not None:
        bullets.append(f"Median pitch {latest['metrics']['median_f0_hz']:.0f} Hz vs {flash['metrics']['median_f0_hz']:.0f} Hz ({comp['median_f0_delta_hz']:+.0f} Hz).")
    if latest["metrics"].get("f0_range_semitones") is not None and flash["metrics"].get("f0_range_semitones") is not None:
        bullets.append(f"Pitch range {latest['metrics']['f0_range_semitones']:.1f} st vs {flash['metrics']['f0_range_semitones']:.1f} st; loudness range {latest['metrics']['loudness_range_db']:.1f} dB vs {flash['metrics']['loudness_range_db']:.1f} dB.")
    bullets.append(f"Raw clipped samples: {latest.get('raw_clipped_samples')} vs {flash.get('raw_clipped_samples')}; both mastered to {_fmt(latest.get('mastered_peak_dbtp'), ' dBTP', 1)}.")
    bullet_font = load_font(14)
    for i, bullet in enumerate(bullets):
        lines = wrap_text(draw, "• " + bullet, bullet_font, W - rx - 80)
        for line in lines[:2]:
            draw.text((rx, ry + 22 + i * 32), line, font=bullet_font, fill=PALETTE["ink"])
    draw.text(
        (58, H - 42),
        "Automated acoustic metrics, not a listening panel; different speakers per model. Training simulation only — follow certified local emergency protocols & dial 112.",
        font=load_font(13),
        fill=PALETTE["muted"],
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, optimize=True)
    return out_path


def render_gif(
    bundle: dict[str, Any],
    out_path: Path,
    *,
    duration_s: float = 15.0,
    fps: int = 5,
    size: tuple[int, int] = (1200, 800),
) -> Path:
    """Render a 15-second animated GIF: playhead sweep then summary card."""
    W, H = size
    flash = bundle["flash"]
    latest = bundle["latest"]
    comp = bundle["comparison"]
    max_dur = max(flash["metrics"]["duration_s"], latest["metrics"]["duration_s"])
    total_frames = int(round(duration_s * fps))
    sweep_frames = max(1, int(round(total_frames * 0.8)))
    frame_ms = int(round(1000.0 / fps))

    # Precompute envelopes and spectrograms
    def prep(clip: dict[str, Any]) -> dict[str, Any]:
        times, db = rms_envelope_db(clip["samples"], clip["sample_rate"], frame_ms=20.0, hop_ms=10.0)
        f0_times, f0 = estimate_f0_track(clip["samples"], clip["sample_rate"])
        spec_db = stft_magnitude_db(clip["samples"], clip["sample_rate"], nperseg=512, hop=128, max_freq_hz=8000.0)
        norm = np.clip((spec_db + 70.0) / 70.0, 0.0, 1.0)
        spec_rgb = colormap_rgb(norm[::-1, :])
        return {
            "times": times,
            "db": db,
            "f0_times": f0_times,
            "f0": f0,
            "spec_rgb": spec_rgb,
            "spec_frames": spec_rgb.shape[1],
            "spec_times": np.linspace(0.0, clip["metrics"]["duration_s"], spec_rgb.shape[1]),
        }

    prepped = {"flash": prep(flash), "latest": prep(latest)}
    frames: list[Image.Image] = []
    title_font = load_font(30, "sans_bold")
    sub_font = load_font(16)
    label_font = load_font(18, "sans_bold")
    small_font = load_font(14)
    mono_font = load_font(13, "mono")
    big_font = load_font(34, "sans_bold")

    for frame_idx in range(total_frames):
        img = Image.new("RGB", (W, H), hex_rgb(PALETTE["bg"]))
        draw = ImageDraw.Draw(img)
        draw_pill(draw, (28, 18), "AAPDADRILL · VISUAL CONTRAST", load_font(13, "sans_bold"), PALETTE["accent"], PALETTE["ink"])
        draw.text((28, 52), "Same line, two voices", font=title_font, fill=PALETTE["ink"])
        draw.text((28, 92), f"Grease-fire alert, {bundle['language_code']} — same words, calm Flash vs panic TTS", font=sub_font, fill=PALETTE["muted"])
        draw.text((W - 300, 22), "Training simulation only — Dial 112", font=load_font(12, "sans_bold"), fill=PALETTE["muted"])

        if frame_idx < sweep_frames:
            progress = frame_idx / max(1, sweep_frames - 1)
            play_t = progress * max_dur
            for row, clip in enumerate((flash, latest)):
                top = 132 + row * 300
                color = clip["color"]
                soft = clip["soft_color"]
                draw.rounded_rectangle([24, top, W - 24, top + 282], radius=18, fill=hex_rgb(PALETTE["card"]), outline=hex_rgb(PALETTE["border"]), width=2)
                badge = "BULBUL V4 FLASH · CALM" if clip["key"] == "flash" else "SARVAM'S LATEST TTS MODEL · PANIC"
                draw_pill(draw, (42, top + 14), badge, load_font(13, "sans_bold"), color, "#FFFFFF")
                draw.text((W - 360, top + 20), f"{clip['speaker']} · {clip['language_code']}", font=mono_font, fill=PALETTE["muted"])
                # Waveform strip
                wf = (42, top + 58, 720, top + 196)
                x0, y0, x1, y1 = wf
                mid = (y0 + y1) // 2
                draw.rectangle([x0, y0, x1, y1], fill="#FCFAF5", outline=PALETTE["grid"])
                for s, e in speech_segments(clip["samples"], clip["sample_rate"]):
                    sx0 = x0 + int(s / max_dur * (x1 - x0))
                    sx1 = x0 + int(e / max_dur * (x1 - x0))
                    draw.rectangle([sx0, y0 + 1, sx1, y1 - 1], fill=soft)
                draw.line([x0, mid, x1, mid], fill=PALETTE["grid"], width=1)
                arr = clip["samples"]
                cols = x1 - x0 - 2
                edges = np.linspace(0, arr.size, cols + 1).astype(int)
                peak = max(float(np.max(np.abs(arr))), 1e-6)
                for i in range(cols):
                    chunk = arr[edges[i] : max(edges[i] + 1, edges[i + 1])]
                    if chunk.size == 0:
                        continue
                    lo = float(np.min(chunk)) / peak
                    hi = float(np.max(chunk)) / peak
                    py0 = mid - int(hi * ((y1 - y0) * 0.44))
                    py1 = mid - int(lo * ((y1 - y0) * 0.44))
                    draw.line([x0 + 1 + i, py0, x0 + 1 + i, max(py1, py0 + 1)], fill=color, width=1)
                # Spectrogram reveal up to playhead
                sp = (748, top + 58, 1156, top + 196)
                p = prepped[clip["key"]]
                spec_img = Image.fromarray(p["spec_rgb"], mode="RGB").resize((sp[2] - sp[0], sp[3] - sp[1]), Image.BILINEAR)
                reveal = int((sp[2] - sp[0]) * min(1.0, play_t / max(clip["metrics"]["duration_s"], 1e-6)))
                if reveal > 0:
                    img.paste(spec_img.crop((0, 0, reveal, sp[3] - sp[1])), (sp[0], sp[1]))
                draw.rectangle([sp[0], sp[1], sp[2], sp[3]], outline=PALETTE["grid"])
                # Playhead
                px = x0 + int(min(1.0, play_t / max_dur) * (x1 - x0))
                draw.line([px, y0, px, y1], fill=PALETTE["ink"], width=3)
                # Live readouts
                idx = min(len(p["db"]) - 1, max(0, int(play_t / 0.01))) if len(p["db"]) else 0
                cur_db = float(p["db"][idx]) if len(p["db"]) else -120.0
                f0_idx = min(len(p["f0"]) - 1, max(0, int(play_t / 0.01))) if len(p["f0"]) else 0
                cur_f0 = float(p["f0"][f0_idx]) if len(p["f0"]) else 0.0
                draw.text((42, top + 208), f"t = {min(play_t, clip['metrics']['duration_s']):.2f}s / {clip['metrics']['duration_s']:.2f}s", font=label_font, fill=PALETTE["ink"])
                draw.text((260, top + 210), f"RMS {cur_db:.1f} dB", font=small_font, fill=PALETTE["muted"])
                draw.text((430, top + 210), f"F0 {cur_f0:.0f} Hz" if cur_f0 > 0 else "F0 —", font=small_font, fill=PALETTE["muted"])
                draw.text((600, top + 210), f"LUFS {clip['metrics']['lufs']:.1f} · {clip['metrics']['words_per_minute']:.0f} wpm", font=small_font, fill=PALETTE["muted"])
                draw.text((42, top + 238), f"median F0 {_fmt(clip['metrics'].get('median_f0_hz'), ' Hz', 0)} · range {_fmt(clip['metrics'].get('f0_range_semitones'), ' st', 1)} · raw clipped {clip.get('raw_clipped_samples')}", font=small_font, fill=PALETTE["muted"])
            draw.text((W // 2 - 130, H - 42), f"elapsed {frame_idx / fps:4.1f}s / {duration_s:.0f}s", font=mono_font, fill=PALETTE["muted"])
        else:
            # Summary card
            draw.rounded_rectangle([24, 132, W - 24, H - 64], radius=22, fill=hex_rgb(PALETTE["card"]), outline=hex_rgb(PALETTE["border"]), width=2)
            draw.text((56, 160), "Same words. Different nervous system.", font=big_font, fill=PALETTE["ink"])
            rows = [
                ("Duration", f"{flash['metrics']['duration_s']:.2f}s", f"{latest['metrics']['duration_s']:.2f}s", f"{comp.get('duration_ratio') or 0:.2f}×"),
                ("Median pitch", f"{_fmt(flash['metrics'].get('median_f0_hz'), ' Hz', 0)}", f"{_fmt(latest['metrics'].get('median_f0_hz'), ' Hz', 0)}", f"{comp.get('median_f0_delta_hz') or 0:+.0f} Hz"),
                ("Pitch range", f"{_fmt(flash['metrics'].get('f0_range_semitones'), ' st', 1)}", f"{_fmt(latest['metrics'].get('f0_range_semitones'), ' st', 1)}", f"{comp.get('f0_range_delta_semitones') or 0:+.1f} st"),
                ("Pace", f"{flash['metrics']['words_per_minute']:.0f} wpm", f"{latest['metrics']['words_per_minute']:.0f} wpm", f"{comp.get('wpm_delta') or 0:+.0f} wpm"),
                ("Loudness range", f"{flash['metrics']['loudness_range_db']:.1f} dB", f"{latest['metrics']['loudness_range_db']:.1f} dB", f"{comp.get('loudness_range_delta_db') or 0:+.1f} dB"),
                ("Raw clipped samples", f"{flash.get('raw_clipped_samples')}", f"{latest.get('raw_clipped_samples')}", f"{comp.get('raw_clipped_samples_delta') or 0:+.0f}"),
            ]
            hy = 232
            draw.text((56, hy), "METRIC", font=load_font(14, "sans_bold"), fill=PALETTE["muted"])
            draw.text((430, hy), "BULBUL V4 FLASH", font=load_font(14, "sans_bold"), fill=PALETTE["flash"])
            draw.text((700, hy), "SARVAM'S LATEST TTS MODEL", font=load_font(14, "sans_bold"), fill=PALETTE["latest"])
            draw.text((1010, hy), "DELTA", font=load_font(14, "sans_bold"), fill=PALETTE["muted"])
            for i, (label, fv, lv, dv) in enumerate(rows):
                ry = 272 + i * 62
                draw.line([56, ry - 10, W - 56, ry - 10], fill=PALETTE["grid"], width=1)
                draw.text((56, ry + 6), label, font=label_font, fill=PALETTE["ink"])
                draw.text((430, ry + 6), fv, font=label_font, fill=PALETTE["flash"])
                draw.text((700, ry + 6), lv, font=label_font, fill=PALETTE["latest"])
                draw.text((1010, ry + 6), dv, font=label_font, fill=PALETTE["ink"])
            draw.text((56, H - 150), f"Flash request_id {flash['request_id'] or '—'}", font=mono_font, fill=PALETTE["muted"])
            draw.text((56, H - 128), f"Latest TTS request_id {latest['request_id'] or '—'}", font=mono_font, fill=PALETTE["muted"])
            draw.text((56, H - 100), "Automated acoustic metrics, not a listening panel. Both clips mastered to -1.0 dBTP.", font=small_font, fill=PALETTE["muted"])
        frames.append(img)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    pal_frames = [f.convert("P", palette=Image.ADAPTIVE, colors=128) for f in frames]
    pal_frames[0].save(
        out_path,
        save_all=True,
        append_images=pal_frames[1:],
        duration=frame_ms,
        loop=0,
        optimize=True,
    )
    return out_path


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------


def sanitize_payload(payload: Any, settings) -> Any:
    return json.loads(settings.sanitize(json.dumps(payload, ensure_ascii=False)))


def serialize_bundle(bundle: dict[str, Any]) -> dict[str, Any]:
    def clip_public(clip: dict[str, Any]) -> dict[str, Any]:
        return {
            "key": clip["key"],
            "label": clip["label"],
            "model_label": clip["model_label"],
            "speaker": clip["speaker"],
            "language_code": clip["language_code"],
            "request_id": clip["request_id"],
            "prompt_text": clip["prompt_text"],
            "spoken_text": clip["spoken_text"],
            "raw_peak_dbfs": clip["raw_peak_dbfs"],
            "raw_clipped_samples": clip["raw_clipped_samples"],
            "raw_true_peak_dbtp": clip["raw_true_peak_dbtp"],
            "mastered_peak_dbtp": clip["mastered_peak_dbtp"],
            "source": clip["source"],
            "metrics": clip["metrics"],
        }

    return {
        "drill_id": bundle["drill_id"],
        "language_code": bundle["language_code"],
        "flash": clip_public(bundle["flash"]),
        "latest": clip_public(bundle["latest"]),
        "comparison": bundle["comparison"],
    }


async def run(args: argparse.Namespace) -> int:
    settings = get_settings()
    fixtures = load_drills_fixture()
    languages = [code.strip() for code in args.languages.split(",") if code.strip()]
    audio_dir = Path(args.audio_dir) if args.audio_dir else AUDIO_DIR
    out_dir = Path(args.out_dir) if args.out_dir else OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    audio_dir.mkdir(parents=True, exist_ok=True)

    results: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model_label": PUBLIC_MODEL_LABEL,
        "flash_model_label": FLASH_MODEL_LABEL,
        "method": "same spoken line rendered by both models; mastered WAVs analyzed with NumPy DSP",
        "languages": {},
    }
    for language_code in languages:
        specs = fixture_clip_specs(fixtures, args.drill, language_code)
        latest_prompt = specs["latest"].get("prompt_text") or ""
        same_line_text = strip_tts_tags(latest_prompt)
        flash_meta = load_cached_flash_same_line(args.drill, language_code, audio_dir)
        if flash_meta is None and args.live and settings.live_enabled:
            speaker = specs["flash"].get("speaker") or "shubh_enhi_ads"
            print(f"[visual-contrast] live Flash same-line call for {args.drill} {language_code} ({speaker})...", flush=True)
            try:
                flash_meta = await fetch_flash_same_line(
                    settings,
                    text=same_line_text,
                    language_code=language_code,
                    speaker=speaker,
                    drill_id=args.drill,
                    audio_dir=audio_dir,
                )
            except Exception as exc:  # noqa: BLE001
                print(f"[visual-contrast] live Flash call failed: {settings.sanitize(str(exc))}", flush=True)
                flash_meta = None
        if flash_meta is None:
            print(f"[visual-contrast] using existing Flash fixture for {language_code} (paraphrase, not same line)", flush=True)
        bundle = build_language_bundle(
            fixtures=fixtures,
            drill_id=args.drill,
            language_code=language_code,
            flash_same_line=flash_meta,
            audio_dir=audio_dir,
        )
        results["languages"][language_code] = serialize_bundle(bundle)
        panel_path = out_dir / ("contrast-panel.png" if language_code == "en-IN" else f"contrast-panel-{language_code.split('-')[0]}.png")
        subtitle = None
        indic = False
        if language_code != "en-IN":
            subtitle = f"{language_code} — “{bundle['latest']['spoken_text']}”"
            indic = True
        render_panel(bundle, panel_path, subtitle=subtitle, indic_subtitle=indic)
        print(f"[visual-contrast] wrote {panel_path.relative_to(ROOT)}", flush=True)
        if language_code == "en-IN":
            gif_path = out_dir / "contrast.gif"
            render_gif(bundle, gif_path, duration_s=args.gif_seconds, fps=args.gif_fps)
            print(f"[visual-contrast] wrote {gif_path.relative_to(ROOT)} ({gif_path.stat().st_size / 1024:.0f} KB)", flush=True)

    results = sanitize_payload(results, settings)
    metrics_json = json.dumps(results, ensure_ascii=False, indent=2)
    metrics_path = out_dir / "metrics.json"
    metrics_path.write_text(metrics_json, encoding="utf-8")
    print(f"[visual-contrast] wrote {metrics_path.relative_to(ROOT)}", flush=True)
    if out_dir.resolve() == OUT_DIR.resolve():
        fixture_metrics_path = FIXTURES_DIR / "visual_contrast_metrics.json"
        fixture_metrics_path.write_text(metrics_json, encoding="utf-8")
        print(f"[visual-contrast] wrote {fixture_metrics_path.relative_to(ROOT)}", flush=True)
    for language_code, bundle in results["languages"].items():
        f, l = bundle["flash"], bundle["latest"]
        print(
            f"  {language_code}: Flash {f['metrics']['duration_s']}s / {f['metrics'].get('median_f0_hz')} Hz / "
            f"{f['metrics']['words_per_minute']} wpm vs Latest {l['metrics']['duration_s']}s / "
            f"{l['metrics'].get('median_f0_hz')} Hz / {l['metrics']['words_per_minute']} wpm"
        )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render the AapdaDrill visual emotional contrast artifact.")
    parser.add_argument("--live", action="store_true", help="Fetch same-line Bulbul v4 Flash clips when not cached.")
    parser.add_argument("--drill", default="grease-fire")
    parser.add_argument("--languages", default="en-IN,hi-IN")
    parser.add_argument("--out-dir", default=None)
    parser.add_argument("--audio-dir", default=None)
    parser.add_argument("--gif-seconds", type=float, default=15.0)
    parser.add_argument("--gif-fps", type=int, default=5)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return asyncio.run(run(args))


if __name__ == "__main__":
    raise SystemExit(main())
