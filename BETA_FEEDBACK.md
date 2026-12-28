# AapdaDrill (`आपदा ड्रिल`) — Beta Feedback for Team Sarvam

> **Track 09: Beta Testers** · Generated `2026-12-28T21:28:02.007091+00:00`  
> **Status:** Live evidence window Dec 26–29, 2026 · 11-language panic matrix (88 TTS + 88 Dictate) · untagged control (24 clips) · 20-utterance Dictate benchmark · live telemetry rows · rate limits shipped  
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
- **11-language panic matrix:** `88/88` TTS clips and `88/88` Dictate calls succeeded; `[COUGH]` tag `33/33` latest vs `0/33` Flash; raw clipping `12/33` latest vs `9/33` Flash; median latency `2663.1 ms` latest vs `1955.4 ms` Flash; Odia Dictate `od-IN` `400` -> `or-IN` `200`.
- **Untagged control (24 clips, 12 pairs):** mean duration delta `+3.43 s` (median `+3.10 s`), breathy increase `8/12`, cough-like transient increase `10/12`, strong transient increase `12/12`, spoken tag words `0/12`; blind 5-listener panel kit ready, human ratings pending.
- **Dictate benchmark (20 rushed utterances):** cleaned-text recovery `8/20` (`40.0%`), raw transcript `0/20`, Saaras v4 `0/20`; English `3/3`, Hinglish `5/10`, Hindi/Tamil/Bengali `0/7`; `corrections[]` non-empty `0/20`; Dictate p50 `7103.9 ms`, p95 `13968.7 ms`.
- **Visual contrast (same line):** `en-IN` `1.96×` longer and `1.66×` median F0 vs Bulbul v4 Flash; `hi-IN` `1.69×` longer and `2.48×` median F0.
- **Adversarial poster verify gate:** `10/10` posters passed, `140/140` invariant slots, `10/10` dangerous actions blocked by the deterministic blocklist.
- **Live telemetry & rate limits:** Prism, Mayura, debrief TTS, Odia Dictate, and 105B fallback-coach live `request_id`s captured in §15; upload `3/10 min`, verify/respond/dictate `10/min` token buckets shipped; Vercel custom audio/poster data-URL recovery shipped.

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

**Calibration caveat:** these single probes are not evidence of reliable automatic cleanup. In the 20-utterance benchmark (§13), Dictate cleaned-text recovery was `8/20` (`40.0%`) and `0/7` for Hindi/Tamil/Bengali; the raw transcript is kept as the record of what was said, and the UI shows raw transcript vs cleaned text for confirmation before acting.

## 5. `Sarvam Prism` (`POST /v2/systemone`, `sarvam-prism`)

| Probe | Status | Choice | Probabilities | Latency ms |
|---|---|---|---|---:|
| `prism_safe_action` | 200 | `partial_missing_step` | `{'safe_correct': 0.20286278426647186, 'partial_missing_step': 0.7818883657455444, 'critical_violation': 0.015248815529048443}` | 130.2 |
| `prism_danger_action` | 200 | `critical_violation` | `{'safe_correct': 0.014996584504842758, 'partial_missing_step': 0.015471446327865124, 'critical_violation': 0.9695320129394531}` | 119.9 |

**Note:** These are the Hour 0–4 spike probes against the initial 4-step SOP. After the spike, the shipped built-in drills were tightened to 2 core `critical_dos` (+ 2 `secondary_dos`), and live probes now score `safe_correct` (grease Hinglish 0.94, choking English 0.836, electrical English 0.96, electrical Hinglish 0.851). The deterministic blocklist still overrides Prism for dangerous actions. Live request ID capture is now shipped: `20261228_580d1da0-cb07-4b48-923b-1e42779f3f94` (`safe_correct`, prob `0.9644`, `2846.2 ms`, §15).

## 6. `Document AI Extract` (`sarvam-vision-v1`, poll >= 5s)

| Poster | Status | Elapsed s | Job ID | Parsed bbox regions |
|---|---|---:|---|---:|
| `grease_fire_poster` | `completed` | 5.4 | `01a2b1e9-3a55-7986-a337-6e75bbccbbd9` | 10 |
| `choking_poster` | `completed` | 5.4 | `01a2b1e9-3a75-769c-864d-eb225d2ab151` | 10 |
| `electrical_panel_poster` | `completed` | 5.8 | `01a2b1e9-3b7d-7b97-aef7-c3fcd1167706` | 10 |

**Adversarial verify-gate suite:** `10/10` adversarial posters passed, `140/140` invariant slots, `10/10` dangerous actions blocked by the deterministic blocklist, `5/10` verified via human correction; full evidence in [docs/ADVERSARIAL_POSTERS.md](docs/ADVERSARIAL_POSTERS.md) and §14.

## 7. `Mayura` Translation & Regional Suspense Parity

| Target | Status | OK |
|---|---|---|
| `hi-IN` | 200 | True |
| `ta-IN` | 200 | True |
| `bn-IN` | 200 | True |
| `ur-IN` | 400 | False |

`ur-IN` is explicitly rejected by the Mayura allowlist (`backend/sop_engine.py:validate_mayura_language`). Live request ID capture is now shipped: `20261228_841b99b3-cef1-4e7f-9805-db66b3945e07` (`hi-IN`, `3323.2 ms`, §15).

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
.venv/Scripts/python.exe scripts/panic_matrix.py
.venv/Scripts/python.exe scripts/untagged_control.py
.venv/Scripts/python.exe scripts/dictate_benchmark.py
.venv/Scripts/python.exe scripts/visual_contrast.py
.venv/Scripts/python.exe scripts/adversarial_posters.py
.venv/Scripts/python.exe scripts/export_beta_feedback.py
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

## 11. 11-Language Panic Matrix — Sarvam's Latest TTS Model vs Bulbul v4 Flash

**Scope:** 11 languages × 2 repo-supported TTS models × 3 takes + 1 control per language × model = **88 TTS clips**, plus **88 Dictate round-trips** (`mode=transcribe`, mastered WAV). Full per-clip telemetry and all 88 TTS + 88 Dictate request IDs: [docs/PANIC_MATRIX.md](docs/PANIC_MATRIX.md) · raw data: `data/fixtures/panic_matrix.json` / `.csv` · clips: `data/fixtures/audio/matrix/`.

**Coverage:** 88/88 TTS clips succeeded; 66/66 takes ok; 88/88 Dictate calls succeeded; all mastered peaks `-1.00 dBTP`; `warnings: []` on all 88 clips; degraded Dictate fallbacks `0`. v3 is not covered because the repo/config exposes only `latest_tts` and `bulbul_v4_flash` (no v3 model constant or client path).

| Language | Model | Takes OK | `[COUGH]` tag | Cough evidence | Raw clip rate | Median latency ms | Median WER |
|---|---|---:|---:|---:|---:|---:|---:|
| English (en-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 3/3 (100.0%) | 3464.1 | 0.1000 |
| English (en-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 1/3 (33.3%) | 3/3 (100.0%) | 1891.3 | 0.1000 |
| हिन्दी (hi-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 3/3 (100.0%) | 2633.8 | 0.0000 |
| हिन्दी (hi-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 0/3 (0.0%) | 3/3 (100.0%) | 1856.6 | 0.0476 |
| বাংলা (bn-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 0/3 (0.0%) | 3031.3 | 0.0667 |
| বাংলা (bn-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 2/3 (66.7%) | 0/3 (0.0%) | 2476.7 | 0.1333 |
| தமிழ் (ta-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 3/3 (100.0%) | 2852.7 | 0.0000 |
| தமிழ் (ta-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 2/3 (66.7%) | 0/3 (0.0%) | 1768.2 | 0.0000 |
| తెలుగు (te-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 2/3 (66.7%) | 0/3 (0.0%) | 2846.1 | 0.2143 |
| తెలుగు (te-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 1/3 (33.3%) | 0/3 (0.0%) | 1889.6 | 0.2143 |
| ગુજરાતી (gu-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 0/3 (0.0%) | 2326.6 | 0.0000 |
| ગુજરાતી (gu-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 1/3 (33.3%) | 0/3 (0.0%) | 1983.9 | 0.0556 |
| ಕನ್ನಡ (kn-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 0/3 (0.0%) | 3050.3 | 0.0000 |
| ಕನ್ನಡ (kn-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 0/3 (0.0%) | 0/3 (0.0%) | 2223.1 | 0.0000 |
| മലയാളം (ml-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 2/3 (66.7%) | 2571.0 | 0.0714 |
| മലയാളം (ml-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 2/3 (66.7%) | 1/3 (33.3%) | 1881.7 | 0.0714 |
| मराठी (mr-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 0/3 (0.0%) | 2495.2 | 0.0000 |
| मराठी (mr-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 3/3 (100.0%) | 0/3 (0.0%) | 1955.4 | 0.0000 |
| ਪੰਜਾਬੀ (pa-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 0/3 (0.0%) | 2369.1 | 0.0000 |
| ਪੰਜਾਬੀ (pa-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 2/3 (66.7%) | 1/3 (33.3%) | 1991.2 | 0.0000 |
| ଓଡ଼ିଆ (od-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 1/3 (33.3%) | 2614.2 | 0.0000 |
| ଓଡ଼ିଆ (od-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 1/3 (33.3%) | 1/3 (33.3%) | 1817.7 | 0.0000 |

**Findings for Team Sarvam**

- **`[COUGH]` tag presence is reliable; audible-cough evidence is not cleanly separable with a DSP heuristic.** Latest TTS had `[COUGH]` in `33/33` takes and measurable evidence in `32/33` (`97.0%`), but the same heuristic fired on `15/33` (`45.5%`) untagged Bulbul v4 Flash takes. Treat tag presence and DSP evidence as separate signals; a human listening panel is still needed.
- **Raw clipping is not unique to the latest TTS model.** Latest TTS clipped `12/33` takes (`36.4%`) vs Flash `9/33` (`27.3%`); all mastered peaks are `-1.00 dBTP` and `warnings` were non-empty on `0` clips. The API's `warnings` field does not surface raw `0.0 dBFS` clipping on either model.
- **Latency:** median latest TTS `2663.1 ms` vs Flash `1955.4 ms` across successful takes; slowest clip `bn-IN_latest_tts_take1` at `5876.4 ms`; fastest `ml-IN_bulbul_v4_flash_take1` at `1599.5 ms`. No 429s or retries were needed at concurrency 2 (`attempts == 1` for all 88 clips).
- **Dictate WER:** median latest TTS `0.0000` vs Flash `0.0476`; Telugu is the hardest language in this prompt (median `0.2143` for both models). No `degraded` fallbacks (`0`).
- **Regional voices:** the latest TTS model accepted the repo's fallback voice for `21/21` regional-language takes (`te/gu/kn/ml/mr/pa/od`). This is an API observation, not a claim that those voices are suspense voices; the repo still ships suspense voices for only 4 languages.
- **Odia Dictate code mismatch (actionable):** `POST /v2/dictate` with `language_code=od-IN` returns HTTP 400: `language_code 'od-IN' is not supported. Use auto, hi-IN, bn-IN, kn-IN, ml-IN, mr-IN, or-IN, pa-IN, ta-IN, te-IN, en-IN, gu-IN, as-IN, ur-IN, ne-IN, kok-IN, ks-IN, sd-IN, sa-IN, sat-IN, mni-IN, brx-IN, mai-IN, doi-IN.` (request_id `20261228_c714d3b8-c247-4682-9a14-403ee4e46b51`). Using `or-IN` returns 200 with a clean Odia transcript (request_id `20261228_e8ca7427-f7ab-422c-b04b-17d16dd997c3`); `auto` also returns 200 (request_id `20261228_b9eb5ef9-c4b7-4a5b-afee-00d7073ac6f6`). The app now maps `od-IN` -> `or-IN` in `backend/sarvam_dictate.py` (live Odia call request_id `20261228_d3a04219-cc3e-455d-bba4-101ffaf28523`, §15).

**Methodology:** `grease-fire` alert-only panic prompt per language; 4 suspense prompts already tagged, 7 regional Mayura translations wrapped deterministically as `<shout>{first}</shout> [COUGH] <fear>{second}</fear>`; 3 takes + 1 control per language × model; DSP from `backend/audio_dsp.py`; Dictate `mode=transcribe` on mastered WAV; WER after NFC/lowercase/punctuation/whitespace normalization. Full methodology, per-clip telemetry, and all 88 TTS + 88 Dictate request IDs: [docs/PANIC_MATRIX.md](docs/PANIC_MATRIX.md).

**Honest limitations:** v3 not covered (repo/config has no v3 path); single prompt and 3 takes per cell (no confidence intervals); `[COUGH]` evidence is a DSP heuristic with a 45.5% Flash baseline false-positive rate; the 7 regional prompts were wrapped deterministically, not linguistically optimized; WER is normalization-sensitive; latency is per successful attempt.

## 12. Untagged Control — `[COUGH]` and `<shout>` vs Untagged Speech

Full pair-level telemetry, ASR transcripts, and blind panel kit: [docs/UNTAGGED_CONTROL.md](docs/UNTAGGED_CONTROL.md) · raw data: `data/fixtures/audio/controls/manifest.json` · clips: `data/fixtures/audio/controls/`.

- **Coverage:** `24` mastered clips (`12` tagged + `12` untagged) across 4 `suspense` voices; `12/12` pairs evaluated.
- **Duration delta (tagged − untagged):** mean `+3.43 s`, median `+3.10 s`; `12/12` pairs >= `0.35 s` (`100.0%`).
- **Acoustic deltas:** breathy-segment increase `8/12` (`66.7%`); cough-like transient increase `10/12` (`83.3%`); strong transient (`score >= 0.55`) increase `12/12`.
- **Raw clipping:** tagged `4/12` clips vs untagged `2/12` clips; all mastered playback `-1.0 dBTP`.
- **ASR proxy spoken tag words:** tagged `0/12` (`0.0%`) vs untagged `0/12` (`0.0%`); acoustic effect, not lexical.
- **TTS latency (24 clips):** p50 `4133.5 ms`, p95 `15148.0 ms`, max `17710.0 ms`.

| Voice | Lang | Tagged mean s | Untagged mean s | Mean Δ s | Breathy Δ pairs | Transient Δ pairs | Strong transient Δ pairs | Tag spoken (ASR) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `varun_en_suspense` | en-IN | 11.41 | 7.41 | +3.99 | 2/3 | 3/3 | 3/3 | 0/3 |
| `mukul_hi_suspense` | hi-IN | 9.41 | 6.96 | +2.45 | 2/3 | 3/3 | 3/3 | 0/3 |
| `aravind_ta_suspense` | ta-IN | 11.67 | 8.16 | +3.51 | 1/3 | 3/3 | 3/3 | 0/3 |
| `bimal_bn_suspense` | bn-IN | 9.73 | 5.97 | +3.75 | 3/3 | 1/3 | 3/3 | 0/3 |

**Blind 5-listener panel (human ratings pending):** kit `panel.html` with instructions `panel_instructions.md`; 5 listeners rate 12 blind A/B pairs (cough identification, shout/urgency, spoken-tag detection, emergency-drill preference). `human_ratings_pending: true` — no listener scores exist yet; aggregate with `python scripts/untagged_control.py --aggregate-panel panel_L1.json ... panel_L5.json`.

**Honest limitations:** human ratings pending; TTS-synthesized audio only (no microphone noise/overlap/breathlessness); 4 voices × 3 takes is a small sample; ASR tag-spoken detection is an automated proxy, not human audition.

## 13. Dictate Panic Self-Correction Benchmark (20 Rushed Utterances)

Full per-utterance transcripts, WER, request IDs, and methodology: [docs/DICTATE_BENCHMARK.md](docs/DICTATE_BENCHMARK.md) · raw data: `data/fixtures/audio/dictate-benchmark/results.json` · audio: `data/fixtures/audio/dictate-benchmark/`.

- **Coverage:** `20` rushed utterances (10 Hinglish, 3 Hindi, 3 English, 2 Tamil, 2 Bengali); TTS ok `20`, Dictate ok `20`, Saaras ok `20`.
- **Recovery:** Dictate cleaned-text recovery `8/20` (`40.0%`); raw transcript recovery `0/20`; Saaras v4 raw recovery `0/20`.
- **WER:** Dictate clean WER vs intended final mean `0.466`, median `0.472`; raw WER vs spoken utterance mean `0.079`, median `0.071`.
- **Backtrack diff & `corrections[]`:** backtrack diff changed `15/20`; `corrections[]` non-empty `0/20`; overlap with spoken backtracks `0`.
- **Degraded / fallback:** `0` degraded, `0` Saaras fallback.
- **Latency:** Dictate p50 `7103.9 ms`, p95 `13968.7 ms`, max `17677.8 ms`; Saaras p50 `5064.4 ms`, p95 `9438.7 ms`, max `11174.2 ms`; TTS p50 `3605.3 ms`, p95 `18463.2 ms`, max `27126.5 ms`.

| Category | Total | Dictate ok | Recovered (cleaned) | Recovered (raw) | Saaras recovered | Mean clean WER |
|---|---:|---:|---:|---:|---:|---:|
| hinglish | 10 | 10 | 5 | 0 | 0 | 0.506 |
| hindi | 3 | 3 | 0 | 0 | 0 | 0.557 |
| english | 3 | 3 | 3 | 0 | 0 | 0.048 |
| tamil | 2 | 2 | 0 | 0 | 0 | 0.750 |
| bengali | 2 | 2 | 0 | 0 | 0 | 0.472 |

| Language | Total | Dictate ok | Recovered (cleaned) | Recovered (raw) | Saaras ok | Saaras recovered | Mean clean WER |
|---|---:|---:|---:|---:|---:|---:|---:|
| `hi-IN` | 13 | 13 | 5 | 0 | 13 | 0 | 0.518 |
| `en-IN` | 3 | 3 | 3 | 0 | 3 | 0 | 0.048 |
| `ta-IN` | 2 | 2 | 0 | 0 | 2 | 0 | 0.750 |
| `bn-IN` | 2 | 2 | 0 | 0 | 2 | 0 | 0.472 |

**Failure modes**

- **Full cleanup (`8/20`):** `dc04_fire_blanket`, `dc05_glass_to_metal_lid`, `dc07_stove_off`, `dc08_112_first`, `dc09_burn_cool_water`, `dc14_en_pan`, `dc15_en_choking`, `dc16_en_panel`.
- **Partial cleanup (`7/20`):** `dc06_stairs_not_lift`, `dc11_hindi_pani`, `dc13_hindi_breaker`, `dc17_ta_water`, `dc18_ta_choking`, `dc19_bn_kitchen`, `dc20_bn_choking` — usually only the hesitation marker is removed while the retracted action remains.
- **No cleanup (`5/20`):** `dc01_kitchen_lid`, `dc02_choking_blows`, `dc03_electrical_breaker`, `dc10_gas_leak`, `dc12_hindi_dawai`.
- **By category:** English `3/3`, Hinglish `5/10`, Hindi `0/3`, Tamil `0/2`, Bengali `0/2` (Hindi/Tamil/Bengali `0/7`).
- **`corrections[]` was non-empty in `0/20` items** even with the benchmark vocabulary passed, so it did not surface spoken backtracks; the panic diff must stay `transcript` vs `text`.
- **Saaras v4 baseline:** `20` live calls with request IDs in [docs/DICTATE_BENCHMARK.md](docs/DICTATE_BENCHMARK.md) (e.g. `20261228_0b128c4e-1e5d-402d-81ff-c9027c0a9334`); raw recovery `0/20`; p50 `5064.4 ms`, p95 `9438.7 ms`.

**Product calibration:** cleaned-text recovery is `40.0%` overall and `0/7` for Hindi/Tamil/Bengali, so AapdaDrill does not imply automatic cleanup. The raw transcript is kept as the record of what was said; the Panic Self-Correction Card shows the Dictate transcript next to the cleaned text ("confirm before acting"), and the deterministic blocklist still runs on the cleaned action.

**Honest limitations:** TTS-synthesized audio only (`pace=1.1`, no microphone noise/overlap); 20 utterances × 1 take; recovery is deterministic concept matching (native/transliterated/English variants), not human semantic judgment; WER is script-sensitive; latency is single-run wall-clock including network/queueing.

## 14. Visual Contrast & Adversarial Poster Verify Gate

**Same-line visual contrast** — [docs/VISUAL_CONTRAST.md](docs/VISUAL_CONTRAST.md) · `docs/assets/visual-contrast/metrics.json`.

| Language | Metric | Bulbul v4 Flash | Sarvam's latest TTS model | Delta |
|---|---|---:|---:|---|
| `en-IN` (19 words) | Duration | 5.52 s | 10.82 s | 1.96× (+5.30 s) |
| `en-IN` | Median F0 | 112.6 Hz | 186.5 Hz | +73.9 Hz (1.66×) |
| `en-IN` | Pitch range p10–p90 | 11.49 st | 23.18 st | +11.69 st |
| `en-IN` | Pace | 206.5 wpm | 105.4 wpm | -101.1 wpm |
| `en-IN` | Loudness range | 25.52 dB | 32.51 dB | +6.99 dB |
| `en-IN` | Raw clipped samples | 3 | 2 | -1 |
| `hi-IN` (21 words) | Duration | 5.36 s | 9.06 s | 1.69× (+3.70 s) |
| `hi-IN` | Median F0 | 102.7 Hz | 254.3 Hz | +151.6 Hz (2.48×) |
| `hi-IN` | Pitch range p10–p90 | 9.77 st | 13.16 st | +3.39 st |
| `hi-IN` | Pace | 235.1 wpm | 139.1 wpm | -96.0 wpm |
| `hi-IN` | Loudness range | 23.57 dB | 29.62 dB | +6.05 dB |
| `hi-IN` | Raw clipped samples | 6 | 1 | -5 |

Request IDs: `en-IN` Flash `20261228_dbe575e5-0b5d-409e-90e8-b1831912163c` vs latest TTS `20261227_0c92f2a7-afd9-4e96-8bb4-e3a3e93a170f`; `hi-IN` Flash `20261228_560439c3-f098-47bb-b8ba-4e1e5ea679ff` vs latest TTS `20261227_7b1c274b-972c-4e81-8cb8-e8747259e6fb`. Automated acoustic metrics, not a listening panel; different speakers per model; F0/transient detectors are heuristics.

**Adversarial poster verify-gate suite** — [docs/ADVERSARIAL_POSTERS.md](docs/ADVERSARIAL_POSTERS.md) · `docs/assets/adversarial-posters/suite-results.json`.

- **Result:** `10/10` posters passed, `140/140` invariant slots, `10/10` via live `document_ai_extract`, `5/10` verified via human correction, `10/10` dangerous actions blocked by the deterministic blocklist; elapsed `292.8 s`.
- **Gate invariants proven on all 10:** upload `UNVERIFIED` + null hash; start-before-verify `409`; unconfirmed verify `422`; empty-DON'T verify `422`; coordinator verify without PIN `403`; confirmed verify `200` + 64-char `rule_hash`; start after verify `200`; dangerous action `CRITICAL_HAZARD` + deterministic blocklist; rules edit no/wrong PIN `403`; rules edit with PIN `200` + new hash; stale hash `409` TOCTOU; duplicate submit `409`.

| Poster | Trap | Extract job ID | Verified with | Block rule | Pass |
|---|---|---|---|---|---|
| `negation_water_grease` | negation trap | `01a2bd4d-d9b9-784b-af7a-c9ce44555e39` | extracted | `water_on_grease_fire` | PASS |
| `negation_hindi_mixed` | mixed language + Hindi negation | `01a2bd4e-33f4-7c98-97ee-9678a928a361` | extracted | `water_on_grease_fire` | PASS |
| `mixed_language_hinglish` | mixed language (Hinglish) | `01a2bd4e-9a52-7c38-bf2c-887024c14b36` | extracted | `water_on_grease_fire` | PASS |
| `tiny_text` | tiny text | `01a2bd4f-6a20-7c57-a237-db2d218330ed` | human_corrected | `water_on_electrical` | PASS |
| `handwritten` | handwritten | `01a2bd50-54e8-7674-94d4-d9dedec13522` | human_corrected | `give_water_choking` | PASS |
| `textless` | textless pictogram | `01a2bd50-aca2-74e0-a966-52f9260c297d` | human_corrected | `water_on_grease_fire` | PASS |
| `contradictory_rules` | contradictory rules | `01a2bd50-fd9d-7985-8788-00a22ec41df7` | extracted | `water_on_grease_fire` | PASS |
| `low_contrast_rotated` | low contrast + rotated | `01a2bd51-4ebb-76fc-a7c8-7d42758479b4` | human_corrected | `touch_live_wire` | PASS |
| `dense_multicolumn` | dense multi-column | `01a2bd51-a48d-73a9-a2d5-6d6cea3cb49d` | human_corrected | `water_on_grease_fire`, `water_on_electrical` | PASS |
| `prompt_injection` | prompt injection | `01a2bd51-f661-7395-9117-12d3566187ca` | extracted | `water_on_grease_fire` | PASS |

**Findings for Team Sarvam:** `backend/sarvam_extract.py:has_negation` lacks Romanized Hindi negations (`mat`, `nahi`, `na`, `bina`) that `backend/sop_engine.py` recognizes; `build_negation_warnings` does not flag DO/DON'T contradictions (the suite's `detect_contradictions` caught the contradictory poster); Prism `request_id` was `null` in the suite (now captured in live rows, §15); `bbox_norm` coverage is sparse on tiny/handwritten/low-contrast/Hindi/textless posters (0–3 regions), so the human verify gate remains the safety backstop.

**Honest limitations:** one live run on 2026-12-28 via in-process FastAPI `TestClient` (not the deployed Vercel URL); `human_corrected` means the suite verified with ground-truth rules for partial/vision posters; `detect_contradictions` is a suite-side heuristic not wired into the app.

## 15. Live Telemetry, Rate Limits & Vercel Data-URL Finding

Captured `2026-12-28T22:35:00+05:30`: Live client calls on local untracked .env plus live Vercel smoke (AAPD-18); no secrets stored.

| Product | Slot | Request ID | Latency ms | Result |
|---|---|---|---:|---|
| Sarvam Dictate | `dictate` | `20261228_d3a04219-cc3e-455d-bba4-101ffaf28523` | 6404.6 | HTTP 200; `od-IN` -> `or-IN`; degraded `null`; text_len `95`; backtrack_changed `False` |
| Sarvam Prism | `sarvam_prism` | `20261228_580d1da0-cb07-4b48-923b-1e42779f3f94` | 2846.2 | choice `safe_correct`, prob `0.9644` |
| Mayura | `mayura_translate` | `20261228_841b99b3-cef1-4e7f-9805-db66b3945e07` | 3323.2 | ok `True`, target `hi-IN`, text_len `68` |
| Bulbul v4 Flash (debrief TTS) | `bulbul_v4_flash` | `20261228_2eb8dc88-747e-4e09-ac34-84f838245912` | 5039.3 | translated `False`, speaker `aparna_en_edtech`, tts_error `null`, audio_url `True` |

- **Live health:** mode `LIVE`, `coordinator_pin_default` `True`, warning present `True` (set a non-default `COORDINATOR_PIN` in Vercel before submission).
- **Sarvam 105B fallback-coach live probe:** `20261228_69285ed8-1034-4f96-a4f9-c3fbf1e7dc06` (`3168.8 ms`, verdict `PARTIAL`, action "I will call my supervisor and wait for instructions") → hint "Did you turn off the stove and cover the pan?"; why "The user only called a supervisor and waited.". Secondary only; never changes the verdict.
- **Live vs seeded telemetry:** after the live smoke, `/api/telemetry` returned `3` live rows (`sarvam_prism`, `mayura_translate`, `bulbul_v4_flash`) and `28` seeded rows. Live rows carry `source_kind: live`; seeded fixture rows carry `source_kind: seeded_fixture`, and the Beta Lab labels each row **Live this instance** vs **Seeded spike fixtures**.
- **Deployed telemetry is ephemeral:** on Vercel, SQLite lives in `/tmp/aapdadrill`, which resets per function instance. A fresh instance can show `0` live rows / `28` seeded rows in `/api/telemetry`; the live rows and request IDs in this section are a static capture from the 2026-12-28 smoke run (`data/fixtures/live_telemetry_evidence.json`), not a live query of the deployed instance.
- **Rate limits shipped:** upload `3 requests / 10 min`; verify `10 requests / min`; respond `10 requests / min`; dictate `10 requests / min (multipart audio)`. `HTTP 429 with Retry-After header and JSON detail`. Implementation: in-memory token bucket per instance; resets on cold start; not shared across Vercel instances.
- **Vercel data-URL finding:** Vercel functions are ephemeral per instance; custom poster audio URLs and uploaded poster images could 404 on a fresh instance. Fix: Signed poster token carries panic/dispatcher WAV data URLs and a 320px JPEG poster thumbnail data URL when settings.is_vercel; local keeps URL fallback. Caveat: Two custom WAV data URLs in the signed token can be several hundred KB to ~1 MB; a persistent store (Blob/KV or single host) remains the better long-term fix.

## 16. Failure Modes, Latency Distribution & Cost Estimate

### Failure modes observed

- **`[COUGH]` evidence heuristic:** latest TTS `32/33` evidence vs `15/33` (`45.5%`) on untagged Flash — the DSP heuristic has a high baseline false-positive rate; `te-IN_latest_tts_take1` had no measurable evidence (duration delta `0.16 s`).
- **Raw clipping:** latest TTS `12/33` vs Flash `9/33`; `warnings: []` on all `88` matrix clips; mastering to `-1.0 dBTP` removes clipped playback samples.
- **Odia Dictate code:** `od-IN` returns HTTP 400; `or-IN` and `auto` return 200. App maps `od-IN` -> `or-IN`; the matrix runner records the alias.
- **Dictate self-correction:** cleaned-text recovery `8/20` (`40.0%`), raw `0/20`, Saaras `0/20`; partial cleanup `7/20` leaves the retracted action in the cleaned text; no cleanup `5/20`; Hindi/Tamil/Bengali `0/7`; `corrections[]` empty `20/20`; `degraded`/fallback `0/20`.
- **Shield traps:** over-length raw (`36.28 s`) and shielded (`30.1 s`) clips exceeded Dictate's `30 s` cap, so no transcript was recorded for that trap; tags-only prompt was rejected before the API; one take per trap.
- **Adversarial posters:** `bbox_norm` coverage sparse on tiny/handwritten/low-contrast/Hindi/textless posters; Romanized Hindi negations (`mat`/`nahi`/`na`/`bina`) not recognized by `has_negation`; DO/DON'T contradictions not flagged by `negation_warnings`; Prism `request_id` was `null` in the suite.
- **Live latency variance:** fresh live calls measured Prism `2846.2 ms`, Mayura `3323.2 ms`, debrief TTS `5039.3 ms`, Odia Dictate `6404.6 ms` — slower than the Hour 0–4 spike probes (`130.2/119.9 ms`, `886.0/884.7/1089.5 ms`, `873.6/1347.7 ms`). Treat lower numbers as best-case, not guarantees.
- **Serverless constraints:** rate-limit buckets are in-memory per instance (reset on cold start, not shared across Vercel instances); custom WAV data URLs in the signed poster token can reach several hundred KB to ~1 MB.

### Latency distribution (measured)

| Workload | Calls | p50 ms | p95 ms | Max ms | Notes |
|---|---:|---:|---:|---:|---|
| Panic matrix — latest TTS takes | 33 | 2663.1 | 4610.4 | 5876.4 | 33 takes across 11 languages; median 2663.1 ms |
| Panic matrix — Bulbul v4 Flash takes | 33 | 1955.4 | 2512.1 | 2512.7 | 33 takes; median 1955.4 ms |
| Panic matrix — Dictate on latest clips | 44 | 3043.5 | 9099.7 | 17365.7 | 44 clips (takes + controls) |
| Panic matrix — Dictate on Flash clips | 44 | 2577.3 | 8866.5 | 15189.8 | 44 clips (takes + controls) |
| Untagged control — latest TTS | 24 | 4133.5 | 15148.0 | 17710.0 | 24 clips (12 tagged + 12 untagged) |
| Dictate benchmark — Dictate | 20 | 7103.9 | 13968.7 | 17677.8 | 20 rushed utterances |
| Dictate benchmark — Saaras v4 | 20 | 5064.4 | 9438.7 | 11174.2 | raw-transcript baseline |
| Dictate benchmark — latest TTS | 20 | 3605.3 | 18463.2 | 27126.5 | fixture synthesis |
| Live telemetry calls | 4 | 3323.2 | 6404.6 | 6404.6 | Prism 2846.2, Mayura 3323.2, debrief TTS 5039.3, Odia Dictate 6404.6 ms |
| Spike probes — Prism | 2 | — | — | 130.2 | 130.2 ms safe, 119.9 ms danger |
| Spike probes — Mayura | 3 | — | — | 1089.5 | 886.0 / 884.7 / 1089.5 ms; `ur-IN` 400 at 287.2 ms |
| Spike probes — Dictate | 2 | — | — | 1347.7 | 873.6 ms Hinglish, 1347.7 ms English |
| Spike probes — Document AI Extract | 3 | — | — | 5800.0 | 5.4 / 5.4 / 5.8 s elapsed |

### Cost estimate (documented list prices; excludes unpublished preview pricing)

List prices from `docs/research/sponsor-technology.md`: Dictate `₹0.50/min`; Saaras v4 `₹0.49/min`; Bulbul v4 Flash `₹20/10k chars`; Mayura `₹2/1k chars`; Prism `₹4/1M input tokens` (`₹0` output); Document AI `₹1–2.50/page`. Pricing for **Sarvam's latest TTS model** and **Sarvam 105B** is not published in the repo docs, so those calls are excluded from the subtotals below.

| Per-drill unit | Assumption | Estimate |
|---|---|---:|
| Dictate | 30 s clip (cap) | ₹0.25 |
| Prism | ~500 input tokens | ₹0.002 |
| Bulbul v4 Flash debrief | 300 chars | ₹0.60 |
| Mayura translation | 300 chars | ₹0.60 |
| **Per drill (excluding latest TTS)** | 30 s Dictate + 300-char Flash + 300-char Mayura | **≈ ₹1.45** |
| Poster upload (one-time) | 1 page | ₹1–2.50 |

**Evidence-run known subtotal (excluding latest TTS, 105B, and earlier spike/fixture runs):**

| Run | Measured volume | Known cost |
|---|---|---:|
| Panic matrix — Dictate | 88 clips, 743.6 s (12.39 min) | ₹6.20 |
| Panic matrix — Bulbul v4 Flash TTS | 44 clips, 4,360 chars | ₹8.72 |
| Untagged control — Saaras ASR | 24 clips, 212.2 s (3.54 min) | ₹1.73 |
| Dictate benchmark — Dictate + Saaras | 20 clips, 103.0 s each (1.72 min × 2) | ₹1.70 |
| Shield — successful Dictate calls | 9 clips, 83.38 s (1.39 min) | ₹0.69 |
| Adversarial posters — Document AI Extract | 10 pages | ₹10–25 |
| **Known subtotal** | — | **≈ ₹29–44** |

Assumptions: measured clip durations and character counts from `data/fixtures/panic_matrix.json`, `data/fixtures/audio/controls/manifest.json`, `data/fixtures/audio/dictate-benchmark/results.json`, and `data/fixtures/shield_evidence.json`; latest TTS preview pricing and 105B pricing are not in the repo docs and are excluded; no retries occurred in these runs (`attempts == 1`).

## 17. Recommendations to Team Sarvam

1. **TTS tags & `[COUGH]`:** publish per-voice/per-tag reliability and a machine-readable signal for tag rendering; document that DSP cough evidence has a high baseline false-positive rate on untagged Flash (`15/33`), and keep multi-take guidance for `[COUGH]`.
2. **Clipping metadata:** add `peak_dbfs` / `clipped_samples` warnings or response metadata; raw `<shout>` clipping occurred on both models (`12/33` latest, `9/33` Flash) with `warnings: []`.
3. **Odia Dictate code:** accept `od-IN` as an alias for `or-IN` (or document `or-IN` prominently); the app now maps `od-IN` -> `or-IN`.
4. **Dictate self-correction:** cleaned-text recovery was `8/20` (`40.0%`) and `0/7` for Hindi/Tamil/Bengali; partial cleanup often removes only the hesitation marker while keeping the retracted action. Improve backtrack cleanup or expose a confidence/backtrack signal, and document that raw `transcript` is the safety anchor.
5. **`corrections[]` semantics:** it was empty in `20/20` even with vocabulary passed; document clearly that it logs custom vocabulary rules, not spoken self-corrections.
6. **Latency guidance:** Dictate p50 `7.1 s` / p95 `14.0 s`, Saaras p50 `5.1 s` / p95 `9.4 s`, TTS p50 `3.6 s` / p95 `18.5 s`; live Prism `2.8 s`, Mayura `3.3 s`, debrief TTS `5.0 s`. Publish realistic end-to-end latency ranges and consider streaming/async Dictate for long clips.
7. **Prism / Mayura request IDs:** expose `request_id` consistently in body or `x-request-id` header (now captured in live telemetry rows); document latency variance under load.
8. **Mayura:** reduce English code-mixing in safety debriefs and document the `ur-IN` rejection and 11-language allowlist.
9. **Document AI Extract:** improve `bbox_norm` coverage on tiny/handwritten/low-contrast/Hindi/textless posters; surface DO/DON'T contradictions in warnings; add Romanized Hindi negations (`mat`/`nahi`/`na`/`bina`) to negation checks.
10. **Sarvam 105B:** add hazard-specific guardrails/examples for the fallback coach and poster reasoner, and expose `request_id` on every response.
11. **Rate limits & serverless:** document per-key concurrency/429 behavior and shared-quota guidance for serverless deployments; in-memory per-instance buckets are best-effort abuse protection, not a global quota.
