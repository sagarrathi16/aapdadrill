# Visual Emotional Contrast — Same Line, Two Voices

> Public model labels only: **"Sarvam's latest TTS model"** vs **Bulbul v4 Flash**.  
> Training simulation only — follow certified local emergency protocols & dial `112` in any real emergency.

The 15-second hook of AapdaDrill is audio-only: the same alert line sounds calm from Bulbul v4 Flash and panicked from Sarvam's latest TTS model (`<shout>` + `[COUGH]` + `<fear>`). This artifact makes that contrast visible on mute with waveform, spectrogram, pitch (F0), loudness, pace, and raw-clipping measurements.

![Same line, two voices — English comparison panel](assets/visual-contrast/contrast-panel.png)

![15-second animated comparison](assets/visual-contrast/contrast.gif)

Hindi (`hi-IN`) panel: [contrast-panel-hi.png](assets/visual-contrast/contrast-panel-hi.png)

## What was compared

Both models spoke the **same words** for the grease-fire alert:

- **English (`en-IN`, 19 words):** “Help! The oil in the pan has caught fire! Smoke is everywhere! I can't see! What do I do?!”
  - Latest TTS prompt: `<shout>Help! The oil in the pan has caught fire! Smoke is everywhere!</shout> [COUGH] <fear>I can't see! What do I do?!</fear>`
  - Flash prompt: the same words with TTS tags stripped.
- **Hindi (`hi-IN`, 21 words):** “बचाओ! कड़ाही में तेल में आग लग गई है! चारों तरफ धुआं है! मुझे कुछ दिख नहीं रहा! मैं क्या करूं?!”
  - Latest TTS prompt: `<shout>बचाओ! कड़ाही में तेल में आग लग गई है! चारों तरफ धुआं है!</shout> [COUGH] <fear>मुझे कुछ दिख नहीं रहा! मैं क्या करूं?!</fear>`
  - Flash prompt: the same words with TTS tags stripped.

The latest TTS clips are the existing pre-audited drill fixtures (`data/fixtures/audio/grease-fire_{en,hi}-IN_panic.wav`). The same-line Flash clips were synthesized live with the repo's Flash baseline speaker (`shubh_enhi_ads`) and cached under `docs/assets/visual-contrast/audio/` (raw + mastered WAVs + metadata JSON).

## Request IDs and provenance

| Language | Model | Speaker | Request ID | Duration | Raw clipped samples | Raw peak | Raw true peak | Mastered peak | Source |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| `en-IN` | Bulbul v4 Flash | `shubh_enhi_ads` | `20261228_dbe575e5-0b5d-409e-90e8-b1831912163c` | 5.52 s | 3 | -0.0 dBFS | +0.07 dBTP | -1.0 dBTP | live same-line call |
| `en-IN` | Sarvam's latest TTS model | `varun_en_suspense` | `20261227_0c92f2a7-afd9-4e96-8bb4-e3a3e93a170f` | 10.82 s | 2 | -0.0 dBFS | +0.25 dBTP | -1.0 dBTP | bundled fixture |
| `hi-IN` | Bulbul v4 Flash | `shubh_enhi_ads` | `20261228_560439c3-f098-47bb-b8ba-4e1e5ea679ff` | 5.36 s | 6 | -0.0 dBFS | +0.05 dBTP | -1.0 dBTP | live same-line call |
| `hi-IN` | Sarvam's latest TTS model | `mukul_hi_suspense` | `20261227_7b1c274b-972c-4e81-8cb8-e8747259e6fb` | 9.06 s | 1 | -0.0 dBFS | +0.14 dBTP | -1.0 dBTP | bundled fixture |

Raw clipping is measured on the raw synthesis output before mastering; playback audio is mastered to `-1.0 dBTP`. Full metrics are in [metrics.json](assets/visual-contrast/metrics.json).

## Measured contrast

### English (`en-IN`, same 19 words)

| Metric | Bulbul v4 Flash (calm) | Sarvam's latest TTS model (panic) | Delta |
|---|---:|---:|---:|
| Duration | 5.52 s | 10.82 s | **1.96× longer** |
| Integrated loudness | -14.32 LUFS | -15.90 LUFS | -1.58 LU |
| RMS level | -13.83 dBFS | -16.84 dBFS | -3.01 dB |
| Median pitch (F0) | 112.6 Hz | 186.5 Hz | **+73.9 Hz (1.66×)** |
| Pitch p10–p90 | 80.3–155.8 Hz | 87.1–332.2 Hz | — |
| Pitch range (p10–p90) | 11.49 st | 23.18 st | **+11.69 st** |
| Pitch variation (std) | 4.57 st | 8.76 st | +4.19 st |
| Pace | 206.5 wpm | 105.4 wpm | **-101.1 wpm (0.51×)** |
| Articulation rate | 274.7 wpm | 146.2 wpm | -128.5 wpm |
| Pauses ≥ 150 ms | 4 | 8 | +4 |
| Loudness range (p10–p95) | 25.52 dB | 32.51 dB | **+6.99 dB** |
| Spectral centroid | 1009.9 Hz | 1824.4 Hz | +814.5 Hz |
| High-frequency energy ratio (≥ 4 kHz) | 0.0733 | 0.1088 | +0.0355 |
| Raw clipped samples | 3 | 2 | -1 |
| Cough-like transients (heuristic) | 4 | 11 | +7 |

### Hindi (`hi-IN`, same 21 words)

| Metric | Bulbul v4 Flash (calm) | Sarvam's latest TTS model (panic) | Delta |
|---|---:|---:|---:|
| Duration | 5.36 s | 9.06 s | **1.69× longer** |
| Integrated loudness | -14.44 LUFS | -14.10 LUFS | +0.34 LU |
| Median pitch (F0) | 102.7 Hz | 254.3 Hz | **+151.6 Hz (2.48×)** |
| Pitch range (p10–p90) | 9.77 st | 13.16 st | +3.39 st |
| Pace | 235.1 wpm | 139.1 wpm | **-96.0 wpm (0.59×)** |
| Pauses ≥ 150 ms | 4 | 6 | +2 |
| Loudness range (p10–p95) | 23.57 dB | 29.62 dB | **+6.05 dB** |
| Spectral centroid | 506.3 Hz | 1469.7 Hz | +963.4 Hz |
| High-frequency energy ratio (≥ 4 kHz) | 0.0180 | 0.0626 | +0.0446 |
| Raw clipped samples | 6 | 1 | -5 |
| Cough-like transients (heuristic) | 3 | 12 | +9 |

**Read:** on the same words, the latest TTS model stretches the line ~1.7–2.0× longer, raises median pitch 1.7–2.5×, widens pitch range, slows pace by ~100 wpm, and widens loudness range by ~6–7 dB. Both models hit raw `0.0 dBFS` clipping on these lines (`warnings: []` from the API), which is why AapdaDrill counts raw clipped samples and masters playback to `-1.0 dBTP`.

## How it is computed

`scripts/visual_contrast.py` uses only NumPy + Pillow (no matplotlib/scipy dependency):

- **Waveform:** per-pixel min/max envelope; speech regions shaded from a `-40 dBFS` RMS threshold; yellow triangles mark cough-like transients from `backend/audio_dsp.py:detect_cough_transients` (heuristic).
- **Spectrogram:** 512-sample Hann STFT, 128-sample hop, 0–8 kHz, 70 dB range, custom dark-to-yellow colormap.
- **Pitch (F0):** YIN-style cumulative mean normalized difference on 40 ms frames / 10 ms hop, 60–500 Hz; unvoiced frames are skipped in the median/range.
- **Loudness:** BS.1770-style K-weighted gated loudness (`backend/audio_dsp.py:approx_lufs`), RMS, and 4× oversampled true peak (`true_peak_dbtp`).
- **Pace:** word count from the spoken text (TTS tags stripped), words per minute over total duration, articulation rate over speech time, pauses ≥ 150 ms between speech regions.
- **Dynamics/spectrum:** RMS-envelope p10–p95 range, spectral centroid, ≥ 4 kHz energy ratio, spectral flatness, zero-crossing rate.
- **GIF:** 15 s at 5 fps (1200×800, 128-color palette): 12 s playhead sweep with live RMS/F0 readouts, then a 3 s summary card.

## Reproduce

```bash
# Use cached same-line Flash clips (no API calls)
python scripts/visual_contrast.py --languages en-IN,hi-IN

# Fetch same-line Flash clips live if not cached
python scripts/visual_contrast.py --live --languages en-IN,hi-IN

# Pure-function tests
python -m pytest -q tests/test_visual_contrast.py
```

## Honest limitations

- **Automated acoustic metrics, not a listening panel.** No human MOS, emotion rating, or blind preference votes are claimed here. The numbers describe signal properties; listen to the bundled WAVs to judge naturalness.
- **Different speakers per model.** Flash uses the repo's Flash baseline speaker (`shubh_enhi_ads`); the latest TTS model uses its `suspense` voices (`varun_en_suspense`, `mukul_hi_suspense`). Flash has no `suspense` voice category, so this is a model + voice + tag-style contrast, not a same-speaker controlled test.
- **Raw latest-TTS WAVs are not bundled.** The latest-TTS clips are the existing mastered fixtures; their raw clipping counts (`2` and `1` samples) come from fixture metadata captured at synthesis time. The Flash same-line raw and mastered WAVs are both bundled under `docs/assets/visual-contrast/audio/`.
- **F0 tracking is a heuristic.** Shouted/noisy frames can be marked unvoiced (voiced ratio `0.315` for en-IN latest vs `0.548` for Flash), and octave errors are possible. Treat medians and ranges as directional evidence, not clinical pitch measurements.
- **Cough-like transient counts are heuristic.** `detect_cough_transients` flags sharp broadband transients and also fires on some speech plosives; the counts (`4` vs `11` en-IN, `3` vs `12` hi-IN) are not a human cough count. The `[COUGH]` multi-take yield evidence lives in `BETA_FEEDBACK.md`.
- **Two languages rendered.** `en-IN` and `hi-IN` are shown; `ta-IN` and `bn-IN` fixtures exist but were not rendered to keep the artifact tight.
- **GIF is lossy.** The 15 s GIF uses a 128-color palette; the static PNGs are the lossless reference.
- **No placement claims.** Every number above comes from the bundled WAVs and the logged `request_id`s in the table.
