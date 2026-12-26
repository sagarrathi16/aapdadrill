# Hour 0–4 Live Physics Spike — AapdaDrill vs Sukhan Backup

> Generated: 2026-12-26T10:31:49.901187+00:00 · Public model label: **"Sarvam's latest TTS model"** · Flash baseline: **Bulbul v4 Flash**

## Decision

**`LOCK_AAPDADRILL`**

| Gate | Result |
|---|---|
| `cough_yield_ge_50pct` | **True** |
| `shout_mastered_ok` | **True** |
| `dictate_ok` | **True** |
| `prism_ok` | **True** |
| `extract_ok` | **True** |
| `mayura_ok` | **True** |
| `mayura_ur_rejected` | **True** |

## Provisioning & Stream Probe

- `POST /text-to-speech`: status `200`, latency `1423.8 ms`, request_id `20261226_b71d0f67-73b5-41bd-9669-7919f5778f2c`
- `POST /text-to-speech/stream`: status `200`, stream_enabled `True`

## Spike A — `[COUGH]` Multi-Take Yield (`hi/en/ta/bn` suspense voices)

- **Cough tag presence yield:** `12/12` (`100.0%`)
- **Duration-delta evidence (take vs no-`[COUGH]` control >= 0.35s):** `8/12` (`66.7%`)
- **Breathy-segment evidence (take > control):** `5/12`
- **Isolated `[COUGH]` clip durations:** `[1.36, 1.04, 1.84, 1.68]` s
- **Short-prompt calibration deltas (with - without `[COUGH]`):** `[1.68, 1.36, 2.08, 0.16]` s
- **Raw clipping:** `9` takes had raw `0.0 dBFS` clipped samples; max `3` samples
- **Mastered playback:** all mastered peaks <= `-1.0 dBTP` = `True`

| Voice | Lang | Take | Cough | Evidence | Duration Δ s | Raw Peak dBFS | Clipped | Max Run | Mastered dBTP | LUFS | Latency ms | Request ID | Warnings |
|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `varun_en_suspense` | en-IN | 1 | True | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control | 1.92 | 0.0 | 2 | 1 | -1.0 | -16.91 | 2531.9 | `20261226_de97a5a7-24fe-4a65-a683-746b8274337d` | `[]` |
| `varun_en_suspense` | en-IN | 2 | True | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control | 0.88 | -0.0 | 3 | 2 | -1.0 | -16.18 | 3515.4 | `20261226_25f2cf65-927a-4254-ad6b-8261a6eb4579` | `[]` |
| `varun_en_suspense` | en-IN | 3 | True | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control | 2.4 | -0.0 | 2 | 1 | -1.0 | -17.21 | 2682.6 | `20261226_144a28ef-b024-4002-bee6-f6a8a2db8bbf` | `[]` |
| `mukul_hi_suspense` | hi-IN | 1 | True | duration_delta_vs_control, transient_count_vs_control | 0.64 | -0.0 | 1 | 1 | -1.0 | -15.0 | 2685.8 | `20261226_a558dd5a-781c-402d-b42c-6d4b99ad2292` | `[]` |
| `mukul_hi_suspense` | hi-IN | 2 | True | duration_delta_vs_control, transient_count_vs_control | 0.4 | -0.01 | 0 | 0 | -1.0 | -15.46 | 2718.4 | `20261226_56904016-5f61-4f97-b13f-408a52fa020d` | `[]` |
| `mukul_hi_suspense` | hi-IN | 3 | True | transient_count_vs_control | 0.08 | -0.0 | 2 | 1 | -1.0 | -15.1 | 2591.2 | `20261226_8f928515-2994-44b8-95e7-a13c4fc847e0` | `[]` |
| `aravind_ta_suspense` | ta-IN | 1 | True |  | 0.32 | -0.0 | 2 | 1 | -1.0 | -15.33 | 2500.3 | `20261226_8d43765e-5206-4f76-aca8-4346b8a52cf5` | `[]` |
| `aravind_ta_suspense` | ta-IN | 2 | True | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control | 3.68 | -0.05 | 0 | 0 | -1.0 | -15.68 | 2552.1 | `20261226_74ac51db-93d4-45e3-af64-6ddae13c7449` | `[]` |
| `aravind_ta_suspense` | ta-IN | 3 | True | duration_delta_vs_control, transient_count_vs_control | 3.6 | -0.17 | 0 | 0 | -1.0 | -15.36 | 2415.7 | `20261226_25856b39-eac0-4295-8778-d429a99c8f93` | `[]` |
| `bimal_bn_suspense` | bn-IN | 1 | True | transient_count_vs_control | -0.48 | -0.0 | 1 | 1 | -1.0 | -16.37 | 2213.8 | `20261226_eeeb5c7a-0c08-4271-9c04-ec44ffbbfbc1` | `[]` |
| `bimal_bn_suspense` | bn-IN | 2 | True |  | -0.56 | -0.0 | 1 | 1 | -1.0 | -15.7 | 2215.1 | `20261226_6ccf76e8-7e82-4d40-b87a-55ae6ce82b18` | `[]` |
| `bimal_bn_suspense` | bn-IN | 3 | True | duration_delta_vs_control, breathy_segments_vs_control | 1.28 | -0.0 | 1 | 1 | -1.0 | -16.07 | 2270.7 | `20261226_490aefb2-ff18-4a4e-817c-678502ceb75b` | `[]` |

> **Methodology:** `[COUGH]` tag presence is measured by comparing each take against a no-`[COUGH]` control synthesized with the same voice and prompt (duration delta + breathy-segment count), plus isolated `[COUGH]` calibration clips and short with/without prompts. This is an automated acoustic check; raw and mastered WAVs are saved under `tmp/spike/` for human audition. In full prompts the cough often renders as a softer breathy burst rather than a loud isolated cough.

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

### Short-prompt calibration (`<shout>Help! Fire in the kitchen!</shout> [COUGH] <fear>What do I do?!</fear>`)

| Lang | Speaker | With `[COUGH]` s | Without `[COUGH]` s | Delta s |
|---|---|---:|---:|---:|
| en-IN | `varun_en_suspense` | 6.66 | 4.98 | 1.68 |
| hi-IN | `mukul_hi_suspense` | 5.94 | 4.58 | 1.36 |
| ta-IN | `aravind_ta_suspense` | 6.5 | 4.42 | 2.08 |
| bn-IN | `bimal_bn_suspense` | 4.98 | 4.82 | 0.16 |

## Dictate Probe (`POST /v2/dictate`, exact path, no trailing slash)

- **dictate_hinglish_panic**: status `200`, degraded `None`, request_id `20261226_f78db710-16bf-4c68-a8e7-25776322a6a2`  
  - raw `transcript`: `पानी डालो। नहीं नहीं, wait। Metal lid से ढक दो और stove बंद करो।`  
  - cleaned `text`: `पानी डालो। Wait, metal lid से ढक दो और stove बंद करो।`  
  - backtrack diff: `Removed: नहीं नहीं, wait। Metal -> Added: Wait, metal`
- **dictate_english_panic**: status `200`, degraded `None`, request_id `20261226_77cb3f27-8e6e-4ebf-a754-caca18b0c38d`  
  - raw `transcript`: `Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? Stay calm. Turn off the stove and cover the pan with a metal lid.`  
  - cleaned `text`: `Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? Stay calm. Turn off the stove and cover the pan with a metal lid.`  
  - backtrack diff: ``

## Sarvam Prism Probe (`POST /v2/systemone`, `sarvam-prism`)

- **prism_safe_action**: status `200`, choice `partial_missing_step`, probabilities `{'safe_correct': 0.20286278426647186, 'partial_missing_step': 0.7818883657455444, 'critical_violation': 0.015248815529048443}`, latency `130.2 ms`
- **prism_danger_action**: status `200`, choice `critical_violation`, probabilities `{'safe_correct': 0.014996584504842758, 'partial_missing_step': 0.015471446327865124, 'critical_violation': 0.9695320129394531}`, latency `119.9 ms`

## Document AI Extract Probe (`sarvam-vision-v1`, poll >= 5s)

- **grease_fire_poster**: ok `True`, status `completed`, elapsed `5.4 s`, job `01a2b1e9-3a55-7986-a337-6e75bbccbbd9`, parsed regions `10`
- **choking_poster**: ok `True`, status `completed`, elapsed `5.4 s`, job `01a2b1e9-3a75-769c-864d-eb225d2ab151`, parsed regions `10`
- **electrical_panel_poster**: ok `True`, status `completed`, elapsed `5.8 s`, job `01a2b1e9-3b7d-7b97-aef7-c3fcd1167706`, parsed regions `10`

## Mayura Probe (`mayura:v1`)

- target `hi-IN`: status `200`, ok `True`
- target `ta-IN`: status `200`, ok `True`
- target `bn-IN`: status `200`, ok `True`
- target `ur-IN`: status `400`, ok `False`

## Spike B — Sukhan Backup Readiness (`12` couplet clips)

- ok takes: `12/12`
- mean detected silence gap: `332.8 ms`

| Clip | Speaker | Lang | Take | Duration s | Gaps | Mastered dBTP | Request ID |
|---|---|---|---:|---:|---:|---:|---|
| `spike_b_sukhan_hi_1_take1` | `ratan_hi_latenight_warm` | hi-IN | 1 | 9.3 | 690.0ms, 310.0ms, 160.0ms, 330.0ms, 90.0ms, 240.0ms, 230.0ms, 220.0ms | -1.0 | `20261226_71ff3e22-85bd-4e55-affa-5ce19b77f85c` |
| `spike_b_sukhan_hi_1_take2` | `ratan_hi_latenight_warm` | hi-IN | 2 | 8.9 | 1450.0ms, 220.0ms, 190.0ms, 360.0ms, 150.0ms | -1.0 | `20261226_383ee259-de3c-45ce-ba09-3cb03b8700ff` |
| `spike_b_sukhan_hi_1_take3` | `ratan_hi_latenight_warm` | hi-IN | 3 | 8.82 | 790.0ms, 280.0ms, 260.0ms, 200.0ms, 380.0ms, 210.0ms | -1.0 | `20261226_3fedc6cb-a452-43a7-a47e-ffe3b85a853c` |
| `spike_b_sukhan_hi_2_take1` | `ratan_hi_latenight_warm` | hi-IN | 1 | 8.36 | 340.0ms, 130.0ms, 380.0ms, 290.0ms, 400.0ms, 490.0ms, 510.0ms, 180.0ms | -1.0 | `20261226_2930da69-b9a9-426f-b158-d92733e7a9ff` |
| `spike_b_sukhan_hi_2_take2` | `ratan_hi_latenight_warm` | hi-IN | 2 | 7.64 | 210.0ms, 130.0ms, 210.0ms, 200.0ms, 190.0ms, 380.0ms, 570.0ms, 190.0ms | -1.0 | `20261226_e139d73a-b7c7-4c57-85e6-10cd0d8308ea` |
| `spike_b_sukhan_hi_2_take3` | `ratan_hi_latenight_warm` | hi-IN | 3 | 7.72 | 340.0ms, 140.0ms, 620.0ms, 350.0ms, 350.0ms, 360.0ms, 340.0ms, 100.0ms | -1.0 | `20261226_7b74280c-4355-4e63-9baa-4c948e0a4297` |
| `spike_b_sukhan_mr_1_take1` | `mrunal_mr_narration` | mr-IN | 1 | 9.06 | 1050.0ms, 510.0ms, 130.0ms, 370.0ms, 240.0ms, 450.0ms, 210.0ms | -1.0 | `20261226_bc7f696f-0a6a-407a-a9cc-25093d084d9b` |
| `spike_b_sukhan_mr_1_take2` | `mrunal_mr_narration` | mr-IN | 2 | 8.74 | 930.0ms, 500.0ms, 410.0ms, 90.0ms, 130.0ms, 300.0ms, 430.0ms, 120.0ms | -1.0 | `20261226_04da0cce-7cf7-4e41-8810-02e7951d4352` |
| `spike_b_sukhan_mr_1_take3` | `mrunal_mr_narration` | mr-IN | 3 | 7.86 | 130.0ms, 300.0ms, 510.0ms, 160.0ms, 130.0ms, 240.0ms, 400.0ms, 100.0ms | -1.0 | `20261226_8f62566a-778d-400d-b852-193e11d8c267` |
| `spike_b_sukhan_pa_1_take1` | `harpreet_pa_narration` | pa-IN | 1 | 7.94 | 1230.0ms, 320.0ms, 80.0ms, 240.0ms, 400.0ms, 290.0ms | -1.0 | `20261226_866e4cdd-dd0f-4533-a276-8d18531c1cc1` |
| `spike_b_sukhan_pa_1_take2` | `harpreet_pa_narration` | pa-IN | 2 | 7.94 | 1100.0ms, 190.0ms, 80.0ms, 210.0ms, 430.0ms, 260.0ms | -1.0 | `20261226_a905e96a-b1a1-41ba-bc6b-c85c47d3f51c` |
| `spike_b_sukhan_pa_1_take3` | `harpreet_pa_narration` | pa-IN | 3 | 6.98 | 330.0ms, 100.0ms, 230.0ms, 80.0ms, 220.0ms, 430.0ms, 200.0ms | -1.0 | `20261226_ea78d510-5d9e-4acd-ad9f-94217cf257e4` |

## Reproducibility

```bash
.venv/Scripts/python.exe scripts/make_posters.py
.venv/Scripts/python.exe scripts/spike_beta_aapdadrill.py
.venv/Scripts/python.exe scripts/nda_guard.py
```

Confidential preview identifiers are never written to this document; only public label **"Sarvam's latest TTS model"** is used.
