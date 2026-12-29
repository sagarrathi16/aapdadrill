# AapdaDrill (`आपदा ड्रिल`)

[![CI](https://github.com/sagarrathi16/aapdadrill/actions/workflows/ci.yml/badge.svg)](https://github.com/sagarrathi16/aapdadrill/actions/workflows/ci.yml)
[![Sarvam Year-End Hackathon 2026](https://img.shields.io/badge/Sarvam%20Year--End%20Hackathon%202026-Track%2009%20Beta%20Testers-ff8a1f)](#track-09-beta-testers)
[![Beta feedback](https://img.shields.io/badge/BETA_FEEDBACK.md-live%20telemetry-3ecf8e)](BETA_FEEDBACK.md)

**Turn any office, hostel, or kitchen safety poster into a 60-second voice emergency drill with realistic shouted panic and smoke coughs — so you practice making the right call before the clock runs out.**

- **Live demo:** [https://aapdadrill.vercel.app](https://aapdadrill.vercel.app) — the keyless offline demo boots with pre-audited drills; add `SARVAM_API_KEY`, `SARVAM_TTS_MODEL`, and `SARVAM_PREVIEW_DOCS_HOST` in Vercel project settings to switch to live Sarvam APIs.
- **Demo video:** _Day-2 recording placeholder (≤ 2:30, 1080p, zero confidential preview identifiers)._
- **Beta feedback for Team Sarvam:** [BETA_FEEDBACK.md](BETA_FEEDBACK.md)
- **Training simulation only** — follow certified local emergency protocols & dial `112` in any real emergency.

![AapdaDrill landing page](docs/assets/hero.png)

## What it does

AapdaDrill is a 60-second voice emergency drill that runs in the browser. Pick a pre-audited scenario (kitchen grease fire, choking first aid, electrical panel short-circuit) or upload a safety poster. You hear an emergency alert siren and a panicked alert-only cue (no solution spoken), hold **Push-to-Call** to say what you would do, and get a stamped verdict with a calm spoken coach in your language — a safe call ends the session, anything else gives a guiding hint and a retry.

The product is built around one contrast: **Sarvam's latest TTS model** shouts, panics, and coughs through smoke, while **Bulbul v4 Flash** reads the calm coach feedback and the compare-voices baseline. Hearing the difference is the 15-second hook; making the right call under a running clock is the practice.

## The 15-second demo flow

1. **Hear the alert.** The drill opens with a 2-second emergency siren, then a pre-audited alert-only panic clip that never speaks the solution. The 60-second clock starts with the alert.
2. **Hold Push-to-Call.** All drill audio pauses the instant you press, so the mic stays echo-free. Speak your action; release to send. No mic? Tap a SOP action card or type your call.
3. **Get the spoken verdict.** Safe call, almost there, unsafe, or time's up — a stamped verdict, a calm coach voice that confirms a safe call or gives a guiding hint, and a hint card. A safe call ends the session; unsafe, almost, or timeout offers **Try again**.
4. **Upload any poster.** Sarvam Document AI Extract returns highlight boxes and negation warnings. The poster stays **UNVERIFIED** until a human confirms the rules; only then does Start Drill unlock.

| Active drill | Verdict + spoken coaching |
|---|---|
| ![Active drill](docs/assets/drill.png) | ![Verdict card](docs/assets/verdict.png) |

| Poster verify gate | Beta Feedback Lab |
|---|---|
| ![Poster verify](docs/assets/verify.png) | ![Beta Feedback Lab](docs/assets/beta-lab.png) |

<p align="center">
  <img src="docs/assets/mobile.png" alt="AapdaDrill on a 360px mobile viewport" width="300" />
</p>

## What's inside

- **Voice contrast:** hear a panicked emergency alert from Sarvam's latest TTS model next to a calm Bulbul v4 Flash coach voice, plus a Flash Mode comparison.
- **Echo-free Push-to-Call:** drill audio pauses the moment the mic opens, so you can shout your call without feedback. A live level meter shows the mic is hearing you; 1-tap SOP actions and a text input are always available.
- **Panic self-correction:** if you backtrack mid-sentence, the app shows what you first said and what you finally meant.
- **Deterministic safety:** a fixed blocklist of dangerous actions (such as pouring water on a grease fire) always overrides the AI.
- **Human SOP verify gate:** custom posters stay unverified until a person confirms the extracted Do's and Don'ts; only then can the drill start.
- **Multilingual drills + spoken coaching:** 11 Indian languages for coaching. Four languages use Sarvam's latest TTS model for suspense voices; the other seven use Bulbul v4 Flash fallback audio and show a clear notice in the app.
- **Poster-aware coaching:** built-in drills use pre-audited hints; custom posters get hints based on their own verified hazards, Do's, and Don'ts.
- **AI fallback coach (secondary):** when a noisy or paraphrased call matches none of the poster's rules, a fallback model maps it to the poster's rules and writes a short grounded hint. It never changes the verdict.
- **Beta Feedback Lab:** a footer panel with beta evidence, regional parity, audit rows, and one-click `BETA_FEEDBACK.md` export.
- **Keyless offline boot:** the app boots with pre-audited drills, captured poster fixtures, and browser speech / 1-tap actions even without API keys.

<details>
<summary><strong>Technical details (for developers and beta reviewers)</strong></summary>

- **Voice contrast:** alert-only panic clips from Sarvam's latest TTS model vs calm Bulbul v4 Flash coach/compare-voice baselines, with raw `0.0 dBFS` clipping counted and every playback clip mastered to `-1.0 dBTP`.
- **Echo-free Push-to-Call:** `pause()` runs synchronously before `getUserMedia` / browser speech opens.
- **Panic self-correction:** `POST /v2/dictate` (exact path, no trailing slash) with a ≤ 30 s / 10 MB clip cap, `degraded !== null` → Saaras v4 fallback, and a word-level diff computed strictly between `transcript` (raw) and `text` (cleaned) — not `corrections[]`.
- **Deterministic safety:** Sarvam Prism classifies the cleaned action against the verified SOP, then a Python `critical_donts` blocklist (`water_on_grease_fire`, `water_on_electrical`, `touch_live_wire`, `give_water_choking`, `carry_burning_pan`) always overrides the LLM.
- **Human SOP verify gate:** `POST /api/posters/{id}/verify` requires explicit confirmation and a non-empty Do/Don't list, hashes the final rules with SHA-256, and locks the run to that `rule_hash`. Unverified, stale, or duplicate requests return `409`; coordinator edits require a PIN (`403` otherwise).
- **Multilingual drills + spoken coaching:** Mayura translates the coach feedback across the 11-language allowlist (`ur-IN` explicitly rejected). The 4 `suspense` languages (`hi/en/ta/bn`) use Sarvam's latest TTS model; the other 7 (`te/gu/kn/ml/mr/pa/od`) ship pre-audited Bulbul v4 Flash fallback audio (alert-only panic + calm compare voice) and a visible fallback notice in the drill UI.
- **Poster-aware coaching:** built-in drills use pre-audited hints; custom posters derive the unsafe/almost/timeout coach text from the poster's own verified hazards, Do's, and Don'ts, so unknown posters work without hardcoded drill copy.
- **AI fallback coach (secondary):** when a noisy or paraphrased call matches none of the poster's critical Do's, Sarvam 105B Conversations (`sarvam-105b-conversations`) maps the call to the poster's rules and writes a short grounded hint. It never changes the verdict; the deterministic blocklist and Prism stay primary, and the fallback is logged with its `request_id`.
- **Beta Feedback Lab:** footer modal with `[COUGH]` multi-take yield, raw clipping matrix, Dictate recovery cards, Prism/Extract/Mayura probes, regional parity table, append-only audit rows, and one-click `BETA_FEEDBACK.md` export.
- **Keyless offline boot:** `AAPDA_OFFLINE_FALLBACK=true` serves pre-audited drills, captured Extract crops, compare-voices playback, and browser speech / 1-tap actions with no API key.

</details>

## Safety & NDA boundaries

- **Zero-tolerance Beta NDA:** the confidential preview TTS model string and preview docs host live only in untracked `.env` / host secrets. Public copy says **"Sarvam's latest TTS model"** everywhere. `scripts/nda_guard.py` scans source, docs, fixtures, compiled `frontend/dist/`, and git history, and fails CI on any leak.
- **Simulation only:** every screen carries *"Training simulation only — follow certified local emergency protocols & dial 112 in any real emergency."*
- **No unverified drills:** custom posters cannot start until a human confirms the extracted rules; rule edits rotate the `rule_hash` and stale runs are rejected.
- **Append-only evidence:** `drill_audit` and `beta_telemetry` rows are never mutated or deleted by `New Drill`; session rotation only creates a new `session_id`.
- **No placement claims:** every metric in this repo and in `BETA_FEEDBACK.md` comes from logged `request_id`s and measured telemetry.

<details>
<summary><strong>Architecture and API surface (for developers)</strong></summary>

### Architecture (≤ 2 runtime units)

```mermaid
flowchart LR
  subgraph Browser["Browser (React + TypeScript + Vite SPA)"]
    UI[Drill floor / Poster verify / Beta Lab]
    Mic[Push-to-Call + Web Audio meter]
    Speech[Browser speech fallback]
  end

  subgraph Server["FastAPI + SQLite WAL + NumPy DSP (1 process)"]
    API[REST API + static SPA]
    SOP[Deterministic SOP engine + blocklist]
    DSP[NumPy clipping / true-peak mastering]
    DB[(SQLite: runs, posters, audit, telemetry)]
  end

  subgraph Sarvam["Sarvam APIs (live mode only)"]
    TTS[Latest TTS model + Bulbul v4 Flash]
    DICT[Dictate /v2/dictate]
    PRISM[Prism /v2/systemone]
    EXTRACT[Document AI Extract]
    MAYURA[Mayura translate]
    COACH[105B Conversations fallback coach]
  end

  UI --> API
  Mic --> API
  Speech --> API
  API --> SOP --> DB
  API --> DSP
  API --> TTS
  API --> DICT
  API --> PRISM
  API --> EXTRACT
  API --> MAYURA
  API -. fallback only .-> COACH
```

- **Runtime unit 1:** one Python `FastAPI` server (`uvicorn`) with SQLite WAL, NumPy DSP, and the deterministic SOP engine.
- **Runtime unit 2:** one `React + TypeScript + Vite` SPA served statically by FastAPI in production.
- No queue, no worker, no extra database, no third runtime.

### API surface

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Health + public mode/model labels |
| `GET` | `/api/config` | Public config, 11 language labels, suspense voices, parity gaps |
| `GET` | `/api/drills` · `/api/drills/{id}` | Pre-audited drills + audio clip metadata |
| `POST` | `/api/sessions/new` | Rotate `session_id` without touching audit/telemetry |
| `POST` | `/api/drills/{id}/start` | Create a run locked to the drill `rule_hash` |
| `POST` | `/api/drills/{run_id}/respond` | JSON or multipart call → verdict + diff + spoken feedback (deterministic, 105B fallback when unmatched) |
| `POST` | `/api/drills/{run_id}/timeout` | Mark a 60-second timeout + spoken hint |
| `POST` | `/api/posters/upload` | Upload poster → live Extract or offline fixture |
| `GET` | `/api/posters/{id}` · `/api/posters/{id}/image` | Poster state + image |
| `POST` | `/api/posters/{id}/verify` | Human confirmation → SHA-256 `rule_hash` |
| `POST` | `/api/posters/{id}/rules` | Coordinator PIN edit → new `rule_hash` |
| `POST` | `/api/posters/{id}/start` | Start only if `VERIFIED` and hash is current |
| `GET` | `/api/telemetry` · `/api/beta-feedback.md` | Beta Lab payload + markdown export |
| `GET` | `/api/audit` · `/api/runs` | Append-only audit + run history |
| `GET` | `/api/audio/{path}` | Serves mastered fixture/cache WAVs |

</details>

<details>
<summary><strong>Run locally, deploy, and regenerate fixtures</strong></summary>

### Quickstart

#### 1. Backend

```bash
python -m venv .venv
# Windows:
.venv\Scripts\python.exe -m pip install -r requirements.txt
# macOS / Linux:
# .venv/bin/python -m pip install -r requirements.txt
```

Optional live mode: copy `.env.example` to `.env` and fill `SARVAM_API_KEY`, `SARVAM_TTS_MODEL`, and `SARVAM_PREVIEW_DOCS_HOST` locally. Never commit `.env`. Without credentials, set `AAPDA_OFFLINE_FALLBACK=true` and the app boots with pre-audited drills and captured poster fixtures.

#### 2. Frontend

```bash
cd frontend
npm ci
npm run build
cd ..
```

#### 3. Run

```bash
# Windows:
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
# macOS / Linux:
# .venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. For SPA hot reload during development, run `npm run dev` in `frontend/` (Vite proxies `/api` to `127.0.0.1:8000`).

### Printable test posters

Upload either of these on the landing page to test the full Extract → human verify gate → custom drill flow:

- [Kitchen grease fire poster](docs/assets/test-poster-kitchen-fire.png)
- [Electrical panel short-circuit poster](docs/assets/test-poster-electrical-safety.png)

### Deploy on Vercel

The repo is configured for Vercel's FastAPI runtime (`pyproject.toml` + `vercel.json`):

- `[tool.vercel] entrypoint = "backend.main:app"` runs the FastAPI app as one function.
- `[tool.vercel.scripts] build = "cd frontend && npm ci && npm run build"` builds the Vite SPA; `app.frontend("/", directory="frontend/dist")` serves it from the CDN.
- On Vercel, SQLite, uploads, and custom audio cache live in `/tmp/aapdadrill` (ephemeral per function instance); local runs use `data/`.
- Add `SARVAM_API_KEY`, `SARVAM_TTS_MODEL`, and `SARVAM_PREVIEW_DOCS_HOST` in **Vercel → Project → Settings → Environment Variables** (Production + Preview) and redeploy to switch from `OFFLINE_FALLBACK` to `LIVE`. Optionally set `COORDINATOR_PIN`.

### Regenerate fixtures / beta feedback

```bash
.venv/Scripts/python.exe scripts/make_posters.py
.venv/Scripts/python.exe scripts/spike_beta_aapdadrill.py   # live API calls; writes tmp/spike/results.json
.venv/Scripts/python.exe scripts/generate_alert_packs.py  # live API calls; alert-only panic clips + siren
.venv/Scripts/python.exe scripts/build_fixtures.py
.venv/Scripts/python.exe scripts/export_beta_feedback.py    # writes BETA_FEEDBACK.md
.venv/Scripts/python.exe scripts/nda_guard.py
.venv/Scripts/python.exe -m pytest -q
```

</details>

<details>
<summary><strong>Verification details (tests, live checks, CI)</strong></summary>

- **Backend:** `105 passed` in `pytest -q` covering audio DSP, SOP blocklist, Dictate diff/fallback, Prism override/threshold, NDA guard, API safety (`409` unverified/stale/duplicate, `403` PIN, `413` > 30 s), offline flow, Extract, TTS, feedback, spoken coach/hints/session-end, poster-aware custom coaching, 105B fallback coach triggers/validation, alert-only prompts, 11-language fallback packs, and Vercel frontend serving.
- **Frontend:** `npm run build` succeeds (TypeScript strict + Vite production bundle); headless Chrome smoke tests passed `34/34` local flow checks and `37/37` theme/layout checks at 360/768/1440 across landing, alert-first drill, safe/partial/unsafe verdicts, spoken coach, Beta Lab, poster upload → verify gate → poster drill, and mobile overflow checks.
- **Live deployment:** [https://aapdadrill.vercel.app](https://aapdadrill.vercel.app) tested end-to-end (drill start → respond → duplicate `409`, poster upload → verify → start → respond, audio, telemetry) in `LIVE` mode with Sarvam APIs; the keyless `OFFLINE_FALLBACK` path is covered by `pytest`. The 11-language fallback flow (Gujarati fallback notice, Gujarati panic clip, safe verdict + Mayura debrief, 360 px mobile) passed `15/15` headless Chrome checks on the live URL.
- **NDA guard:** `scripts/nda_guard.py` passes with 0 leaks across source, docs, fixtures, compiled `frontend/dist/`, and git history.
- **CI:** [`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs `pytest` + `nda_guard.py` on the backend and builds the SPA + re-runs the guard on `frontend/dist/`.

</details>

<details>
<summary><strong>Beta telemetry evidence (request IDs, clipping, Extract, Dictate, Mayura)</strong></summary>

From the Hour 0–4 live spike (`LOCK_AAPDADRILL`, all gates true) and the shipped fixtures — full tables, request IDs, and caveats in [BETA_FEEDBACK.md](BETA_FEEDBACK.md):

| Signal | Observed |
|---|---|
| `[COUGH]` tag presence across 12 multi-take probes (`hi/en/ta/bn`) | `12/12` (100%) |
| Duration delta vs no-`[COUGH]` controls | `8/12` (66.7%) |
| Breathy-segment evidence vs controls | `5/12` |
| Isolated `[COUGH]` clip durations | `1.36 s`, `1.04 s`, `1.84 s`, `1.68 s` |
| Raw `<shout>` takes hitting `0.0 dBFS` | `9/12` (max 3 clipped samples; `warnings: []`) |
| Mastered playback peaks | all `-1.0 dBTP` |
| Document AI Extract posters | `3/3` completed in `5.4–5.8 s`, 10 `bbox_norm` regions each |
| Dictate Hinglish panic recovery | raw `पानी डालो। नहीं नहीं, wait। Metal lid…` → cleaned `पानी डालो। Wait, metal lid…` |
| Mayura targets | `hi-IN`, `ta-IN`, `bn-IN` → `200`; `ur-IN` → `400` (explicitly rejected) |

**Honest caveat:** tag presence alone is not proof the cough is audible. In full prompts the cough often renders as a softer breathy burst; isolated `[COUGH]` clips are clearly audible. We publish both numbers.

### Regional suspense parity

Beta `suspense` voices cover **4** languages (`hi-IN`, `en-IN`, `ta-IN`, `bn-IN`). The other **7** Mayura languages — `gu-IN`, `mr-IN`, `te-IN`, `kn-IN`, `pa-IN`, `ml-IN`, `od-IN` — have no `suspense` voice. They ship pre-audited **Bulbul v4 Flash** fallback audio (alert-only panic + calm compare voice) plus Mayura-translated coach feedback, and the drill screen shows a clear fallback notice instead of pretending suspense parity. Drill coverage is 11 languages for grease-fire, 10 for choking, and 9 for electrical-panel. This gap is disclosed in the app, the Beta Lab, and `BETA_FEEDBACK.md`.

</details>

<details>
<summary><strong>Project structure</strong></summary>

```text
backend/            FastAPI app, config, SQLite WAL, NumPy DSP, SOP engine, Sarvam clients
frontend/           React 19 + TypeScript + Vite SPA (served from frontend/dist)
scripts/            NDA guard, poster generator, live spike, fixture builder, feedback exporter
data/fixtures/      Mastered WAVs, drill metadata, poster images + Extract bbox fixtures
tests/              pytest suite (105 tests)
docs/               Architecture notes, spike results, screenshots, and supporting docs
BETA_FEEDBACK.md    Reproducible beta telemetry for Team Sarvam
```

</details>

## Track 09: Beta Testers

Built for **Sarvam Year-End Hackathon 2026 — Track 09: Beta Testers**. AapdaDrill pairs a working 60-second emergency drill with honest, reproducible beta feedback for Sarvam's latest TTS model, Dictate, Prism, Document AI Extract, Mayura, and Bulbul v4 Flash.

- [Architecture notes](docs/engineering/architecture.md)
- [Hour 0–4 spike results](docs/spike-results.md)
