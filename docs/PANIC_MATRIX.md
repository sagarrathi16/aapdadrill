# 11-Language Panic Matrix — Sarvam's Latest TTS Model vs Bulbul v4 Flash

> Generated: `2026-12-28T15:34:03.907594+00:00` · Public model labels: **Sarvam's latest TTS model** and **Bulbul v4 Flash**
> Confidential preview identifiers are never written here; only unmodified `request_id`s, `warnings`, and measured telemetry are published.

## Scope

- **Languages:** 11 (`en-IN, hi-IN, bn-IN, ta-IN, te-IN, gu-IN, kn-IN, ml-IN, mr-IN, pa-IN, od-IN`)
- **Models:** **Sarvam's latest TTS model**, **Bulbul v4 Flash**
- **Takes:** 3 per language × model + 1 control per language × model
- **Prompt:** `grease-fire` alert-only panic prompt per language from `backend/drills.py` + `data/fixtures/language_packs.json`
- **v3:** not called — repo/config exposes only `latest_tts` and `bulbul_v4_flash`; no v3 model constant or client path exists.

## Headline table

| Language | Model | Takes OK | `[COUGH]` tag | Cough evidence | Raw clip rate | Median latency ms | Median WER | Notes |
|---|---|---:|---:|---:|---:|---:|---:|---|
| English (en-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 3/3 (100.0%) | 3464.1 | 0.1000 | tagged prompt |
| English (en-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 1/3 (33.3%) | 3/3 (100.0%) | 1891.3 | 0.1000 | no tag support; evidence is baseline variance |
| हिन्दी (hi-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 3/3 (100.0%) | 2633.8 | 0.0000 | tagged prompt |
| हिन्दी (hi-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 0/3 (0.0%) | 3/3 (100.0%) | 1856.6 | 0.0476 | no tag support; evidence is baseline variance |
| বাংলা (bn-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 0/3 (0.0%) | 3031.3 | 0.0667 | tagged prompt |
| বাংলা (bn-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 2/3 (66.7%) | 0/3 (0.0%) | 2476.7 | 0.1333 | no tag support; evidence is baseline variance |
| தமிழ் (ta-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 3/3 (100.0%) | 2852.7 | 0.0000 | tagged prompt |
| தமிழ் (ta-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 2/3 (66.7%) | 0/3 (0.0%) | 1768.2 | 0.0000 | no tag support; evidence is baseline variance |
| తెలుగు (te-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 2/3 (66.7%) | 0/3 (0.0%) | 2846.1 | 0.2143 | tagged prompt |
| తెలుగు (te-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 1/3 (33.3%) | 0/3 (0.0%) | 1889.6 | 0.2143 | no tag support; evidence is baseline variance |
| ગુજરાતી (gu-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 0/3 (0.0%) | 2326.6 | 0.0000 | tagged prompt |
| ગુજરાતી (gu-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 1/3 (33.3%) | 0/3 (0.0%) | 1983.9 | 0.0556 | no tag support; evidence is baseline variance |
| ಕನ್ನಡ (kn-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 0/3 (0.0%) | 3050.3 | 0.0000 | tagged prompt |
| ಕನ್ನಡ (kn-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 0/3 (0.0%) | 0/3 (0.0%) | 2223.1 | 0.0000 | no tag support; evidence is baseline variance |
| മലയാളം (ml-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 2/3 (66.7%) | 2571.0 | 0.0714 | tagged prompt |
| മലയാളം (ml-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 2/3 (66.7%) | 1/3 (33.3%) | 1881.7 | 0.0714 | no tag support; evidence is baseline variance |
| मराठी (mr-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 0/3 (0.0%) | 2495.2 | 0.0000 | tagged prompt |
| मराठी (mr-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 3/3 (100.0%) | 0/3 (0.0%) | 1955.4 | 0.0000 | no tag support; evidence is baseline variance |
| ਪੰਜਾਬੀ (pa-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 0/3 (0.0%) | 2369.1 | 0.0000 | tagged prompt |
| ਪੰਜਾਬੀ (pa-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 2/3 (66.7%) | 1/3 (33.3%) | 1991.2 | 0.0000 | no tag support; evidence is baseline variance |
| ଓଡ଼ିଆ (od-IN) | Sarvam's latest TTS model | 3/3 | 3/3 | 3/3 (100.0%) | 1/3 (33.3%) | 2614.2 | 0.0000 | tagged prompt |
| ଓଡ଼ିଆ (od-IN) | Bulbul v4 Flash | 3/3 | 0/3 | 1/3 (33.3%) | 1/3 (33.3%) | 1817.7 | 0.0000 | no tag support; evidence is baseline variance |

**How to read this table:** `[COUGH]` tag is the fraction of takes whose prompt contained `[COUGH]`. Cough evidence is the fraction of successful takes with at least one measurable signal vs the no-`[COUGH]` control: duration delta ≥ 0.35 s, more breathy segments, or more DSP cough transients. Bulbul v4 Flash has zero emotion/sound tags, so its prompts contain no `[COUGH]`; any Flash evidence is baseline variance/false-positive rate of the DSP detector. Raw clip rate counts takes with raw clipped samples > 0. Median WER is against the tag-stripped reference text using Dictate's cleaned `text`.

## Key findings

- **Coverage:** 88/88 TTS clips succeeded; 66/66 takes ok; 88/88 Dictate calls succeeded.
- **Latest TTS `[COUGH]`:** tag present in 33/33 takes; measurable cough evidence in 32/33 (97.0%).
- **Flash baseline:** no `[COUGH]` tag (0/33); the same DSP heuristic fires on 15/33 (45.5%) untagged takes, so evidence alone is not proof of an audible cough.
- **Raw clipping:** latest TTS 12/33 (36.4%) vs Flash 9/33 (27.3%); all mastered peaks <= -1.0 dBTP = True; `warnings` non-empty on 0 clips.
- **Latency:** median latest TTS 2663.1 ms vs Flash 1955.4 ms across successful takes.
- **WER:** median latest TTS 0.0000 vs Flash 0.0476 across 33/33 takes with Dictate; degraded fallbacks: 0.
- **Regional voices:** latest TTS accepted the repo's fallback voice for 21/21 regional-language takes (te/gu/kn/ml/mr/pa/od).
- **Odia Dictate:** Dictate rejected `od-IN` with HTTP 400; the matrix runner used `or-IN` for 8 Odia clips (all succeeded). The repo's `backend/sarvam_dictate.py` still passes `od-IN` unchanged.

## Per-clip TTS telemetry (takes)

| Tag | Lang | Model | Take | Speaker | Status | Request ID | Latency ms | Warnings | Raw peak dBFS | Clipped samples | Mastered dBTP | LUFS | Duration s | Δ vs control s | Cough evidence |
|---|---|---|---:|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| `en-IN_latest_tts_take1` | en-IN | Sarvam's latest TTS model | 1 | `varun_en_suspense` | ok | `20261228_64df3af2-6fe0-4e55-8be2-893ea4fd9379` | 3464.1 | [] | -0.00 | 1 | -1.00 | -15.67 | 15.78 | 7.52 | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control |
| `en-IN_latest_tts_take2` | en-IN | Sarvam's latest TTS model | 2 | `varun_en_suspense` | ok | `20261228_e2263b13-6d89-4f17-8be0-3c9656b4d109` | 3786.6 | [] | -0.00 | 1 | -1.00 | -15.96 | 11.30 | 3.04 | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control |
| `en-IN_latest_tts_take3` | en-IN | Sarvam's latest TTS model | 3 | `varun_en_suspense` | ok | `20261228_836ce838-dbb3-4ca3-b47f-7dc70dd03059` | 2952.3 | [] | -0.00 | 1 | -1.00 | -15.33 | 8.98 | 0.72 | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control |
| `en-IN_bulbul_v4_flash_take1` | en-IN | Bulbul v4 Flash | 1 | `shubh_enhi_ads` | ok | `20261228_d5687248-958e-42f1-aa7b-bf9aaf5aa8c0` | 2143.8 | [] | -0.00 | 2 | -1.00 | -14.75 | 5.52 | 0.00 | — |
| `en-IN_bulbul_v4_flash_take2` | en-IN | Bulbul v4 Flash | 2 | `shubh_enhi_ads` | ok | `20261228_ca09012c-f715-46cc-a6e3-8c6f4f2011d4` | 1891.3 | [] | -0.00 | 1 | -1.00 | -13.60 | 6.08 | 0.56 | duration_delta_vs_control |
| `en-IN_bulbul_v4_flash_take3` | en-IN | Bulbul v4 Flash | 3 | `shubh_enhi_ads` | ok | `20261228_69a015bc-ed8e-4e1c-b08b-9e2cb6bdc540` | 1804.9 | [] | -0.00 | 1 | -1.00 | -13.66 | 5.36 | -0.16 | — |
| `hi-IN_latest_tts_take1` | hi-IN | Sarvam's latest TTS model | 1 | `mukul_hi_suspense` | ok | `20261228_9a87147e-9961-406c-b0f2-1f429056d5c3` | 2813.5 | [] | -0.00 | 1 | -1.00 | -14.19 | 9.78 | 2.40 | duration_delta_vs_control, transient_count_vs_control |
| `hi-IN_latest_tts_take2` | hi-IN | Sarvam's latest TTS model | 2 | `mukul_hi_suspense` | ok | `20261228_81a16689-a5af-462b-b8a4-a19e41cdc051` | 2297.3 | [] | -0.00 | 2 | -1.00 | -14.24 | 8.90 | 1.52 | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control |
| `hi-IN_latest_tts_take3` | hi-IN | Sarvam's latest TTS model | 3 | `mukul_hi_suspense` | ok | `20261228_73bf11e8-19b9-45dd-8d84-481ee7184cd8` | 2633.8 | [] | -0.00 | 2 | -1.00 | -14.52 | 9.54 | 2.16 | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control |
| `hi-IN_bulbul_v4_flash_take1` | hi-IN | Bulbul v4 Flash | 1 | `shubh_enhi_ads` | ok | `20261228_4b9306c0-d814-446c-8cbc-a3c19973aa93` | 1840.2 | [] | -0.00 | 2 | -1.00 | -14.40 | 5.68 | -0.24 | — |
| `hi-IN_bulbul_v4_flash_take2` | hi-IN | Bulbul v4 Flash | 2 | `shubh_enhi_ads` | ok | `20261228_1c739ab8-fded-44ee-83af-63681a024cdc` | 1856.6 | [] | -0.00 | 3 | -1.00 | -13.77 | 5.92 | 0.00 | — |
| `hi-IN_bulbul_v4_flash_take3` | hi-IN | Bulbul v4 Flash | 3 | `shubh_enhi_ads` | ok | `20261228_ab6197c1-c0dd-44ad-a652-1c7c0f33cb9b` | 1930.1 | [] | -0.00 | 2 | -1.00 | -14.05 | 5.52 | -0.40 | — |
| `bn-IN_latest_tts_take1` | bn-IN | Sarvam's latest TTS model | 1 | `bimal_bn_suspense` | ok | `20261228_ba0b8970-b358-4c9a-88d5-35bee840c01c` | 5876.4 | [] | -0.15 | 0 | -1.00 | -15.22 | 9.38 | 2.24 | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control |
| `bn-IN_latest_tts_take2` | bn-IN | Sarvam's latest TTS model | 2 | `bimal_bn_suspense` | ok | `20261228_4f9297d0-a816-4d7a-9d4f-fe84266b9023` | 3031.3 | [] | -0.43 | 0 | -1.00 | -15.03 | 8.66 | 1.52 | duration_delta_vs_control |
| `bn-IN_latest_tts_take3` | bn-IN | Sarvam's latest TTS model | 3 | `bimal_bn_suspense` | ok | `20261228_6aa45440-01d7-494a-8a57-42dd5b1e9c60` | 2454.7 | [] | -0.09 | 0 | -1.00 | -15.60 | 8.26 | 1.12 | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control |
| `bn-IN_bulbul_v4_flash_take1` | bn-IN | Bulbul v4 Flash | 1 | `arnab_bn_conversation` | ok | `20261228_4d1ae801-7c09-4ff9-a35b-bb508357d43a` | 1976.3 | [] | -0.07 | 0 | -1.00 | -15.34 | 7.92 | 0.32 | transient_count_vs_control |
| `bn-IN_bulbul_v4_flash_take2` | bn-IN | Bulbul v4 Flash | 2 | `arnab_bn_conversation` | ok | `20261228_5c727332-c93c-4a45-a9b7-d513aa63d0eb` | 2497.6 | [] | -0.18 | 0 | -1.00 | -15.31 | 7.12 | -0.48 | transient_count_vs_control |
| `bn-IN_bulbul_v4_flash_take3` | bn-IN | Bulbul v4 Flash | 3 | `arnab_bn_conversation` | ok | `20261228_f7d0fe5f-0e26-4868-993c-7a3a2a48b734` | 2476.7 | [] | -0.02 | 0 | -1.00 | -14.37 | 6.80 | -0.80 | — |
| `ta-IN_latest_tts_take1` | ta-IN | Sarvam's latest TTS model | 1 | `aravind_ta_suspense` | ok | `20261228_6db592cf-3667-42b9-816c-ce080850ad19` | 3232.5 | [] | 0.00 | 1 | -1.00 | -15.33 | 10.18 | 1.36 | duration_delta_vs_control, transient_count_vs_control |
| `ta-IN_latest_tts_take2` | ta-IN | Sarvam's latest TTS model | 2 | `aravind_ta_suspense` | ok | `20261228_31382a1c-e722-449e-a777-2cc4d76bcb1c` | 2852.7 | [] | 0.00 | 1 | -1.00 | -14.83 | 10.50 | 1.68 | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control |
| `ta-IN_latest_tts_take3` | ta-IN | Sarvam's latest TTS model | 3 | `aravind_ta_suspense` | ok | `20261228_fa730b6b-633b-4670-8de1-0dde0432ec53` | 2750.3 | [] | 0.00 | 1 | -1.00 | -14.68 | 11.54 | 2.72 | duration_delta_vs_control, transient_count_vs_control |
| `ta-IN_bulbul_v4_flash_take1` | ta-IN | Bulbul v4 Flash | 1 | `gokul_ta_narration` | ok | `20261228_4a4dc914-c1e8-469c-a3f9-8ab33b92233b` | 1732.5 | [] | -0.35 | 0 | -1.00 | -16.87 | 6.72 | -0.08 | transient_count_vs_control |
| `ta-IN_bulbul_v4_flash_take2` | ta-IN | Bulbul v4 Flash | 2 | `gokul_ta_narration` | ok | `20261228_bc642979-61e2-4d38-bc96-b80fa1f63ead` | 1768.2 | [] | -0.25 | 0 | -1.00 | -16.24 | 7.04 | 0.24 | transient_count_vs_control |
| `ta-IN_bulbul_v4_flash_take3` | ta-IN | Bulbul v4 Flash | 3 | `gokul_ta_narration` | ok | `20261228_ec409d50-d624-40af-b448-254f69ef9c05` | 1988.4 | [] | -0.44 | 0 | -1.00 | -16.98 | 7.04 | 0.24 | — |
| `te-IN_latest_tts_take1` | te-IN | Sarvam's latest TTS model | 1 | `kavitha_te_narration` | ok | `20261228_bb7a0f66-8f1a-4911-96a8-555cd24162aa` | 2641.8 | [] | -0.29 | 0 | -1.00 | -14.82 | 10.74 | 0.16 | — |
| `te-IN_latest_tts_take2` | te-IN | Sarvam's latest TTS model | 2 | `kavitha_te_narration` | ok | `20261228_8346bd3e-9db8-4214-933c-eac8e98baf29` | 3171.0 | [] | -0.21 | 0 | -1.00 | -14.72 | 11.38 | 0.80 | duration_delta_vs_control |
| `te-IN_latest_tts_take3` | te-IN | Sarvam's latest TTS model | 3 | `kavitha_te_narration` | ok | `20261228_cb8c3be7-c0e6-4066-9048-3304027c1a0d` | 2846.1 | [] | -0.45 | 0 | -1.00 | -14.76 | 10.98 | 0.40 | duration_delta_vs_control |
| `te-IN_bulbul_v4_flash_take1` | te-IN | Bulbul v4 Flash | 1 | `kavitha_te_narration` | ok | `20261228_6c88c77b-a116-42a8-a864-4ff0b7bf79e1` | 1740.4 | [] | -0.76 | 0 | -1.00 | -15.45 | 8.24 | -0.40 | — |
| `te-IN_bulbul_v4_flash_take2` | te-IN | Bulbul v4 Flash | 2 | `kavitha_te_narration` | ok | `20261228_b6f4f4d6-12e9-492c-ae46-c49fbec3b3fb` | 1889.6 | [] | -0.52 | 0 | -1.00 | -15.67 | 8.72 | 0.08 | — |
| `te-IN_bulbul_v4_flash_take3` | te-IN | Bulbul v4 Flash | 3 | `kavitha_te_narration` | ok | `20261228_ee116e86-a7c1-46f5-938f-85ae8a30f83a` | 2229.3 | [] | -0.47 | 0 | -1.00 | -16.24 | 8.64 | 0.00 | transient_count_vs_control |
| `gu-IN_latest_tts_take1` | gu-IN | Sarvam's latest TTS model | 1 | `bhavik_gu_conversation` | ok | `20261228_6a4ef8ed-3c4a-4855-bacf-8a0fd434e27c` | 2228.4 | [] | -0.24 | 0 | -1.00 | -14.52 | 9.62 | 1.12 | duration_delta_vs_control, transient_count_vs_control |
| `gu-IN_latest_tts_take2` | gu-IN | Sarvam's latest TTS model | 2 | `bhavik_gu_conversation` | ok | `20261228_263b5841-a800-4455-8fef-5cffd5c1e5f6` | 2484.3 | [] | -0.42 | 0 | -1.00 | -15.87 | 8.42 | -0.08 | transient_count_vs_control |
| `gu-IN_latest_tts_take3` | gu-IN | Sarvam's latest TTS model | 3 | `bhavik_gu_conversation` | ok | `20261228_bf81ab5c-dcd1-4253-9688-313665f153ae` | 2326.6 | [] | -0.32 | 0 | -1.00 | -15.28 | 9.30 | 0.80 | duration_delta_vs_control |
| `gu-IN_bulbul_v4_flash_take1` | gu-IN | Bulbul v4 Flash | 1 | `bhavik_gu_conversation` | ok | `20261228_fbff5f18-9a29-493a-a19a-b75c6f444e68` | 1978.0 | [] | -0.48 | 0 | -1.00 | -15.91 | 6.64 | -0.16 | — |
| `gu-IN_bulbul_v4_flash_take2` | gu-IN | Bulbul v4 Flash | 2 | `bhavik_gu_conversation` | ok | `20261228_b0adf270-0eb7-4a68-8f9b-efebcfd7bc60` | 2512.1 | [] | -0.09 | 0 | -1.00 | -16.16 | 7.28 | 0.48 | duration_delta_vs_control |
| `gu-IN_bulbul_v4_flash_take3` | gu-IN | Bulbul v4 Flash | 3 | `bhavik_gu_conversation` | ok | `20261228_e706ad9e-801c-4679-a698-49659ccdeebd` | 1983.9 | [] | -0.25 | 0 | -1.00 | -16.25 | 7.12 | 0.32 | — |
| `kn-IN_latest_tts_take1` | kn-IN | Sarvam's latest TTS model | 1 | `chaitra_kn_narration` | ok | `20261228_7ab3f7c9-f7da-4e18-af6e-8055c3d8d960` | 4610.4 | [] | -0.03 | 0 | -1.00 | -15.33 | 12.98 | 1.20 | duration_delta_vs_control, transient_count_vs_control |
| `kn-IN_latest_tts_take2` | kn-IN | Sarvam's latest TTS model | 2 | `chaitra_kn_narration` | ok | `20261228_f0a19f45-94e9-4a97-9a13-3dc6b59f920c` | 3050.3 | [] | -0.10 | 0 | -1.00 | -14.77 | 12.90 | 1.12 | duration_delta_vs_control, transient_count_vs_control |
| `kn-IN_latest_tts_take3` | kn-IN | Sarvam's latest TTS model | 3 | `chaitra_kn_narration` | ok | `20261228_3461a2d3-0a56-4351-8c2f-6883af96650e` | 2927.9 | [] | -0.15 | 0 | -1.00 | -14.58 | 14.82 | 3.04 | duration_delta_vs_control, transient_count_vs_control |
| `kn-IN_bulbul_v4_flash_take1` | kn-IN | Bulbul v4 Flash | 1 | `chaitra_kn_narration` | ok | `20261228_bd3955e9-b2fc-434e-96a5-2a7813286f85` | 2223.1 | [] | -0.36 | 0 | -1.00 | -16.32 | 10.72 | -0.40 | — |
| `kn-IN_bulbul_v4_flash_take2` | kn-IN | Bulbul v4 Flash | 2 | `chaitra_kn_narration` | ok | `20261228_9f87b155-8581-49b9-a5c6-922d3d2cd1e8` | 2432.3 | [] | -0.59 | 0 | -1.00 | -16.58 | 10.56 | -0.56 | — |
| `kn-IN_bulbul_v4_flash_take3` | kn-IN | Bulbul v4 Flash | 3 | `chaitra_kn_narration` | ok | `20261228_77f738b8-1088-41b5-8819-2a782d4ffbb4` | 2214.9 | [] | -0.23 | 0 | -1.00 | -16.91 | 10.32 | -0.80 | — |
| `ml-IN_latest_tts_take1` | ml-IN | Sarvam's latest TTS model | 1 | `shubh_enhi_ads` | ok | `20261228_8fe04363-1e59-450c-b2c2-4085b63fcc97` | 2894.1 | [] | -0.00 | 1 | -1.00 | -12.67 | 8.90 | 0.72 | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control |
| `ml-IN_latest_tts_take2` | ml-IN | Sarvam's latest TTS model | 2 | `shubh_enhi_ads` | ok | `20261228_8c169dbb-4ef2-4f0e-b4ee-ff089d284fb0` | 2563.2 | [] | -0.07 | 0 | -1.00 | -12.71 | 8.26 | 0.08 | transient_count_vs_control |
| `ml-IN_latest_tts_take3` | ml-IN | Sarvam's latest TTS model | 3 | `shubh_enhi_ads` | ok | `20261228_64e26c1e-bf24-4961-b76b-0e1395553eda` | 2571.0 | [] | -0.00 | 1 | -1.00 | -12.19 | 7.78 | -0.40 | breathy_segments_vs_control, transient_count_vs_control |
| `ml-IN_bulbul_v4_flash_take1` | ml-IN | Bulbul v4 Flash | 1 | `shubh_enhi_ads` | ok | `20261228_b651c6c1-7265-4897-ac43-79b28322fd18` | 1599.5 | [] | -0.08 | 0 | -1.00 | -13.70 | 6.32 | 0.32 | — |
| `ml-IN_bulbul_v4_flash_take2` | ml-IN | Bulbul v4 Flash | 2 | `shubh_enhi_ads` | ok | `20261228_18716980-4a02-49b3-a728-36f84195256e` | 1881.7 | [] | -0.00 | 1 | -1.00 | -13.51 | 6.56 | 0.56 | duration_delta_vs_control |
| `ml-IN_bulbul_v4_flash_take3` | ml-IN | Bulbul v4 Flash | 3 | `shubh_enhi_ads` | ok | `20261228_3d7db966-4717-4bb7-af96-b1243fbf8617` | 1986.9 | [] | -0.12 | 0 | -1.00 | -13.49 | 6.56 | 0.56 | duration_delta_vs_control |
| `mr-IN_latest_tts_take1` | mr-IN | Sarvam's latest TTS model | 1 | `ishita_mr_conversational` | ok | `20261228_fbd55c55-9e08-4757-ba83-ceca2cf1c1c6` | 2495.2 | [] | -0.02 | 0 | -1.00 | -15.54 | 9.38 | 0.56 | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control |
| `mr-IN_latest_tts_take2` | mr-IN | Sarvam's latest TTS model | 2 | `ishita_mr_conversational` | ok | `20261228_98296a7a-835c-4845-905e-8e0754116706` | 2285.0 | [] | -0.16 | 0 | -1.00 | -15.90 | 9.86 | 1.04 | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control |
| `mr-IN_latest_tts_take3` | mr-IN | Sarvam's latest TTS model | 3 | `ishita_mr_conversational` | ok | `20261228_334fc6e7-cd7d-4bba-ac51-437a2557c6e8` | 2518.7 | [] | -0.22 | 0 | -1.00 | -14.71 | 9.62 | 0.80 | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control |
| `mr-IN_bulbul_v4_flash_take1` | mr-IN | Bulbul v4 Flash | 1 | `ishita_mr_conversational` | ok | `20261228_4133c134-b888-41bd-829a-ce13deab752b` | 1955.4 | [] | -0.33 | 0 | -1.00 | -15.70 | 7.84 | 1.36 | duration_delta_vs_control, transient_count_vs_control |
| `mr-IN_bulbul_v4_flash_take2` | mr-IN | Bulbul v4 Flash | 2 | `ishita_mr_conversational` | ok | `20261228_60947d9b-d750-4e7d-a1f1-58d84122d119` | 2179.8 | [] | -0.63 | 0 | -1.00 | -16.33 | 7.20 | 0.72 | duration_delta_vs_control |
| `mr-IN_bulbul_v4_flash_take3` | mr-IN | Bulbul v4 Flash | 3 | `ishita_mr_conversational` | ok | `20261228_8021c3d3-46b2-477b-bb9b-65ef2cd25b76` | 1739.0 | [] | -0.37 | 0 | -1.00 | -16.20 | 7.20 | 0.72 | duration_delta_vs_control |
| `pa-IN_latest_tts_take1` | pa-IN | Sarvam's latest TTS model | 1 | `anand_pa_conversation` | ok | `20261228_3d19a11a-3d3e-49ff-958c-93597c1268c7` | 2335.4 | [] | -0.27 | 0 | -1.00 | -14.13 | 9.54 | 1.92 | duration_delta_vs_control, breathy_segments_vs_control, transient_count_vs_control |
| `pa-IN_latest_tts_take2` | pa-IN | Sarvam's latest TTS model | 2 | `anand_pa_conversation` | ok | `20261228_eaf18e8e-5481-4ff2-b766-0615f227ac70` | 2369.1 | [] | -0.05 | 0 | -1.00 | -14.49 | 9.62 | 2.00 | duration_delta_vs_control |
| `pa-IN_latest_tts_take3` | pa-IN | Sarvam's latest TTS model | 3 | `anand_pa_conversation` | ok | `20261228_c93814d8-5f5d-4cfc-bba0-87e85377dbdf` | 4471.4 | [] | -0.22 | 0 | -1.00 | -14.17 | 9.94 | 2.32 | duration_delta_vs_control |
| `pa-IN_bulbul_v4_flash_take1` | pa-IN | Bulbul v4 Flash | 1 | `anand_pa_conversation` | ok | `20261228_f25ca710-bdfa-4b7d-8d79-235a4b297193` | 2512.7 | [] | -0.26 | 0 | -1.00 | -16.98 | 8.08 | 1.36 | duration_delta_vs_control, transient_count_vs_control |
| `pa-IN_bulbul_v4_flash_take2` | pa-IN | Bulbul v4 Flash | 2 | `anand_pa_conversation` | ok | `20261228_7dc2e964-0982-4469-98e4-9cf1dfc4e63c` | 1991.2 | [] | 0.00 | 1 | -1.00 | -16.94 | 7.60 | 0.88 | duration_delta_vs_control |
| `pa-IN_bulbul_v4_flash_take3` | pa-IN | Bulbul v4 Flash | 3 | `anand_pa_conversation` | ok | `20261228_768167be-0071-49c0-bdda-641adaaeb82a` | 1714.9 | [] | -0.05 | 0 | -1.00 | -16.48 | 6.72 | 0.00 | — |
| `od-IN_latest_tts_take1` | od-IN | Sarvam's latest TTS model | 1 | `shubh_enhi_ads` | ok | `20261228_4a4fea8d-3cde-48f4-ba10-f1175c226be9` | 2663.1 | [] | -0.00 | 1 | -1.00 | -12.73 | 10.10 | 2.64 | duration_delta_vs_control, transient_count_vs_control |
| `od-IN_latest_tts_take2` | od-IN | Sarvam's latest TTS model | 2 | `shubh_enhi_ads` | ok | `20261228_889aac17-7048-47e5-bf0c-b28cd273bbb9` | 2614.2 | [] | -0.12 | 0 | -1.00 | -12.05 | 8.34 | 0.88 | duration_delta_vs_control, transient_count_vs_control |
| `od-IN_latest_tts_take3` | od-IN | Sarvam's latest TTS model | 3 | `shubh_enhi_ads` | ok | `20261228_a48598f5-5df0-4b55-9b70-ef9ffbd4c8e0` | 2603.0 | [] | -0.27 | 0 | -1.00 | -12.53 | 8.34 | 0.88 | duration_delta_vs_control, transient_count_vs_control |
| `od-IN_bulbul_v4_flash_take1` | od-IN | Bulbul v4 Flash | 1 | `shubh_enhi_ads` | ok | `20261228_3c9e3ea6-401a-49c4-8154-a8ec0cf3bfe4` | 1821.1 | [] | -0.00 | 2 | -1.00 | -13.39 | 5.92 | -0.40 | — |
| `od-IN_bulbul_v4_flash_take2` | od-IN | Bulbul v4 Flash | 2 | `shubh_enhi_ads` | ok | `20261228_88fea43d-dbb2-4591-9745-e8e2f91cc4f0` | 1650.6 | [] | -0.06 | 0 | -1.00 | -14.13 | 6.32 | 0.00 | transient_count_vs_control |
| `od-IN_bulbul_v4_flash_take3` | od-IN | Bulbul v4 Flash | 3 | `shubh_enhi_ads` | ok | `20261228_9645c6c2-bc7c-4792-ad38-8cf5dbc34535` | 1817.7 | [] | -0.19 | 0 | -1.00 | -13.85 | 6.24 | -0.08 | — |

## Per-clip Dictate round-trip (takes)

| Tag | Lang | Model | Take | Dictate lang | Dictate request ID | Degraded | WER (cleaned) | WER (raw) | Transcript (cleaned, truncated) |
|---|---|---|---:|---|---|---|---:|---:|---|
| `en-IN_latest_tts_take1` | en-IN | Sarvam's latest TTS model | 1 | en-IN | `20261228_925fa4cb-eedd-44b7-bf9b-8117a7b5b601` | — | 0.1000 | 0.1000 | Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? |
| `en-IN_latest_tts_take2` | en-IN | Sarvam's latest TTS model | 2 | en-IN | `20261228_d9f48502-66ff-4f58-a80e-1e0c1887ebc5` | — | 0.1000 | 0.1000 | Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? |
| `en-IN_latest_tts_take3` | en-IN | Sarvam's latest TTS model | 3 | en-IN | `20261228_182e6178-a882-46c8-9990-c520b851a3d7` | — | 0.1000 | 0.1000 | Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? |
| `en-IN_bulbul_v4_flash_take1` | en-IN | Bulbul v4 Flash | 1 | en-IN | `20261228_91add085-6ba9-4bd3-9dca-6eeb9a784d18` | — | 0.1000 | 0.1000 | Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? |
| `en-IN_bulbul_v4_flash_take2` | en-IN | Bulbul v4 Flash | 2 | en-IN | `20261228_3c8b64f8-752c-44a2-ae6c-b853554ff3de` | — | 0.1000 | 0.1000 | Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? |
| `en-IN_bulbul_v4_flash_take3` | en-IN | Bulbul v4 Flash | 3 | en-IN | `20261228_0fd6d43a-1342-4636-985d-3548b3dcad77` | — | 0.1000 | 0.1000 | Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? |
| `hi-IN_latest_tts_take1` | hi-IN | Sarvam's latest TTS model | 1 | hi-IN | `20261228_0f464aff-ea06-4b93-be69-9e851da0b99b` | — | 0.0476 | 0.0476 | बचाओ! कड़ाही में तेल में आग लग गई है। चारों तरफ धुआं है। मुझे कुछ दिख नहीं रहा। मैं क्या करूँ? |
| `hi-IN_latest_tts_take2` | hi-IN | Sarvam's latest TTS model | 2 | hi-IN | `20261228_46ce8a69-aa2d-45c6-bbbf-58c9d7f5029b` | — | 0.0000 | 0.0000 | बचाओ! कड़ाही में तेल में आग लग गई है। चारों तरफ धुआं है। मुझे कुछ दिख नहीं रहा। मैं क्या करूं? |
| `hi-IN_latest_tts_take3` | hi-IN | Sarvam's latest TTS model | 3 | hi-IN | `20261228_a05bbcb3-9396-439a-9337-47d141c66602` | — | 0.0000 | 0.0000 | बचाओ! कड़ाही में तेल में आग लग गई है। चारों तरफ धुआं है। मुझे कुछ दिख नहीं रहा। मैं क्या करूं? |
| `hi-IN_bulbul_v4_flash_take1` | hi-IN | Bulbul v4 Flash | 1 | hi-IN | `20261228_54ba404c-b398-400e-bcfc-43c0240b30d7` | — | 0.0476 | 0.0476 | बचाओ! कड़ाही में तेल में आग लग गई है। चारों तरफ धुआं है। मुझे कुछ दिख नहीं रहा। मैं क्या करूँ? |
| `hi-IN_bulbul_v4_flash_take2` | hi-IN | Bulbul v4 Flash | 2 | hi-IN | `20261228_5ba647e5-aa7c-4491-bec4-1e12b9cab359` | — | 0.0476 | 0.0476 | बचाओ! कड़ाही में तेल में आग लग गई है। चारों तरफ धुआं है। मुझे कुछ दिख नहीं रहा। मैं क्या करूँ? |
| `hi-IN_bulbul_v4_flash_take3` | hi-IN | Bulbul v4 Flash | 3 | hi-IN | `20261228_7a7dec5e-f788-4cd8-a57e-db4f2f5e93b7` | — | 0.1429 | 0.1429 | बचाओ! कढ़ाई में तेल में आग लग गई है। चारों तरफ धुआँ है। मुझे कुछ दिख नहीं रहा। मैं क्या करूँ? |
| `bn-IN_latest_tts_take1` | bn-IN | Sarvam's latest TTS model | 1 | bn-IN | `20261228_53a2b861-d587-4577-8534-bc812ddf8388` | — | 0.0667 | 0.0667 | বাঁচাও! কড়াইয়ের তেলে আগুন লেগেছে, চারদিকে ধোঁয়া। আমি কিছু দেখতে পাচ্ছি না। আমি কি করব? |
| `bn-IN_latest_tts_take2` | bn-IN | Sarvam's latest TTS model | 2 | bn-IN | `20261228_611905a4-d4b0-4d2d-98a2-1819cb995436` | — | 0.0667 | 0.0667 | বাঁচাও! কড়াইয়ের তেলে আগুন লেগেছে, চারদিকে ধোঁয়া। আমি কিছু দেখতে পাচ্ছি না। আমি কি করব? |
| `bn-IN_latest_tts_take3` | bn-IN | Sarvam's latest TTS model | 3 | bn-IN | `20261228_71f3ba14-b147-47cf-a320-65bc3b50aa4f` | — | 0.0667 | 0.0667 | বাঁচাও! কড়াইয়ের তেলে আগুন লেগেছে, চারদিকে ধোঁয়া। আমি কিছু দেখতে পাচ্ছি না। আমি কি করব? |
| `bn-IN_bulbul_v4_flash_take1` | bn-IN | Bulbul v4 Flash | 1 | bn-IN | `20261228_54fd7563-a881-4232-bffd-e04b36867ecc` | — | 0.1333 | 0.1333 | বাঁচাও, কড়াইয়ের তেলে আগুন লেগেছে। চারদিকে ধোঁয়া, আমি কিছু দেখতে পাচ্ছি না। আমি কি করবো? |
| `bn-IN_bulbul_v4_flash_take2` | bn-IN | Bulbul v4 Flash | 2 | bn-IN | `20261228_10519bca-d163-460e-ac33-a92fad363837` | — | 0.1333 | 0.1333 | বাঁচাও, কড়াইয়ের তেলে আগুন লেগেছে, চারদিকে ধোঁয়া, আমি কিছু দেখতে পাচ্ছি না, আমি কি করবো? |
| `bn-IN_bulbul_v4_flash_take3` | bn-IN | Bulbul v4 Flash | 3 | bn-IN | `20261228_debca39c-0c48-4aad-b98d-1818297ca84e` | — | 0.1333 | 0.1333 | বাঁচাও, কড়াইয়ের তেলে আগুন লেগেছে, চারদিকে ধোঁয়া, আমি কিছু দেখতে পাচ্ছি না, আমি কি করবো? |
| `ta-IN_latest_tts_take1` | ta-IN | Sarvam's latest TTS model | 1 | ta-IN | `20261228_faa9fd91-03c3-467b-ba0e-b4357b95eced` | — | 0.0000 | 0.0000 | உதவி! கடாயில் எண்ணெய் தீப்பிடித்துவிட்டது. எங்கும் புகை. எனக்கு எதுவும் தெரியவில்லை. நான் என்ன செய்வது? |
| `ta-IN_latest_tts_take2` | ta-IN | Sarvam's latest TTS model | 2 | ta-IN | `20261228_d33830fc-0463-46e8-83fb-de8c86165708` | — | 0.0000 | 0.0000 | உதவி! கடாயில் எண்ணெய் தீப்பிடித்துவிட்டது. எங்கும் புகை. எனக்கு எதுவும் தெரியவில்லை. நான் என்ன செய்வது? |
| `ta-IN_latest_tts_take3` | ta-IN | Sarvam's latest TTS model | 3 | ta-IN | `20261228_c11e3382-174f-431a-bae2-82f630c64a29` | — | 0.1667 | 0.1667 | உதவி! கடாயில் எண்ணெய் தீப்பிடித்து விட்டது. எங்கும் புகை. எனக்கு எதுவும் தெரியவில்லை. நான் என்ன செய்வது? |
| `ta-IN_bulbul_v4_flash_take1` | ta-IN | Bulbul v4 Flash | 1 | ta-IN | `20261228_bd362852-5fe6-432b-aa2e-99de68187eeb` | — | 0.0000 | 0.0000 | உதவி, கடாயில் எண்ணெய் தீப்பிடித்துவிட்டது. எங்கும் புகை. எனக்கு எதுவும் தெரியவில்லை. நான் என்ன செய்வது? |
| `ta-IN_bulbul_v4_flash_take2` | ta-IN | Bulbul v4 Flash | 2 | ta-IN | `20261228_76360bd6-e156-4d79-8ac0-6d397f58f175` | — | 0.0000 | 0.0000 | உதவி, கடாயில் எண்ணெய் தீப்பிடித்துவிட்டது. எங்கும் புகை. எனக்கு எதுவும் தெரியவில்லை. நான் என்ன செய்வது? |
| `ta-IN_bulbul_v4_flash_take3` | ta-IN | Bulbul v4 Flash | 3 | ta-IN | `20261228_9ad1286d-cbf8-4811-b5e7-63aef80a5936` | — | 0.1667 | 0.1667 | உதவி, கடாயில் எண்ணெய் தீப்பிடித்து விட்டது. எங்கும் புகை. எனக்கு எதுவும் தெரியவில்லை. நான் என்ன செய்வது? |
| `te-IN_latest_tts_take1` | te-IN | Sarvam's latest TTS model | 1 | te-IN | `20261228_fe154d68-c688-42a1-8fdf-5a49f2663168` | — | 0.2143 | 0.2143 | సహాయం! పాన్లోని నూనెకు నిప్పు అంటుకుంది. పొగ ప్రతి చోటా ఉంది. నాకు కనిపించడం లేదు. నేను ఏమి చేయాలి? |
| `te-IN_latest_tts_take2` | te-IN | Sarvam's latest TTS model | 2 | te-IN | `20261228_d9cd5715-188e-46e3-83e2-f896a1deb8f7` | — | 0.0714 | 0.0714 | సహాయం! పాన్లోని నూనెకు నిప్పు అంటుకుంది. పొగ ప్రతిచోటా ఉంది. నాకు కనిపించడం లేదు. నేను ఏమి చేయాలి? |
| `te-IN_latest_tts_take3` | te-IN | Sarvam's latest TTS model | 3 | te-IN | `20261228_eaad66ce-9cd2-4ad8-a1c6-cae2045a1f6d` | — | 0.2143 | 0.2143 | సహాయం! పాన్లోని నూనెకు నిప్పు అంటుకుంది. పొగ ప్రతి చోటా ఉంది. నాకు కనిపించడం లేదు. నేను ఏమి చేయాలి? |
| `te-IN_bulbul_v4_flash_take1` | te-IN | Bulbul v4 Flash | 1 | te-IN | `20261228_63ff5cb9-f861-40e2-bacb-d89add1252f3` | — | 0.2857 | 0.2857 | సహాయం! పాన్ లోని నూనెకు నిప్పు అంటుకుంది. పొగ ప్రతి చోటా ఉంది. నాకు కనిపించడం లేదు. నేను ఏమి చేయాలి? |
| `te-IN_bulbul_v4_flash_take2` | te-IN | Bulbul v4 Flash | 2 | te-IN | `20261228_edc8a35a-b2b9-4795-9d5d-5b9f0ffb6520` | — | 0.2143 | 0.2143 | సహాయం! పాన్లోని నూనెకు నిప్పు అంటుకుంది. పొగ ప్రతి చోటా ఉంది. నాకు కనిపించడం లేదు. నేను ఏమి చేయాలి? |
| `te-IN_bulbul_v4_flash_take3` | te-IN | Bulbul v4 Flash | 3 | te-IN | `20261228_b9c95d71-88cd-4fda-9a62-a1f41de875d6` | — | 0.0714 | 0.0714 | సహాయం, పాన్లోని నూనెకు నిప్పు అంటుకుంది. పొగ ప్రతిచోటా ఉంది. నాకు కనిపించడం లేదు. నేను ఏమి చేయాలి? |
| `gu-IN_latest_tts_take1` | gu-IN | Sarvam's latest TTS model | 1 | gu-IN | `20261228_b589050b-6c72-4e06-ad2d-6506118812d2` | — | 0.0000 | 0.0000 | મદદ કરો! કઢાણમાં તેલ બળી ગયું છે. ધુમાડો તો દરેક જગ્યાએ છે. મને દેખાતું નથી. હું શું કરું? |
| `gu-IN_latest_tts_take2` | gu-IN | Sarvam's latest TTS model | 2 | gu-IN | `20261228_6976d137-6fc2-4a61-8943-583cd73f2e7c` | — | 0.0000 | 0.0000 | મદદ કરો, કઢાણમાં તેલ બળી ગયું છે. ધુમાડો તો દરેક જગ્યાએ છે, મને દેખાતું નથી. હું શું કરું? |
| `gu-IN_latest_tts_take3` | gu-IN | Sarvam's latest TTS model | 3 | gu-IN | `20261228_8480919c-2056-4595-99e4-79df3a5c570d` | — | 0.0000 | 0.0000 | મદદ કરો! કઢાણમાં તેલ બળી ગયું છે. ધુમાડો તો દરેક જગ્યાએ છે. મને દેખાતું નથી. હું શું કરું? |
| `gu-IN_bulbul_v4_flash_take1` | gu-IN | Bulbul v4 Flash | 1 | gu-IN | `20261228_b90ee38d-dbd5-43ad-988b-855e27e1fd5e` | — | 0.0000 | 0.0000 | મદદ કરો, કઢાણમાં તેલ બળી ગયું છે. ધુમાડો તો દરેક જગ્યાએ છે. મને દેખાતું નથી. હું શું કરું? |
| `gu-IN_bulbul_v4_flash_take2` | gu-IN | Bulbul v4 Flash | 2 | gu-IN | `20261228_d5426941-9fea-4de3-9322-9f1f03172d8f` | — | 0.0556 | 0.0556 | મદદ કરો, કળાણમાં તેલ બળી ગયું છે. ધુમાડો તો દરેક જગ્યાએ છે. મને દેખાતું નથી. હું શું કરું? |
| `gu-IN_bulbul_v4_flash_take3` | gu-IN | Bulbul v4 Flash | 3 | gu-IN | `20261228_761c643c-75a4-4e25-9976-610a7f4112ca` | — | 0.0556 | 0.0556 | મદદ કરો, કડાણમાં તેલ બળી ગયું છે. ધુમાડો તો દરેક જગ્યાએ છે. મને દેખાતું નથી. હું શું કરું? |
| `kn-IN_latest_tts_take1` | kn-IN | Sarvam's latest TTS model | 1 | kn-IN | `20261228_07c4dff5-1159-46fa-aa94-eeb7854cd643` | — | 0.0000 | 0.0000 | ಸಹಾಯ! ಬಾಣಲೆಯಲ್ಲಿನ ಎಣ್ಣೆಗೆ ಬೆಂಕಿ ಹೊತ್ತಿಕೊಂಡಿದೆ. ಧೂಮ್ರಾವತಾರ ಎಲ್ಲೆಡೆ ಹರಡಿಕೊಂಡಿದೆ. ನನಗೆ ಕಾಣಿಸುತ್ತಿಲ್ಲ. ನನಗೆ ಏನು ಮಾಡಬೇಕೆಂದು … |
| `kn-IN_latest_tts_take2` | kn-IN | Sarvam's latest TTS model | 2 | kn-IN | `20261228_76727a5b-dbe2-4122-8844-3f03e5fe3445` | — | 0.0000 | 0.0000 | ಸಹಾಯ! ಬಾಣಲೆಯಲ್ಲಿನ ಎಣ್ಣೆಗೆ ಬೆಂಕಿ ಹೊತ್ತಿಕೊಂಡಿದೆ. ಧೂಮ್ರಾವತಾರ ಎಲ್ಲೆಡೆ ಹರಡಿಕೊಂಡಿದೆ. ನನಗೆ ಕಾಣಿಸುತ್ತಿಲ್ಲ. ನನಗೆ ಏನು ಮಾಡಬೇಕೆಂದು … |
| `kn-IN_latest_tts_take3` | kn-IN | Sarvam's latest TTS model | 3 | kn-IN | `20261228_aa00b3ed-bcfe-4913-a1fb-426fd8eb3642` | — | 0.0000 | 0.0000 | ಸಹಾಯ! ಬಾಣಲೆಯಲ್ಲಿನ ಎಣ್ಣೆಗೆ ಬೆಂಕಿ ಹೊತ್ತಿಕೊಂಡಿದೆ. ಧೂಮ್ರಾವತಾರ ಎಲ್ಲೆಡೆ ಹರಡಿಕೊಂಡಿದೆ. ನನಗೆ ಕಾಣಿಸುತ್ತಿಲ್ಲ. ನನಗೆ ಏನು ಮಾಡಬೇಕೆಂದು … |
| `kn-IN_bulbul_v4_flash_take1` | kn-IN | Bulbul v4 Flash | 1 | kn-IN | `20261228_55653422-9d5f-4427-ae34-cc13fa855262` | — | 0.0000 | 0.0000 | ಸಹಾಯ! ಬಾಣಲೆಯಲ್ಲಿನ ಎಣ್ಣೆಗೆ ಬೆಂಕಿ ಹೊತ್ತಿಕೊಂಡಿದೆ. ಧೂಮ್ರಾವತಾರ ಎಲ್ಲೆಡೆ ಹರಡಿಕೊಂಡಿದೆ. ನನಗೆ ಕಾಣಿಸುತ್ತಿಲ್ಲ. ನನಗೆ ಏನು ಮಾಡಬೇಕೆಂದು … |
| `kn-IN_bulbul_v4_flash_take2` | kn-IN | Bulbul v4 Flash | 2 | kn-IN | `20261228_aefadd33-7200-4d55-8bdf-4256f3606d2a` | — | 0.0000 | 0.0000 | ಸಹಾಯ! ಬಾಣಲೆಯಲ್ಲಿನ ಎಣ್ಣೆಗೆ ಬೆಂಕಿ ಹೊತ್ತಿಕೊಂಡಿದೆ. ಧೂಮ್ರಾವತಾರ ಎಲ್ಲೆಡೆ ಹರಡಿಕೊಂಡಿದೆ. ನನಗೆ ಕಾಣಿಸುತ್ತಿಲ್ಲ. ನನಗೆ ಏನು ಮಾಡಬೇಕೆಂದು … |
| `kn-IN_bulbul_v4_flash_take3` | kn-IN | Bulbul v4 Flash | 3 | kn-IN | `20261228_81459031-1722-4d01-984a-a1f8e65acb54` | — | 0.0000 | 0.0000 | ಸಹಾಯ! ಬಾಣಲೆಯಲ್ಲಿನ ಎಣ್ಣೆಗೆ ಬೆಂಕಿ ಹೊತ್ತಿಕೊಂಡಿದೆ. ಧೂಮ್ರಾವತಾರ ಎಲ್ಲೆಡೆ ಹರಡಿಕೊಂಡಿದೆ. ನನಗೆ ಕಾಣಿಸುತ್ತಿಲ್ಲ. ನನಗೆ ಏನು ಮಾಡಬೇಕೆಂದು … |
| `ml-IN_latest_tts_take1` | ml-IN | Sarvam's latest TTS model | 1 | ml-IN | `20261228_96a4917a-a8ba-499a-8e78-e65b1926d1f3` | — | 0.1429 | 0.1429 | സഹായം! പാനലിൽ എണ്ണയ്ക്ക് തീ പിടിച്ചു. പുക എല്ലായ്പ്പോഴും ഉണ്ട്. എനിക്ക് കാണാൻ കഴിയുന്നില്ല. ഞാൻ എന്ത് ചെയ്യണം? |
| `ml-IN_latest_tts_take2` | ml-IN | Sarvam's latest TTS model | 2 | ml-IN | `20261228_50cef137-e4b0-474c-8d4a-2a3897e4d692` | — | 0.0714 | 0.0714 | സഹായം! പാനിൽ എണ്ണയ്ക്ക് തീ പിടിച്ചു. പുക എല്ലായ്പ്പോഴും ഉണ്ട്. എനിക്ക് കാണാൻ കഴിയുന്നില്ല. ഞാൻ എന്ത് ചെയ്യണം? |
| `ml-IN_latest_tts_take3` | ml-IN | Sarvam's latest TTS model | 3 | ml-IN | `20261228_9ce5f279-b0e0-42bc-8168-0985a9880533` | — | 0.0714 | 0.0714 | സഹായം! പാനിൽ എണ്ണയ്ക്ക് തീ പിടിച്ചു. പുക എല്ലായ്പ്പോഴും ഉണ്ട്. എനിക്ക് കാണാൻ കഴിയുന്നില്ല. ഞാൻ എന്ത് ചെയ്യണം? |
| `ml-IN_bulbul_v4_flash_take1` | ml-IN | Bulbul v4 Flash | 1 | ml-IN | `20261228_b9f3a0b2-8946-4fa0-8fbb-4df45de57061` | — | 0.0714 | 0.0714 | സഹായം, പാനിൽ എണ്ണയ്ക്ക് തീ പിടിച്ചു. പുക എല്ലായ്പ്പോഴും ഉണ്ട്. എനിക്ക് കാണാൻ കഴിയുന്നില്ല. ഞാൻ എന്ത് ചെയ്യണം? |
| `ml-IN_bulbul_v4_flash_take2` | ml-IN | Bulbul v4 Flash | 2 | ml-IN | `20261228_3db8662d-fb1e-4d31-8b27-5d39e4741327` | — | 0.1429 | 0.1429 | സഹായം. പാനലിൽ എണ്ണയ്ക്ക് തീ പിടിച്ചു. പുക എല്ലായ്പ്പോഴും ഉണ്ട്. എനിക്ക് കാണാൻ കഴിയുന്നില്ല. ഞാൻ എന്ത് ചെയ്യണം? |
| `ml-IN_bulbul_v4_flash_take3` | ml-IN | Bulbul v4 Flash | 3 | ml-IN | `20261228_506f585e-8e6e-4c90-8418-f948ead8625a` | — | 0.0714 | 0.0714 | സഹായം. പാനിൽ എണ്ണയ്ക്ക് തീ പിടിച്ചു. പുക എല്ലായ്പ്പോഴും ഉണ്ട്. എനിക്ക് കാണാൻ കഴിയുന്നില്ല. ഞാൻ എന്ത് ചെയ്യണം? |
| `mr-IN_latest_tts_take1` | mr-IN | Sarvam's latest TTS model | 1 | mr-IN | `20261228_8b3e3ac2-c09f-4d5e-af09-29978d791327` | — | 0.0000 | 0.0000 | मदत करा, कढईतील तेलाला आग लागली आहे. धूर सर्वत्र पसरला आहे. मला दिसत नाहीये. मी काय करू? |
| `mr-IN_latest_tts_take2` | mr-IN | Sarvam's latest TTS model | 2 | mr-IN | `20261228_717f5f78-cae1-495e-8f85-bfb43c512de1` | — | 0.0000 | 0.0000 | मदत करा, कढईतील तेलाला आग लागली आहे. धूर सर्वत्र पसरला आहे. मला दिसत नाहीये, मी काय करू? |
| `mr-IN_latest_tts_take3` | mr-IN | Sarvam's latest TTS model | 3 | mr-IN | `20261228_9d531d6f-5f65-46e0-9266-31f8c24edfb6` | — | 0.0000 | 0.0000 | मदत करा! कढईतील तेलाला आग लागली आहे. धूर सर्वत्र पसरला आहे. मला दिसत नाहीये. मी काय करू? |
| `mr-IN_bulbul_v4_flash_take1` | mr-IN | Bulbul v4 Flash | 1 | mr-IN | `20261228_26c6c5e7-28c1-48b1-9931-5e1998076aa7` | — | 0.0000 | 0.0000 | मदत करा, कढईतील तेलाला आग लागली आहे. धूर सर्वत्र पसरला आहे. मला दिसत नाहीये, मी काय करू? |
| `mr-IN_bulbul_v4_flash_take2` | mr-IN | Bulbul v4 Flash | 2 | mr-IN | `20261228_b1304e3e-1b32-4517-941a-edc2946233be` | — | 0.0000 | 0.0000 | मदत करा, कढईतील तेलाला आग लागली आहे. धूर सर्वत्र पसरला आहे. मला दिसत नाहीये, मी काय करू? |
| `mr-IN_bulbul_v4_flash_take3` | mr-IN | Bulbul v4 Flash | 3 | mr-IN | `20261228_e3558baa-21e4-4ef4-a3c3-3a587b409a7b` | — | 0.0000 | 0.0000 | मदत करा, कढईतील तेलाला आग लागली आहे. धूर सर्वत्र पसरला आहे. मला दिसत नाहीये, मी काय करू? |
| `pa-IN_latest_tts_take1` | pa-IN | Sarvam's latest TTS model | 1 | pa-IN | `20261228_e6eea8aa-9023-4a69-9c0e-62386b67e69e` | — | 0.0000 | 0.0000 | ਮਦਦ ਕਰੋ! ਪੈਨ ਵਿੱਚ ਤੇਲ ਨੂੰ ਅੱਗ ਲੱਗ ਗਈ ਹੈ। ਧੂੰਆਂ ਹਰ ਪਾਸੇ ਹੈ। ਮੈਨੂੰ ਨਹੀਂ ਦਿਖਾਈ ਦੇ ਰਿਹਾ। ਮੈਂ ਕੀ ਕਰਾਂ? |
| `pa-IN_latest_tts_take2` | pa-IN | Sarvam's latest TTS model | 2 | pa-IN | `20261228_c67d4b54-ef55-40d9-a661-8a7ebcb56964` | — | 0.0000 | 0.0000 | ਮਦਦ ਕਰੋ, ਪੈਨ ਵਿੱਚ ਤੇਲ ਨੂੰ ਅੱਗ ਲੱਗ ਗਈ ਹੈ। ਧੂੰਆਂ ਹਰ ਪਾਸੇ ਹੈ, ਮੈਨੂੰ ਨਹੀਂ ਦਿਖਾਈ ਦੇ ਰਿਹਾ। ਮੈਂ ਕੀ ਕਰਾਂ? |
| `pa-IN_latest_tts_take3` | pa-IN | Sarvam's latest TTS model | 3 | pa-IN | `20261228_9e0af029-7b02-4a0e-a6f1-256f2456c382` | — | 0.0000 | 0.0000 | ਮਦਦ ਕਰੋ, ਪੈਨ ਵਿੱਚ ਤੇਲ ਨੂੰ ਅੱਗ ਲੱਗ ਗਈ ਹੈ। ਧੂੰਆਂ ਹਰ ਪਾਸੇ ਹੈ, ਮੈਨੂੰ ਨਹੀਂ ਦਿਖਾਈ ਦੇ ਰਿਹਾ, ਮੈਂ ਕੀ ਕਰਾਂ? |
| `pa-IN_bulbul_v4_flash_take1` | pa-IN | Bulbul v4 Flash | 1 | pa-IN | `20261228_03bd3a62-8651-47ec-824f-89f2207fe787` | — | 0.0000 | 0.0000 | ਮਦਦ ਕਰੋ, ਪੈਨ ਵਿੱਚ ਤੇਲ ਨੂੰ ਅੱਗ ਲੱਗ ਗਈ ਹੈ, ਧੂੰਆਂ ਹਰ ਪਾਸੇ ਹੈ, ਮੈਨੂੰ ਨਹੀਂ ਦਿਖਾਈ ਦੇ ਰਿਹਾ, ਮੈਂ ਕੀ ਕਰਾਂ? |
| `pa-IN_bulbul_v4_flash_take2` | pa-IN | Bulbul v4 Flash | 2 | pa-IN | `20261228_8f478206-cf6d-4d9a-b00c-bf4956c279b2` | — | 0.0000 | 0.0000 | ਮਦਦ ਕਰੋ, ਪੈਨ ਵਿੱਚ ਤੇਲ ਨੂੰ ਅੱਗ ਲੱਗ ਗਈ ਹੈ। ਧੂੰਆਂ ਹਰ ਪਾਸੇ ਹੈ, ਮੈਨੂੰ ਨਹੀਂ ਦਿਖਾਈ ਦੇ ਰਿਹਾ। ਮੈਂ ਕੀ ਕਰਾਂ? |
| `pa-IN_bulbul_v4_flash_take3` | pa-IN | Bulbul v4 Flash | 3 | pa-IN | `20261228_b9ada6fd-5c4e-471b-8c7b-9a7df1523fcc` | — | 0.0000 | 0.0000 | ਮਦਦ ਕਰੋ, ਪੈਨ ਵਿੱਚ ਤੇਲ ਨੂੰ ਅੱਗ ਲੱਗ ਗਈ ਹੈ, ਧੂੰਆਂ ਹਰ ਪਾਸੇ ਹੈ, ਮੈਨੂੰ ਨਹੀਂ ਦਿਖਾਈ ਦੇ ਰਿਹਾ, ਮੈਂ ਕੀ ਕਰਾਂ? |
| `od-IN_latest_tts_take1` | od-IN | Sarvam's latest TTS model | 1 | or-IN | `20261228_5ad52599-6c15-4cd8-9cb0-a485ea4855c2` | — | 0.0000 | 0.0000 | ସାହାଯ୍ୟ କରନ୍ତୁ, କଢ଼େଇରେ ତେଲକୁ ନିଆଁ ଲାଗିଗଲା। ଧୂଆଁ ସବୁଆଡ଼େ ଅଛି, ମୁଁ ଦେଖିପାରୁନାହିଁ, ମୁଁ କ'ଣ କରିବି? |
| `od-IN_latest_tts_take2` | od-IN | Sarvam's latest TTS model | 2 | or-IN | `20261228_dc8bc204-f339-40f4-b3a8-7e8c3493a292` | — | 0.0000 | 0.0000 | ସାହାଯ୍ୟ କରନ୍ତୁ, କଢ଼େଇରେ ତେଲକୁ ନିଆଁ ଲାଗିଗଲା। ଧୂଆଁ ସବୁଆଡ଼େ ଅଛି, ମୁଁ ଦେଖିପାରୁନାହିଁ, ମୁଁ କ'ଣ କରିବି? |
| `od-IN_latest_tts_take3` | od-IN | Sarvam's latest TTS model | 3 | or-IN | `20261228_0a75397f-87d2-4edf-a9b6-9eb0953e8ba6` | — | 0.0000 | 0.0000 | ସାହାଯ୍ୟ କରନ୍ତୁ, କଢ଼େଇରେ ତେଲକୁ ନିଆଁ ଲାଗିଗଲା। ଧୂଆଁ ସବୁଆଡ଼େ ଅଛି, ମୁଁ ଦେଖିପାରୁନାହିଁ, ମୁଁ କ'ଣ କରିବି? |
| `od-IN_bulbul_v4_flash_take1` | od-IN | Bulbul v4 Flash | 1 | or-IN | `20261228_7e0632e7-a80c-42c7-b495-7427280ce898` | — | 0.0000 | 0.0000 | ସାହାଯ୍ୟ କରନ୍ତୁ, କଢ଼େଇରେ ତେଲକୁ ନିଆଁ ଲାଗିଗଲା। ଧୂଆଁ ସବୁଆଡ଼େ ଅଛି। ମୁଁ ଦେଖିପାରୁନାହିଁ, ମୁଁ କ'ଣ କରିବି? |
| `od-IN_bulbul_v4_flash_take2` | od-IN | Bulbul v4 Flash | 2 | or-IN | `20261228_1667cd17-01d6-4d1d-8e07-ff32cfa75ce8` | — | 0.0000 | 0.0000 | ସାହାଯ୍ୟ କରନ୍ତୁ। କଢ଼େଇରେ ତେଲକୁ ନିଆଁ ଲାଗିଗଲା। ଧୂଆଁ ସବୁଆଡ଼େ ଅଛି। ମୁଁ ଦେଖିପାରୁନାହିଁ। ମୁଁ କ'ଣ କରିବି? |
| `od-IN_bulbul_v4_flash_take3` | od-IN | Bulbul v4 Flash | 3 | or-IN | `20261228_fe3d8e31-dc3d-43b0-b87d-0a6e8e861300` | — | 0.0000 | 0.0000 | ସାହାଯ୍ୟ କରନ୍ତୁ, କଢ଼େଇରେ ତେଲକୁ ନିଆଁ ଲାଗିଗଲା। ଧୂଆଁ ସବୁଆଡ଼େ ଅଛି, ମୁଁ ଦେଖିପାରୁନାହିଁ। ମୁଁ କ'ଣ କରିବି? |

## Controls

| Tag | Lang | Model | Speaker | Status | Request ID | Latency ms | Raw peak dBFS | Clipped samples | Mastered dBTP | LUFS | Duration s | Dictate request ID | WER (cleaned) |
|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| `en-IN_latest_tts_control` | en-IN | Sarvam's latest TTS model | `varun_en_suspense` | ok | `20261228_ce3c432a-e906-459e-a1d5-82b434165503` | 2217.7 | -0.00 | 1 | -1.00 | -15.39 | 8.26 | `20261228_c9b35ecc-53d7-4bc6-8c87-9066b7b473de` | 0.1000 |
| `en-IN_bulbul_v4_flash_control` | en-IN | Bulbul v4 Flash | `shubh_enhi_ads` | ok | `20261228_dfbaa4cb-4e94-4a2a-8a0a-7d496742db4f` | 1576.3 | -0.00 | 5 | -1.00 | -13.80 | 5.52 | `20261228_84608732-b0c3-46e7-b5cc-52048fbd4033` | 0.1000 |
| `hi-IN_latest_tts_control` | hi-IN | Sarvam's latest TTS model | `mukul_hi_suspense` | ok | `20261228_1a473ca8-c1dd-4dae-a7ce-0d572fa1f9e4` | 2290.7 | -0.00 | 1 | -1.00 | -14.42 | 7.38 | `20261228_9768bac4-2365-4fea-9309-02630d547f12` | 0.0476 |
| `hi-IN_bulbul_v4_flash_control` | hi-IN | Bulbul v4 Flash | `shubh_enhi_ads` | ok | `20261228_fa4d257c-523d-4584-8172-2da06b970a51` | 1878.4 | -0.00 | 3 | -1.00 | -14.14 | 5.92 | `20261228_4397d8cf-2189-4ed2-8e52-8411ce60bdda` | 0.0476 |
| `bn-IN_latest_tts_control` | bn-IN | Sarvam's latest TTS model | `bimal_bn_suspense` | ok | `20261228_bc00b0f1-1282-4b4d-9e2d-f0c86c9d58cd` | 2737.4 | -0.16 | 0 | -1.00 | -14.64 | 7.14 | `20261228_6fc71696-349d-4fb0-b6a4-03169f110bfb` | 0.1333 |
| `bn-IN_bulbul_v4_flash_control` | bn-IN | Bulbul v4 Flash | `arnab_bn_conversation` | ok | `20261228_27cb0bf9-8eff-4946-9233-ec70de9f4d31` | 1998.4 | -0.03 | 0 | -1.00 | -15.40 | 7.60 | `20261228_a1d3c7eb-e634-4141-a562-c41adf71fdc6` | 0.1333 |
| `ta-IN_latest_tts_control` | ta-IN | Sarvam's latest TTS model | `aravind_ta_suspense` | ok | `20261228_53f7a058-9bce-4dce-a7b5-5164b0bf5821` | 3109.6 | 0.00 | 1 | -1.00 | -14.07 | 8.82 | `20261228_5f9eb603-6619-473d-a2d5-4ab50906432f` | 0.0000 |
| `ta-IN_bulbul_v4_flash_control` | ta-IN | Bulbul v4 Flash | `gokul_ta_narration` | ok | `20261228_ca504554-8acc-4a5a-abd6-70165d8eab39` | 1923.5 | -0.61 | 0 | -1.00 | -16.20 | 6.80 | `20261228_fbd31956-cecd-4b2c-b68d-288b871e9686` | 0.0000 |
| `te-IN_latest_tts_control` | te-IN | Sarvam's latest TTS model | `kavitha_te_narration` | ok | `20261228_bcdbe75d-6ce8-43f4-8fc8-a2fbf7c91917` | 2545.7 | -0.44 | 0 | -1.00 | -14.68 | 10.58 | `20261228_7f77616e-7127-4561-b097-31681659c391` | 0.2143 |
| `te-IN_bulbul_v4_flash_control` | te-IN | Bulbul v4 Flash | `kavitha_te_narration` | ok | `20261228_3f1d8192-9374-4b75-8aea-783321e106fa` | 1946.4 | -0.47 | 0 | -1.00 | -15.51 | 8.64 | `20261228_35602343-38fc-48d6-b299-0fbdf4518ac1` | 0.0714 |
| `gu-IN_latest_tts_control` | gu-IN | Sarvam's latest TTS model | `bhavik_gu_conversation` | ok | `20261228_ed49d0c6-43e9-4b26-9f1f-cf4c7337673a` | 7044.9 | -0.22 | 0 | -1.00 | -14.35 | 8.50 | `20261228_a7058a95-838a-49d1-80ff-083fa1742e3e` | 0.0000 |
| `gu-IN_bulbul_v4_flash_control` | gu-IN | Bulbul v4 Flash | `bhavik_gu_conversation` | ok | `20261228_6dc6212c-9286-4b4f-b62c-08da5c73381d` | 1914.2 | 0.00 | 1 | -1.00 | -16.56 | 6.80 | `20261228_4da88cd8-e56b-442b-add4-2b9fb03d57d3` | 0.0556 |
| `kn-IN_latest_tts_control` | kn-IN | Sarvam's latest TTS model | `chaitra_kn_narration` | ok | `20261228_5275c811-2aee-4baf-8508-2b04d3823ed7` | 3410.9 | -0.46 | 0 | -1.00 | -14.26 | 11.78 | `20261228_4ae1a4c6-8dfc-4837-8c7b-090f665ca569` | 0.0000 |
| `kn-IN_bulbul_v4_flash_control` | kn-IN | Bulbul v4 Flash | `chaitra_kn_narration` | ok | `20261228_5f7f197a-574b-441f-8229-bacef9b86c24` | 2080.9 | -0.35 | 0 | -1.00 | -16.46 | 11.12 | `20261228_fa969685-82df-482d-8cbd-3acfe5bdcb36` | 0.0000 |
| `ml-IN_latest_tts_control` | ml-IN | Sarvam's latest TTS model | `shubh_enhi_ads` | ok | `20261228_7a13cfe2-1886-49ed-ae7b-9e68de7c0262` | 2661.9 | -0.18 | 0 | -1.00 | -10.47 | 8.18 | `20261228_26e2cfb2-af2d-4b1a-999b-63e81e0bfeaf` | 0.0714 |
| `ml-IN_bulbul_v4_flash_control` | ml-IN | Bulbul v4 Flash | `shubh_enhi_ads` | ok | `20261228_3add87df-7c7f-4cd8-87e3-1ab5813c1140` | 1812.9 | -0.03 | 0 | -1.00 | -13.60 | 6.00 | `20261228_1e58746c-6dc8-4f1d-92a7-9de448a8631b` | 0.0714 |
| `mr-IN_latest_tts_control` | mr-IN | Sarvam's latest TTS model | `ishita_mr_conversational` | ok | `20261228_cacefcfd-1f3f-4966-a923-9ef100b5c6b0` | 2123.3 | -0.28 | 0 | -1.00 | -14.53 | 8.82 | `20261228_dfede555-245b-4423-869c-052581204787` | 0.0000 |
| `mr-IN_bulbul_v4_flash_control` | mr-IN | Bulbul v4 Flash | `ishita_mr_conversational` | ok | `20261228_7ee5c364-58f2-4ed9-b232-7171cc03a56c` | 3047.7 | -0.55 | 0 | -1.00 | -15.65 | 6.48 | `20261228_887e0cd1-cd15-4723-99dd-a16467155c10` | 0.0000 |
| `pa-IN_latest_tts_control` | pa-IN | Sarvam's latest TTS model | `anand_pa_conversation` | ok | `20261228_c3263fe8-3ffa-4a43-8b29-418ed8025832` | 2389.2 | -0.43 | 0 | -1.00 | -14.62 | 7.62 | `20261228_649f7de7-83ca-4ed9-b191-1cfedf9ad0f8` | 0.0000 |
| `pa-IN_bulbul_v4_flash_control` | pa-IN | Bulbul v4 Flash | `anand_pa_conversation` | ok | `20261228_8448e32b-1539-4297-a6a9-624399fdf845` | 1881.7 | 0.00 | 1 | -1.00 | -16.72 | 6.72 | `20261228_43e0e7c8-2a1c-41b5-8ee2-c678c59e24c2` | 0.0000 |
| `od-IN_latest_tts_control` | od-IN | Sarvam's latest TTS model | `shubh_enhi_ads` | ok | `20261228_169ed69f-3e91-47d3-9fb9-210033fb94a8` | 2354.9 | -0.07 | 0 | -1.00 | -11.56 | 7.46 | `20261228_6a08aaec-b24e-4311-8454-9718823769fe` | 0.0000 |
| `od-IN_bulbul_v4_flash_control` | od-IN | Bulbul v4 Flash | `shubh_enhi_ads` | ok | `20261228_97be45df-ee61-4619-8630-739a3868c66a` | 1563.5 | -0.00 | 2 | -1.00 | -13.85 | 6.32 | `20261228_a2a99b45-c31f-4270-b534-9917363ef1af` | 0.0000 |

## Methodology

1. **Prompt source.** The `grease-fire` drill alert-only panic prompt is read from `backend/drills.py` (4 suspense languages: `en-IN`, `hi-IN`, `ta-IN`, `bn-IN`) and `data/fixtures/language_packs.json` (7 regional languages: `te-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `mr-IN`, `pa-IN`, `od-IN`).
2. **Tagged prompt for all 11 languages.** The 4 suspense prompts already contain `<shout>...</shout> [COUGH] <fear>...</fear>`. The 7 regional prompts are untagged Mayura translations (Bulbul v4 Flash has no emotion/sound tags); the script wraps each deterministically at the sentence boundary as `<shout>{first}</shout> [COUGH] <fear>{second}</fear>` so the same `[COUGH]` test applies to all 11 languages.
3. **Models and voices.** `latest_tts` uses `SARVAM_TTS_MODEL` from the untracked local `.env` (never written here) with the repo's `drill.voices[lang].suspense` voice; `bulbul_v4_flash` uses `bulbul:v4-flash` with `drill.voices[lang].flash`. For the 7 regional languages the repo's fallback voice is used for both models; the latest TTS model accepted those voices for all 7 regional languages in this run.
4. **Takes and controls.** 3 takes per language × model. One control per language × model: for `latest_tts`, the same tagged prompt with `[COUGH]` removed; for `bulbul_v4_flash`, a 4th take of the same untagged prompt (baseline duration variance, since Flash has no tag).
5. **DSP.** `backend/audio_dsp.py` (`master_wav_bytes`, `analyze_pcm`, `breathy_segments`). Raw peak dBFS, raw clipped sample count, mastered dBTP, LUFS, duration, and breathy segments are measured from the raw/mastered WAVs saved under `data/fixtures/audio/matrix/`.
6. **Dictate round-trip.** `backend/sarvam_dictate.py` calls `POST /v2/dictate` (exact path, no trailing slash) with the mastered WAV, `mode=transcribe`, and the clip's language code. Dictate rejects `od-IN` with HTTP 400 and lists `or-IN` as the supported Odia code, so the matrix runner maps `od-IN` -> `or-IN` for Dictate calls and records the alias in the `Dictate lang` column. If `degraded` is non-null the client falls back to Saaras v4 and records `fallback_used`. WER is word-level edit distance / reference word count after NFC normalization, lowercasing, punctuation-to-space, and whitespace collapse; `wer_text` uses Dictate's cleaned `text`, `wer_transcript` uses raw `transcript`.
7. **Concurrency and retries.** TTS concurrency is bounded by `AAPDA_TTS_CONCURRENCY` (default 2); Dictate uses a separate semaphore (default 2). HTTP 429/5xx and network errors retry with exponential backoff (max 4 retries, base 2 s, jitter); 4xx validation errors are not retried. `attempts` and `retry_errors` are recorded per clip.

## Honest limitations

- **v3 not covered.** The repo/config exposes only `latest_tts` and `bulbul_v4_flash`; there is no v3 model constant or client path, so v3 was not called. This is a 2-model matrix, not 3-model.
- **Single prompt, 3 takes.** One `grease-fire` alert-only prompt per language and 3 takes per cell is a small sample; no confidence intervals or human listening panel are included.
- **`[COUGH]` evidence is a DSP heuristic.** Duration delta ≥ 0.35 s, breathy segments, and transient counts are proxies, not proof of an audible cough. The 7 regional prompts were wrapped with tags deterministically, which may not be linguistically optimal.
- **WER is normalization-sensitive.** Native-script ASR, transliteration, and punctuation handling affect WER; `mode=transcribe` was used for all languages. Some clips may degrade to Saaras v4; `degraded` and `fallback_used` are recorded per clip.
- **Odia Dictate code mismatch.** Dictate returns HTTP 400 for `od-IN` and lists `or-IN` as the supported Odia code. The matrix runner maps `od-IN` -> `or-IN` so Odia gets a WER row; the repo's `backend/sarvam_dictate.py` currently passes `od-IN` unchanged, so the app's live Dictate path for Odia will 400 until that mapping is added.
- **Latency is per successful attempt.** `latency_ms` is the successful request's latency; retry sleeps are not included. Rate limits can inflate wall-clock time.
- **Regional voices are not suspense voices.** If the latest TTS model accepts a repo regional fallback voice, that is an API observation, not a claim that the voice is a suspense voice; the repo still ships suspense voices for only 4 languages.
- **NDA.** Confidential preview identifiers are never written; only the public label **"Sarvam's latest TTS model"** is used. Request IDs are unmodified; errors are sanitized.

## Reproducibility

```bash
cp /path/to/local/.env .env   # untracked; never commit
python scripts/panic_matrix.py
python scripts/nda_guard.py
python -m pytest -q
```

## Files

- `data/fixtures/panic_matrix.json` — full per-clip records, cells, and summary
- `data/fixtures/panic_matrix.csv` — flat per-clip table
- `data/fixtures/audio/matrix/raw/` — raw TTS WAVs
- `data/fixtures/audio/matrix/mastered/` — mastered playback WAVs
