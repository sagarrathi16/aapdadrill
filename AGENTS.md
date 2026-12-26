# Project Instructions — **AapdaDrill (`आपदा ड्रिल`)**

> **Track:** Sarvam Year-End Hackathon 2026 — **Track 09: Beta Testers** (`Dec 25 – Dec 30, 2026`, Hard Close `2026-12-30T00:00:00+05:30`)  
> **Owner:** `Sagar Rathi` (`saga•••808@gmail.com` · leaderboard slug `OFXDpemtKntx`)  
> **Architecture & Full Blueprint:** [docs/implementation-plan.md](docs/implementation-plan.md) · [docs/product/PRD.md](docs/product/PRD.md) · [docs/engineering/architecture.md](docs/engineering/architecture.md)

---

## 1. CRITICAL BETA NDA RULE (`ZERO TOLERANCE`)
From Team Sarvam's official Beta Testers access notice:
- **NEVER write, commit, log, return in API responses, display in UI/README/feedback reports, or speak/show on demo video** the confidential early-preview TTS model string or preview documentation host/URL.
- **Runtime Storage Only:** `$SARVAM_API_KEY`, `$SARVAM_TTS_MODEL`, and optional `$SARVAM_PREVIEW_DOCS_HOST` live **exclusively** in local untracked `.env` and host secret storage.
- **Public Attribution Strictly:** Call it **"Sarvam's latest TTS model"** everywhere publicly (`README.md`, `BETA_FEEDBACK.md`, X/LinkedIn posts, Tally form, YouTube video).
- **Mandatory Automated Guard:** Run `python scripts/nda_guard.py` in CI, pre-commit, and before every push or video capture. Fail build (`exit 1`) on any match across code, docs, tests, fixtures, or compiled frontend `dist/`.

---

## 2. Hard Hackathon Anti-Loss & Engineering Rules
1. **No Optimistic Placement Claims:** Never claim `"Top 15"`, `"#1"`, or `"Guaranteed Winner"` in README, docs, or posts. Only report metrics verified directly from running code and logged `request_id`s.
2. **15-Second Adult-Credibility & Zero-Jargon Gameplay:**
   - Plain-English pitch: *"Turn any office, hostel, or kitchen safety poster into a 60-second voice emergency drill with realistic shouted panic and smoke coughs so you practice making the right call before the clock runs out."*
   - Keep active drill screens free of internal metric/API jargon (`RMS`, `dBFS`, `TOCTOU`, `bbox_norm`); place reproducible clipping/cough telemetry neatly in the **Beta Feedback Lab** + `BETA_FEEDBACK.md`.
3. **Life-Safety Simulation Boundary & Mandatory SOP Verify Gate (`Red Team A1`):**
   - Display *"Training simulation only — follow certified local emergency protocols & dial `112` in any real emergency."*
   - Custom uploaded posters start **`UNVERIFIED`** (`POST /doc-ai/v1/job/extract` `sarvam-vision-v1`, poll `>=5s`), display `bbox_norm` highlight boxes flagging negations (*"Do NOT pour water"*), and MUST pass explicit user/coordinator confirmation (`rule_hash` SHA-256 `TOCTOU` lock; `409` if unverified or stale) before `Start Drill` unlocks.
   - Maintain a deterministic Python **`critical_donts` blocklist** (`"pour water"` on grease/electrical) that ALWAYS overrides any LLM / `Sarvam Prism` output.
   - Coordinator SOP edits require PIN auth (`403` otherwise); `New Drill` rotates `session_id` without mutating or bypassing append-only `drill_audit` or `beta_telemetry` rows.
4. **Verified Sarvam Beta API Constraints (`Do Not Violate`):**
   - **`[COUGH]` Multi-Take Rule (`Red Team A2`):** Confine `[COUGH]` strictly to **pre-audited multi-take built-in drills (`0ms` countdown lag)**; custom poster drills pre-generate upfront (`asyncio.Semaphore(2)`, `timeout=90`, before clock start) using `<shout>` (`16/16`) + `<fear>` + `...` (`<=360` chars/chunk; `<=420` hard ceiling).
   - **`<shout>` Clipping & Echo-Free Mic (`Red Team A3`):** Record raw `0.0 dBFS` clipped-sample counts in `beta_telemetry` / `BETA_FEEDBACK.md` while mastering playback to `-1.0 dBTP`. **`Push-to-Call` MUST `pause()` all drill/alarm audio before mic capture**, with instant 1-tap SOP action buttons as fallback.
   - **`Sarvam Dictate` (`Red Team A4`):** Call `POST /v2/dictate` exact (NO trailing slash -> prevents `307`), enforce `<=30s` clip cap, check `degraded !== null -> Saaras v4` backup, and compute panicked self-correction diffs strictly between **`transcript` (raw) and `text` (cleaned)** (note: `corrections[]` logs custom vocabulary rules, NOT spoken backtracks!).
   - **`Mayura` & Regional Parity:** Validate `Mayura` `11`-language allowlist (explicitly reject `ur-IN`). Disclose honestly that Beta `suspense` voices span `hi/en/ta/bn` and document missing `gu/mr/te/kn/pa/ml/od` parity with `Bulbul v4 Flash` counterfactual/debrief (`<250ms` wrapped in non-fatal try/except after DB verdict commit).
5. **Stack Budget & Keyless Live Boot:**
   - Strictly **`<= 2` runtime units**: `1` Python `FastAPI + SQLite WAL + NumPy DSP` server (`uvicorn`) + `1` `React + TypeScript + Vite` SPA served statically by FastAPI in production.
   - Zero API-key/mic blockers on landing: `AAPDA_OFFLINE_FALLBACK=true` boots pre-audited NDMA/Red-Cross drills + `Flash Mode` comparison + captured `Document AI Extract` crops + Web Speech / 1-tap actions cleanly.
6. **Git, Hour-4 Pivot & Submission Discipline (`Dec 26–29`):**
   - Run Phase 0 parallel spike (`Spike A: AapdaDrill` vs `Spike B: Sukhan`) FIRST. **Pivot cleanly to `#2 Sukhan` at Hour 4** if `[COUGH]` achieves `<50%` multi-take yield or raw `<shout>` severely distorts across verified `suspense` voices.
   - Ship atomic feature/fix/test commits daily (`Dec 26–29`), capture real reproducible `request_id`s in `BETA_FEEDBACK.md`, verify clean `<=2:30` `1080p` demo video against the retake gate, and submit `shipped` update before `Dec 29 20:00 IST`.
7. **Agent Tooling Discipline (Long-Running Commands & Verification Loop):**
   - **Never call `wait` on a foreground `bash` command that auto-yielded after 60s.** The operation can finish while the wait stays parked on a stale handle (and its timeout may not fire), leaving the thread stuck in `waiting`. Run long jobs with `execution: "background"` or split them into commands that finish under 60s; if a foreground command yields, inspect it with `operation.get` instead of calling `wait`.
   - **Before any check expected to take >30s, send a one-line `message_user` status** (what is running and the expected time) so silence is never mistaken for a hang.
   - **On failure, reproduce the single failing request/step first** (focused curl, Playwright snippet, or unit test) before rerunning the full end-to-end suite. The cross-instance Vercel 404 took a 5s focused repro to find after a 75s full-suite rerun had only shown a timeout.
   - **Time-box checks:** if a command runs >2 minutes without output, stop it, report partial status, and split it. Never let a verification loop run unattended.
   - **Use `python scripts/verify.py fast`** (nda_guard + pytest + frontend build, <60s) before every push, and **`python scripts/verify.py live`** (HTTP smoke, <30s) after every deploy. Run the full Playwright UI check only when the UI changed, in the background.
