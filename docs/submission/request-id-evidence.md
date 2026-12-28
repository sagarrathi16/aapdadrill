# Request-ID Evidence Table — AapdaDrill (`आपदा ड्रिल`)

**Track 09: Beta Testers** · Sarvam Year-End Hackathon 2026  
**Public model label:** **"Sarvam's latest TTS model"** · Flash baseline: **Bulbul v4 Flash**  
**NDA:** No confidential preview model string or preview docs host appears in this file. Every identifier below is an unmodified `request_id` or Extract `job_id` copied from `BETA_FEEDBACK.md`, `docs/spike-results.md`, or `data/fixtures/*.json`.

> **Scope:** Seven product tiles are checked on the leaderboard: **Sarvam 105B, Sarvam Prism, Saaras, Bulbul, Mayura / Sarvam Translate, Dictate, Document AI**. The Beta TTS model is counted under **Bulbul**, so it gets its own row below alongside **Bulbul v4 Flash**.

## 1. Summary table (all 7 products)

| Product | Role in AapdaDrill | Exact `request_id`(s) / `job_id`(s) | Latency | Warnings | Artifact |
|---|---|---|---|---|---|
| **Bulbul** — Sarvam's latest TTS model (Beta TTS) | Alert-only panic clips (`<shout>`, `[COUGH]`, `<fear>`) in the 4 `suspense` languages (`hi/en/ta/bn`); 12 multi-take spike + 8 controls/cough-only clips + pre-audited fixture clips + 6 break → fix → prove shield pairs | `20261226_de97a5a7-24fe-4a65-a683-746b8274337d` (en-IN take 1), `20261226_a558dd5a-781c-402d-b42c-6d4b99ad2292` (hi-IN take 1), `20261226_8d43765e-5206-4f76-aca8-4346b8a52cf5` (ta-IN take 1), `20261226_eeeb5c7a-0c08-4271-9c04-ec44ffbbfbc1` (bn-IN take 1); **+8 more takes and 8 controls in §2–3 below; 6 shield pairs in §10** | `2213.8–3515.4 ms` across 12 takes; provisioning probe `1423.8 ms`; fixture panic clips `1488.5–2724.8 ms`; shield raw `1658.0–6965.8 ms` vs shielded `1942.1–9398.5 ms` | `[]` on all 12 takes and 8 controls (API does not warn about clipping); shield raw warnings `[]` except stacked-tag/SSML warnings, shielded `[]` (tags-only rejected) | [BETA_FEEDBACK.md §2–3, §10](../../BETA_FEEDBACK.md), [docs/spike-results.md](../spike-results.md), [docs/BETA_SHIELD.md](../BETA_SHIELD.md), [data/fixtures/drills.json](../../data/fixtures/drills.json), [data/fixtures/audio/](../../data/fixtures/audio/) |
| **Bulbul** — Bulbul v4 Flash | Calm coach/debrief voice, flat compare-voice baseline, and regional fallback for the 7 languages without a `suspense` voice | `20261226_6bfa882c-f08d-48bd-b5c2-c9e9b4480944` (en-IN), `20261226_f57738e7-be96-4f3d-a6dd-bb11782a3a07` (hi-IN), `20261226_115f26ce-4d4d-421f-bf22-010091e975a4` (ta-IN), `20261226_734370c7-9bcc-4028-b915-1977147b61bd` (bn-IN); **+5 more rows in §4 below** | `712.4–1341.0 ms` (fixture synthesis, `data/fixtures/drills.json`) | `[]` on all 9 rows | [BETA_FEEDBACK.md §3](../../BETA_FEEDBACK.md), [data/fixtures/drills.json](../../data/fixtures/drills.json) |
| **Dictate** | Panic self-correction cleanup (`POST /v2/dictate`, exact path); word-level diff between raw `transcript` and cleaned `text`; `degraded !== null` → Saaras v4 fallback | `20261226_f78db710-16bf-4c68-a8e7-25776322a6a2` (Hinglish panic), `20261226_77cb3f27-8e6e-4ebf-a754-caca18b0c38d` (English panic) | `873.6 ms` (Hinglish), `1347.7 ms` (English) — `data/fixtures/drills.json` | None reported; `degraded: null` on both | [BETA_FEEDBACK.md §4](../../BETA_FEEDBACK.md), [docs/spike-results.md](../spike-results.md), [data/fixtures/drills.json](../../data/fixtures/drills.json) |
| **Sarvam Prism** | Classifies the cleaned action against the verified SOP (`POST /v2/systemone`, `sarvam-prism`); deterministic `critical_donts` blocklist always overrides | **pending** — spike output and live probes returned no `request_id` (null) | `130.2 ms` (safe probe), `119.9 ms` (danger probe) | None reported | [BETA_FEEDBACK.md §5](../../BETA_FEEDBACK.md), [docs/spike-results.md](../spike-results.md), [backend/sarvam_prism.py](../../backend/sarvam_prism.py), [tests/test_prism.py](../../tests/test_prism.py) |
| **Saaras** | `saaras:v4` fallback when Dictate returns `degraded !== null` (`POST /speech-to-text`) | **pending** — no live Saaras call logged; fallback path is covered by a mocked unit test (`req-saaras` is a mock, not evidence) | **pending** | **pending** | [backend/sarvam_dictate.py](../../backend/sarvam_dictate.py), [tests/test_dictate.py](../../tests/test_dictate.py) |
| **Mayura / Sarvam Translate** | Translates coach feedback/debrief across the 11-language allowlist (`mayura:v1`, `POST /translate`); `ur-IN` explicitly rejected | **pending** — spike output returned no `request_id` (null) | `886.0 ms` (hi-IN), `884.7 ms` (ta-IN), `1089.5 ms` (bn-IN), `287.2 ms` (ur-IN `400`) — `data/fixtures/drills.json` | None reported; `ur-IN` → `400` | [BETA_FEEDBACK.md §7](../../BETA_FEEDBACK.md), [docs/spike-results.md](../spike-results.md), [backend/sarvam_debrief.py](../../backend/sarvam_debrief.py), [backend/sop_engine.py](../../backend/sop_engine.py) |
| **Document AI** | `sarvam-vision-v1` Extract on uploaded safety posters (`POST /doc-ai/v1/job/extract`, poll ≥ 5 s) → structured hazards/Do's/Don'ts + `bbox_norm` regions; human verify gate before drill unlocks | `01a2b1e9-3a55-7986-a337-6e75bbccbbd9` (grease-fire poster), `01a2b1e9-3a75-769c-864d-eb225d2ab151` (choking poster), `01a2b1e9-3b7d-7b97-aef7-c3fcd1167706` (electrical-panel poster) — these are Extract `job_id`s | `5.4 s`, `5.4 s`, `5.8 s` elapsed (polling) | None reported | [BETA_FEEDBACK.md §6](../../BETA_FEEDBACK.md), [docs/spike-results.md](../spike-results.md), [data/fixtures/posters.json](../../data/fixtures/posters.json) |
| **Sarvam 105B** | `sarvam-105b-conversations` secondary fallback coach for noisy/unmatched calls; poster rule reasoner when extraction is incomplete; textless poster inference. Never changes the verdict | **pending** — no 105B `request_id` committed in the repo (live audit probes captured IDs in scratch only) | **pending** in repo | **pending** | [backend/sarvam_coach.py](../../backend/sarvam_coach.py), [backend/sarvam_reasoner.py](../../backend/sarvam_reasoner.py), [tests/test_coach_fallback.py](../../tests/test_coach_fallback.py), [tests/test_reasoner.py](../../tests/test_reasoner.py) |

## 2. Sarvam's latest TTS model — 12 multi-take probes (`hi/en/ta/bn` `suspense` voices)

Source: `BETA_FEEDBACK.md` §2–3 and `docs/spike-results.md`. All rows: status `200`, `warnings: []`, mastered playback `-1.0 dBTP`.

| Voice | Lang | Take | Request ID | Latency ms | Raw peak dBFS | Clipped samples | Max run |
|---|---|---:|---|---:|---:|---:|---:|
| `varun_en_suspense` | en-IN | 1 | `20261226_de97a5a7-24fe-4a65-a683-746b8274337d` | 2531.9 | 0.0 | 2 | 1 |
| `varun_en_suspense` | en-IN | 2 | `20261226_25f2cf65-927a-4254-ad6b-8261a6eb4579` | 3515.4 | -0.0 | 3 | 2 |
| `varun_en_suspense` | en-IN | 3 | `20261226_144a28ef-b024-4002-bee6-f6a8a2db8bbf` | 2682.6 | -0.0 | 2 | 1 |
| `mukul_hi_suspense` | hi-IN | 1 | `20261226_a558dd5a-781c-402d-b42c-6d4b99ad2292` | 2685.8 | -0.0 | 1 | 1 |
| `mukul_hi_suspense` | hi-IN | 2 | `20261226_56904016-5f61-4f97-b13f-408a52fa020d` | 2718.4 | -0.01 | 0 | 0 |
| `mukul_hi_suspense` | hi-IN | 3 | `20261226_8f928515-2994-44b8-95e7-a13c4fc847e0` | 2591.2 | -0.0 | 2 | 1 |
| `aravind_ta_suspense` | ta-IN | 1 | `20261226_8d43765e-5206-4f76-aca8-4346b8a52cf5` | 2500.3 | -0.0 | 2 | 1 |
| `aravind_ta_suspense` | ta-IN | 2 | `20261226_74ac51db-93d4-45e3-af64-6ddae13c7449` | 2552.1 | -0.05 | 0 | 0 |
| `aravind_ta_suspense` | ta-IN | 3 | `20261226_25856b39-eac0-4295-8778-d429a99c8f93` | 2415.7 | -0.17 | 0 | 0 |
| `bimal_bn_suspense` | bn-IN | 1 | `20261226_eeeb5c7a-0c08-4271-9c04-ec44ffbbfbc1` | 2213.8 | -0.0 | 1 | 1 |
| `bimal_bn_suspense` | bn-IN | 2 | `20261226_6ccf76e8-7e82-4d40-b87a-55ae6ce82b18` | 2215.1 | -0.0 | 1 | 1 |
| `bimal_bn_suspense` | bn-IN | 3 | `20261226_490aefb2-ff18-4a4e-817c-678502ceb75b` | 2270.7 | -0.0 | 1 | 1 |

**Summary:** `[COUGH]` tag presence `12/12` (100%); duration delta vs no-`[COUGH]` controls `8/12` (66.7%); breathy-segment evidence `5/12`; raw `<shout>` clipping `9/12` takes hit `0.0 dBFS` (max 3 clipped samples); all mastered peaks `-1.0 dBTP`. Honest caveat: tag presence alone is not proof the cough is audible; in full prompts it often renders as a softer breathy burst, while isolated `[COUGH]` clips are clearly audible.

## 3. Sarvam's latest TTS model — controls and isolated `[COUGH]` clips

Source: `BETA_FEEDBACK.md` §2 and `docs/spike-results.md`.

| Clip | Speaker | Lang | Duration s | Raw peak dBFS | Clipped | Request ID |
|---|---|---|---:|---:|---:|---|
| `spike_a_control_en-IN_no_cough` | `varun_en_suspense` | en-IN | 13.4 | -0.0 | 1 | `20261226_9973b5aa-55f4-4347-91d3-a9541ff43dfa` |
| `spike_a_control_hi-IN_no_cough` | `mukul_hi_suspense` | hi-IN | 14.12 | -0.07 | 0 | `20261226_64cf8171-04a1-4fc9-97f5-ed29d33cd428` |
| `spike_a_control_ta-IN_no_cough` | `aravind_ta_suspense` | ta-IN | 14.52 | -0.0 | 2 | `20261226_ba22c7ce-5029-444f-8f3d-11ff33761ac7` |
| `spike_a_control_bn-IN_no_cough` | `bimal_bn_suspense` | bn-IN | 13.32 | -0.0 | 1 | `20261226_706f8888-11ed-4bc4-92d8-6e40d5e2777a` |
| `spike_a_coughonly_en-IN` | `varun_en_suspense` | en-IN | 1.36 | -0.65 | 0 | `20261226_ecfd3ac8-f930-4926-9b6a-46429c920d77` |
| `spike_a_coughonly_hi-IN` | `mukul_hi_suspense` | hi-IN | 1.04 | -0.35 | 0 | `20261226_3af6a93c-66bd-4e80-a315-e607db707a43` |
| `spike_a_coughonly_ta-IN` | `aravind_ta_suspense` | ta-IN | 1.84 | -0.26 | 0 | `20261226_f040af48-56b7-46a1-8ec5-0f6535288171` |
| `spike_a_coughonly_bn-IN` | `bimal_bn_suspense` | bn-IN | 1.68 | -0.53 | 0 | `20261226_11cd108e-f867-495f-89ba-c111e506bba1` |

**Provisioning probe:** `POST /text-to-speech` status `200`, latency `1423.8 ms`, request_id `20261226_b71d0f67-73b5-41bd-9669-7919f5778f2c`, warnings `[]` (`docs/spike-results.md`, `data/fixtures/drills.json` `probe.tts`). `POST /text-to-speech/stream` status `200`, stream enabled `True`.

**Fixture panic clips (representative, en-IN):** `grease-fire` `20261227_0c92f2a7-afd9-4e96-8bb4-e3a3e93a170f` (`2223.5 ms`), `choking` `20261227_7997f195-5800-49f3-8195-7e30012938a9` (`2184.0 ms`), `electrical-panel` `20261227_dde426f2-804c-4465-9fa8-12e47e446f6a` (`2125.9 ms`); all `warnings: []`. Full 30-clip set in `data/fixtures/drills.json`.

## 4. Bulbul v4 Flash — clipping matrix and fixture synthesis

Source: `BETA_FEEDBACK.md` §3 and `data/fixtures/drills.json` (`fixture_synthesis.flash`). All rows: `warnings: []`, mastered `-1.0 dBTP`.

| Speaker | Lang | Request ID | Latency ms | Raw peak dBFS | Clipped samples | Max run |
|---|---|---|---:|---:|---:|---:|
| `shubh_enhi_ads` | en-IN | `20261226_6bfa882c-f08d-48bd-b5c2-c9e9b4480944` | 931.9 | -0.0 | 2 | 2 |
| `shubh_enhi_ads` | hi-IN | `20261226_f57738e7-be96-4f3d-a6dd-bb11782a3a07` | 712.4 | -0.06 | 0 | 0 |
| `gokul_ta_narration` | ta-IN | `20261226_115f26ce-4d4d-421f-bf22-010091e975a4` | 1104.7 | -0.07 | 0 | 0 |
| `arnab_bn_conversation` | bn-IN | `20261226_734370c7-9bcc-4028-b915-1977147b61bd` | 1341.0 | -0.21 | 0 | 0 |
| `shubh_enhi_ads` | hi-IN | `20261226_cbef63ec-aac9-4248-a9a7-a3a5c0d3db1a` | 775.5 | -0.0 | 1 | 1 |
| `arnab_bn_conversation` | bn-IN | `20261226_dc025136-3c1c-4145-b58a-d1c8e185194a` | 948.8 | -0.4 | 0 | 0 |
| `shubh_enhi_ads` | en-IN | `20261226_85119e90-1b31-4e6f-a552-b86396976b81` | 1161.4 | -0.0 | 1 | 1 |
| `gokul_ta_narration` | ta-IN | `20261226_dc97a80d-c948-44a5-b567-770c354f6f58` | 1242.2 | -0.64 | 0 | 0 |
| `shubh_enhi_ads` | en-IN | `20261226_f4acc71c-b5c8-44d3-8418-b6d79c2d4ad7` | 899.6 | -0.11 | 0 | 0 |

## 5. Sarvam Dictate — panic recovery probes

Source: `BETA_FEEDBACK.md` §4, `docs/spike-results.md`, `data/fixtures/drills.json`.

| Probe | Status | Degraded | Request ID | Latency ms | Raw `transcript` → cleaned `text` |
|---|---|---|---|---|---|
| `dictate_hinglish_panic` | 200 | `null` | `20261226_f78db710-16bf-4c68-a8e7-25776322a6a2` | 873.6 | `पानी डालो। नहीं नहीं, wait। Metal lid से ढक दो और stove बंद करो।` → `पानी डालो। Wait, metal lid से ढक दो और stove बंद करो।` |
| `dictate_english_panic` | 200 | `null` | `20261226_77cb3f27-8e6e-4ebf-a754-caca18b0c38d` | 1347.7 | Raw and cleaned text identical (no backtrack in this clip) |

**Backtrack diff rule:** computed strictly between `transcript` (raw) and `text` (cleaned), never from `corrections[]` (which logs custom vocabulary overrides). Hinglish diff: `Removed: नहीं नहीं, wait। Metal -> Added: Wait, metal`.

## 6. Sarvam Prism — SOP classification probes

Source: `BETA_FEEDBACK.md` §5 and `docs/spike-results.md`.

| Probe | Status | Choice | Probabilities | Latency ms | Request ID | Warnings |
|---|---|---|---|---|---|---|
| `prism_safe_action` | 200 | `partial_missing_step` | `safe_correct 0.203`, `partial_missing_step 0.782`, `critical_violation 0.015` | 130.2 | **pending** | None reported |
| `prism_danger_action` | 200 | `critical_violation` | `safe_correct 0.015`, `partial_missing_step 0.015`, `critical_violation 0.970` | 119.9 | **pending** | None reported |

**Note:** These are the Hour 0–4 spike probes against the initial 4-step SOP. Shipped built-in drills use 2 core `critical_dos` (+ 2 `secondary_dos`); the deterministic `critical_donts` blocklist always overrides Prism for dangerous actions.

## 7. Document AI Extract — poster jobs

Source: `BETA_FEEDBACK.md` §6, `docs/spike-results.md`, `data/fixtures/posters.json`.

| Poster | Status | Elapsed s | Job ID | Parsed `bbox_norm` regions | Warnings |
|---|---|---:|---|---:|---|
| `grease_fire_poster` | `completed` | 5.4 | `01a2b1e9-3a55-7986-a337-6e75bbccbbd9` | 10 | None reported |
| `choking_poster` | `completed` | 5.4 | `01a2b1e9-3a75-769c-864d-eb225d2ab151` | 10 | None reported |
| `electrical_panel_poster` | `completed` | 5.8 | `01a2b1e9-3b7d-7b97-aef7-c3fcd1167706` | 10 | None reported |

## 8. Mayura — translation probes

Source: `BETA_FEEDBACK.md` §7, `docs/spike-results.md`, `data/fixtures/drills.json`.

| Target | Status | OK | Latency ms | Request ID |
|---|---|---|---:|---|
| `hi-IN` | 200 | true | 886.0 | **pending** |
| `ta-IN` | 200 | true | 884.7 | **pending** |
| `bn-IN` | 200 | true | 1089.5 | **pending** |
| `ur-IN` | 400 | false | 287.2 | **pending** |

`ur-IN` is explicitly rejected by the Mayura allowlist (`backend/sop_engine.py:validate_mayura_language`).

## 9. Pending request IDs — what is needed

Only request IDs that exist in the repo are used above. Four products have no committed live request ID yet:

| Product | Current state | What is needed |
|---|---|---|
| **Sarvam Prism** | Spike output and live probes returned `request_id: null`; latency is logged. | Capture `request_id` from the Prism response body/header in a live probe and persist it in `beta_telemetry` / `BETA_FEEDBACK.md`. |
| **Mayura / Sarvam Translate** | Spike output returned `request_id: null`; status and latency are logged. | Capture `request_id` from the live `/translate` response and persist it in `beta_telemetry` / `BETA_FEEDBACK.md`. |
| **Saaras** | Only a mocked unit test (`tests/test_dictate.py`, mock ID `req-saaras` is not evidence). | Run a live Dictate probe that returns `degraded !== null` (or a direct `saaras:v4` call) and log its `request_id` + latency in `BETA_FEEDBACK.md`. |
| **Sarvam 105B** | Live audit probes captured reasoner/coach request IDs in scratch only; no 105B request ID is committed in the repo. | Commit a live 105B probe (fallback coach or poster reasoner) with `request_id` + latency to `BETA_FEEDBACK.md` / fixtures. |

## 10. TTS preflight shield — break → fix → prove (Dec 28)

Source: `BETA_FEEDBACK.md` §10 and `docs/BETA_SHIELD.md`. The deterministic preflight shield (`backend/tts_shield.py`) runs before every synthesis call: strips unknown tags/SSML, flattens stacked tags, rejects tags-only prompts, truncates over-length prompts to 420 chars, and flags clipping risk. Shield latency: avg `56.16 µs`, p95 `176.5 µs` over `1400` runs.

| Trap | Raw request_id | Raw tag words spoken | Raw clipped samples | Shielded request_id | Shielded tag words spoken | Shielded mastered dBTP | Shielded warnings |
|---|---|---|---:|---|---|---:|---|
| `unknown_tag` | `20261228_0bcaf48d-6900-47a0-aac2-71fd87ff17c5` | sarcasm, scream | 0 | `20261228_82895765-1048-4271-af92-36e08b6e1484` | none | -1.0 | `[]` |
| `stacked_tags` | `20261228_93bac3ad-885d-43c8-8bc1-7c840f2b9957` | none | 0 | `20261228_189cadcf-5e71-4215-aae1-137bb4990cb3` | none | -1.0 | `[]` |
| `tags_only` | `20261228_c3bf8737-fe17-4a26-9d70-05e37ea564a2` | none | 0 | rejected by shield | — | — | `['tags_only']` |
| `ssml` | `20261228_78dd4efa-79a5-4e3c-9eba-d3192c46ec17` | speak, prosody, break | 2 | `20261228_c9c7ac6c-92b7-4962-92ef-95ed24c2b3b1` | none | -1.0 | `[]` |
| `over_length` | `20261228_9736c067-de20-4fed-8560-7dc885214b73` | dictate failed | 3 | `20261228_782019d8-20c8-4515-ad05-852d18f4dc13` | dictate failed | -1.0 | `[]` |
| `shout_clipping` | `20261228_9d2cd0f7-215e-45d3-a102-0d8c5beb184c` | none | 0 | `20261228_959ae373-ea1c-4849-89e9-59476a3fd2b6` | none | -1.0 | `[]` |

**Result:** `6/6` raw calls succeeded; `5/6` shielded calls succeeded (`1` rejected by the shield before the API); raw tag words appeared in `2` trap transcripts vs `0` shielded; shielded mastered peaks `<= -1.0 dBTP` with zero clipped samples. Honest limitation: one take per trap on `varun_en_suspense` / `en-IN`; tag-spoken detection is inferred from Dictate transcripts; the shield is a syntax/format/budget preflight, not a semantic safety check.

## 11. Reproduce

```bash
# Regenerate fixtures and BETA_FEEDBACK.md (live keys required for live calls)
.venv/Scripts/python.exe scripts/make_posters.py
.venv/Scripts/python.exe scripts/spike_beta_aapdadrill.py
.venv/Scripts/python.exe scripts/build_fixtures.py
.venv/Scripts/python.exe scripts/export_beta_feedback.py

# Verify NDA guard and tests
python scripts/nda_guard.py
.venv/Scripts/python.exe -m pytest -q
```

**NDA guard:** `python scripts/nda_guard.py` must pass with `0 leaks` before any push, post, or video upload.
