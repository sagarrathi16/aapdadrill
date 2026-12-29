# Product Requirements Document — AapdaDrill (`आपदा ड्रिल`)

> **Plain-English summary:** Turn any office, hostel, or kitchen safety poster into a 60-second voice emergency drill with realistic shouted panic and smoke coughs, so you practice making the right call before the clock runs out.

## 1. What AapdaDrill is

AapdaDrill is a browser-based training simulation that turns a safety poster into a short, voice-led emergency drill. The trainee hears a panicked alert, says what they would do, and gets a clear verdict plus calm spoken coaching in their own language.

**Training simulation only.** Follow certified local emergency protocols and dial `112` in any real emergency.

## 2. Who it is for

- **Trainees, floor marshals, parents, and hostel residents** who want to practice the first 60 seconds of an emergency on a phone or laptop.
- **Safety coordinators and beta evaluators** who upload a workplace poster, confirm the extracted rules, and review drill history and beta feedback.

## 3. The experience

1. **Start a drill.** Pick a pre-audited scenario (kitchen grease fire, choking first aid, electrical panel short-circuit) or upload a safety poster.
2. **Hear the alert.** A short siren and a panicked alert-only clip set the scene. The alert never speaks the solution, and the 60-second clock starts. A Flash Mode button lets the trainee compare the panicked alert with a flat Bulbul v4 Flash readout.
3. **Say what you would do.** Hold **Push-to-Call** to pause the drill audio and speak your call. No mic? Tap a suggested action card or type your call.
4. **Get a verdict and coaching.** The app shows a stamped verdict (safe call, almost there, unsafe, or time's up) and plays calm spoken coaching in the chosen language. A safe call ends the drill; anything else gives a guiding hint and a retry.
5. **Upload a poster (optional).** The app extracts hazards, Do's, and Don'ts from the poster and highlights them on the image. A person must confirm the rules before the drill can start.

## 4. What is included

- **Three pre-audited drills:** kitchen grease fire, choking first aid, and electrical panel short-circuit.
- **Custom poster upload:** extract rules from a photo or PDF, review them, and run a drill based on that poster.
- **Voice contrast:** hear a panicked emergency alert from Sarvam's latest TTS model next to a calm Bulbul v4 Flash coach voice, plus a Flash Mode comparison.
- **Echo-free Push-to-Call:** drill audio pauses the moment the mic opens, so the trainee can shout their call without feedback.
- **Panic self-correction:** if the trainee backtracks mid-sentence, the app shows what they first said and what they finally meant. The card shows the raw transcript next to the cleaned text with "confirm before acting" — cleaned-text recovery was 8/20 in our benchmark, so cleanup is not guaranteed.
- **Deterministic safety:** dangerous actions such as pouring water on a grease fire are always blocked, even if an AI model would score them highly.
- **Human verify gate:** custom posters stay unverified until a person confirms the extracted Do's and Don'ts.
- **Multilingual coaching:** 11 Indian languages for coaching. Four languages use Sarvam's latest TTS model for suspense voices; the other seven use Bulbul v4 Flash fallback audio and show a clear notice in the app.
- **Poster-aware coaching:** custom posters get hints based on their own verified hazards, Do's, and Don'ts.
- **AI fallback coach:** when a noisy or paraphrased call matches none of the poster's rules, a fallback model maps it to the poster's rules and writes a short grounded hint. It never changes the verdict.
- **Reliability and evidence:** a TTS preflight shield, adversarial poster verify-gate suite, 11-language panic matrix, untagged control, and Dictate benchmark back the beta feedback.
- **Beta Feedback Lab:** a footer panel with beta evidence, regional parity, audit rows, and one-click `BETA_FEEDBACK.md` export.
- **Keyless offline demo:** the app boots with pre-audited drills and captured poster fixtures even without API keys.

## 5. Safety and trust

- **Simulation only:** every drill screen carries the training-simulation notice and reminds users to dial `112` in a real emergency.
- **No unverified drills:** a custom poster cannot start until a person confirms its rules. If the rules change, old runs are rejected.
- **Dangerous actions always blocked:** a fixed blocklist overrides any AI scoring for known dangerous actions.
- **Coordinator edits are protected:** changing verified rules requires a coordinator PIN.
- **Audit history is append-only:** starting a new drill rotates the session without deleting or changing earlier audit or telemetry rows.
- **Best-effort rate limits:** uploads are limited to 3 per 10 minutes; verify, respond, and dictate are limited to 10 per minute per instance. These are abuse protections, not a global quota.
- **Beta NDA:** the confidential preview TTS model name and preview docs host live only in untracked `.env` or host secrets. Public copy says **"Sarvam's latest TTS model"** everywhere. `scripts/nda_guard.py` fails the build on any leak.
- **No placement claims:** every metric comes from logged request IDs and measured telemetry.

## 6. How we know it works

- A custom poster cannot start a drill until a person confirms its rules.
- A stale or tampered rule set is rejected.
- A coordinator rule edit without the PIN is rejected.
- A dangerous action like "pour water" is never marked safe, even if a mocked AI score says otherwise.
- A duplicate request is rejected.
- Starting a new drill preserves earlier audit rows.
- A TTS failure during debrief still leaves the verdict saved.
- The NDA guard reports zero leaks across source, docs, fixtures, compiled frontend, and git history.

## 7. Technical details (for engineers)

<details>
<summary><strong>API, models, and implementation notes</strong></summary>

### Execution modes

- **Live mode:** calls Sarvam APIs for TTS, Dictate, Prism, Document AI Extract, Mayura, and the 105B fallback coach.
- **Offline fallback mode:** `AAPDA_OFFLINE_FALLBACK=true` serves pre-audited drills, captured Extract fixtures, compare-voices playback, and browser speech / 1-tap actions with no API key.

### Functional requirements

| ID | Requirement | Live mode | Offline fallback |
|---|---|---|---|
| **FR-01** | **Instant keyless drills + Flash Mode:** three pre-audited packs (kitchen grease fire `en-IN`/`hi-IN`, choking first aid `hi-IN`/`bn-IN`, electrical panel short-circuit `ta-IN`/`en-IN`) play at `0ms` during the 60-second countdown, with a one-click Flash Mode comparison on Turn 1. | Bundled verified WAVs with unmodified `request_id`s + live re-synthesis | Same pre-audited WAVs + Flash pairs |
| **FR-02** | **Poster extraction + human verify gate:** custom photo/PDF runs `POST /doc-ai/v1/job/extract` (`sarvam-vision-v1`, poll `>=5s`) with structured `{hazards[], critical_dos[], critical_donts[]}` schema returning `bbox_norm` + `confidence`. Rules start `UNVERIFIED`; the UI draws `bbox_norm` boxes and flags low-confidence or missing-negation warnings. A person must confirm the rules (SHA-256 `rule_hash`) before Start Drill unlocks; unverified or stale runs return `409`. | `sarvam-vision-v1` | Captured real Extract JSON + crops for 3 posters |
| **FR-03** | **Upfront custom drill synthesis + TTS preflight shield:** custom verified posters batch `<shout>` (`16/16`) + `<fear>` + `...` prompts (`<=360` chars/clip, `asyncio.Semaphore(2)`, `timeout=90`, `/stream` probed with REST fallback) before the 60-second clock starts. Multi-take `[COUGH]` stays confined to pre-audited built-in drills. The preflight shield strips unknown tags/SSML, flattens stacked tags, rejects tags-only prompts, truncates over-length prompts to 420 chars, and flags clipping risk. Raw WAVs are inspected for `0.0 dBFS` clipping and mastered to `-1.0 dBTP` for playback. | `SARVAM_TTS_MODEL`, `max=2` semaphore | Pre-audited fixtures |
| **FR-04** | **Echo-free Push-to-Call + panic self-correction:** pressing Push-to-Call immediately `pause()`s drill audio/alarms, records `<=30s`, calls `POST /v2/dictate` (exact path, no trailing slash, emergency `vocabulary` + `sounds_like`, `degraded != null` → Saaras v4), and computes the panic reversal diff between `Dictate.transcript` (raw) and `Dictate.text` (cleaned), not `corrections[]`. The Panic Self-Correction Card shows the raw transcript next to the cleaned text with "confirm before acting"; cleaned-text recovery was `8/20` (`40.0%`) in the benchmark, raw `0/20`, Saaras v4 `0/20`. Odia `od-IN` maps to `or-IN`. Falls back to browser Web Speech or 1-tap action cards. | `POST /v2/dictate` → Saaras v4 backup | Web Speech + sample clips + 1-tap cards |
| **FR-05** | **Deterministic blocklist + Prism SOP scorer:** every response first runs against deterministic `critical_donts` matchers; non-forbidden actions then run `POST /v2/systemone` (`sarvam-prism`: `choice` = `safe_correct` / `partial_missing_step` / `critical_violation`, threshold `probabilities[choice] >= 0.78`, `0` gen params). Measured live Prism latency is ~0.2–0.7s typical (varies with load); the 44ms vendor median is not end-to-end. Runs inside SQLite `BEGIN IMMEDIATE` verifying the matching `rule_hash` (`409` on mismatch or duplicate submit). | `sarvam-prism` + deterministic Python rules | Recorded Prism scores + deterministic check |
| **FR-06** | **Multilingual debrief + Beta Feedback Lab:** Mayura translates post-drill feedback across the 11-language allowlist (no `ur-IN`); Bulbul v4 Flash reads the calm debrief (~2.4s live measured, varies with load; the vendor `<250ms` median is not end-to-end; full respond ~8s). Exports `BETA_FEEDBACK.md` with `[COUGH]` multi-take yield, raw `<shout>` clipping matrix, Dictate `transcript->text` backtrack accuracy, and missing `gu/mr/te/kn/pa/ml/od` suspense parity. Evidence also includes the 11-language panic matrix, untagged control, Dictate benchmark, visual contrast artifact, adversarial poster suite, and TTS preflight shield. | Mayura + Bulbul v4 Flash | Browser `SpeechSynthesis` + bundled metrics |
| **FR-07** | **Coordinator lock + audit preservation + rate limits:** locked rule approvals/custom overrides require a Coordinator PIN token (`403` otherwise); `POST /api/sessions/new` rotates `session_id` without altering `drill_audit` or `beta_telemetry` rows. Best-effort in-memory token buckets: upload `3/10 min`, verify/respond/dictate `10/min` (`429` + `Retry-After`). On Vercel, custom poster audio and a 320px poster thumbnail travel as data URLs in the signed token so a fresh instance can still serve them. | SQLite WAL | SQLite WAL |

### Non-functional requirements

- **Zero-key first run:** opening `/` with empty API keys boots the kitchen grease fire drill immediately with pre-audited clips, Flash Mode contrast, Web Speech / 1-tap actions, and captured Extract poster boxes.
- **Stack budget:** `1` Python `FastAPI + SQLite WAL + NumPy DSP` backend (`uvicorn`) + `1` `React + TypeScript + Vite` SPA served statically by FastAPI in production.

### Acceptance criteria

- Unverified poster upload cannot start a drill (`409`).
- Tampered or stale `rule_hash` on a drill response is rejected (`409`).
- Coordinator rule update without the PIN is rejected (`403`).
- A deterministic `"pour water"` action never scores `SAFE`, even if a mocked Prism response suggests high confidence.
- Concurrent double-submit returns `409`.
- `New Drill` preserves prior `drill_audit` logs.
- TTS failure during debrief leaves the drill verdict saved.
- Exact `/v2/dictate` path (no trailing slash), `transcript` vs `text` diff parser, `degraded` fallback to Saaras v4, Mayura `ur-IN` rejection guard, raw PCM clipping detector (`>=3` consecutive `±1.0`), and `scripts/nda_guard.py` returns `0` leaks.

### Evidence and benchmarks

- [BETA_FEEDBACK.md](../../BETA_FEEDBACK.md) — reproducible beta telemetry
- [docs/PANIC_MATRIX.md](../PANIC_MATRIX.md) — 11 languages × 2 models, 88 TTS + 88 Dictate clips
- [docs/UNTAGGED_CONTROL.md](../UNTAGGED_CONTROL.md) — 24-clip tagged-vs-untagged control
- [docs/DICTATE_BENCHMARK.md](../DICTATE_BENCHMARK.md) — 20 rushed utterances, 40% cleaned-text recovery
- [docs/VISUAL_CONTRAST.md](../VISUAL_CONTRAST.md) — same-line waveform/pitch/pace contrast
- [docs/ADVERSARIAL_POSTERS.md](../ADVERSARIAL_POSTERS.md) — 10 adversarial posters, 140/140 gate invariants
- [docs/BETA_SHIELD.md](../BETA_SHIELD.md) — TTS preflight shield
- [docs/spike-results.md](../spike-results.md) — Hour 0–4 live spike report

</details>
