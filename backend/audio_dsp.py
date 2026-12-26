"""Audio DSP for AapdaDrill.

Measures raw 24 kHz PCM clipping (the ``warnings: []`` blind spot), detects
cough-like broadband transients, and masters playback audio to -1.0 dBTP.
"""
from __future__ import annotations

import io
import math
import struct
import wave
from typing import Any

import numpy as np

CLIP_THRESHOLD = 0.999
COUGH_MIN_SCORE = 0.55
TARGET_DBTP = -1.0


def _parse_riff_wav(data: bytes) -> tuple[np.ndarray, int]:
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError("Not a RIFF/WAVE file")
    pos = 12
    fmt: bytes | None = None
    pcm: bytes | None = None
    while pos + 8 <= len(data):
        chunk_id = data[pos : pos + 4]
        chunk_size = struct.unpack("<I", data[pos + 4 : pos + 8])[0]
        body = data[pos + 8 : pos + 8 + chunk_size]
        if chunk_id == b"fmt ":
            fmt = body
        elif chunk_id == b"data":
            pcm = body
        pos += 8 + chunk_size + (chunk_size % 2)
    if fmt is None or pcm is None or len(fmt) < 16:
        raise ValueError("Missing fmt or data chunk")
    audio_format, channels, sample_rate, _, _, bits = struct.unpack("<HHIIHH", fmt[:16])
    if audio_format == 3 and bits == 32:
        arr = np.frombuffer(pcm, dtype="<f4").astype(np.float32)
    elif audio_format == 1 and bits == 16:
        arr = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
    elif audio_format == 1 and bits == 8:
        arr = (np.frombuffer(pcm, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif audio_format == 1 and bits == 24:
        raw = np.frombuffer(pcm, dtype=np.uint8)
        raw = raw[: (raw.size // 3) * 3].reshape(-1, 3)
        vals = (
            raw[:, 0].astype(np.int32)
            | (raw[:, 1].astype(np.int32) << 8)
            | (raw[:, 2].astype(np.int8).astype(np.int32) << 16)
        )
        arr = vals.astype(np.float32) / 8388608.0
    elif audio_format == 1 and bits == 32:
        arr = np.frombuffer(pcm, dtype="<i4").astype(np.float32) / 2147483648.0
    else:
        raise ValueError(f"Unsupported WAV format={audio_format} bits={bits}")
    if channels > 1:
        arr = arr.reshape(-1, channels).mean(axis=1)
    return arr.astype(np.float32), int(sample_rate)


def read_wav_bytes(data: bytes) -> tuple[np.ndarray, int]:
    """Decode WAV bytes to mono float32 samples in [-1, 1] and sample rate."""
    try:
        with wave.open(io.BytesIO(data), "rb") as wav:
            channels = wav.getnchannels()
            width = wav.getsampwidth()
            rate = wav.getframerate()
            frames = wav.readframes(wav.getnframes())
        if width == 2:
            arr = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
        elif width == 1:
            arr = (np.frombuffer(frames, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
        elif width == 3:
            raw = np.frombuffer(frames, dtype=np.uint8)
            raw = raw[: (raw.size // 3) * 3].reshape(-1, 3)
            vals = (
                raw[:, 0].astype(np.int32)
                | (raw[:, 1].astype(np.int32) << 8)
                | (raw[:, 2].astype(np.int8).astype(np.int32) << 16)
            )
            arr = vals.astype(np.float32) / 8388608.0
        elif width == 4:
            arr = np.frombuffer(frames, dtype="<i4").astype(np.float32) / 2147483648.0
        else:
            raise ValueError(f"Unsupported WAV sample width: {width}")
        if channels > 1:
            arr = arr.reshape(-1, channels).mean(axis=1)
        return arr.astype(np.float32), int(rate)
    except (wave.Error, EOFError):
        return _parse_riff_wav(data)


def write_wav_bytes(samples: np.ndarray, sample_rate: int = 24000) -> bytes:
    """Encode mono float samples to 16-bit PCM WAV bytes."""
    arr = np.asarray(samples, dtype=np.float64)
    arr = np.clip(arr, -1.0, 1.0)
    pcm = np.round(arr * 32767.0).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(int(sample_rate))
        wav.writeframes(pcm.tobytes())
    return buf.getvalue()


def wav_duration_s(data: bytes) -> float:
    samples, rate = read_wav_bytes(data)
    return float(samples.size) / float(rate) if rate else 0.0


def true_peak_dbtp(
    samples: np.ndarray,
    sample_rate: int = 24000,
    oversample: int = 4,
    chunk_s: float = 8.0,
) -> float:
    """Estimate true peak (dBTP) via 4x FFT oversampling in overlapping chunks."""
    arr = np.asarray(samples, dtype=np.float32)
    if arr.size == 0:
        return -120.0
    peak = float(np.max(np.abs(arr)))
    chunk = max(2048, int(chunk_s * sample_rate))
    if arr.size <= chunk:
        chunks = [arr]
    else:
        hop = chunk // 2
        chunks = [arr[i : i + chunk] for i in range(0, arr.size, hop)]
    for part in chunks:
        n = part.size
        if n < 16:
            continue
        spec = np.fft.rfft(part.astype(np.float64))
        m = n * oversample
        padded = np.zeros(m // 2 + 1, dtype=np.complex128)
        padded[: spec.size] = spec
        up = np.fft.irfft(padded, n=m) * oversample
        peak = max(peak, float(np.max(np.abs(up))))
    return 20.0 * math.log10(max(peak, 1e-9))


def _frame_signal(samples: np.ndarray, frame_len: int, hop: int) -> np.ndarray:
    if samples.size < frame_len or frame_len <= 0 or hop <= 0:
        return np.empty((0, frame_len), dtype=np.float32)
    count = 1 + (samples.size - frame_len) // hop
    idx = np.arange(count)[:, None] * hop + np.arange(frame_len)[None, :]
    return samples[idx]


def detect_cough_transients(samples: np.ndarray, sample_rate: int) -> list[dict[str, Any]]:
    """Detect cough-like broadband transients (sharp onset, fast decay, noisy burst).

    This is an acoustic heuristic, not a human listening test: it flags short
    high-flatness, high-zero-crossing bursts with a sharp energy rise and decay.
    """
    frame_len = max(16, int(0.02 * sample_rate))
    hop = max(8, int(0.01 * sample_rate))
    frames = _frame_signal(samples, frame_len, hop)
    if frames.shape[0] < 5:
        return []
    rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1) + 1e-12)
    db = 20.0 * np.log10(rms + 1e-9)
    smooth = np.convolve(db, np.ones(3) / 3.0, mode="same")
    n = smooth.size
    candidates: list[dict[str, Any]] = []
    for i in range(2, n - 2):
        if smooth[i] < -34.0:
            continue
        if not (smooth[i] >= smooth[i - 1] and smooth[i] >= smooth[i + 1]):
            continue
        pre = smooth[max(0, i - 4) : i]
        post = smooth[i + 1 : min(n, i + 32)]
        if pre.size == 0 or post.size == 0:
            continue
        rise = float(smooth[i] - np.min(pre))
        decay = float(smooth[i] - np.min(post))
        if rise < 8.0 or decay < 6.0:
            continue
        w0 = max(0, (i - 2) * hop)
        w1 = min(samples.size, (i + 16) * hop + frame_len)
        burst = samples[w0:w1].astype(np.float64)
        if burst.size < frame_len:
            continue
        window = np.hanning(burst.size)
        spec = np.abs(np.fft.rfft(burst * window)) ** 2 + 1e-12
        flatness = float(np.exp(np.mean(np.log(spec))) / np.mean(spec))
        sign_changes = np.count_nonzero(np.diff(np.signbit(burst)))
        zcr = float(sign_changes / max(1, burst.size - 1))
        score = 0.0
        if flatness >= 0.30:
            score += 0.35
        elif flatness >= 0.18:
            score += 0.25
        elif flatness >= 0.10:
            score += 0.10
        if zcr >= 0.10:
            score += 0.25
        elif zcr >= 0.06:
            score += 0.15
        if rise >= 14.0:
            score += 0.20
        elif rise >= 10.0:
            score += 0.10
        if decay >= 12.0:
            score += 0.20
        elif decay >= 8.0:
            score += 0.10
        if smooth[i] >= -18.0:
            score += 0.10
        candidates.append(
            {
                "time_s": round(w0 / sample_rate, 3),
                "peak_db": round(float(smooth[i]), 2),
                "rise_db": round(rise, 2),
                "decay_db": round(decay, 2),
                "flatness": round(flatness, 3),
                "zcr": round(zcr, 3),
                "duration_ms": round((w1 - w0) / sample_rate * 1000.0, 1),
                "score": round(min(1.0, score), 3),
            }
        )
    merged: list[dict[str, Any]] = []
    for cand in sorted(candidates, key=lambda c: c["time_s"]):
        if merged and cand["time_s"] - merged[-1]["time_s"] < 0.22:
            if cand["score"] > merged[-1]["score"]:
                merged[-1] = cand
        else:
            merged.append(cand)
    return merged


def _biquad_mag(freqs: np.ndarray, sample_rate: int, f0: float, q: float, gain_db: float, shelf: bool) -> np.ndarray:
    a = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * np.pi * f0 / sample_rate
    alpha = np.sin(w0) / (2.0 * q)
    if shelf:
        b0 = a * ((a + 1) + (a - 1) * np.cos(w0) + 2 * np.sqrt(a) * alpha)
        b1 = -2 * a * ((a - 1) + (a + 1) * np.cos(w0))
        b2 = a * ((a + 1) + (a - 1) * np.cos(w0) - 2 * np.sqrt(a) * alpha)
        a0 = (a + 1) - (a - 1) * np.cos(w0) + 2 * np.sqrt(a) * alpha
        a1 = 2 * ((a - 1) - (a + 1) * np.cos(w0))
        a2 = (a + 1) - (a - 1) * np.cos(w0) - 2 * np.sqrt(a) * alpha
    else:
        b0 = (1 + np.cos(w0)) / 2.0
        b1 = -(1 + np.cos(w0))
        b2 = (1 + np.cos(w0)) / 2.0
        a0 = 1 + alpha
        a1 = -2 * np.cos(w0)
        a2 = 1 - alpha
    z = np.exp(-1j * 2.0 * np.pi * freqs / sample_rate)
    num = b0 + b1 * z + b2 * z * z
    den = a0 + a1 * z + a2 * z * z
    return np.abs(num / den)


def _k_weight_mag(freqs: np.ndarray, sample_rate: int) -> np.ndarray:
    shelf = _biquad_mag(freqs, sample_rate, 1681.974450955533, 0.7071752369554196, 3.999843853973347, True)
    highpass = _biquad_mag(freqs, sample_rate, 38.13547087602444, 0.5003270373238773, 0.0, False)
    return shelf * highpass


def approx_lufs(samples: np.ndarray, sample_rate: int) -> float:
    """Approximate integrated loudness (BS.1770-style K-weighting + gating)."""
    arr = np.asarray(samples, dtype=np.float64)
    if arr.size == 0:
        return -120.0
    block = max(256, int(0.4 * sample_rate))
    hop = max(128, int(0.1 * sample_rate))
    if arr.size < block:
        blocks = [arr]
    else:
        blocks = [arr[i : i + block] for i in range(0, arr.size - block + 1, hop)]
    powers: list[float] = []
    for part in blocks:
        n = part.size
        if n < 16:
            continue
        freqs = np.fft.rfftfreq(n, d=1.0 / sample_rate)
        spec = np.fft.rfft(part)
        weight = _k_weight_mag(freqs, sample_rate)
        weighted = (np.abs(spec) * weight) ** 2
        if n % 2 == 0:
            total = weighted[0] + 2.0 * np.sum(weighted[1:-1]) + weighted[-1]
        else:
            total = weighted[0] + 2.0 * np.sum(weighted[1:])
        powers.append(float(total / (n * n)))
    if not powers:
        return -120.0
    p = np.array(powers, dtype=np.float64)
    loud = -0.691 + 10.0 * np.log10(np.maximum(p, 1e-12))
    mask = loud > -70.0
    if not np.any(mask):
        return -120.0
    ungated = -0.691 + 10.0 * np.log10(max(float(np.mean(p[mask])), 1e-12))
    mask2 = mask & (loud > ungated - 10.0)
    if not np.any(mask2):
        mask2 = mask
    return float(-0.691 + 10.0 * np.log10(max(float(np.mean(p[mask2])), 1e-12)))


def breathy_segments(
    samples: np.ndarray,
    sample_rate: int,
    min_duration_s: float = 0.15,
) -> list[dict[str, float]]:
    """Find low-harmonicity breathy/noisy bursts (cough-like in context)."""
    arr = np.asarray(samples, dtype=np.float32)
    frame_len = max(16, int(0.05 * sample_rate))
    hop = max(8, int(0.025 * sample_rate))
    if arr.size < frame_len:
        return []
    segments: list[dict[str, float]] = []
    start: float | None = None
    last_t = 0.0
    for i in range(0, arr.size - frame_len + 1, hop):
        seg = arr[i : i + frame_len].astype(np.float64)
        t = i / sample_rate
        last_t = t
        rms = 20.0 * math.log10(max(float(np.sqrt(np.mean(seg**2))), 1e-9))
        is_breathy = False
        if -42.0 <= rms <= -15.0:
            zcr = float(np.mean(np.abs(np.diff(np.signbit(seg)))))
            spec = np.abs(np.fft.rfft(seg * np.hanning(seg.size))) ** 2 + 1e-12
            flatness = float(np.exp(np.mean(np.log(spec))) / np.mean(spec))
            x = seg - seg.mean()
            denom = float(np.dot(x, x)) + 1e-12
            ac = np.correlate(x, x, mode="full")[x.size - 1 :] / denom
            min_lag = max(1, int(sample_rate / 500))
            max_lag = max(min_lag + 1, int(sample_rate / 60))
            harmonicity = float(np.max(ac[min_lag:max_lag])) if max_lag <= ac.size else 0.0
            is_breathy = zcr > 0.12 and 0.025 < flatness < 0.22 and harmonicity < 0.35
        if is_breathy and start is None:
            start = t
        elif not is_breathy and start is not None:
            duration = t - start
            if duration >= min_duration_s:
                segments.append({"start_s": round(start, 3), "duration_s": round(duration, 3)})
            start = None
    if start is not None:
        duration = last_t + frame_len / sample_rate - start
        if duration >= min_duration_s:
            segments.append({"start_s": round(start, 3), "duration_s": round(duration, 3)})
    return segments


def analyze_pcm(samples: np.ndarray, sample_rate: int) -> dict[str, Any]:
    arr = np.asarray(samples, dtype=np.float32)
    if arr.size == 0:
        return {
            "sample_rate": int(sample_rate),
            "duration_s": 0.0,
            "raw_peak_dbfs": -120.0,
            "raw_rms_dbfs": -120.0,
            "raw_clipped_samples": 0,
            "raw_clipped_runs": 0,
            "max_clipped_run": 0,
            "true_peak_dbtp": -120.0,
            "cough_transients": [],
            "cough_count": 0,
            "cough_detected": False,
            "speech_ratio": 0.0,
        }
    peak = float(np.max(np.abs(arr)))
    rms = float(np.sqrt(np.mean(arr.astype(np.float64) ** 2)))
    clipped = np.abs(arr) >= CLIP_THRESHOLD
    clipped_samples = int(np.count_nonzero(clipped))
    padded = np.concatenate(([0], clipped.astype(np.int8), [0]))
    diff = np.diff(padded)
    starts = np.flatnonzero(diff == 1)
    ends = np.flatnonzero(diff == -1)
    lengths = ends - starts
    clipped_runs = int(np.count_nonzero(lengths >= 3))
    max_run = int(lengths.max()) if lengths.size else 0
    transients = detect_cough_transients(arr, sample_rate)
    strong = [t for t in transients if t["score"] >= COUGH_MIN_SCORE]
    frame_len = max(16, int(0.02 * sample_rate))
    hop = max(8, int(0.01 * sample_rate))
    frames = _frame_signal(arr, frame_len, hop)
    if frames.shape[0]:
        frms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1) + 1e-12)
        fdb = 20.0 * np.log10(frms + 1e-9)
        speech_ratio = float(np.mean(fdb > -45.0))
    else:
        speech_ratio = 0.0
    return {
        "sample_rate": int(sample_rate),
        "duration_s": round(arr.size / float(sample_rate), 3),
        "raw_peak_dbfs": round(20.0 * math.log10(max(peak, 1e-9)), 2),
        "raw_rms_dbfs": round(20.0 * math.log10(max(rms, 1e-9)), 2),
        "raw_clipped_samples": clipped_samples,
        "raw_clipped_runs": clipped_runs,
        "max_clipped_run": max_run,
        "true_peak_dbtp": round(true_peak_dbtp(arr, sample_rate), 2),
        "cough_transients": transients,
        "cough_count": len(strong),
        "cough_detected": len(strong) >= 1,
        "speech_ratio": round(speech_ratio, 3),
    }


def master_to_dbtp(
    samples: np.ndarray,
    sample_rate: int,
    target_dbtp: float = TARGET_DBTP,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Peak-normalize to target true peak (default -1.0 dBTP) for safe playback."""
    arr = np.asarray(samples, dtype=np.float64)
    raw_tp = true_peak_dbtp(arr.astype(np.float32), sample_rate)
    peak_lin = 10.0 ** (raw_tp / 20.0)
    target_lin = 10.0 ** (target_dbtp / 20.0)
    if peak_lin <= 1e-9:
        mastered = np.zeros_like(arr)
        gain_db = 0.0
    else:
        gain = target_lin / peak_lin
        mastered = arr * gain
        tp2 = true_peak_dbtp(mastered.astype(np.float32), sample_rate)
        if tp2 > target_dbtp + 0.01:
            mastered = mastered * (target_lin / (10.0 ** (tp2 / 20.0)))
        mastered = np.clip(mastered, -1.0, 1.0)
        gain_db = 20.0 * math.log10(gain)
    mastered_f32 = mastered.astype(np.float32)
    peak_out = float(np.max(np.abs(mastered_f32))) if mastered_f32.size else 0.0
    rms_out = float(np.sqrt(np.mean(mastered_f32.astype(np.float64) ** 2))) if mastered_f32.size else 0.0
    info = {
        "target_dbtp": target_dbtp,
        "raw_true_peak_dbtp": round(raw_tp, 2),
        "gain_db": round(gain_db, 2),
        "mastered_peak_dbtp": round(true_peak_dbtp(mastered_f32, sample_rate), 2),
        "mastered_peak_dbfs": round(20.0 * math.log10(max(peak_out, 1e-9)), 2),
        "mastered_rms_dbfs": round(20.0 * math.log10(max(rms_out, 1e-9)), 2),
        "mastered_lufs": round(approx_lufs(mastered_f32, sample_rate), 2),
    }
    return mastered_f32, info


def analyze_wav_bytes(data: bytes) -> dict[str, Any]:
    samples, sample_rate = read_wav_bytes(data)
    return analyze_pcm(samples, sample_rate)


def master_wav_bytes(
    data: bytes,
    target_dbtp: float = TARGET_DBTP,
) -> tuple[bytes, dict[str, Any], dict[str, Any]]:
    """Analyze raw WAV, master to target dBTP, and return (mastered_wav, analysis, master_info)."""
    samples, sample_rate = read_wav_bytes(data)
    analysis = analyze_pcm(samples, sample_rate)
    mastered, info = master_to_dbtp(samples, sample_rate, target_dbtp)
    return write_wav_bytes(mastered, sample_rate), analysis, info
