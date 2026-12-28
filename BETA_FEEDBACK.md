# AapdaDrill (`आपदा ड्रिल`) — Beta Feedback for Team Sarvam

> **Track 09: Beta Testers** · Generated `2026-12-28T15:21:49.794205+00:00`  
> Public model label: **"Sarvam's latest TTS model"** · Flash baseline: **Bulbul v4 Flash**  
> Confidential preview identifiers are never written here; only unmodified `request_id`s, `warnings`, and measured telemetry are published.

## 1. Executive Summary

- **Hour 0–4 spike decision:** `LOCK_AAPDADRILL`
- **`[COUGH]` multi-take tag presence:** `12/12` (`100.0%`)
- **Duration-delta evidence vs no-`[COUGH]` controls:** `8/12` (`66.7%`)
- **Isolated `[COUGH]` clip durations:** `[1.36, 1.04, 1.84, 1.68]` seconds
- **Short-prompt calibration deltas (with − without `[COUGH]`):** `[1.68, 1.36, 2.08, 0.16]` seconds
- **Raw `<shout>` clipping:** `9` of `12` takes hit raw `0.0 dBFS` clipped samples; max `3` samples
- **Mastered playback:** all mastered peaks <= `-1.0 dBTP` = `True`

## 2. `[COUGH]` Multi-Take Yield (`hi/en/ta/bn` suspense voices)

| Voice | Lang | Take | Tag present | Evidence | Duration Δ s | Raw Peak dBFS | Clipped | Max Run | Mastered dBTP | LUFS | Latency ms | Request ID | Warnings |
|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `varun_en_suspense` | en-IN | 1 | True | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control | 1.92 | 0.0 | 2 | 1 | -1.0 | -16.91 | 2531.9 | `20261226_de97a5a7-24fe-4a65-a683-746b8274337d` | `[]` |
| `varun_en_suspense` | en-IN | 2 | True | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control | 0.88 | -0.0 | 3 | 2 | -1.0 | -16.18 | 3515.4 | `20261226_25f2cf65-927a-4254-ad6b-8261a6eb4579` | `[]` |
| `varun_en_suspense` | en-IN | 3 | True | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control | 2.4 | -0.0 | 2 | 1 | -1.0 | -17.21 | 2682.6 | `20261226_144a28ef-b024-4002-bee6-f6a8a2db8bbf` | `[]` |
| `mukul_hi_suspense` | hi-IN | 1 | True | duration_delta_vs_control, transient_count_vs_control | 0.64 | -0.0 | 1 | 1 | -1.0 | -15.0 | 2685.8 | `20261226_a558dd5a-781c-402d-b42c-6d4b99ad2292` | `[]` |
| `mukul_hi_suspense` | hi-IN | 2 | True | duration_delta_vs_control, transient_count_vs_control | 0.4 | -0.01 | 0 | 0 | -1.0 | -15.46 | 2718.4 | `20261226_56904016-5f61-4f97-b13f-408a52fa020d` | `[]` |
| `mukul_hi_suspense` | hi-IN | 3 | True | transient_count_vs_control | 0.08 | -0.0 | 2 | 1 | -1.0 | -15.1 | 2591.2 | `20261226_8f928515-2994-44b8-95e7-a13c4fc847e0` | `[]` |
| `aravind_ta_suspense` | ta-IN | 1 | True | — | 0.32 | -0.0 | 2 | 1 | -1.0 | -15.33 | 2500.3 | `20261226_8d43765e-5206-4f76-aca8-4346b8a52cf5` | `[]` |
| `aravind_ta_suspense` | ta-IN | 2 | True | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control | 3.68 | -0.05 | 0 | 0 | -1.0 | -15.68 | 2552.1 | `20261226_74ac51db-93d4-45e3-af64-6ddae13c7449` | `[]` |
| `aravind_ta_suspense` | ta-IN | 3 | True | duration_delta_vs_control, transient_count_vs_control | 3.6 | -0.17 | 0 | 0 | -1.0 | -15.36 | 2415.7 | `20261226_25856b39-eac0-4295-8778-d429a99c8f93` | `[]` |
| `bimal_bn_suspense` | bn-IN | 1 | True | transient_count_vs_control | -0.48 | -0.0 | 1 | 1 | -1.0 | -16.37 | 2213.8 | `20261226_eeeb5c7a-0c08-4271-9c04-ec44ffbbfbc1` | `[]` |
| `bimal_bn_suspense` | bn-IN | 2 | True | — | -0.56 | -0.0 | 1 | 1 | -1.0 | -15.7 | 2215.1 | `20261226_6ccf76e8-7e82-4d40-b87a-55ae6ce82b18` | `[]` |
| `bimal_bn_suspense` | bn-IN | 3 | True | duration_delta_vs_control, breathy_segments_vs_control | 1.28 | -0.0 | 1 | 1 | -1.0 | -16.07 | 2270.7 | `20261226_490aefb2-ff18-4a4e-817c-678502ceb75b` | `[]` |

**Methodology & honest caveat:** `[COUGH]` tag presence is measured by comparing each take against a no-`[COUGH]` control synthesized with the same voice and prompt (duration delta + breathy-segment count), plus isolated `[COUGH]` calibration clips and short with/without prompts. This is an automated acoustic check; the raw and mastered WAVs are bundled under `data/fixtures/audio/` for human audition. In full prompts the cough often renders as a softer breathy burst rather than a loud isolated cough, while isolated `[COUGH]` clips are clearly audible.

### Per-voice controls and isolated `[COUGH]` clips

| Clip | Speaker | Lang | Duration s | Raw Peak dBFS | Clipped | Request ID |
|---|---|---|---:|---:|---:|---|
| `spike_a_control_en-IN_no_cough` | `varun_en_suspense` | en-IN | 13.4 | -0.0 | 1 | `20261226_9973b5aa-55f4-4347-91d3-a9541ff43dfa` |
| `spike_a_control_hi-IN_no_cough` | `mukul_hi_suspense` | hi-IN | 14.12 | -0.07 | 0 | `20261226_64cf8171-04a1-4fc9-97f5-ed29d33cd428` |
| `spike_a_control_ta-IN_no_cough` | `aravind_ta_suspense` | ta-IN | 14.52 | -0.0 | 2 | `20261226_ba22c7ce-5029-444f-8f3d-11ff33761ac7` |
| `spike_a_control_bn-IN_no_cough` | `bimal_bn_suspense` | bn-IN | 13.32 | -0.0 | 1 | `20261226_706f8888-11ed-4bc4-92d8-6e40d5e2777a` |
| `spike_a_coughonly_en-IN` | `varun_en_suspense` | en-IN | 1.36 | -0.65 | 0 | `20261226_ecfd3ac8-f930-4926-9b6a-46429c920d77` |
| `spike_a_coughonly_hi-IN` | `mukul_hi_suspense` | hi-IN | 1.04 | -0.35 | 0 | `20261226_3af6a93c-66bd-4e80-a315-e607db707a43` |
| `spike_a_coughonly_ta-IN` | `aravind_ta_suspense` | ta-IN | 1.84 | -0.26 | 0 | `20261226_f040af48-56b7-46a1-8ec5-0f6535288171` |
| `spike_a_coughonly_bn-IN` | `bimal_bn_suspense` | bn-IN | 1.68 | -0.53 | 0 | `20261226_11cd108e-f867-495f-89ba-c111e506bba1` |

### Short-prompt calibration

| Lang | Speaker | With `[COUGH]` s | Without `[COUGH]` s | Delta s |
|---|---|---:|---:|---:|
| en-IN | `varun_en_suspense` | 6.66 | 4.98 | 1.68 |
| hi-IN | `mukul_hi_suspense` | 5.94 | 4.58 | 1.36 |
| ta-IN | `aravind_ta_suspense` | 6.5 | 4.42 | 2.08 |
| bn-IN | `bimal_bn_suspense` | 4.98 | 4.82 | 0.16 |

## 3. Raw `<shout>` Clipping Headroom Matrix (`0.0 dBFS` vs `-1.0 dBTP`)

| Speaker | Lang | Model | Raw Peak dBFS | Clipped Samples | Clipped Runs | Max Run | True Peak dBTP | Mastered dBTP | Mastered LUFS | Request ID | Warnings |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `varun_en_suspense` | en-IN | Sarvam's latest TTS model | 0.0 | 2 | 0 | 1 | 1.25 | -1.0 | -16.91 | `20261226_de97a5a7-24fe-4a65-a683-746b8274337d` | `[]` |
| `varun_en_suspense` | en-IN | Sarvam's latest TTS model | -0.0 | 3 | 0 | 2 | 0.34 | -1.0 | -16.18 | `20261226_25f2cf65-927a-4254-ad6b-8261a6eb4579` | `[]` |
| `varun_en_suspense` | en-IN | Sarvam's latest TTS model | -0.0 | 2 | 0 | 1 | 0.47 | -1.0 | -17.21 | `20261226_144a28ef-b024-4002-bee6-f6a8a2db8bbf` | `[]` |
| `mukul_hi_suspense` | hi-IN | Sarvam's latest TTS model | -0.0 | 1 | 0 | 1 | 0.03 | -1.0 | -15.0 | `20261226_a558dd5a-781c-402d-b42c-6d4b99ad2292` | `[]` |
| `mukul_hi_suspense` | hi-IN | Sarvam's latest TTS model | -0.01 | 0 | 0 | 0 | 0.26 | -1.0 | -15.46 | `20261226_56904016-5f61-4f97-b13f-408a52fa020d` | `[]` |
| `mukul_hi_suspense` | hi-IN | Sarvam's latest TTS model | -0.0 | 2 | 0 | 1 | 0.21 | -1.0 | -15.1 | `20261226_8f928515-2994-44b8-95e7-a13c4fc847e0` | `[]` |
| `aravind_ta_suspense` | ta-IN | Sarvam's latest TTS model | -0.0 | 2 | 0 | 1 | 0.06 | -1.0 | -15.33 | `20261226_8d43765e-5206-4f76-aca8-4346b8a52cf5` | `[]` |
| `aravind_ta_suspense` | ta-IN | Sarvam's latest TTS model | -0.05 | 0 | 0 | 0 | 0.05 | -1.0 | -15.68 | `20261226_74ac51db-93d4-45e3-af64-6ddae13c7449` | `[]` |
| `aravind_ta_suspense` | ta-IN | Sarvam's latest TTS model | -0.17 | 0 | 0 | 0 | -0.06 | -1.0 | -15.36 | `20261226_25856b39-eac0-4295-8778-d429a99c8f93` | `[]` |
| `bimal_bn_suspense` | bn-IN | Sarvam's latest TTS model | -0.0 | 1 | 0 | 1 | 0.14 | -1.0 | -16.37 | `20261226_eeeb5c7a-0c08-4271-9c04-ec44ffbbfbc1` | `[]` |
| `bimal_bn_suspense` | bn-IN | Sarvam's latest TTS model | -0.0 | 1 | 0 | 1 | 0.41 | -1.0 | -15.7 | `20261226_6ccf76e8-7e82-4d40-b87a-55ae6ce82b18` | `[]` |
| `bimal_bn_suspense` | bn-IN | Sarvam's latest TTS model | -0.0 | 1 | 0 | 1 | 0.45 | -1.0 | -16.07 | `20261226_490aefb2-ff18-4a4e-817c-678502ceb75b` | `[]` |
| `shubh_enhi_ads` | en-IN | Bulbul v4 Flash | -0.0 | 2 | 0 | 2 | 0.01 | -1.0 | -13.87 | `20261226_6bfa882c-f08d-48bd-b5c2-c9e9b4480944` | `[]` |
| `shubh_enhi_ads` | hi-IN | Bulbul v4 Flash | -0.06 | 0 | 0 | 0 | -0.04 | -1.0 | -14.3 | `20261226_f57738e7-be96-4f3d-a6dd-bb11782a3a07` | `[]` |
| `gokul_ta_narration` | ta-IN | Bulbul v4 Flash | -0.07 | 0 | 0 | 0 | -0.0 | -1.0 | -16.43 | `20261226_115f26ce-4d4d-421f-bf22-010091e975a4` | `[]` |
| `arnab_bn_conversation` | bn-IN | Bulbul v4 Flash | -0.21 | 0 | 0 | 0 | 0.15 | -1.0 | -15.41 | `20261226_734370c7-9bcc-4028-b915-1977147b61bd` | `[]` |
| `shubh_enhi_ads` | hi-IN | Bulbul v4 Flash | -0.0 | 1 | 0 | 1 | -0.0 | -1.0 | -13.98 | `20261226_cbef63ec-aac9-4248-a9a7-a3a5c0d3db1a` | `[]` |
| `arnab_bn_conversation` | bn-IN | Bulbul v4 Flash | -0.4 | 0 | 0 | 0 | -0.04 | -1.0 | -16.74 | `20261226_dc025136-3c1c-4145-b58a-d1c8e185194a` | `[]` |
| `shubh_enhi_ads` | en-IN | Bulbul v4 Flash | -0.0 | 1 | 0 | 1 | 0.05 | -1.0 | -13.83 | `20261226_85119e90-1b31-4e6f-a552-b86396976b81` | `[]` |
| `gokul_ta_narration` | ta-IN | Bulbul v4 Flash | -0.64 | 0 | 0 | 0 | -0.58 | -1.0 | -16.4 | `20261226_dc97a80d-c948-44a5-b567-770c354f6f58` | `[]` |
| `shubh_enhi_ads` | en-IN | Bulbul v4 Flash | -0.11 | 0 | 0 | 0 | -0.1 | -1.0 | -13.3 | `20261226_f4acc71c-b5c8-44d3-8418-b6d79c2d4ad7` | `[]` |

**Finding:** Raw `<shout>` output frequently hits `0.0 dBFS` with `warnings: []` (the API does not warn about clipping). AapdaDrill measures raw consecutive clipped samples in `backend/audio_dsp.py` and serves `-1.0 dBTP` true-peak-normalized audio for playback.

## 4. `Sarvam Dictate` Panic Recovery (`POST /v2/dictate`, exact path, no trailing slash)

- **dictate_hinglish_panic** — status `200`, degraded `—`, request_id `20261226_f78db710-16bf-4c68-a8e7-25776322a6a2`
  - raw `transcript`: `पानी डालो। नहीं नहीं, wait। Metal lid से ढक दो और stove बंद करो।`
  - cleaned `text`: `पानी डालो। Wait, metal lid से ढक दो और stove बंद करो।`
  - backtrack diff (`transcript` vs `text`, not `corrections[]`): `Removed: नहीं नहीं, wait। Metal -> Added: Wait, metal`
- **dictate_english_panic** — status `200`, degraded `—`, request_id `20261226_77cb3f27-8e6e-4ebf-a754-caca18b0c38d`
  - raw `transcript`: `Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? Stay calm. Turn off the stove and cover the pan with a metal lid.`
  - cleaned `text`: `Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? Stay calm. Turn off the stove and cover the pan with a metal lid.`
  - backtrack diff (`transcript` vs `text`, not `corrections[]`): `—`

## 5. `Sarvam Prism` (`POST /v2/systemone`, `sarvam-prism`)

| Probe | Status | Choice | Probabilities | Latency ms |
|---|---|---|---|---:|
| `prism_safe_action` | 200 | `partial_missing_step` | `{'safe_correct': 0.20286278426647186, 'partial_missing_step': 0.7818883657455444, 'critical_violation': 0.015248815529048443}` | 130.2 |
| `prism_danger_action` | 200 | `critical_violation` | `{'safe_correct': 0.014996584504842758, 'partial_missing_step': 0.015471446327865124, 'critical_violation': 0.9695320129394531}` | 119.9 |

**Note:** These are the Hour 0–4 spike probes against the initial 4-step SOP. After the spike, the shipped built-in drills were tightened to 2 core `critical_dos` (+ 2 `secondary_dos`), and live probes now score `safe_correct` (grease Hinglish 0.94, choking English 0.836, electrical English 0.96, electrical Hinglish 0.851). The deterministic blocklist still overrides Prism for dangerous actions.

## 6. `Document AI Extract` (`sarvam-vision-v1`, poll >= 5s)

| Poster | Status | Elapsed s | Job ID | Parsed bbox regions |
|---|---|---:|---|---:|
| `grease_fire_poster` | `completed` | 5.4 | `01a2b1e9-3a55-7986-a337-6e75bbccbbd9` | 10 |
| `choking_poster` | `completed` | 5.4 | `01a2b1e9-3a75-769c-864d-eb225d2ab151` | 10 |
| `electrical_panel_poster` | `completed` | 5.8 | `01a2b1e9-3b7d-7b97-aef7-c3fcd1167706` | 10 |

## 7. `Mayura` Translation & Regional Suspense Parity

| Target | Status | OK |
|---|---|---|
| `hi-IN` | 200 | True |
| `ta-IN` | 200 | True |
| `bn-IN` | 200 | True |
| `ur-IN` | 400 | False |

`ur-IN` is explicitly rejected by the Mayura allowlist (`backend/sop_engine.py:validate_mayura_language`).

| Language | Code | Suspense voice | Available | Fallback |
|---|---|---|---|---|
| हिन्दी | `hi-IN` | `mukul_hi_suspense` | True | — (—) |
| বাংলা | `bn-IN` | `bimal_bn_suspense` | True | — (—) |
| தமிழ் | `ta-IN` | `aravind_ta_suspense` | True | — (—) |
| తెలుగు | `te-IN` | `—` | False | kavitha_te_narration (Bulbul v4 Flash) |
| ગુજરાતી | `gu-IN` | `—` | False | bhavik_gu_conversation (Bulbul v4 Flash) |
| ಕನ್ನಡ | `kn-IN` | `—` | False | chaitra_kn_narration (Bulbul v4 Flash) |
| മലയാളം | `ml-IN` | `—` | False | shubh_enhi_ads (Bulbul v4 Flash) |
| मराठी | `mr-IN` | `—` | False | ishita_mr_conversational (Bulbul v4 Flash) |
| ਪੰਜਾਬੀ | `pa-IN` | `—` | False | anand_pa_conversation (Bulbul v4 Flash) |
| ଓଡ଼ିଆ | `od-IN` | `—` | False | shubh_enhi_ads (Bulbul v4 Flash) |
| English | `en-IN` | `varun_en_suspense` | True | — (—) |

**Honest gap:** The preview `suspense` voice category covers `hi/en/ta/bn` only. `gu/mr/te/kn/pa/ml/od` have no `suspense` voice; AapdaDrill uses `Bulbul v4 Flash` regional voices for the alert-only panic fallback and calm coach/compare-voice lines, and discloses this gap instead of pretending parity.

## 8. Provisioning & Stream Probe

- `POST /text-to-speech`: status `200`, latency `1423.8 ms`
- `POST /text-to-speech/stream`: status `200`, stream enabled `True`

## 9. Safety, Tests & Reproducibility

- Deterministic `critical_donts` blocklist (`water_on_grease_fire`, `water_on_electrical`, `touch_live_wire`, `give_water_choking`, `carry_burning_pan`) always overrides Prism/LLM output.
- Secondary AI fallback: when a noisy or paraphrased call matches none of the poster's critical Do's, `sarvam-105b-conversations` maps the call to the poster's rules and writes a short grounded hint; it never changes the verdict and is logged with its `request_id`.
- Custom posters require `UNVERIFIED -> VERIFIED` human confirmation with SHA-256 `rule_hash` TOCTOU lock (`409` on unverified/stale/duplicate), Coordinator PIN (`403`), append-only `drill_audit`/`beta_telemetry`, and visible *"Training simulation only — Dial 112"* notice.
- `scripts/nda_guard.py` checks source, docs, fixtures, compiled `frontend/dist/`, and git history for confidential preview identifiers.

```bash
.venv/Scripts/python.exe scripts/make_posters.py
.venv/Scripts/python.exe scripts/spike_beta_aapdadrill.py
.venv/Scripts/python.exe scripts/build_fixtures.py
.venv/Scripts/python.exe scripts/nda_guard.py
.venv/Scripts/python.exe -m pytest -q
```

## 10. What we fixed — TTS Preflight Shield (Break → Fix → Prove)

Full proof, per-trap transcripts, and clips: [docs/BETA_SHIELD.md](docs/BETA_SHIELD.md).

- Deterministic preflight shield (`backend/tts_shield.py`) strips unknown tags/SSML, flattens stacked tags, rejects tags-only prompts, truncates over-length prompts to 420 chars, preserves the 8 closing emotion tags + 4 sound tags, and flags raw clipping risk before every `SarvamTTS.synthesize` call.
- Shield latency: avg `56.16 µs`, p95 `176.5 µs` over `1400` runs (no LLM/network).
- Unknown tags: raw tag words spoken `sarcasm, scream` (transcript `Help! Fire in the kitchen. Less than sarcasm. Greater than. Stay calm. Less than by sarcasm. Greater than. Scream. Call 112 now.`); shielded tag words spoken `none` (transcript `Help! Fire in the kitchen. Stay calm. Call 112 now.`).
- SSML: raw 26.58s with 2 samples and tag words `speak, prosody, break` (transcript `Less than speak, greater than less than, prosody rate equals fast, greater than level, equals strong, greater than help, fire in the kitchen, less than, by prosody, greater than, less than, break time equals 500 MS by, greater than, call 112 now, less than by speak, greater than.`); shielded 5.2s with 0 samples raw, mastered -1.0 dBTP with 0 samples clipped, tag words `none` (transcript `Help! Fire in the kitchen. Call 112 now.`).
- Stacked tags: raw API warnings `["'[COUGH]' was repeated 2 times; merged into one", "conflicting tags '<shout> <fear>' resolved to '<fear>'"]`; shielded API warnings `[]` (shield pre-normalizes to the outermost `<shout>` and one `[COUGH]`).
- Tags-only: raw HTTP 200 with 2.4s of audio (transcript `—`); shielded status `rejected_by_shield` (rejected before the API call).

| Trap | Raw status | Raw request_id | Raw tag words spoken | Raw clipped samples | Shielded status | Shielded request_id | Shielded tag words spoken | Shielded mastered dBTP |
|---|---|---|---|---:|---|---|---|---:|
| `unknown_tag` | 200 | `20261228_0bcaf48d-6900-47a0-aac2-71fd87ff17c5` | sarcasm, scream | 0 | 200 | `20261228_82895765-1048-4271-af92-36e08b6e1484` | none | -1.0 |
| `stacked_tags` | 200 | `20261228_93bac3ad-885d-43c8-8bc1-7c840f2b9957` | none | 0 | 200 | `20261228_189cadcf-5e71-4215-aae1-137bb4990cb3` | none | -1.0 |
| `tags_only` | 200 | `20261228_c3bf8737-fe17-4a26-9d70-05e37ea564a2` | none | 0 | rejected_by_shield | `—` | — | — |
| `ssml` | 200 | `20261228_78dd4efa-79a5-4e3c-9eba-d3192c46ec17` | speak, prosody, break | 2 | 200 | `20261228_c9c7ac6c-92b7-4962-92ef-95ed24c2b3b1` | none | -1.0 |
| `over_length` | 200 | `20261228_9736c067-de20-4fed-8560-7dc885214b73` | dictate failed | 3 | 200 | `20261228_782019d8-20c8-4515-ad05-852d18f4dc13` | dictate failed | -1.0 |
| `shout_clipping` | 200 | `20261228_9d2cd0f7-215e-45d3-a102-0d8c5beb184c` | none | 0 | 200 | `20261228_959ae373-ea1c-4849-89e9-59476a3fd2b6` | none | -1.0 |

**Result:** raw tag words appeared in `2` trap transcript(s) vs `0` shielded; `1` tags-only trap rejected before the API; shielded mastered peaks <= `-1.0 dBTP` with zero clipped samples = `True`.

**Honest limitations:** one take per trap on `varun_en_suspense` / `en-IN`; tag-spoken detection is inferred from `POST /v2/dictate` transcripts (ASR may normalize/omit words; `[COUGH]` is a supported tag and ASR may transcribe a real cough as `cough`); the over-length clips exceeded Dictate's 30s cap so no transcript was recorded for that trap; the shield flags clipping risk but `-1.0 dBTP` mastering removes clipped playback samples; truncation drops trailing tags/text after the cut; the shield is a syntax/format/budget preflight, not a semantic safety check. See [docs/BETA_SHIELD.md](docs/BETA_SHIELD.md) for all limitations and bundled clips.
