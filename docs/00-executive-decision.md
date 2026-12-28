# Executive Decision — Sarvam Year-End Hackathon (`2026` · Fresh Track 09 Selection)

> **Historical planning document (pre-build). Shipped state and verification: [README.md](../README.md).**

## 1. Decision Summary
- **Recommended Primary Entry:** **`AapdaDrill` (`आपदा ड्रिल`)** (*"Turn any office, hostel, or kitchen safety poster into a 60-second voice emergency drill with realistic shouted panic and smoke coughs so you practice making the right call before the clock runs out."*)
- **Target Track:** **Track 09 — Beta Testers (`Early Exclusive Access`)**
- **Why We Pivoted Twice Cleanly Before Coding:**
  1. `SahiLoad` (`Track 02: Hit the Gym`) retired after Dec 26 `13:30 IST` showed Track 02 surged to `27` repos (`mudracoach`, `yogai 40`, `no-excuses 39`, `prana 33`) and Sagar received official Track 09 Beta access.
  2. Initial Track 09 candidate `Sannata` (warden-escape stealth game) was rejected immediately at Gate E (`"wtf ai helping to escape warden"` — failing the **15-Second Adult-Credibility & Owner Test**).
  3. Fresh 10-concept generation (`B01`–`B10`) + verified **`469`-repo GitHub collision sweep (`task-7607`)** eliminated `PanelCoach`/`InterviewIQ` clones (`B01`), `Chitthi` clone (`B03`), `GullyLingo` clone (`B06`), `Debate Arena` clone (`B09`), and fragile `Flash`-replicable or ungrounded pitches (`B02`, `B04`, `B08`), crowning **`B05 AapdaDrill` (`9 / 12` pts)** with **`B10 Sukhan` (`7 / 12` pts)** as clean Hour-4 fallback!
- **Strict Beta NDA Policy:** Model string lives solely in server `.env` (`SARVAM_TTS_MODEL`) + `scripts/nda_guard.py`; UI, docs, README, social posts, and demo video refer strictly to **"Sarvam's latest TTS model"**.
- **Status:** **HALTED AT GATE E** — Zero application code written. All 16 lean Principal deliverables audited (`engineering/final-red-team-review.md` = `GO FOR HOUR 0–4 SPIKE`).

---

## 2. Fresh 4-Agent Competitive Ballot (`B01`–`B10` · Verified Against `469` GH Repos)

| Rank | Candidate | Judging Panel Analyst | Sponsor Tech Analyst | Idea Scorecard Evaluator | Red Team Challenger | **Total Points (`Max 12`)** | Final Status |
|---:|---|---|---|---|---|---:|---|
| **#1** | **`B05` AapdaDrill** *(60s Safety-Poster Voice Emergency Drill)* | **1st (`3 pts`)** | 3rd (`1 pt`) | **1st (`3 pts`, `4.40/5`)** | 2nd (`2 pts`) | **`9 / 12` pts** | **SELECTED PRIMARY (0 `NO-GO`, 4/4 votes)** |
| **#2** | **`B10` Sukhan** *(Classical Verse Delivery & Waqfa Studio)* | `0` (`4th`) | 2nd (`2 pts`) | 2nd (`2 pts`, `4.40/5`) | **1st (`3 pts`)** | **`7 / 12` pts** | **HOUR-4 AUTOMATIC FALLBACK** |
| **#3** | **`B07` SahajBoli** *(SwarSetu renamed · `</whisper>` Soft Onset)* | 3rd (`1 pt`) | **1st (`3 pts`)** | `0` (`4th`, `3.80/5`) | 3rd (`1 pt`) | **`5 / 12` pts** | **3rd (Gated on Hour-2 `</whisper>` slope)** |
| **#4** | **`B08` VarnanAD** | 2nd (`2 pts`) | `0` | `0` (`3.60/5`) | **`NO-GO` (`0`)** | `2 / 12` pts | **ELIMINATED (No MP4 vision model)** |
| **#5** | **`B04` HaqBol** | `0` | `0` | 3rd (`1 pt`, `4.20/5`) | **`NO-GO` (`0`)** | `1 / 12` pts | **ELIMINATED (`<angry>` 7/16 & Flash parity)** |
| **—** | *`B01 MockPanel`, `B02 KathaMap`, `B03 Chitthi`, `B06 BoliBridge`, `B09 DoPaksh`* | `0` | `0` | `0` | `0` (`NO-GO`) | `0 / 12` pts | **ELIMINATED (`469`-GH Clones / `Flash` parity)** |

---

## 3. Why **`AapdaDrill`** Contends Strongly in Track 09 Without Past Traps
1. **100% Adult-Credible, Zero-Overlap 5-Second Hook (`0 / 469` Clones):** Toggling **`Flash Mode`** plays a calm airline-style reading of a grease-fire emergency (`<3s` failure!), whereas **`Sarvam's latest TTS model`** erupts in `<fear><shout>` (`16/16` reliability!) + pre-audited smoke `[COUGH]`.
2. **True `6`-Primitive Sarvam Architecture (Every Product Load-Bearing):** Pairs **`Document AI Extract`** (`bbox_norm` poster safety rules + Human Verify Gate) + **`Sarvam Dictate`** (hurried panic speech backtracks parsed via raw `transcript` vs cleaned `text`) + **`Sarvam Prism`** (`44ms` SOP scoring backed by deterministic lethal blocklist) + **`Saaras v4`** + **`Mayura` -> `Bulbul v4 Flash`** (`11`-lang calm debrief + counterfactual).
3. **Unclaimed `BETA_FEEDBACK.md` Value:** Publishes (a) empirical multi-take `[COUGH]` success rates across `hi/en/ta/bn` `suspense` voices, (b) raw `<shout>` `0.0 dBFS` sample clipping matrix before `-1.0 dBTP` mastering, (c) `Dictate` recovery accuracy under panicked Hinglish speech, and (d) transparent `gu/mr/te/kn/pa/ml/od` `suspense` parity matrix—complete with unmodified `request_id`s & `warnings`.
4. **Hardened Safety & Zero-Echo UX:** Pre-verified NDMA drills (`0ms` countdown lag), mandatory `UNVERIFIED -> VERIFIED` poster rule lock (`TOCTOU rule_hash 409`), `Push-to-Call` mic button auto-pausing drill audio + 1-tap fallback, coordinator PIN `403`, append-only audit logs, and `scripts/nda_guard.py`.

---

## 4. Gate E Sign-Off Request Before Parallel Hour 0–4 Spike
Review [implementation-plan.md](implementation-plan.md) and confirm:
1. **Primary & Backup Lock:** Approve **`AapdaDrill` (`Track 09: Beta Testers`)** — with automatic Hour-4 promotion of **`#2 Sukhan`** if Spike A finds `[COUGH]` `<50%` multi-take yield or bad `<shout>` distortion across verified `suspense` voices?
2. **Ready for Hour 0–4 Spike (`Dec 26` Night Commit):** Confirm `$SARVAM_API_KEY` and confidential `SARVAM_TTS_MODEL` are ready for `.env` so we test Spike A + Spike B immediately and push **Day 1 (`Dec 26`) repo + `#started` update tonight**!
