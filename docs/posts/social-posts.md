# Social Posts Pack — AapdaDrill (`आपदा ड्रिल`)

**Track 09: Beta Testers** · Sarvam Year-End Hackathon 2026  
**Cadence:** 5 posts on **Dec 28** + 5 posts on **Dec 29** (site post form: max 5/day, 4 pts/post).  
**NDA:** Every post uses only **"Sarvam's latest TTS model"**. Never write the confidential preview model string or preview docs host.  
**No placement claims:** No "Top 15", "#1", "guaranteed winner", or rank predictions. Every number below is from `BETA_FEEDBACK.md`, `docs/spike-results.md`, or `data/fixtures/*.json`.

## Posting rules & wall link

- **Required tags on every post:** `@SarvamForDevs`, `@SarvamAI`, `#SarvamYearEndHackathon`.
- **Site post form:** submit each post link at the hackathon site (post form requires the tags above; max 5 posts/day; 4 pts/post). Review SLA is ~3h; no reviews 12 AM–8 AM IST, so post the Dec 29 batch by ~20:00 IST.
- **Wall link:** after publishing each post, paste its live URL into the official wall / post form at https://www.sarvam.ai/year-end-hackathon/wall (posts close at 12 AM IST on Dec 30).
- **Before posting:** run `python scripts/nda_guard.py` (it scans this file too) and confirm the post copy has no confidential identifiers.
- **Media:** use only NDA-clean screenshots/clips from `docs/assets/` or a fresh screen recording of the live demo. Never show `.env`, terminal secrets, or preview docs.

---

## Dec 28 — 5 posts

### Dec 28 · Post 1 — Hook: flat TTS vs panic

**Hook:** A grease-fire drill read by flat TTS sounds like an airline announcement. Then switch to Sarvam's latest TTS model.

**Post copy:**
> Flat TTS reads a grease fire like an airline notice. Same words: Sarvam's latest TTS model is 1.96× longer, +73.9 Hz pitch, `<shout>` + `[COUGH]` + `<fear>`. AapdaDrill turns posters into 60s drills. https://aapdadrill.vercel.app @SarvamForDevs @SarvamAI #SarvamYearEndHackathon

**Verified evidence:** `[COUGH]` tag presence `12/12` across 12 takes (`hi/en/ta/bn` suspense voices); request_id `20261226_de97a5a7-24fe-4a65-a683-746b8274337d` (en-IN take 1, `2531.9 ms`, warnings `[]`); same-line contrast `en-IN` `1.96×` longer, `+73.9 Hz` median pitch, `-101.1 wpm` pace (`20261228_dbe575e5-0b5d-409e-90e8-b1831912163c` vs `20261227_0c92f2a7-afd9-4e96-8bb4-e3a3e93a170f`).

**Media suggestion:** 15-second screen recording of **Play alert** (flat Bulbul v4 Flash vs panic clip), or `docs/assets/drill.png` + `docs/assets/verdict.png`.

**Hashtags:** `#SarvamYearEndHackathon #BetaTesters @SarvamForDevs @SarvamAI`

**Wall link:** Paste the live post URL into https://www.sarvam.ai/year-end-hackathon/wall after publishing.

---

### Dec 28 · Post 2 — Raw `<shout>` clipping finding

**Hook:** We measured raw `<shout>` clipping across 12 takes. 9/12 hit 0.0 dBFS — and the API returned `warnings: []`.

**Post copy:**
> Raw `<shout>` clipping across 12 takes of Sarvam's latest TTS model: 9/12 hit 0.0 dBFS (max 3 samples) with `warnings: []`. AapdaDrill counts clipped samples and masters playback to -1.0 dBTP. Table in BETA_FEEDBACK.md. @SarvamForDevs @SarvamAI #SarvamYearEndHackathon

**Verified evidence:** `9/12` takes hit raw `0.0 dBFS`, max `3` clipped samples; request_id `20261226_25f2cf65-927a-4254-ad6b-8261a6eb4579` (en-IN take 2, 3 clipped samples, warnings `[]`); all mastered peaks `-1.0 dBTP`.

**Media suggestion:** Screenshot of the Beta Lab clipping matrix (`docs/assets/beta-lab.png`) or a before/after waveform of raw vs mastered audio.

**Hashtags:** `#SarvamYearEndHackathon #BetaTesters @SarvamForDevs @SarvamAI`

**Wall link:** Paste the live post URL into https://www.sarvam.ai/year-end-hackathon/wall after publishing.

---

### Dec 28 · Post 3 — Dictate panic self-correction

**Hook:** Panicked Hinglish: "पानी डालो। नहीं नहीं, wait। Metal lid से ढक दो..." — Sarvam Dictate cleaned the backtrack.

**Post copy:**
> Panicked Hinglish: "पानी डालो। नहीं नहीं, wait। Metal lid से ढक दो..." Sarvam Dictate cleaned it to "पानी डालो। Wait, metal lid से ढक दो..." AapdaDrill diffs raw `transcript` vs cleaned `text`, not `corrections[]`. In our 20-utterance benchmark, cleaned-text recovery was 8/20 (40%), so the card shows both and says confirm before acting. @SarvamForDevs @SarvamAI #SarvamYearEndHackathon

**Verified evidence:** request_id `20261226_f78db710-16bf-4c68-a8e7-25776322a6a2` (status `200`, `degraded: null`, `873.6 ms`); diff `Removed: नहीं नहीं, wait। Metal -> Added: Wait, metal`. English panic probe: `20261226_77cb3f27-8e6e-4ebf-a754-caca18b0c38d` (`1347.7 ms`). Benchmark: cleaned-text recovery `8/20` (`40.0%`), raw `0/20`, Saaras `0/20`; English `3/3`, Hinglish `5/10`, Hindi/Tamil/Bengali `0/7` (`docs/DICTATE_BENCHMARK.md`).

**Media suggestion:** 15-second clip of the Dictate recovery card in Beta Lab, or a screenshot of the raw vs cleaned transcript.

**Hashtags:** `#SarvamYearEndHackathon #BetaTesters @SarvamForDevs @SarvamAI`

**Wall link:** Paste the live post URL into https://www.sarvam.ai/year-end-hackathon/wall after publishing.

---

### Dec 28 · Post 4 — Document AI Extract + human verify gate

**Hook:** Upload a safety poster → Document AI Extract returns 10 bbox regions in 5.4–5.8 s. But the poster stays UNVERIFIED until a human confirms the rules.

**Post copy:**
> Upload a safety poster → Document AI Extract returns 10 `bbox_norm` regions in 5.4–5.8 s. AapdaDrill keeps it UNVERIFIED until a human confirms the rules, then locks the drill to a SHA-256 rule_hash. 3/3 posters completed. @SarvamForDevs @SarvamAI #SarvamYearEndHackathon

**Verified evidence:** `3/3` posters completed in `5.4–5.8 s`, `10` `bbox_norm` regions each; job IDs `01a2b1e9-3a55-7986-a337-6e75bbccbbd9`, `01a2b1e9-3a75-769c-864d-eb225d2ab151`, `01a2b1e9-3b7d-7b97-aef7-c3fcd1167706`; adversarial suite `10/10` posters passed, `140/140` invariant slots (`docs/ADVERSARIAL_POSTERS.md`).

**Media suggestion:** Screenshot `docs/assets/verify.png`, or a 15-second clip of upload → bbox highlights → verify gate → Start Drill unlocks.

**Hashtags:** `#SarvamYearEndHackathon #BetaTesters @SarvamForDevs @SarvamAI`

**Wall link:** Paste the live post URL into https://www.sarvam.ai/year-end-hackathon/wall after publishing.

---

### Dec 28 · Post 5 — Regional suspense parity + Mayura

**Hook:** Sarvam's latest TTS model has `suspense` voices for hi/en/ta/bn only. The other 7 languages get a visible Bulbul v4 Flash fallback — not fake parity.

**Post copy:**
> Sarvam's latest TTS model has `suspense` voices for hi/en/ta/bn only. AapdaDrill uses Bulbul v4 Flash fallback audio + Mayura-translated coach feedback for the other 7 languages, with a visible notice. Mayura: ur-IN 400. @SarvamForDevs @SarvamAI #SarvamYearEndHackathon

**Verified evidence:** `4` suspense languages (`hi/en/ta/bn`) vs `7` fallback languages (`gu/mr/te/kn/pa/ml/od`); Mayura `hi-IN` `886.0 ms`, `ta-IN` `884.7 ms`, `bn-IN` `1089.5 ms`, `ur-IN` `400` (`287.2 ms`); 11-language allowlist.

**Media suggestion:** Screenshot of the language selector / fallback notice, or `docs/assets/mobile.png`.

**Hashtags:** `#SarvamYearEndHackathon #BetaTesters @SarvamForDevs @SarvamAI`

**Wall link:** Paste the live post URL into https://www.sarvam.ai/year-end-hackathon/wall after publishing.

---

## Dec 29 — 5 posts

### Dec 29 · Post 6 — Shipped: live demo + repo

**Hook:** Shipped AapdaDrill for Track 09 Beta Testers: turn any safety poster into a 60-second voice emergency drill.

**Post copy:**
> Shipped AapdaDrill for Track 09: any safety poster becomes a 60s voice emergency drill. 7 Sarvam products, 11 languages, SOP verify gate, 10/10 adversarial posters held, 224 pytest + 7 frontend tests, NDA guard 0 leaks. https://aapdadrill.vercel.app @SarvamForDevs @SarvamAI #SarvamYearEndHackathon

**Verified evidence:** `224` pytest + `7` frontend tests passed; `python scripts/nda_guard.py` → `0 leaks`; `7` product tiles; `3` built-in drills; live URL returns `200`; shield `6/6` raw vs `5/6` shielded traps, raw tag words spoken in `2` traps vs `0` shielded (request IDs `20261228_0bcaf48d-6900-47a0-aac2-71fd87ff17c5` / `20261228_82895765-1048-4271-af92-36e08b6e1484`); adversarial suite `10/10` posters, `140/140` invariant slots.

**Media suggestion:** Hero screenshot `docs/assets/hero.png` or a 30-second screen recording of the live demo.

**Hashtags:** `#SarvamYearEndHackathon #BetaTesters @SarvamForDevs @SarvamAI`

**Wall link:** Paste the live post URL into https://www.sarvam.ai/year-end-hackathon/wall after publishing.

---

### Dec 29 · Post 7 — Beta feedback summary + honest caveat

**Hook:** 12/12 `[COUGH]` tag presence, 8/12 duration delta, 5/12 breathy evidence. We publish all three numbers — and the caveat.

**Post copy:**
> 12/12 `[COUGH]` tag presence in 12 takes of Sarvam's latest TTS model, 8/12 duration delta vs controls, 5/12 breathy evidence. Tag presence ≠ audible cough, so AapdaDrill publishes all three numbers + WAVs. BETA_FEEDBACK.md. @SarvamForDevs @SarvamAI #SarvamYearEndHackathon

**Verified evidence:** `12/12` tag presence, `8/12` duration delta, `5/12` breathy evidence; isolated `[COUGH]` clips `1.36 s`, `1.04 s`, `1.84 s`, `1.68 s`; request_id `20261226_74ac51db-93d4-45e3-af64-6ddae13c7449` (ta-IN take 2, duration delta `3.68 s`, warnings `[]`).

**Media suggestion:** Screenshot of the `[COUGH]` yield table in Beta Lab (`docs/assets/beta-lab.png`).

**Hashtags:** `#SarvamYearEndHackathon #BetaTesters @SarvamForDevs @SarvamAI`

**Wall link:** Paste the live post URL into https://www.sarvam.ai/year-end-hackathon/wall after publishing.

---

### Dec 29 · Post 8 — Safety design: deterministic blocklist

**Hook:** An LLM should never be the last line of defense on a grease fire. AapdaDrill's deterministic blocklist overrides Prism.

**Post copy:**
> An LLM shouldn't be the last line of defense on a grease fire. AapdaDrill runs Sarvam Prism, then a deterministic `critical_donts` blocklist overrides any "pour water" reflex. Unverified posters 409; PIN edits 403. 224 pytest + 7 frontend tests. @SarvamForDevs @SarvamAI #SarvamYearEndHackathon

**Verified evidence:** Prism safe probe `130.2 ms` (`partial_missing_step` `0.782`), danger probe `119.9 ms` (`critical_violation` `0.970`), live Prism request ID `20261228_580d1da0-cb07-4b48-923b-1e42779f3f94` (`safe_correct`, prob `0.9644`, `2846.2 ms`); blocklist keys `water_on_grease_fire`, `water_on_electrical`, `touch_live_wire`, `give_water_choking`, `carry_burning_pan`; `409` unverified/stale/duplicate and `403` PIN tests.

**Media suggestion:** Screenshot `docs/assets/verdict.png`, or a 15-second clip of "pour water" → `CRITICAL HAZARD`.

**Hashtags:** `#SarvamYearEndHackathon #BetaTesters @SarvamForDevs @SarvamAI`

**Wall link:** Paste the live post URL into https://www.sarvam.ai/year-end-hackathon/wall after publishing.

---

### Dec 29 · Post 9 — 11-language coverage + fixture request ID

**Hook:** 11 languages for grease fire, 10 for choking, 9 for electrical panel — with a 2-second siren and a 60-second clock.

**Post copy:**
> 11 languages for grease fire, 10 for choking, 9 for electrical panel. Every drill: 2s siren + alert-only panic clip from Sarvam's latest TTS model, then a 60s clock. No mic? Tap a SOP card or type. https://aapdadrill.vercel.app @SarvamForDevs @SarvamAI #SarvamYearEndHackathon

**Verified evidence:** `11/10/9` language coverage; fixture panic request_id `20261227_0c92f2a7-afd9-4e96-8bb4-e3a3e93a170f` (grease-fire en-IN, `2223.5 ms`, warnings `[]`); `2.0 s` siren.

**Media suggestion:** 15-second clip switching languages, or `docs/assets/mobile.png`.

**Hashtags:** `#SarvamYearEndHackathon #BetaTesters @SarvamForDevs @SarvamAI`

**Wall link:** Paste the live post URL into https://www.sarvam.ai/year-end-hackathon/wall after publishing.

---

### Dec 29 · Post 10 — Final call: live demo + BETA_FEEDBACK.md

**Hook:** Every number in AapdaDrill traces to a request_id or Extract job ID. Try the 60-second drill and read the beta feedback.

**Post copy:**
> Every number in AapdaDrill traces to a request_id or Extract job ID — pending ones marked honestly. Try the 60s drill: https://aapdadrill.vercel.app. Beta feedback in the repo: https://github.com/sagarrathi16/aapdadrill @SarvamForDevs @SarvamAI #SarvamYearEndHackathon

**Verified evidence:** `12` multi-take + `8` control/cough-only + `9` Bulbul v4 Flash request IDs; `6` shield pairs (`12` request IDs); `2` same-line contrast Flash IDs; `10` adversarial Extract job IDs; `3` Extract job IDs; `2` Dictate probes + live Odia Dictate `20261228_d3a04219-cc3e-455d-bba4-101ffaf28523`; 88-clip panic matrix + 24-clip untagged control + 20-utterance Dictate benchmark (request IDs in `docs/PANIC_MATRIX.md`, `docs/UNTAGGED_CONTROL.md`, `docs/DICTATE_BENCHMARK.md`); live Prism `20261228_580d1da0-cb07-4b48-923b-1e42779f3f94`, Mayura `20261228_841b99b3-cef1-4e7f-9805-db66b3945e07`, debrief TTS `20261228_2eb8dc88-747e-4e09-ac34-84f838245912`; `1` 105B reasoner ID (`20261228_f492ea73-97bc-4661-94e8-ac1eeaa6a021`) + live 105B fallback-coach ID (`20261228_69285ed8-1034-4f96-a4f9-c3fbf1e7dc06`, `3168.8 ms`); pending: spike probes with null IDs, optional live Saaras degraded path. Provisioning probe `20261226_b71d0f67-73b5-41bd-9669-7919f5778f2c` (`1423.8 ms`).

**Media suggestion:** Screenshot of the README judge tour / request-ID table, or a 20-second screen recording of the live demo.

**Hashtags:** `#SarvamYearEndHackathon #BetaTesters @SarvamForDevs @SarvamAI`

**Wall link:** Paste the live post URL into https://www.sarvam.ai/year-end-hackathon/wall after publishing.

---

## Site update-form copy — "shipped" update

> The site update form is for leaderboard points only; the final submission is Discord-only. See `docs/submission/final-submission.md` for the final submission block.

| Field | Value |
|---|---|
| **Stage** | `shipped` |
| **Registered email** | `[your registered hackathon email]` |
| **Public GitHub repo** | `https://github.com/sagarrathi16/aapdadrill` |
| **Products used (check 7)** | Sarvam 105B, Sarvam Prism, Saaras, Bulbul, Mayura / Sarvam Translate, Dictate, Document AI |
| **Live link** | `https://aapdadrill.vercel.app` |
| **Demo video** | `https://github.com/sagarrathi16/aapdadrill/blob/main/docs/assets/demo.mp4` (2:21, 1080p, NDA-clean) |
| **Your name** | Sagar Rathi |
| **Team name** | AapdaDrill (solo) |
| **Discord username** | `[Sagar's Discord username]` |

**Update text (copy-paste):**

> Shipped AapdaDrill: turn any safety poster into a 60-second voice emergency drill. 7 Sarvam products wired (Sarvam's latest TTS model, Bulbul v4 Flash, Dictate, Prism, Document AI Extract, Mayura, 105B fallback coach), 11-language drills, human SOP verify gate, deterministic safety blocklist, TTS preflight shield, same-line visual contrast artifact, 10/10 adversarial poster verify-gate suite, 11-language panic matrix (88 TTS + 88 Dictate), 24-clip untagged control, 20-utterance Dictate benchmark, live telemetry rows, rate limits, 224 pytest + 7 frontend tests, NDA guard 0 leaks. Live demo: https://aapdadrill.vercel.app · Repo: https://github.com/sagarrathi16/aapdadrill · Demo video: https://github.com/sagarrathi16/aapdadrill/blob/main/docs/assets/demo.mp4 · Beta feedback: https://github.com/sagarrathi16/aapdadrill/blob/main/BETA_FEEDBACK.md

**Before submitting the update:**

- [x] Demo video shipped (`docs/assets/demo.mp4`, 2:21, 1080p, NDA-clean) and linked in README + `docs/submission/final-submission.md`; paste the GitHub URL into the form.
- [ ] Run `python scripts/nda_guard.py` and confirm `0 leaks`.
- [ ] Confirm the 7 checked products match the wired code paths (no extra tiles).
- [ ] Submit before the review window closes; target Dec 29 ~20:00 IST.
