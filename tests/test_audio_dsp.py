from __future__ import annotations

import numpy as np

from backend import audio_dsp


def _tone(freq: float = 440.0, duration_s: float = 0.5, sr: int = 24000, amp: float = 0.5) -> np.ndarray:
    t = np.arange(int(sr * duration_s)) / sr
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def test_raw_pcm_clipping_detector_counts_consecutive_full_scale_samples():
    samples = _tone(amp=0.5)
    samples[1000:1005] = 1.0
    samples[2000:2003] = -1.0
    wav = audio_dsp.write_wav_bytes(samples, 24000)
    analysis = audio_dsp.analyze_wav_bytes(wav)
    assert analysis["raw_clipped_samples"] >= 8
    assert analysis["raw_clipped_runs"] >= 2
    assert analysis["max_clipped_run"] >= 5
    assert analysis["raw_peak_dbfs"] >= -0.1


def test_master_to_dbtp_normalizes_loud_clipped_audio_to_minus_one_dbtp():
    samples = _tone(amp=1.0)
    samples[500:520] = 1.0
    wav = audio_dsp.write_wav_bytes(samples, 24000)
    mastered_wav, analysis, info = audio_dsp.master_wav_bytes(wav, target_dbtp=-1.0)
    assert analysis["raw_clipped_samples"] >= 20
    assert info["mastered_peak_dbtp"] <= -0.9
    assert info["mastered_peak_dbfs"] <= -1.0
    assert info["mastered_lufs"] < 0.0
    mastered_analysis = audio_dsp.analyze_wav_bytes(mastered_wav)
    assert mastered_analysis["raw_clipped_samples"] == 0


def test_true_peak_oversampling_is_at_least_sample_peak():
    samples = _tone(freq=11000.0, duration_s=0.2, amp=0.9)
    sample_peak_db = 20 * np.log10(float(np.max(np.abs(samples))))
    tp = audio_dsp.true_peak_dbtp(samples, 24000)
    assert tp >= sample_peak_db - 0.05


def test_breathy_segments_detects_noisy_burst():
    sr = 24000
    rng = np.random.default_rng(7)
    silence = np.zeros(int(0.3 * sr), dtype=np.float32)
    raw = rng.standard_normal(int(0.35 * sr))
    filtered = np.convolve(raw, np.ones(8) / 8.0, mode="same")
    noise = (0.35 * filtered / max(1e-6, float(np.max(np.abs(filtered))))).astype(np.float32)
    samples = np.concatenate([silence, noise, silence])
    segments = audio_dsp.breathy_segments(samples, sr)
    assert len(segments) >= 1
    assert segments[0]["duration_s"] >= 0.15


def test_wav_roundtrip_preserves_duration_and_rate():
    samples = _tone(duration_s=0.25)
    wav = audio_dsp.write_wav_bytes(samples, 24000)
    decoded, rate = audio_dsp.read_wav_bytes(wav)
    assert rate == 24000
    assert abs(decoded.size / rate - 0.25) < 0.01
