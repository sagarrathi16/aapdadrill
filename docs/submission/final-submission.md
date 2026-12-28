# Final Submission — AapdaDrill (`आपदा ड्रिल`)

**Event:** Sarvam Year-End Hackathon 2026  
**Track:** Track 09 — Beta Testers  
**Hard close:** 2026-12-30 00:00 IST  
**Teammates:** Sagar Rathi (solo)  
**NDA:** Public model label only — **"Sarvam's latest TTS model"**. No confidential preview model string or preview docs host appears in this file.

---

## 1. Copy-paste submission block

> Final submission is Discord-only; the site update form is for leaderboard points. Check Discord `#rules` / announcements for the exact final form and cutoff before submitting.

- **Track:** Track 09 — Beta Testers
- **Teammates:** Sagar Rathi (solo)
- **Project:** AapdaDrill (`आपदा ड्रिल`)
- **Problem statement:** Every office, hostel, and kitchen hangs a fire or first-aid safety poster on the wall, and almost nobody remembers a word of it when smoke fills the room. Under panic, people freeze or reach for dangerous reflexes like throwing water on a burning oil pan. Passive posters and flat text-to-speech readouts do not train the right call under a running clock.
- **Project description:** AapdaDrill turns any safety poster into a 60-second voice emergency drill. **Sarvam's latest TTS model** shouts an alert-only panic cue with smoke coughs; the trainee holds Push-to-Call and says what they would do; **Sarvam Dictate** cleans panicked self-corrections; **Sarvam Prism** classifies the cleaned action against the verified SOP; a deterministic `critical_donts` blocklist overrides unsafe reflexes; **Bulbul v4 Flash** speaks the calm coach feedback; **Mayura** translates across 11 languages; **Document AI Extract** turns uploaded posters into structured rules with `bbox_norm` highlights and a human verify gate; **Sarvam 105B** is a secondary fallback coach/reasoner; **Saaras v4** is the Dictate degraded fallback. The Beta Feedback Lab and `BETA_FEEDBACK.md` publish reproducible request-ID telemetry for Team Sarvam: `[COUGH]` multi-take yield, raw `<shout>` clipping, Dictate recovery, Prism/Extract/Mayura probes, the regional `suspense`-voice gap, a TTS preflight shield, a same-line visual contrast artifact, and a 10-poster adversarial verify-gate suite.
- **Live link:** https://aapdadrill.vercel.app
- **Repo link:** https://github.com/sagarrathi16/aapdadrill
- **Demo video:** _Link coming before submission (≤ 2:30, 1080p, NDA-clean) — replace with the uploaded URL before submitting._
- **Sarvam products used:** Sarvam 105B, Sarvam Prism, Saaras, Bulbul (Sarvam's latest TTS model + Bulbul v4 Flash), Mayura / Sarvam Translate, Dictate, Document AI
- **Beta feedback:** https://github.com/sagarrathi16/aapdadrill/blob/main/BETA_FEEDBACK.md
- **Request-ID evidence:** https://github.com/sagarrathi16/aapdadrill/blob/main/docs/submission/request-id-evidence.md
- **Safety notice:** Training simulation only — follow certified local emergency protocols & dial `112` in any real emergency.

---

## 2. Problem statement

Every office, hostel, and kitchen hangs a fire or first-aid safety poster on the wall, and almost nobody remembers a word of it when smoke fills the room. Under panic, people freeze or reach for dangerous reflexes like throwing water on a burning oil pan. Passive posters and flat text-to-speech readouts do not train the right call under a running clock.

AapdaDrill makes the poster playable: it turns a printed safety poster into a 60-second voice emergency drill that sounds like an emergency, runs on a visible clock, and checks the trainee's spoken call against the poster's verified rules.

## 3. Track 09: Beta Testers

Track 09 asks builders to push Sarvam's early-access models to the limit, build a creative app or test harness, and share hands-on product feedback with the Sarvam team. AapdaDrill does both:

- **Creative app:** a working, keyless-bootable 60-second emergency drill across 11 languages, with a human SOP verify gate and deterministic safety blocklist.
- **Hands-on beta feedback:** `BETA_FEEDBACK.md` and the in-app Beta Lab publish reproducible request-ID telemetry on `[COUGH]` multi-take yield, raw `<shout>` clipping, Dictate panic recovery, Prism/Extract/Mayura probes, and the regional `suspense`-voice gap.

## 4. Project description

AapdaDrill is a browser-based 60-second voice emergency drill. Pick a pre-audited scenario (Hostel Kitchen Grease Fire, Office / Hostel Choking First Aid, Electrical Panel Short-Circuit) or upload a safety poster. You hear a 2-second siren and an alert-only panic clip from **Sarvam's latest TTS model** (`<shout>`, `[COUGH]`, `<fear>`) that never speaks the solution. The 60-second clock starts with the alert.

Hold **Hold to Call** (Push-to-Call) and say what you would do. All drill audio pauses before the mic opens, so the mic stays echo-free. Spoken calls go through **Sarvam Dictate** (`POST /v2/dictate`, exact path) and the app computes a word-level diff between raw `transcript` and cleaned `text` — not `corrections[]`. **Sarvam Prism** classifies the cleaned action against the verified SOP, and a deterministic Python `critical_donts` blocklist always overrides the LLM for dangerous reflexes (`water_on_grease_fire`, `water_on_electrical`, `touch_live_wire`, `give_water_choking`, `carry_burning_pan`). A stamped verdict and calm **Bulbul v4 Flash** coach feedback follow; **Mayura** translates the coach feedback across the 11-language allowlist (`ur-IN` explicitly rejected).

Upload a poster and **Document AI Extract** (`sarvam-vision-v1`, poll ≥ 5 s) returns structured hazards, Do's, Don'ts, and `bbox_norm` highlight regions with negation warnings. The poster stays **UNVERIFIED** until a human confirms the rules; only then does Start Drill unlock, and the run is locked to a SHA-256 `rule_hash`. Coordinator rule edits require a PIN (`403` otherwise); unverified, stale, or duplicate submissions return `409`.

The app is built around one contrast: **Sarvam's latest TTS model** shouts, panics, and coughs through smoke, while **Bulbul v4 Flash** reads the calm coach feedback and the compare-voices baseline. Hearing the difference is the 15-second hook; making the right call under a running clock is the practice.

## 5. What was built

- **60-second voice drill engine** with 3 built-in drills (grease fire, choking, electrical panel), 11/10/9 language coverage, alert-first audio, 60-second clock, stamped verdicts, hints, retry, and spoken coach feedback.
- **Echo-free Push-to-Call** with synchronous audio pause before mic capture, live level meter, 1-tap SOP action cards, and text input fallback.
- **Sarvam Dictate panic self-correction** with a ≤ 30 s / 10 MB clip cap, `degraded !== null` → Saaras v4 fallback, and a word-level `transcript` vs `text` diff.
- **Sarvam Prism SOP classification** with thresholding plus a deterministic `critical_donts` blocklist that always overrides the LLM.
- **Document AI Extract poster flow** with `bbox_norm` highlights, negation warnings, human SOP verify gate, SHA-256 `rule_hash` TOCTOU lock, and coordinator PIN edits.
- **Mayura 11-language coach translation** with explicit `ur-IN` rejection and a visible Bulbul v4 Flash fallback notice for the 7 languages without a `suspense` voice.
- **Sarvam 105B secondary fallback coach and poster rule reasoner** for noisy/unmatched calls and incomplete/textless poster extraction; it never changes the verdict.
- **TTS preflight shield** (`backend/tts_shield.py`, `scripts/tts_shield.py`) that strips unknown tags/SSML, flattens stacked tags, rejects tags-only prompts, truncates over-length prompts to 420 chars, and flags clipping risk before every synthesis call, with live break → fix → prove evidence in `docs/BETA_SHIELD.md`.
- **Visual contrast artifact** (`docs/VISUAL_CONTRAST.md`) comparing the same alert line in Bulbul v4 Flash vs Sarvam's latest TTS model: waveform, spectrogram, pitch (F0), loudness, pace, and raw clipping (`en-IN`: 1.96× longer, +73.9 Hz median pitch, -101.1 wpm pace; `hi-IN`: 1.69× longer, +151.6 Hz median pitch, -96.0 wpm pace).
- **Adversarial poster verify-gate suite** (`docs/ADVERSARIAL_POSTERS.md`): 10 adversarial posters (negation traps, Hinglish, tiny text, handwritten, textless, contradictory rules, prompt injection) → 10/10 posters passed, 140/140 invariant slots, 10/10 dangerous actions blocked by the deterministic blocklist, 5/10 human-corrected.
- **Beta Feedback Lab** (footer modal) with `[COUGH]` multi-take yield, raw clipping matrix, Dictate recovery cards, Prism/Extract/Mayura probes, regional parity table, append-only audit rows, and one-click `BETA_FEEDBACK.md` export.
- **Keyless offline boot** (`AAPDA_OFFLINE_FALLBACK=true`) with pre-audited drills, captured Extract crops, compare-voices playback, and browser speech / 1-tap actions.
- **Verification:** 169 passing pytest tests, `npm run build` succeeds, `scripts/nda_guard.py` passes with 0 leaks, CI runs pytest + NDA guard + frontend build + compiled-bundle NDA guard, and `scripts/verify.py live` passes 10/10 HTTP smoke checks against the live URL.

## 6. Sarvam products used (7 product tiles)

| Product tile | Role in AapdaDrill | Evidence |
|---|---|---|
| **Sarvam 105B** | `sarvam-105b-conversations` secondary fallback coach for noisy/unmatched calls; poster rule reasoner when extraction is incomplete; textless poster inference. Never changes the verdict. | `docs/ADVERSARIAL_POSTERS.md`; reasoner request ID `20261228_f492ea73-97bc-4661-94e8-ac1eeaa6a021` (`2930.4 ms`); fallback-coach live request ID pending |
| **Sarvam Prism** | Classifies the cleaned action against the verified SOP (`POST /v2/systemone`, `sarvam-prism`); deterministic blocklist overrides. | `BETA_FEEDBACK.md` §5 (130.2 ms / 119.9 ms); request ID pending |
| **Saaras** | `saaras:v4` fallback when Dictate returns `degraded !== null` (`POST /speech-to-text`). | `backend/sarvam_dictate.py`, `tests/test_dictate.py`; live request ID pending |
| **Bulbul** | **Sarvam's latest TTS model** for alert-only panic clips in `hi/en/ta/bn`; **Bulbul v4 Flash** for calm coach/debrief, compare-voice baseline, and 7-language regional fallback; deterministic preflight shield before synthesis; same-line visual contrast baseline. | `BETA_FEEDBACK.md` §2–3, §10; 12 multi-take + 8 control/cough-only request IDs + 9 Flash request IDs + 6 shield pairs + same-line contrast IDs `20261228_dbe575e5-0b5d-409e-90e8-b1831912163c` / `20261228_560439c3-f098-47bb-b8ba-4e1e5ea679ff`; `docs/BETA_SHIELD.md`, `docs/VISUAL_CONTRAST.md` |
| **Mayura / Sarvam Translate** | Translates coach feedback/debrief across the 11-language allowlist (`mayura:v1`, `POST /translate`); `ur-IN` explicitly rejected. | `BETA_FEEDBACK.md` §7; latencies in `data/fixtures/drills.json`; request ID pending |
| **Dictate** | Panic self-correction cleanup (`POST /v2/dictate`, exact path); raw `transcript` vs cleaned `text` diff. | `BETA_FEEDBACK.md` §4; request IDs `20261226_f78db710-16bf-4c68-a8e7-25776322a6a2` and `20261226_77cb3f27-8e6e-4ebf-a754-caca18b0c38d` |
| **Document AI** | `sarvam-vision-v1` Extract on uploaded safety posters (`POST /doc-ai/v1/job/extract`, poll ≥ 5 s) → structured rules + `bbox_norm` regions; human verify gate. | `BETA_FEEDBACK.md` §6; job IDs `01a2b1e9-3a55-7986-a337-6e75bbccbbd9`, `01a2b1e9-3a75-769c-864d-eb225d2ab151`, `01a2b1e9-3b7d-7b97-aef7-c3fcd1167706`; +10 adversarial poster job IDs in `docs/ADVERSARIAL_POSTERS.md` |

Full per-take tables and pending-evidence checklist: [docs/submission/request-id-evidence.md](request-id-evidence.md).

## 7. Beta feedback summary

From `BETA_FEEDBACK.md` and `docs/spike-results.md` (all numbers trace to logged request IDs, Extract job IDs, or measured telemetry; pending IDs are marked):

- **`[COUGH]` multi-take yield (`hi/en/ta/bn` `suspense` voices, 3 takes each):** tag presence `12/12` (100%); duration delta vs no-`[COUGH]` controls `8/12` (66.7%); breathy-segment evidence `5/12`; isolated `[COUGH]` clip durations `1.36 s`, `1.04 s`, `1.84 s`, `1.68 s`; short-prompt calibration deltas `1.68 s`, `1.36 s`, `2.08 s`, `0.16 s`.
- **Honest caveat:** tag presence alone is not proof the cough is audible. In full prompts the cough often renders as a softer breathy burst; isolated `[COUGH]` clips are clearly audible. Both numbers are published, and the raw/mastered WAVs are bundled under `data/fixtures/audio/`.
- **Raw `<shout>` clipping:** `9/12` latest-TTS takes hit raw `0.0 dBFS` (max `3` clipped samples) with `warnings: []`; Bulbul v4 Flash also clipped `1–2` samples on `3/9` rows. All playback clips are mastered to `-1.0 dBTP`.
- **TTS preflight shield (break → fix → prove):** `6/6` raw trap calls succeeded; `5/6` shielded calls succeeded (`1` tags-only prompt rejected before the API); raw tag words were spoken in `2` trap transcripts vs `0` shielded; shielded mastered peaks `<= -1.0 dBTP` with zero clipped samples; shield latency avg `56.16 µs` (p95 `176.5 µs` over `1400` runs).
- **Same-line visual contrast:** on the same English alert line (19 words), Sarvam's latest TTS model is `1.96×` longer, `+73.9 Hz` median pitch (`1.66×`), `-101.1 wpm` pace, and `+6.99 dB` loudness range vs Bulbul v4 Flash; Hindi (21 words) is `1.69×` longer, `+151.6 Hz` median pitch (`2.48×`), `-96.0 wpm` pace, `+6.05 dB` loudness range. Both models hit raw `0.0 dBFS` clipping with `warnings: []`.
- **Adversarial poster verify-gate suite:** `10/10` adversarial posters passed, `140/140` invariant slots, `10/10` dangerous actions returned `CRITICAL_HAZARD` with `deterministic_block_hit: true`, `5/10` used the human-correction path; prompt injection and a contradictory DO/DON'T poster did not bypass the gate.
- **Dictate panic recovery:** Hinglish panic probe cleaned `पानी डालो। नहीं नहीं, wait। Metal lid से ढक दो और stove बंद करो।` → `पानी डालो। Wait, metal lid से ढक दो और stove बंद करो।` (request ID `20261226_f78db710-16bf-4c68-a8e7-25776322a6a2`, 873.6 ms); English panic probe request ID `20261226_77cb3f27-8e6e-4ebf-a754-caca18b0c38d` (1347.7 ms).
- **Prism probes:** safe probe `partial_missing_step` (`0.782`, 130.2 ms); danger probe `critical_violation` (`0.970`, 119.9 ms). Deterministic blocklist overrides Prism for dangerous actions.
- **Document AI Extract:** `3/3` posters completed in `5.4–5.8 s` with `10` `bbox_norm` regions each.
- **Mayura:** `hi-IN`, `ta-IN`, `bn-IN` → `200` (886.0 / 884.7 / 1089.5 ms); `ur-IN` → `400` (287.2 ms, explicitly rejected).
- **Regional `suspense` parity gap:** `suspense` voices cover `hi/en/ta/bn` only; `gu/mr/te/kn/pa/ml/od` have no `suspense` voice. AapdaDrill ships pre-audited Bulbul v4 Flash fallback audio plus Mayura-translated coach feedback and a visible fallback notice instead of pretending parity.
- **Feedback themes for Team Sarvam:** add clipping warnings/metadata (`peak_dbfs`, `clipped_samples`) since `<shout>` hits `0.0 dBFS` with `warnings: []`; document per-voice `[COUGH]` reliability; add or document regional `suspense` parity; clarify that Dictate `corrections[]` is custom vocabulary, not self-correction; expose Prism/Mayura request IDs and realistic latency guidance; reduce Mayura code-mixing in safety debriefs; improve Extract `bbox_norm` coverage and textless poster inference; add hazard-specific guardrails/examples for 105B reasoner/coach.

## 8. Honest limitations

- **Demo video is pending.** The README and this pack carry a clearly marked placeholder until the ≤ 2:30, 1080p, NDA-clean video is uploaded and linked.
- **Some request IDs are pending.** Prism and Mayura responses returned `request_id: null` in the spike; Saaras has only a mocked fallback test; 105B has a committed reasoner request ID (`20261228_f492ea73-97bc-4661-94e8-ac1eeaa6a021`) but its fallback-coach live request ID is still pending. Latency/status evidence exists for Prism and Mayura, and all pending items are listed in `docs/submission/request-id-evidence.md`.
- **Live telemetry is partial.** Prism/Mayura request IDs are null in live rows, and only some live calls are persisted; the Beta Lab mixes seeded spike fixtures with live rows.
- **Vercel ephemeral storage.** SQLite, uploads, and custom audio cache live in `/tmp/aapdadrill` on Vercel and can reset across function instances; local runs use `data/`.
- **Live response latency.** End-to-end respond calls in live mode measured roughly `6–13 s` in live probes (including debrief audio), not instant.
- **Regional parity gap.** Only `hi/en/ta/bn` have `suspense` voices; the other 7 languages use Bulbul v4 Flash fallback audio with a visible notice.
- **Cough evidence is automated.** `[COUGH]` yield is measured by duration delta, breathy-segment count, and transient count against controls, plus bundled WAVs for human audition; there is no large human listening panel.
- **Mayura code-mixing.** Hindi/Gujarati safety debriefs retain some English words (`Call unclear`, `user`, `steps`, `Hint`, `stove`, `gas knob off`).
- **Textless poster inference improved but still has no bboxes.** In the adversarial suite, the pan-fire pictogram returned title "Grease fire" and water-blocking rules, but 0 `bbox_norm` regions and required human confirmation; an earlier textless probe returned generic building-fire rules.
- **Adversarial suite scope.** One live run on 2026-12-28 against the in-process FastAPI app (not the deployed Vercel URL); `human_corrected` is not a claim that Extract failed; `detect_contradictions` is a suite-side heuristic not wired into the app; `backend/sarvam_extract.py:has_negation` does not recognize Romanized Hindi negations (`mat`/`nahi`/`na`/`bina`); DO/DON'T contradictions are not surfaced by `negation_warnings`; Prism `request_id` remained `null`.
- **Shield scope is preflight only.** The TTS preflight shield is a syntax/format/budget guard, not a semantic safety check; its live evidence is one take per trap on `varun_en_suspense` / `en-IN`, and tag-spoken detection is inferred from Dictate transcripts.
- **Visual contrast is automated acoustic metrics.** No human MOS or blind listening panel; different speakers per model (`shubh_enhi_ads` vs `varun_en_suspense`/`mukul_hi_suspense`); F0 and cough-like transient counts are heuristics; only `en-IN` and `hi-IN` were rendered.
- **Demo defaults.** The default coordinator PIN is a demo value; set a non-default `COORDINATOR_PIN` in production. There is no rate limiting yet.
- **Solo build, no large user study.** AapdaDrill is a solo submission; the feedback is a structured technical spike, not a large-scale user study.
- **Simulation only.** AapdaDrill is a training simulation, not a substitute for certified emergency training. Follow certified local emergency protocols and dial `112` in any real emergency.

## 9. Links

- **Live demo:** https://aapdadrill.vercel.app
- **Repo:** https://github.com/sagarrathi16/aapdadrill
- **Beta feedback:** https://github.com/sagarrathi16/aapdadrill/blob/main/BETA_FEEDBACK.md
- **Request-ID evidence:** https://github.com/sagarrathi16/aapdadrill/blob/main/docs/submission/request-id-evidence.md
- **Spike report:** https://github.com/sagarrathi16/aapdadrill/blob/main/docs/spike-results.md
- **Pitch & demo script:** https://github.com/sagarrathi16/aapdadrill/blob/main/docs/go-to-market/pitch-and-demo.md
- **TTS preflight shield:** https://github.com/sagarrathi16/aapdadrill/blob/main/docs/BETA_SHIELD.md
- **Visual contrast:** https://github.com/sagarrathi16/aapdadrill/blob/main/docs/VISUAL_CONTRAST.md
- **Adversarial poster suite:** https://github.com/sagarrathi16/aapdadrill/blob/main/docs/ADVERSARIAL_POSTERS.md
- **Social posts pack:** https://github.com/sagarrathi16/aapdadrill/blob/main/docs/posts/social-posts.md

## 10. Pre-submit checklist (manual)

- [ ] Upload the ≤ 2:30, 1080p, NDA-clean demo video; run `python scripts/nda_guard.py`; paste the URL into README, this pack, and the site update form.
- [ ] Check Discord `#rules` / announcements for the final submission form, team form, cutoff, and how `shipped` is awarded.
- [ ] Submit the final submission before `2026-12-30 00:00 IST` (target Dec 29 ~20:00 IST; reviews stop 12 AM–8 AM IST).
- [ ] Submit the site update form with stage `shipped` (copy in `docs/posts/social-posts.md`).
- [ ] Post 5 times on Dec 28 and 5 times on Dec 29; add each post link to the official wall/post form.
- [ ] Commit on the public repo on Dec 29 IST (day-5 streak).
