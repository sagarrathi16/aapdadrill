# Submission Readiness & Compliance Checklist — **AapdaDrill (`आपदा ड्रिल`)**

**Event:** Sarvam Year-End Hackathon (`2026-12-25T00:00:00+05:30` – `2026-12-30T00:00:00+05:30`)  
**Locked Track:** **Track 09 — Beta Testers (`Early Exclusive Access`)**  
**Registered Participant:** `Sagar Rathi` (`saga•••808@gmail.com` · slug `OFXDpemtKntx` · verified Beta email invite)

---

## 1. Strict Beta NDA & Secret Hygiene (`MANDATORY`)
- [ ] **Confidential Model ID & Preview URL Zero-Leak Gate:** Run `python scripts/nda_guard.py` before every commit, deploy, and video upload -> **`0 matches`** across Python/TS code, markdown, `BETA_FEEDBACK.md`, screenshots, git history, and `dist/`.
- [ ] **Runtime-Only Config:** `$SARVAM_API_KEY` and `$SARVAM_TTS_MODEL` stored ONLY in untracked `.env` and host secrets manager (`.env.example` uses `SARVAM_TTS_MODEL=your-beta-tts-model-id`).
- [ ] **Public Attribution Rule:** Every README section, UI badge, X/LinkedIn post, Tally note, and YouTube script refers strictly to **"Sarvam's latest TTS model"**.

---

## 2. Eligibility, Streak & Portal Submission Checklist (`Dec 26–29`)
- [ ] **Hour 0–4 Provisioning & Physics Spike:** Verify `$SARVAM_API_KEY` + `$SARVAM_TTS_MODEL` return `200`, log `/text-to-speech/stream` status (`200` vs `400`), run 12-clip `AapdaDrill` `[COUGH]`/`<shout>`/`Dictate`/`Extract`/`Prism` check + 12-clip `Sukhan` fallback readiness check.
- [ ] **4 Consecutive Daily Leaderboard Updates (`#update`):**
  - [ ] **Dec 26 (Started):** Public GitHub repo w/ `nda_guard.py` + Hour-0–4 spike telemetry -> submit `#update` + Post #1 BEFORE midnight IST!
  - [ ] **Dec 27 (Building):** Live deployed AapdaDrill SPA + pre-audited drills + `Document AI` poster Verify Gate + `Dictate`/`Prism` -> submit `#update` w/ live URL + Post #2.
  - [ ] **Dec 28 (Building):** Multi-voice `[COUGH]` & raw `<shout>` clipping telemetry (`BETA_FEEDBACK.md`) + `11`-lang debrief + CI badge + **Tally Feedback (`https://tally.so/r/EqK2bo`, `+10` pts)** -> submit `#update` + Post #3.
  - [ ] **Dec 29 (Shipped — Submit BEFORE `20:00 IST`):** Final polished README + live URL + `<2:30` `1080p` clean video -> submit `#update` (`shipped`) + Launch Post #4 + confirm Track 09 lock!
- [ ] **Honest Product Checkboxes Only:** Check strictly implemented products (`Document AI`, `Dictate`, `Sarvam Prism`, `Saaras`, `Bulbul`, `Mayura / Sarvam Translate` — zero unchecked/unwired tiles!).

---

## 3. Repository Polish & Final Safety Gate (`HACKATHON_LOSS_MEMORY.md` §5)
- [ ] **GitHub Meta:** Set repo `description`, `homepage` live link, and topics (`sarvam-year-end-hackathon`, `sarvam-ai`, `beta-testers`, `safety-tech`, `voice-ai`).
- [ ] **Atomic Commits:** Minimum `8–12` cohesive commits spanning Dec 26–29 (zero single-commit dumps!).
- [ ] **Top-20 Lines of `README.md`:** Plain-English 1-liner (`0` jargon) + `Live Demo` badge + `<2:30` Demo Video + passing CI badge + clickable **`BETA_FEEDBACK.md`** + crisp hero screenshot/GIF.
- [ ] **Adversarial `pytest` After Final Edit:** Unverified poster `409`, stale `TOCTOU rule_hash` `409`, coordinator auth `403`, deterministic `"water"` lethal block, raw PCM clipping check, `Dictate` `transcript/text` backtrack diff + no trailing slash, `New Drill` audit log isolation, `nda_guard` clean pass = `100%` passing.
- [ ] **Clean `< 2:30` Video Retake Check:** Clear voice playback, `Push-to-Call` echo-free mic capture, every proof tab opened live, `0` leaks.
