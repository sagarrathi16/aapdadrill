# System Architecture — **AapdaDrill (`आपदा ड्रिल`)** (`<= 2` Runtime Units · Track 09 NDA-Safe)

## 1. Runtime Stack Budget (`<= 2` Units Verified)
1. **Runtime Unit 1 — Python `FastAPI` + Embedded `SQLite (WAL)` + `NumPy` Clipping DSP (`uvicorn`, single process):**
   - Reads `$SARVAM_API_KEY` and `$SARVAM_TTS_MODEL` strictly server-side from `.env` (never emitted to frontend or logs).
   - Runs **Audio Quality & Peak Clipping DSP (`audio_dsp.py`)**: inspects raw `24 kHz WAV` arrays for peak `dBFS`, `>=3` consecutive full-scale `±1.0` clipped samples (`warnings: []` blind spot!), audible `[COUGH]` transient presence, and emits safe `-1.0 dBTP` normalized audio for drill playback.
   - Manages `asyncio.Semaphore(2)` against `"Sarvam's latest TTS model"` (safely under `4`-concurrency `429`), SHA-256 disk audio cache, `TOCTOU` SQLite `BEGIN IMMEDIATE` SOP verification locks, and `BETA_FEEDBACK.md` exporter.
   - Serves compiled React SPA files statically in production.
2. **Runtime Unit 2 — `React + TypeScript + Vite` Emergency Drill SPA (`plain CSS`):**
   - Renders `360px+` mobile-first & desktop drill floor: annotated `bbox_norm` poster viewer + Human SOP Verify toggles, **`Flash Mode` compare button** (implemented), 60s countdown + WebAudio player (`pause()`-locked during **`Push-to-Call`** mic capture), **Panic Self-Correction Card** (`transcript` vs `text`, implemented), and the **Beta Clipping & Telemetry Lab** drawer.

---

## 2. End-to-End Flow & Trust Boundaries

```mermaid
sequenceDiagram
    actor Trainee as Trainee (Browser SPA)
    participant API as FastAPI + Clipping DSP + Rule Engine
    participant DB as SQLite (WAL + Append Audit)
    participant Sarvam as Sarvam Cloud APIs (.env SARVAM_TTS_MODEL)

    Trainee->>API: Select Built-In Drill (0ms Keyless) OR POST /api/posters/upload
    alt Custom Safety Poster Upload
        API->>Sarvam: POST /doc-ai/v1/job/extract (sarvam-vision-v1, poll >=5s)
        Sarvam-->>API: hazards + critical_dos + critical_donts + bbox_norm + confidence
        API-->>Trainee: UNVERIFIED Rules + bbox_norm Crops (Flag missing negations!)
        Trainee->>API: POST /api/posters/{id}/verify (Confirmed Dos/Donts + PIN if coordinator)
        API->>API: Pre-bake upfront <shout>/<fear> audio (max=2 sem, <=360ch, timeout=90)
        API->>API: audio_dsp.py logs raw 0.0 dBFS clipping & masters -1.0 dBTP WAVs
        API->>DB: Save SOP ACTIVE + rule_hash (SHA-256)
    end

    Trainee->>Trainee: Optional Toggle "Flash Mode" (Hear flat Bulbul v4 Flash counterfactual!)
    Trainee->>API: Start 60s Clock (Play pre-audited [COUGH]/<shout> -> </fear> cues at 0ms lag!)

    Note over Trainee: Holds "Push-to-Call" -> Drill WebAudio immediately pause()s (Zero Echo!)
    Trainee->>API: POST /api/drills/{id}/respond (<=30s mic audio OR 1-tap SOP action + rule_hash)
    API->>Sarvam: POST /v2/dictate (NO trailing slash, emergency vocab, degraded -> Saaras v4)
    Sarvam-->>API: transcript (raw) + text (cleaned panic backtrack)
    API->>API: Deterministic Critical-Donts Blocklist (Checks rule_hash TOCTOU first!)
    API->>Sarvam: POST /v2/systemone (sarvam-prism choice: safe_correct/partial/violation)
    API->>DB: BEGIN IMMEDIATE -> Verify rule_hash & unused turn -> Commit Verdict + Audit
    API->>Sarvam: Mayura (11-lang) -> Bulbul v4 Flash (~2.4s measured Calm Debrief Audio)
    API-->>Trainee: Backtrack Diff + Safe/Hazard Outcome + Debrief + Clipping Telemetry Log
```

---

## 3. Core SQLite Schema (`Embedded WAL + Append-Only Logs`)
- **`posters`**: `id`, `session_id`, `title`, `language_code`, `source_image_url`, `status` (`UNVERIFIED` | `VERIFIED`), `hazards_json`, `critical_dos_json`, `critical_donts_json`, `bbox_regions_json`, `rule_hash` (`SHA-256`), `verified_by`, `created_at`.
- **`drill_runs`**: `id`, `session_id`, `poster_id`, `rule_hash_at_start`, `response_time_ms`, `raw_transcript`, `cleaned_text`, `backtrack_diff_json`, `action_chosen`, `deterministic_block_hit`, `prism_choice`, `prism_prob`, `verdict` (`SAFE_CORRECT` | `PARTIAL` | `CRITICAL_HAZARD` | `TIMED_OUT`), `mode_used` (`LIVE` | `OFFLINE_FALLBACK`), `created_at`.
- **`drill_audit`**: `id`, `run_id`, `actor_role`, `event_type`, `rule_hash_checked`, `prev_state`, `new_state`, `created_at` *(append-only; NEVER modified/deleted by `New Drill` session switcher)*.
- **`beta_telemetry`**: `id`, `model_slot` (`"latest_tts"` | `"bulbul_v4_flash"` — never confidential model ID), `speaker_id`, `language_code`, `prompt_text`, `tags_used`, `attempt_num`, `cough_audible_detected`, `raw_peak_dbfs`, `raw_clipped_samples`, `mastered_lufs`, `ttfa_ms`, `request_id`, `warnings_json`, `dictate_degraded`, `created_at`.

---

## 4. Exact Sarvam API Contracts, Guards & Fallbacks (`Backend Proxy`)

| Module | Endpoint & Model | Verified Guards Baked Into Code | Keyless / Error Fallback |
|---|---|---|---|
| `sarvam_extract.py` | `POST /doc-ai/v1/job/extract` (`sarvam-vision-v1`, poll `>=5s`) | Explicit JSON schema `{hazards, critical_dos, critical_donts}`; forces `UNVERIFIED` until UI highlights `bbox_norm` & user explicitly confirms prohibitions (`409` otherwise). | Pre-captured JSON + crops for Grease Fire, Choking, Electrical Panel posters. |
| `sarvam_tts.py` | `POST /text-to-speech` (`SARVAM_TTS_MODEL` from `.env`), `timeout=90` | **Probes `/text-to-speech/stream` at startup**; shared `asyncio.Semaphore(2)` prevents `429`; enforces `<=420` chars/chunk; keeps `[COUGH]` strictly in pre-audited multi-take packs (`2–3` takes logged in `beta_telemetry`); inspects `audio_dsp.py` raw `±1.0` clipping + normalizes playback `-1.0 dBTP`. | Bundled multi-take audited WAVs with unmodified `request_id`s + `warnings` headers. |
| `sarvam_dictate.py` | `POST /v2/dictate` (**exact no trailing slash**, `dictate-v1-2026-11-05`) | Enforces `<=30s` clip limit; passes curated emergency `vocabulary` w/ `sounds_like`; checks `degraded !== null` -> falls back to `POST /speech-to-text` (`saaras:v4`); computes panic reversal diff via **`transcript` vs `text`** (`difflib` word diff, NOT `corrections[]`!). | Chrome Web Speech (`Push-to-Call` w/ speaker auto-pause) + 1-tap SOP action cards. |
| `sarvam_prism.py` | `POST /v2/systemone` (`sarvam-prism`) | Zero generation params; zero images; gates strictly on `probabilities[choice] >= 0.78`; **runs AFTER deterministic `critical_donts` blocklist** (`"water"` on `"grease/oil"` / `"bare wire"` overrides immediately!). | Recorded calibrated `Prism` outputs + deterministic blocklist engine. |
| `sarvam_debrief.py` | `POST /translate` (`mayura:v1`) + `POST /text-to-speech` (`bulbul:v4-flash`) | Validates target code is in `Mayura` `11`-lang allowlist (**explicitly rejects `ur-IN`**); uses `Bulbul v4 Flash` both for the **Turn-1 Flat Counterfactual** AND calm debrief (~2.4s measured live, varies with load; the vendor `<250ms` median is not end-to-end; wrapped in try/except so post-verdict audio error never fails drill commit). | Clean local text debrief + browser `window.speechSynthesis`. |
| `scripts/nda_guard.py` | Local pre-commit & CI step | Reads `$SARVAM_TTS_MODEL` and `$SARVAM_PREVIEW_DOCS_HOST` from `.env` at runtime to verify **0 leaked occurrences** across Python/TS source, markdown, `BETA_FEEDBACK.md`, and compiled `dist/`. | Fails build immediately (`exit 1`) on any match. |
