# Submission Readiness & Compliance Checklist — **AapdaDrill (`आपदा ड्रिल`)**

**Event:** Sarvam Year-End Hackathon (`2026-12-25T00:00:00+05:30` – `2026-12-30T00:00:00+05:30`)  
**Locked Track:** **Track 09 — Beta Testers (`Early Exclusive Access`)**  
**Registered Participant:** `Sagar Rathi` (solo)  
**Last updated:** 2026-12-29

---

## 1. Strict Beta NDA & Secret Hygiene (`MANDATORY`)

- [x] **Confidential Model ID & Preview URL Zero-Leak Gate:** `python scripts/nda_guard.py` passes with `0 leaks` across source, docs, fixtures, compiled `frontend/dist/`, and git history (verified 2026-12-28).
- [x] **Runtime-Only Config:** `$SARVAM_API_KEY`, `$SARVAM_TTS_MODEL`, and optional `$SARVAM_PREVIEW_DOCS_HOST` live only in untracked `.env` / host secrets (`.env.example` uses placeholders).
- [x] **Public Attribution Rule:** README, `BETA_FEEDBACK.md`, `docs/submission/*`, `docs/posts/social-posts.md`, UI, and demo script use only **"Sarvam's latest TTS model"**.
- [ ] **Before every post / video / push (recurring manual gate):** re-run `python scripts/nda_guard.py` and confirm `0 leaks`.

---

## 2. Eligibility, Streak & Portal Submission Checklist (`Dec 26–29`)

- [x] **Hour 0–4 Provisioning & Physics Spike:** `LOCK_AAPDADRILL`; all gates true; 12-clip `[COUGH]`/`<shout>`/Dictate/Extract/Prism/Mayura spike logged in `docs/spike-results.md` and `BETA_FEEDBACK.md`.
- [ ] **Daily Leaderboard Updates (`#update`):**
  - [x] **Dec 26 (Started):** public repo + `nda_guard.py` + Hour 0–4 spike telemetry.
  - [x] **Dec 27 (Building):** live deployed SPA + pre-audited drills + Document AI verify gate + Dictate/Prism.
  - [ ] **Dec 28 (Building) (manual — Sagar):** submit `#update` + 5 posts (copy in `docs/posts/social-posts.md`); Tally feedback already submitted (`cp=10`).
  - [ ] **Dec 29 (Shipped — submit BEFORE `20:00 IST`) (manual — Sagar):** final README + live URL + ≤ 2:30 1080p NDA-clean video + `shipped` update + 5 posts; confirm Track 09 lock.
- [x] **Honest Product Checkboxes Only:** 7 tiles checked — Sarvam 105B, Sarvam Prism, Saaras, Bulbul, Mayura / Sarvam Translate, Dictate, Document AI — all wired in code; no unchecked/unwired tiles.

---

## 3. Repository Polish & Final Safety Gate

- [x] **GitHub Meta:** repo description, homepage live link, and topics set (`sarvam-year-end-hackathon`, `sarvam-ai`, `beta-testers`, `safety-tech`, `voice-ai`).
- [x] **Atomic Commits:** 26+ cohesive commits spanning Dec 26–29.
- [x] **Top of `README.md`:** plain-English 1-liner + live demo link + judge 60-second tour + CI badge + hero screenshot + clickable `BETA_FEEDBACK.md` + request-ID evidence table + demo video link (`docs/assets/demo.mp4`, 2:21, 1080p, NDA-clean).
- [x] **Adversarial `pytest`:** `224 passed` pytest + `7 passed` frontend (`npm test`) covering unverified poster `409`, stale `TOCTOU rule_hash` `409`, coordinator auth `403`, deterministic `"water"` block, raw PCM clipping check, Dictate `transcript`/`text` backtrack diff + no trailing slash + Odia `od-IN` -> `or-IN` mapping, `New Drill` audit isolation, TTS preflight shield, visual contrast metrics, adversarial poster verify-gate suite, 11-language panic matrix, untagged control, Dictate benchmark, NDA guard, Vercel serving, Vercel data-URL recovery, live telemetry rows, rate limiting, and default-PIN warning.
- [x] **NDA guard:** `python scripts/nda_guard.py` → `0 leaks`; CI runs pytest + NDA guard + frontend build + compiled-bundle NDA guard.
- [x] **Demo video:** `docs/assets/demo.mp4` — 2:21, 1080p, NDA-clean, real live UI captures and Sarvam TTS audio, captions burned in; linked in README, `docs/submission/final-submission.md`, and the site update-form copy (paste the GitHub URL into the form).
- [x] **License:** MIT `LICENSE` added (2026-12-28).

---

## 4. Track 09 Evidence Pack

- [x] **Request-ID evidence table:** [docs/submission/request-id-evidence.md](request-id-evidence.md) covers all 7 products with exact request IDs / Extract job IDs, latency, warnings, and artifact links; live IDs captured for Prism (`20261228_580d1da0-cb07-4b48-923b-1e42779f3f94`), Mayura (`20261228_841b99b3-cef1-4e7f-9805-db66b3945e07`), debrief TTS (`20261228_2eb8dc88-747e-4e09-ac34-84f838245912`), Odia Dictate (`20261228_d3a04219-cc3e-455d-bba4-101ffaf28523`), Saaras v4 (20 benchmark calls), and the 105B fallback coach (`20261228_69285ed8-1034-4f96-a4f9-c3fbf1e7dc06`); remaining pending items (spike probes with null IDs, optional live Saaras degraded path) are marked **pending** with what is needed; 105B reasoner ID is committed.
- [x] **11-language panic matrix:** [docs/PANIC_MATRIX.md](../PANIC_MATRIX.md) — 88 TTS + 88 Dictate clips; `[COUGH]` tag `33/33` latest vs `0/33` Flash; DSP evidence `32/33` vs `15/33` Flash baseline; raw clipping `12/33` vs `9/33`; Odia `od-IN` `400` -> `or-IN` `200`.
- [x] **Untagged control:** [docs/UNTAGGED_CONTROL.md](../UNTAGGED_CONTROL.md) — 24 clips / 12 pairs; mean duration delta `+3.43 s`; breathy `8/12`; cough-like transient `10/12`; strong transient `12/12`; spoken tag words `0/12`; blind 5-listener panel kit ready, human ratings pending.
- [x] **Dictate benchmark:** [docs/DICTATE_BENCHMARK.md](../DICTATE_BENCHMARK.md) — 20 rushed utterances; cleaned-text recovery `8/20` (`40.0%`), raw `0/20`, Saaras `0/20`; English `3/3`, Hinglish `5/10`, Hindi/Tamil/Bengali `0/7`; `corrections[]` `0/20`; Dictate p50 `7.1 s` / p95 `14.0 s`.
- [x] **Break → fix → prove shield:** [docs/BETA_SHIELD.md](../BETA_SHIELD.md) — `6/6` raw vs `5/6` shielded traps, raw tag words spoken in `2` traps vs `0` shielded, shield avg `56.16 µs`.
- [x] **Visual contrast artifact:** [docs/VISUAL_CONTRAST.md](../VISUAL_CONTRAST.md) — same-line Flash vs latest TTS (`en-IN`: `1.96×` longer, `+73.9 Hz` median pitch, `-101.1 wpm` pace; `hi-IN`: `1.69×`, `+151.6 Hz`, `2.48×` F0).
- [x] **Adversarial poster verify-gate suite:** [docs/ADVERSARIAL_POSTERS.md](../ADVERSARIAL_POSTERS.md) — `10/10` posters passed, `140/140` invariant slots, `10/10` dangerous actions blocked.
- [x] **Live telemetry, rate limits & Vercel data-URL recovery:** live Prism/Mayura/debrief TTS/Odia Dictate rows persisted with request IDs; Beta Lab labels **Live this instance** vs **Seeded spike fixtures**; upload `3/10 min`, verify/respond/dictate `10/min` per instance (`429` + `Retry-After`); custom audio + poster thumbnail data URLs survive fresh Vercel instances.
- [x] **Final submission pack:** [docs/submission/final-submission.md](final-submission.md) with problem statement, track 09, project description, live/repo links, demo video link, teammates (Sagar Rathi, solo), what was built, Sarvam products used, beta feedback summary, and honest limitations (rate limiting shipped; Dictate recovery calibrated to `8/20`).
- [x] **Social posts pack:** [docs/posts/social-posts.md](../posts/social-posts.md) with 5 posts for Dec 28 + 5 for Dec 29, verified numbers/request IDs, media suggestions, hashtags, wall-link notes, and the `shipped` site update-form copy.
- [x] **BETA_FEEDBACK.md v2:** [BETA_FEEDBACK.md](../../BETA_FEEDBACK.md) regenerated via `scripts/export_beta_feedback.py` with panic matrix, untagged control, Dictate benchmark, visual contrast/adversarial summary, live telemetry/rate limits/Vercel finding, failure modes, latency distribution, cost estimate, and recommendations to Team Sarvam.

---

## 5. Final Submission & Manual Actions

- [ ] **Check Discord `#rules` / announcements (manual — Sagar)** for the final submission form, team form, cutoff, and how `shipped` is awarded.
- [ ] **Submit the final submission (manual — Sagar, Discord-only)** before `2026-12-30 00:00 IST`; target Dec 29 ~20:00 IST. Use the copy-paste block in [final-submission.md](final-submission.md).
- [ ] **Submit the site update form (manual — Sagar)** with stage `shipped` (copy in [social-posts.md](../posts/social-posts.md)).
- [ ] **Post 5× Dec 28 + 5× Dec 29 (manual — Sagar)** and add each live post URL to the official wall / post form.
- [ ] **Commit on the public repo on Dec 29 IST (manual — Sagar)** (day-5 streak).
- [ ] **Set a non-default `COORDINATOR_PIN` (manual — Sagar)** in Vercel project settings; `/api/health` now warns while the public demo default is in use.
