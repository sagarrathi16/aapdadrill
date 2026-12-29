# AapdaDrill (`आपदा ड्रिल`)

[![CI](https://github.com/sagarrathi16/aapdadrill/actions/workflows/ci.yml/badge.svg)](https://github.com/sagarrathi16/aapdadrill/actions/workflows/ci.yml)
[![Sarvam Year-End Hackathon 2026](https://img.shields.io/badge/Sarvam%20Year--End%20Hackathon%202026-Track%2009%20Beta%20Testers-ff8a1f)](#track-09-beta-testers)
[![Beta feedback](https://img.shields.io/badge/BETA_FEEDBACK.md-live%20telemetry-3ecf8e)](BETA_FEEDBACK.md)
[![Tests](https://img.shields.io/badge/tests-224%20pytest%20%2B%207%20frontend-3ecf8e)](tests/)

**Turn any office, hostel, or kitchen safety poster into a 60-second voice emergency drill with realistic shouted panic and smoke coughs — so you practice making the right call before the clock runs out.**

**Watch the 2-minute demo:** [docs/assets/demo.mp4](docs/assets/demo.mp4) · **Live demo:** [https://aapdadrill.vercel.app](https://aapdadrill.vercel.app) · **Repo:** [github.com/sagarrathi16/aapdadrill](https://github.com/sagarrathi16/aapdadrill) · **Beta feedback for Team Sarvam:** [BETA_FEEDBACK.md](BETA_FEEDBACK.md)

> **Training simulation only** — follow certified local emergency protocols & dial `112` in any real emergency.

[![Watch the 2-minute AapdaDrill demo](docs/assets/demo-poster.png)](docs/assets/demo.mp4)

*2:21 · 1080p · real live UI captures and Sarvam TTS audio · captions for mute viewing · no confidential preview identifiers.*

<details>
<summary>15-second teaser GIF</summary>

![AapdaDrill 15-second teaser](docs/assets/demo-teaser.gif)

</details>

## 60-second tour

| Time | Click | What you see |
|---|---|---|
| 0–15 s | [Open the live demo](https://aapdadrill.vercel.app) → pick **Hostel Kitchen Grease Fire** → press **Play alert** (or **Hear flat Bulbul v4 Flash** to compare) | A 2-second siren, then an alert-only panic clip from **Sarvam's latest TTS model** that never speaks the solution; the 60-second clock starts. Flip to the flat Flash baseline to hear the contrast. |
| 15–35 s | Hold **Hold to Call** (Push-to-Call) and say what you would do — or tap a SOP action card / type a call | All drill audio pauses before the mic opens. Spoken calls go through **Sarvam Dictate**; the verdict card shows the raw transcript next to the cleaned text ("confirm before acting" — cleaned-text recovery was 8/20 in our benchmark, so cleanup is not guaranteed); **Sarvam Prism** classifies the cleaned action against the verified SOP, and a deterministic blocklist overrides any unsafe reflex. |
| 35–45 s | Read the **verdict card** → **Compare voices** | Stamped verdict + calm **Bulbul v4 Flash** coach feedback (Mayura-translated across the 11-language allowlist). Compare the flat Flash readout with the panic alert; see the same-line waveform/pitch/pace contrast in [docs/VISUAL_CONTRAST.md](docs/VISUAL_CONTRAST.md). |
| 45–55 s | Open **Beta Lab** (footer, or **Details for judges** on the verdict card) → **Export `BETA_FEEDBACK.md`** | Beta evidence, regional parity, live vs seeded telemetry rows, and append-only audit rows. |
| 55–60 s | [BETA_FEEDBACK.md](BETA_FEEDBACK.md) · collapsible evidence sections below | Every number traces to a logged `request_id`, Extract job ID, or measured telemetry; pending IDs are marked. |

- **Demo video (2:21, 1080p):** [docs/assets/demo.mp4](docs/assets/demo.mp4) · [poster](docs/assets/demo-poster.png) · [15-second teaser GIF](docs/assets/demo-teaser.gif) — real live UI captures and Sarvam TTS audio, captioned for mute viewing, NDA-clean (no confidential preview identifiers).
- **Try the poster gate:** upload [Kitchen grease-fire poster](docs/assets/test-poster-kitchen-fire.png) or [Electrical-panel poster](docs/assets/test-poster-electrical-safety.png) → **Document AI Extract** returns highlight boxes and negation warnings → the poster stays **UNVERIFIED** until you confirm the rules → **Start Drill** unlocks.
- **Keyless offline demo:** the app boots with pre-audited drills and captured poster fixtures with no API key.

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
- **Panic self-correction:** if you backtrack mid-sentence, the app shows what you first said and what you finally meant. The card shows the raw transcript next to the cleaned text with "confirm before acting" — cleaned-text recovery was 8/20 in our benchmark, so cleanup is not guaranteed.
- **Deterministic safety:** a fixed blocklist of dangerous actions (such as pouring water on a grease fire) always overrides the AI.
- **Human SOP verify gate:** custom posters stay unverified until a person confirms the extracted Do's and Don'ts; only then can the drill start.
- **Multilingual drills + spoken coaching:** 11 Indian languages for coaching. Four languages use Sarvam's latest TTS model for suspense voices; the other seven use Bulbul v4 Flash fallback audio and show a clear notice in the app.
- **Poster-aware coaching:** built-in drills use pre-audited hints; custom posters get hints based on their own verified hazards, Do's, and Don'ts.
- **AI fallback coach (secondary):** when a noisy or paraphrased call matches none of the poster's rules, a fallback model maps it to the poster's rules and writes a short grounded hint. It never changes the verdict.
- **Reliability and evidence:** a TTS preflight shield, adversarial poster verify-gate suite, 11-language panic matrix, untagged control, and Dictate benchmark back the beta feedback.
- **Beta Feedback Lab:** a footer panel with beta evidence, regional parity, audit rows, and one-click `BETA_FEEDBACK.md` export.
- **Keyless offline boot:** the app boots with pre-audited drills, captured poster fixtures, and browser speech / 1-tap actions even without API keys.

<details>
<summary><strong>Technical details (for developers and beta reviewers)</strong></summary>

- **Voice contrast:** alert-only panic clips from Sarvam's latest TTS model vs calm Bulbul v4 Flash coach/compare-voice baselines, with raw `0.0 dBFS` clipping counted and every playback clip mastered to `-1.0 dBTP`.
- **TTS preflight shield:** deterministic preflight guard before every synthesis call strips unknown tags/SSML, flattens stacked tags, rejects tags-only prompts, truncates over-length prompts to 420 chars, and flags clipping risk; live break → fix → prove evidence in [docs/BETA_SHIELD.md](docs/BETA_SHIELD.md).
- **Visual contrast artifact:** same-line waveform, spectrogram, pitch (F0), loudness, pace, and clipping comparison of Bulbul v4 Flash vs Sarvam's latest TTS model in [docs/VISUAL_CONTRAST.md](docs/VISUAL_CONTRAST.md) (same English line: 1.96× longer, +73.9 Hz median pitch, -101.1 wpm pace).
- **Adversarial poster verify-gate suite:** 10 adversarial posters (negation traps, Hinglish, tiny text, handwritten, textless, contradictory rules, prompt injection) → 10/10 posters passed, 140/140 invariant slots, 10/10 dangerous actions blocked by the deterministic blocklist; full evidence in [docs/ADVERSARIAL_POSTERS.md](docs/ADVERSARIAL_POSTERS.md).
- **Echo-free Push-to-Call:** `pause()` runs synchronously before `getUserMedia` / browser speech opens.
- **Panic self-correction (verdict card + Beta Lab):** `POST /v2/dictate` (exact path, no trailing slash) with a ≤ 30 s / 10 MB clip cap, `degraded !== null` → Saaras v4 fallback, and a word-level diff computed strictly between `transcript` (raw) and `text` (cleaned) — not `corrections[]` — returned with the verdict, surfaced in the Panic Self-Correction Card, and shown in the Beta Lab recovery cards. **Calibrated to our benchmark:** cleaned-text recovery was `8/20` (`40.0%`) and `0/7` for Hindi/Tamil/Bengali in [docs/DICTATE_BENCHMARK.md](docs/DICTATE_BENCHMARK.md), so the card shows the Dictate transcript next to the cleaned text ("confirm before acting") and does not imply automatic cleanup; the raw transcript is kept as the record of what was said.
- **11-language panic matrix:** 11 languages × 2 models × 3 takes + 1 control = 88 TTS clips + 88 Dictate round-trips in [docs/PANIC_MATRIX.md](docs/PANIC_MATRIX.md): `[COUGH]` tag `33/33` latest vs `0/33` Flash, DSP evidence `32/33` latest vs `15/33` Flash baseline, raw clipping `12/33` latest vs `9/33` Flash, median latency `2663.1 ms` vs `1955.4 ms`, median WER `0.0000` vs `0.0476`, Odia Dictate `od-IN` `400` -> `or-IN` `200`.
- **Untagged control:** 24 clips / 12 tagged-vs-untagged pairs in [docs/UNTAGGED_CONTROL.md](docs/UNTAGGED_CONTROL.md): mean duration delta `+3.43 s`, breathy increase `8/12`, cough-like transient increase `10/12`, strong transient increase `12/12`, spoken tag words `0/12`; blind 5-listener panel kit ready, human ratings pending.
- **Dictate benchmark:** 20 rushed utterances in [docs/DICTATE_BENCHMARK.md](docs/DICTATE_BENCHMARK.md): cleaned-text recovery `8/20` (`40.0%`), raw `0/20`, Saaras v4 `0/20`; English `3/3`, Hinglish `5/10`, Hindi/Tamil/Bengali `0/7`; `corrections[]` empty `20/20`; Dictate p50 `7.1 s` / p95 `14.0 s`, Saaras p50 `5.1 s` / p95 `9.4 s`.
- **Live telemetry, rate limits & seeded-vs-live labels:** Prism, Mayura, debrief TTS, and Odia Dictate live `request_id`s are captured in `beta_telemetry`; the Beta Lab labels rows **Live this instance** vs **Seeded spike fixtures**. Deployed Vercel `/tmp` resets per function instance, so a fresh instance can show `0` live / `28` seeded rows in `/api/telemetry`; the live rows in `BETA_FEEDBACK.md` §15 are a static capture from the 2026-12-28 smoke run. Best-effort rate limits ship as in-memory token buckets: upload `3/10 min`, verify/respond/dictate `10/min` (`429` + `Retry-After`). On Vercel, custom poster audio and a 320px poster thumbnail travel as data URLs in the signed token so a fresh instance can still serve them.
- **Deterministic safety:** Sarvam Prism classifies the cleaned action against the verified SOP, then a Python `critical_donts` blocklist (`water_on_grease_fire`, `water_on_electrical`, `touch_live_wire`, `give_water_choking`, `carry_burning_pan`) always overrides the LLM.
- **Human SOP verify gate:** `POST /api/posters/{id}/verify` requires explicit confirmation and a non-empty Do/Don't list, hashes the final rules with SHA-256, and locks the run to that `rule_hash`. Unverified, stale, or duplicate requests return `409`; coordinator edits require a PIN (`403` otherwise).
- **Multilingual drills + spoken coaching:** Mayura translates the coach feedback across the 11-language allowlist (`ur-IN` explicitly rejected). The 4 `suspense` languages (`hi/en/ta/bn`) use Sarvam's latest TTS model; the other 7 (`te/gu/kn/ml/mr/pa/od`) ship pre-audited Bulbul v4 Flash fallback audio (alert-only panic + calm compare voice) and a visible fallback notice in the drill UI.
- **Poster-aware coaching:** built-in drills use pre-audited hints; custom posters derive the unsafe/almost/timeout coach text from the poster's own verified hazards, Do's, and Don'ts, so unknown posters work without hardcoded drill copy.
- **AI fallback coach (secondary):** when a noisy or paraphrased call matches none of the poster's critical Do's, Sarvam 105B Conversations (`sarvam-105b-conversations`) maps the call to the poster's rules and writes a short grounded hint. It never changes the verdict; the deterministic blocklist and Prism stay primary, and the fallback is logged with its `request_id`.
- **Beta Feedback Lab:** footer modal with `[COUGH]` multi-take yield, raw clipping matrix, Dictate recovery cards, Prism/Extract/Mayura probes, regional parity table, append-only audit rows, and one-click `BETA_FEEDBACK.md` export.
- **Keyless offline boot:** `AAPDA_OFFLINE_FALLBACK=true` serves pre-audited drills, captured Extract crops, compare-voices playback, and browser speech / 1-tap actions with no API key.

### Evidence artifacts

- [BETA_FEEDBACK.md](BETA_FEEDBACK.md) — reproducible beta telemetry for Team Sarvam
- [docs/PANIC_MATRIX.md](docs/PANIC_MATRIX.md) — 11 languages × 2 models, 88 TTS + 88 Dictate clips
- [docs/UNTAGGED_CONTROL.md](docs/UNTAGGED_CONTROL.md) — 24-clip tagged-vs-untagged control, blind panel kit
- [docs/DICTATE_BENCHMARK.md](docs/DICTATE_BENCHMARK.md) — 20 rushed utterances, 40% cleaned-text recovery
- [docs/VISUAL_CONTRAST.md](docs/VISUAL_CONTRAST.md) — same-line waveform/pitch/pace contrast
- [docs/ADVERSARIAL_POSTERS.md](docs/ADVERSARIAL_POSTERS.md) — 10 adversarial posters, 140/140 gate invariants
- [docs/BETA_SHIELD.md](docs/BETA_SHIELD.md) — TTS preflight shield
- [docs/spike-results.md](docs/spike-results.md) — Hour 0–4 live spike report

</details>

## Safety & NDA boundaries

- **Zero-tolerance Beta NDA:** the confidential preview TTS model string and preview docs host live only in untracked `.env` / host secrets. Public copy says **"Sarvam's latest TTS model"** everywhere. `scripts/nda_guard.py` scans source, docs, fixtures, compiled `frontend/dist/`, and git history, and fails CI on any leak.
- **Simulation only:** every screen carries *"Training simulation only — follow certified local emergency protocols & dial 112 in any real emergency."*
- **No unverified drills:** custom posters cannot start until a human confirms the extracted rules; rule edits rotate the `rule_hash` and stale runs are rejected.
- **Append-only evidence:** `drill_audit` and `beta_telemetry` rows are never mutated or deleted by `New Drill`; session rotation only creates a new `session_id`.
- **Best-effort rate limits:** upload `3/10 min`; verify/respond/dictate `10/min` per instance (in-memory token buckets; `429` with `Retry-After`). Buckets reset on cold start and are not shared across Vercel instances, so this is abuse protection, not a global quota.
- **No placement claims:** every metric in this repo and in `BETA_FEEDBACK.md` comes from logged request IDs, Extract job IDs, or measured telemetry; missing IDs are marked **pending** with what is needed.

<details>
<summary><strong>Request-ID evidence (all 7 products)</strong></summary>

Seven product tiles are checked on the leaderboard: **Sarvam 105B, Sarvam Prism, Saaras, Bulbul, Mayura / Sarvam Translate, Dictate, Document AI**. The Beta TTS model is counted under **Bulbul**, so it gets its own row alongside **Bulbul v4 Flash**. Every identifier below is an unmodified `request_id` or Extract `job_id` from [BETA_FEEDBACK.md](BETA_FEEDBACK.md), [docs/spike-results.md](docs/spike-results.md), or `data/fixtures/*.json`; missing IDs are marked **pending**.

| Product | Role in AapdaDrill | Exact `request_id`(s) / `job_id`(s) | Latency | Warnings | Artifact |
|---|---|---|---|---|---|
| **Bulbul** — Sarvam's latest TTS model (Beta TTS) | Alert-only panic clips (`<shout>`, `[COUGH]`, `<fear>`) in the 4 `suspense` languages (`hi/en/ta/bn`); 12 multi-take spike + 8 controls/cough-only clips + fixture clips + 6 break → fix → prove shield pairs + same-line contrast fixtures + 88-clip 11-language panic matrix + 24-clip untagged control | `20261226_de97a5a7-24fe-4a65-a683-746b8274337d` (en-IN), `20261226_a558dd5a-781c-402d-b42c-6d4b99ad2292` (hi-IN), `20261226_8d43765e-5206-4f76-aca8-4346b8a52cf5` (ta-IN), `20261226_eeeb5c7a-0c08-4271-9c04-ec44ffbbfbc1` (bn-IN); +8 more takes and 8 controls in [BETA_FEEDBACK.md §2–3](BETA_FEEDBACK.md); shield pairs in [§10](BETA_FEEDBACK.md) / [docs/BETA_SHIELD.md](docs/BETA_SHIELD.md); same-line fixtures `20261227_0c92f2a7-afd9-4e96-8bb4-e3a3e93a170f` (en-IN) and `20261227_7b1c274b-972c-4e81-8cb8-e8747259e6fb` (hi-IN) in [docs/VISUAL_CONTRAST.md](docs/VISUAL_CONTRAST.md); 88-clip matrix index in [docs/PANIC_MATRIX.md](docs/PANIC_MATRIX.md) (e.g. `20261228_64df3af2-6fe0-4e55-8be2-893ea4fd9379` en-IN take 1, `20261228_4a4fea8d-3cde-48f4-ba10-f1175c226be9` od-IN take 1); 24-clip untagged control in [docs/UNTAGGED_CONTROL.md](docs/UNTAGGED_CONTROL.md) | `2213.8–3515.4 ms` across 12 takes; provisioning probe `1423.8 ms`; shield raw `1658.0–6965.8 ms` vs shielded `1942.1–9398.5 ms`; panic matrix median `2663.1 ms` (p95 `4610.4 ms`, max `5876.4 ms`); untagged control p50 `4133.5 ms`, p95 `15148.0 ms` | `[]` on all 12 takes, 8 controls, 88 matrix clips, and 24 control clips; shield raw warnings `[]` except stacked-tag/SSML warnings, shielded `[]` (tags-only rejected by shield) | [BETA_FEEDBACK.md](BETA_FEEDBACK.md), [docs/PANIC_MATRIX.md](docs/PANIC_MATRIX.md), [docs/UNTAGGED_CONTROL.md](docs/UNTAGGED_CONTROL.md), [docs/spike-results.md](docs/spike-results.md), [docs/BETA_SHIELD.md](docs/BETA_SHIELD.md), [docs/VISUAL_CONTRAST.md](docs/VISUAL_CONTRAST.md), [data/fixtures/drills.json](data/fixtures/drills.json) |
| **Bulbul** — Bulbul v4 Flash | Calm coach/debrief voice, flat compare-voice baseline, regional fallback for 7 languages without a `suspense` voice, same-line visual contrast baseline, 44-clip panic matrix baseline, 24-clip untagged control baseline | `20261226_6bfa882c-f08d-48bd-b5c2-c9e9b4480944` (en-IN), `20261226_f57738e7-be96-4f3d-a6dd-bb11782a3a07` (hi-IN), `20261226_115f26ce-4d4d-421f-bf22-010091e975a4` (ta-IN), `20261226_734370c7-9bcc-4028-b915-1977147b61bd` (bn-IN); +5 more rows in [BETA_FEEDBACK.md §3](BETA_FEEDBACK.md); same-line contrast `20261228_dbe575e5-0b5d-409e-90e8-b1831912163c` (en-IN) and `20261228_560439c3-f098-47bb-b8ba-4e1e5ea679ff` (hi-IN); live debrief TTS `20261228_2eb8dc88-747e-4e09-ac34-84f838245912` (`aparna_en_edtech`, translated `false`); 44-clip matrix index in [docs/PANIC_MATRIX.md](docs/PANIC_MATRIX.md) | `712.4–1341.0 ms` (fixture synthesis); same-line contrast latency not logged; live debrief TTS `ttfa_ms 5039.3`; panic matrix median `1955.4 ms` (p95 `2512.1 ms`) | `[]` on all 9 rows, same-line contrast, live debrief TTS, 44 matrix clips, and 24 control clips | [BETA_FEEDBACK.md §3](BETA_FEEDBACK.md), [docs/PANIC_MATRIX.md](docs/PANIC_MATRIX.md), [docs/UNTAGGED_CONTROL.md](docs/UNTAGGED_CONTROL.md), [docs/VISUAL_CONTRAST.md](docs/VISUAL_CONTRAST.md), [data/fixtures/drills.json](data/fixtures/drills.json) |
| **Dictate** | Panic self-correction cleanup (`POST /v2/dictate`, exact path); raw `transcript` vs cleaned `text` diff; `degraded !== null` → Saaras v4 fallback; Odia `od-IN` -> `or-IN` mapping | `20261226_f78db710-16bf-4c68-a8e7-25776322a6a2` (Hinglish panic), `20261226_77cb3f27-8e6e-4ebf-a754-caca18b0c38d` (English panic), `20261228_d3a04219-cc3e-455d-bba4-101ffaf28523` (live Odia `od-IN` -> `or-IN`); 88 matrix Dictate calls in [docs/PANIC_MATRIX.md](docs/PANIC_MATRIX.md) (Odia `od-IN` 400 `20261228_c714d3b8-c247-4682-9a14-403ee4e46b51` -> `or-IN` 200 `20261228_e8ca7427-f7ab-422c-b04b-17d16dd997c3`); 20-utterance benchmark IDs in [docs/DICTATE_BENCHMARK.md](docs/DICTATE_BENCHMARK.md) | `873.6 ms` / `1347.7 ms`; live Odia `6404.6 ms`; benchmark p50 `7103.9 ms`, p95 `13968.7 ms` | None reported; `degraded: null` on probes, live Odia call, and 20/20 benchmark items | [BETA_FEEDBACK.md §4](BETA_FEEDBACK.md), [docs/DICTATE_BENCHMARK.md](docs/DICTATE_BENCHMARK.md), [docs/PANIC_MATRIX.md](docs/PANIC_MATRIX.md), [data/fixtures/drills.json](data/fixtures/drills.json) |
| **Sarvam Prism** | Classifies the cleaned action against the verified SOP (`POST /v2/systemone`, `sarvam-prism`); deterministic `critical_donts` blocklist always overrides | `20261228_580d1da0-cb07-4b48-923b-1e42779f3f94` (live `safe_correct`, prob `0.9644`); Hour 0–4 spike probes returned `request_id: null` | `2846.2 ms` (live); `130.2 ms` (safe probe), `119.9 ms` (danger probe) | None reported | [BETA_FEEDBACK.md §5, §15](BETA_FEEDBACK.md), [backend/sarvam_prism.py](backend/sarvam_prism.py), [tests/test_prism.py](tests/test_prism.py) |
| **Saaras** | `saaras:v4` fallback when Dictate returns `degraded !== null` (`POST /speech-to-text`); also the raw-transcript baseline in the Dictate benchmark | `20261228_0b128c4e-1e5d-402d-81ff-c9027c0a9334` (benchmark item 1) + 19 more in [docs/DICTATE_BENCHMARK.md](docs/DICTATE_BENCHMARK.md); degraded-fallback trigger path covered by mocked unit test (`0/20` live `degraded` events) | p50 `5064.4 ms`, p95 `9438.7 ms`, max `11174.2 ms` (20 benchmark calls) | None reported; raw recovery `0/20` | [docs/DICTATE_BENCHMARK.md](docs/DICTATE_BENCHMARK.md), [backend/sarvam_dictate.py](backend/sarvam_dictate.py), [tests/test_dictate.py](tests/test_dictate.py) |
| **Mayura / Sarvam Translate** | Translates coach feedback/debrief across the 11-language allowlist (`mayura:v1`, `POST /translate`); `ur-IN` explicitly rejected | `20261228_841b99b3-cef1-4e7f-9805-db66b3945e07` (live `hi-IN`, `3323.2 ms`); Hour 0–4 spike probes returned `request_id: null` | `3323.2 ms` (live); `886.0 ms` (hi-IN), `884.7 ms` (ta-IN), `1089.5 ms` (bn-IN), `287.2 ms` (ur-IN `400`) | None reported; `ur-IN` → `400` | [BETA_FEEDBACK.md §7, §15](BETA_FEEDBACK.md), [backend/sarvam_debrief.py](backend/sarvam_debrief.py), [backend/sop_engine.py](backend/sop_engine.py) |
| **Document AI** | `sarvam-vision-v1` Extract on uploaded safety posters (`POST /doc-ai/v1/job/extract`, poll ≥ 5 s) → structured hazards/Do's/Don'ts + `bbox_norm` regions; human verify gate before drill unlocks | `01a2b1e9-3a55-7986-a337-6e75bbccbbd9` (grease-fire poster), `01a2b1e9-3a75-769c-864d-eb225d2ab151` (choking poster), `01a2b1e9-3b7d-7b97-aef7-c3fcd1167706` (electrical-panel poster); +10 adversarial poster job IDs in [docs/ADVERSARIAL_POSTERS.md](docs/ADVERSARIAL_POSTERS.md) (e.g., `01a2bd4d-d9b9-784b-af7a-c9ce44555e39`, `01a2bd51-f661-7395-9117-12d3566187ca`) — Extract `job_id`s | `5.4 s`, `5.4 s`, `5.8 s` elapsed; adversarial suite `292.8 s` for 10 posters | None reported | [BETA_FEEDBACK.md §6](BETA_FEEDBACK.md), [docs/ADVERSARIAL_POSTERS.md](docs/ADVERSARIAL_POSTERS.md), [data/fixtures/posters.json](data/fixtures/posters.json) |
| **Sarvam 105B** | `sarvam-105b-conversations` secondary fallback coach for noisy/unmatched calls; poster rule reasoner when extraction is incomplete; textless poster inference. Never changes the verdict | `20261228_f492ea73-97bc-4661-94e8-ac1eeaa6a021` (Hinglish poster reasoner, [docs/ADVERSARIAL_POSTERS.md](docs/ADVERSARIAL_POSTERS.md)); `20261228_69285ed8-1034-4f96-a4f9-c3fbf1e7dc06` (live fallback coach, [BETA_FEEDBACK.md §15](BETA_FEEDBACK.md)) | `2930.4 ms` (reasoner); `3168.8 ms` (fallback coach) | None reported | [BETA_FEEDBACK.md §15](BETA_FEEDBACK.md), [docs/ADVERSARIAL_POSTERS.md](docs/ADVERSARIAL_POSTERS.md), [backend/sarvam_coach.py](backend/sarvam_coach.py), [backend/sarvam_reasoner.py](backend/sarvam_reasoner.py), [tests/test_coach_fallback.py](tests/test_coach_fallback.py), [tests/test_reasoner.py](tests/test_reasoner.py) |

Full per-take tables and controls: [BETA_FEEDBACK.md](BETA_FEEDBACK.md).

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
| 11-language panic matrix (`[COUGH]` tag / DSP evidence / raw clipping) | latest `33/33` / `32/33` / `12/33`; Flash `0/33` / `15/33` / `9/33`; median latency `2663.1` vs `1955.4 ms`; median WER `0.0000` vs `0.0476` |
| Untagged control (24 clips, 12 pairs) | mean duration delta `+3.43 s`; breathy `8/12`; cough-like transient `10/12`; strong transient `12/12`; spoken tag words `0/12`; human panel pending |
| Dictate benchmark (20 rushed utterances) | cleaned-text recovery `8/20` (`40.0%`); raw `0/20`; Saaras `0/20`; English `3/3`, Hinglish `5/10`, Hindi/Tamil/Bengali `0/7`; `corrections[]` `0/20`; Dictate p50 `7.1 s` / p95 `14.0 s` |
| TTS preflight shield traps | `6/6` raw vs `5/6` shielded; raw tag words spoken in `2` traps vs `0` shielded |
| Same-line Flash vs latest TTS (`en-IN`, 19 words) | `1.96×` longer, `+73.9 Hz` median pitch, `-101.1 wpm` pace (`hi-IN`: `1.69×`, `+151.6 Hz`, `2.48×` F0) |
| Adversarial poster verify gate | `10/10` posters passed, `140/140` invariant slots, `10/10` dangerous actions blocked |
| Mastered playback peaks | all `-1.0 dBTP` |
| Document AI Extract posters | `3/3` completed in `5.4–5.8 s`, 10 `bbox_norm` regions each |
| Dictate Hinglish panic recovery | raw `पानी डालो। नहीं नहीं, wait। Metal lid…` → cleaned `पानी डालो। Wait, metal lid…` (single probe; benchmark recovery `8/20`) |
| Live telemetry rows (2026-12-28) | Prism `2846.2 ms`, Mayura `3323.2 ms`, debrief TTS `5039.3 ms`, Odia Dictate `6404.6 ms` (`od-IN` -> `or-IN`) |
| Mayura targets | `hi-IN`, `ta-IN`, `bn-IN` → `200`; `ur-IN` → `400` (explicitly rejected) |

**Honest caveat:** tag presence alone is not proof the cough is audible. In full prompts the cough often renders as a softer breathy burst; isolated `[COUGH]` clips are clearly audible. We publish both numbers.

### Regional suspense parity

Beta `suspense` voices cover **4** languages (`hi-IN`, `en-IN`, `ta-IN`, `bn-IN`). The other **7** Mayura languages — `gu-IN`, `mr-IN`, `te-IN`, `kn-IN`, `pa-IN`, `ml-IN`, `od-IN` — have no `suspense` voice. They ship pre-audited **Bulbul v4 Flash** fallback audio (alert-only panic + calm compare voice) plus Mayura-translated coach feedback, and the drill screen shows a clear fallback notice instead of pretending suspense parity. Drill coverage is 11 languages for grease-fire, 10 for choking, and 9 for electrical-panel. This gap is disclosed in the app, the Beta Lab, and `BETA_FEEDBACK.md`.

</details>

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
- On Vercel, SQLite, uploads, and custom audio cache live in `/tmp/aapdadrill` (ephemeral per function instance); local runs use `data/`. Live telemetry rows can therefore reset to `0` live / `28` seeded on a fresh instance; `BETA_FEEDBACK.md` §15 is a static capture of the 2026-12-28 live smoke.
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

- **Backend:** `224 passed` in `pytest -q` covering audio DSP, SOP blocklist, Dictate diff/fallback + Odia `od-IN` -> `or-IN` mapping, Prism override/threshold, NDA guard, API safety (`409` unverified/stale/duplicate, `403` PIN, `413` > 30 s), offline flow, Extract, TTS, TTS preflight shield, visual contrast metrics, adversarial poster verify-gate suite, 11-language panic matrix, untagged control, Dictate benchmark, live telemetry rows, rate limiting, default-PIN warning, Vercel data-URL recovery, feedback, spoken coach/hints/session-end, poster-aware custom coaching, 105B fallback coach triggers/validation, alert-only prompts, 11-language fallback packs, and Vercel frontend serving.
- **Frontend:** `7 passed` in `npm test` (Node test runner: panic diff + telemetry source helpers); `npm run build` succeeds (TypeScript strict + Vite production bundle).
- **Live deployment:** [https://aapdadrill.vercel.app](https://aapdadrill.vercel.app) tested end-to-end (drill start → respond → duplicate `409`, poster upload → verify → start → respond, audio, telemetry) in `LIVE` mode with Sarvam APIs; the keyless `OFFLINE_FALLBACK` path is covered by `pytest`. `python scripts/verify.py live` passes `10/10` HTTP smoke checks against the live URL (verified 2026-12-28).
- **NDA guard:** `scripts/nda_guard.py` passes with 0 leaks across source, docs, fixtures, compiled `frontend/dist/`, and git history.
- **CI:** [`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs `pytest` + `nda_guard.py` on the backend and builds the SPA + re-runs the guard on `frontend/dist/`.

</details>

<details>
<summary><strong>Project structure</strong></summary>

```text
backend/            FastAPI app, config, SQLite WAL, NumPy DSP, SOP engine, Sarvam clients
frontend/           React 19 + TypeScript + Vite SPA (served from frontend/dist)
scripts/            NDA guard, poster generator, live spike, fixture builder, feedback exporter
data/fixtures/      Mastered WAVs, drill metadata, poster images + Extract bbox fixtures
tests/              pytest suite (224 tests)
docs/               Architecture notes, evidence reports, spike results, screenshots, and supporting docs
BETA_FEEDBACK.md    Reproducible beta telemetry for Team Sarvam
```

</details>

## Track 09: Beta Testers

Built for **Sarvam Year-End Hackathon 2026 — Track 09: Beta Testers**. AapdaDrill pairs a working 60-second emergency drill with honest, reproducible beta feedback for Sarvam's latest TTS model, Dictate, Prism, Document AI Extract, Mayura, and Bulbul v4 Flash.

- [Architecture notes](docs/engineering/architecture.md)
- [Hour 0–4 spike results](docs/spike-results.md)
