from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

from backend import audio_dsp
from scripts import visual_contrast as vc

SR = 24000


def _tone(freq: float, seconds: float, amp: float = 0.4, sr: int = SR) -> np.ndarray:
    t = np.arange(int(sr * seconds)) / sr
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _silence(seconds: float, sr: int = SR) -> np.ndarray:
    return np.zeros(int(sr * seconds), dtype=np.float32)


def _speech_like(seconds: float = 1.2, sr: int = SR) -> np.ndarray:
    t = np.arange(int(sr * seconds)) / sr
    f0 = 140.0 + 40.0 * np.sin(2 * np.pi * 2.0 * t)
    phase = 2 * np.pi * np.cumsum(f0) / sr
    sig = 0.35 * np.sin(phase) + 0.2 * np.sin(2 * phase) + 0.1 * np.sin(3 * phase)
    env = np.where((t % 0.4) < 0.28, 1.0, 0.05)
    return (sig * env).astype(np.float32)


def _bundle(tmp_path: Path) -> dict:
    flash_wav = tmp_path / "flash.wav"
    latest_wav = tmp_path / "latest.wav"
    flash_wav.write_bytes(audio_dsp.write_wav_bytes(_speech_like(1.0), SR))
    latest_wav.write_bytes(audio_dsp.write_wav_bytes(_speech_like(1.4) * 0.9, SR))
    flash = vc.build_clip_bundle(
        key="flash",
        label="Bulbul v4 Flash",
        model_label="Bulbul v4 Flash",
        speaker="shubh_enhi_ads",
        language_code="en-IN",
        wav_path=flash_wav,
        request_id="req-flash",
        prompt_text="Turn off the stove and cover the pan with a metal lid",
        raw_peak_dbfs=-0.1,
        raw_clipped_samples=0,
        raw_true_peak_dbtp=-0.05,
        mastered_peak_dbtp=-1.0,
        source="test",
        color=vc.PALETTE["flash"],
        soft_color=vc.PALETTE["flash_soft"],
    )
    latest = vc.build_clip_bundle(
        key="latest",
        label="Sarvam's latest TTS model",
        model_label="Sarvam's latest TTS model",
        speaker="varun_en_suspense",
        language_code="en-IN",
        wav_path=latest_wav,
        request_id="req-latest",
        prompt_text="<shout>Turn off the stove and cover the pan with a metal lid</shout> [COUGH]",
        raw_peak_dbfs=0.0,
        raw_clipped_samples=2,
        raw_true_peak_dbtp=0.2,
        mastered_peak_dbtp=-1.0,
        source="test",
        color=vc.PALETTE["latest"],
        soft_color=vc.PALETTE["latest_soft"],
    )
    return {
        "drill_id": "grease-fire",
        "language_code": "en-IN",
        "flash": flash,
        "latest": latest,
        "comparison": vc.comparison_summary(flash["metrics"], latest["metrics"]),
    }


def test_strip_tts_tags_recovers_same_spoken_line():
    prompt = (
        "<shout>Help! The oil in the pan has caught fire! Smoke is everywhere!</shout> "
        "[COUGH] <fear>I can't see! What do I do?!</fear>"
    )
    assert vc.strip_tts_tags(prompt) == (
        "Help! The oil in the pan has caught fire! Smoke is everywhere! I can't see! What do I do?!"
    )
    assert vc.word_count(vc.strip_tts_tags(prompt)) == 19
    assert vc.word_count("बचाओ! कड़ाही में तेल में आग लग गई है!") == 9


def test_rms_envelope_and_speech_segments_find_two_bursts():
    signal = np.concatenate([_silence(0.3), _tone(300, 0.4), _silence(0.3), _tone(300, 0.4), _silence(0.2)])
    times, db = vc.rms_envelope_db(signal, SR)
    assert times.size == db.size and times.size > 100
    segments = vc.speech_segments(signal, SR)
    assert len(segments) == 2
    assert 0.25 <= segments[0][0] <= 0.35
    assert 0.65 <= segments[0][1] <= 0.75
    assert 0.95 <= segments[1][0] <= 1.05


def test_estimate_f0_track_handles_sines_harmonics_and_silence():
    for hz in (120.0, 300.0):
        _, f0 = vc.estimate_f0_track(_tone(hz, 0.8), SR)
        voiced = f0[f0 > 0]
        assert voiced.size > 20
        assert abs(float(np.median(voiced)) - hz) < 3.0
    t = np.arange(int(SR * 0.8)) / SR
    harmonic = (
        0.3 * np.sin(2 * np.pi * 180 * t)
        + 0.5 * np.sin(2 * np.pi * 360 * t)
        + 0.2 * np.sin(2 * np.pi * 540 * t)
    ).astype(np.float32)
    _, f0 = vc.estimate_f0_track(harmonic, SR)
    voiced = f0[f0 > 0]
    assert abs(float(np.median(voiced)) - 180.0) < 4.0
    _, silent_f0 = vc.estimate_f0_track(_silence(0.5), SR)
    assert not np.any(silent_f0 > 0)


def test_pitch_metrics_median_and_range():
    f0 = np.array([0.0, 100.0, 100.0, 200.0, 200.0, 0.0])
    metrics = vc.pitch_metrics(f0)
    assert metrics["voiced_ratio"] == round(4 / 6, 3)
    assert metrics["median_f0_hz"] == 150.0
    assert metrics["f0_range_semitones"] > 0
    empty = vc.pitch_metrics(np.zeros(10))
    assert empty["median_f0_hz"] is None and empty["voiced_ratio"] == 0.0


def test_pace_metrics_counts_words_pauses_and_wpm():
    signal = np.concatenate([_tone(220, 0.5), _silence(0.3), _tone(220, 0.5)])
    metrics = vc.pace_metrics(signal, SR, "turn off the stove")
    assert metrics["word_count"] == 4
    assert metrics["pause_count"] == 1
    assert 0.25 <= metrics["longest_pause_s"] <= 0.35
    assert abs(metrics["duration_s"] - 1.3) < 0.01
    assert abs(metrics["words_per_minute"] - round(4 / (1.3 / 60.0), 1)) < 0.2
    assert metrics["articulation_rate_wpm"] > metrics["words_per_minute"]


def test_spectral_metrics_separate_low_and_high_tones():
    low = vc.spectral_metrics(_tone(200, 0.6), SR)
    high = vc.spectral_metrics(_tone(6000, 0.6), SR)
    assert high["spectral_centroid_hz"] > low["spectral_centroid_hz"]
    assert high["high_freq_ratio"] > low["high_freq_ratio"]
    assert high["zero_crossing_rate"] > low["zero_crossing_rate"]


def test_dynamics_metrics_wider_for_modulated_signal():
    steady = _tone(300, 1.0, amp=0.3)
    t = np.arange(int(SR * 1.0)) / SR
    modulated = (0.3 * np.sin(2 * np.pi * 300 * t) * (0.2 + 0.8 * (np.sin(2 * np.pi * 1.5 * t) > 0))).astype(np.float32)
    _, steady_db = vc.rms_envelope_db(steady, SR)
    _, mod_db = vc.rms_envelope_db(modulated, SR)
    steady_m = vc.dynamics_metrics(steady_db)
    mod_m = vc.dynamics_metrics(mod_db)
    assert mod_m["loudness_range_db"] > steady_m["loudness_range_db"]
    assert mod_m["dynamics_std_db"] > steady_m["dynamics_std_db"]


def test_analyze_clip_returns_finite_metrics():
    metrics = vc.analyze_clip(_speech_like(1.0), SR, "turn off the stove and cover the pan")
    for key in (
        "duration_s",
        "lufs",
        "rms_dbfs",
        "median_f0_hz",
        "f0_range_semitones",
        "words_per_minute",
        "pause_count",
        "loudness_range_db",
        "spectral_centroid_hz",
        "cough_count",
    ):
        assert key in metrics
    assert metrics["duration_s"] == 1.0
    assert metrics["word_count"] == 8
    assert np.isfinite(metrics["lufs"])


def test_comparison_summary_deltas_and_ratios():
    flash = {"duration_s": 5.0, "median_f0_hz": 110.0, "f0_range_semitones": 10.0, "words_per_minute": 200.0, "lufs": -14.0, "loudness_range_db": 20.0, "clipped_samples": 0, "cough_count": 0}
    latest = {"duration_s": 10.0, "median_f0_hz": 180.0, "f0_range_semitones": 22.0, "words_per_minute": 100.0, "lufs": -16.0, "loudness_range_db": 30.0, "clipped_samples": 2, "cough_count": 3}
    summary = vc.comparison_summary(flash, latest)
    assert summary["duration_delta_s"] == 5.0
    assert summary["duration_ratio"] == 2.0
    assert summary["median_f0_delta_hz"] == 70.0
    assert summary["wpm_delta"] == -100.0
    assert summary["clipped_samples_delta"] == 2.0
    assert vc.comparison_summary({}, {})["duration_ratio"] is None


def test_stft_magnitude_db_shape_and_range():
    spec = vc.stft_magnitude_db(_speech_like(1.0), SR, nperseg=512, hop=128, max_freq_hz=8000.0)
    assert spec.ndim == 2
    assert spec.shape[0] > 10 and spec.shape[1] > 10
    assert float(np.max(spec)) <= 1e-6
    assert float(np.min(spec)) >= -70.0 - 1e-6
    assert np.all(np.isfinite(spec))


def test_colormap_rgb_shape_and_endpoints():
    values = np.array([[0.0, 0.5, 1.0]])
    rgb = vc.colormap_rgb(values)
    assert rgb.shape == (1, 3, 3)
    assert rgb.dtype == np.uint8
    assert tuple(rgb[0, 0]) == vc.SPECTROGRAM_STOPS[0][1]
    assert tuple(rgb[0, 2]) == vc.SPECTROGRAM_STOPS[-1][1]


def test_bbox_norm_to_pixels_clamps_and_pads():
    assert vc.bbox_norm_to_pixels([0.1, 0.2, 0.5, 0.6], 1000, 2000) == (100, 400, 500, 1200)
    assert vc.bbox_norm_to_pixels([0.0, 0.0, 1.0, 1.0], 100, 200, pad=0.5) == (0, 0, 100, 200)


def test_fixture_clip_specs_expose_same_line_prompt():
    fixtures = vc.load_drills_fixture()
    specs = vc.fixture_clip_specs(fixtures, "grease-fire", "en-IN")
    latest_prompt = specs["latest"]["prompt_text"]
    assert "<shout>" in latest_prompt and "[COUGH]" in latest_prompt
    assert vc.strip_tts_tags(latest_prompt).startswith("Help! The oil in the pan has caught fire!")
    assert specs["latest"]["request_id"]
    assert specs["flash"]["request_id"]


def test_build_clip_bundle_and_serialize_omit_samples(tmp_path):
    bundle = _bundle(tmp_path)
    serialized = vc.serialize_bundle(bundle)
    assert "samples" not in serialized["flash"]
    assert serialized["flash"]["request_id"] == "req-flash"
    assert serialized["latest"]["raw_clipped_samples"] == 2
    assert serialized["comparison"]["duration_ratio"] is not None
    json.dumps(serialized)


def test_sanitize_payload_redacts_secret_strings():
    class StubSettings:
        def sanitize(self, text: object) -> str:
            return str(text).replace("SECRET-MODEL", "[REDACTED]")

    payload = {"note": "model SECRET-MODEL leaked", "nested": ["ok", "SECRET-MODEL"]}
    sanitized = vc.sanitize_payload(payload, StubSettings())
    assert "SECRET-MODEL" not in json.dumps(sanitized)
    assert sanitized["note"] == "model [REDACTED] leaked"


def test_render_panel_and_gif(tmp_path):
    bundle = _bundle(tmp_path)
    panel = vc.render_panel(bundle, tmp_path / "panel.png")
    assert panel.is_file()
    with Image.open(panel) as img:
        assert img.size == (2000, 1300)
    gif = vc.render_gif(bundle, tmp_path / "contrast.gif", duration_s=0.4, fps=5)
    assert gif.is_file()
    with Image.open(gif) as img:
        assert img.size == (1200, 800)
        assert getattr(img, "n_frames", 1) >= 1
