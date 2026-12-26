# Event Rules, Tracks & Operational Mechanics — Sarvam Year-End Hackathon (2026)

## 1. Event Identity & Timeline (`FACT` — Primary Source Verified)
- **Official Portal:** https://www.sarvam.ai/year-end-hackathon (FAQ: `/year-end-hackathon/faq`, Wall: `/year-end-hackathon/wall`)
- **Luma Event:** https://luma.com/b6qvpfh5 (`registration_availability: "sold-out"`; hosts: Aditya Chaudhary, Vinayak Gavariya)
- **Official Community & Support:** Discord `https://discord.com/invite/5rAsykttcs`; X/Twitter `@SarvamAI` & `@SarvamForDevs`; hashtag `#SarvamYearEndHackathon`
- **Hard Coding Window (verified verbatim in portal JS `T0`, `T1`, `T_CLOSE`):**
  - **Kickoff (`T0`):** `2026-12-25T00:00:00+05:30` (Dec 25, 2026, 12:00 AM IST)
  - **Hard Close (`T1` / `T_CLOSE`):** `2026-12-30T00:00:00+05:30` (Midnight between Dec 29 and Dec 30, 2026 IST)
  - **Current Remaining Window:** As of Dec 26, 2026 `14:30 IST`, **~81.5 hours remain** across 4 calendar build days (`Dec 26`, `Dec 27`, `Dec 28`, `Dec 29`).
- **Verification of User Eligibility & Beta Access (`FACT`):**
  - `Sagar Rathi` (`saga•••808@gmail.com`) is verified present in `/api/board` (`slug: OFXDpemtKntx`, `rank: null`, `stage: "none"`, `total: 0`).
  - Sagar received the official **Team Sarvam `Beta Testers` Early Exclusive Access email** (`media_1798272912826_21480b0f.png`), unlocking **"Sarvam's latest TTS model"** until **Dec 30**.
- **Team Size:** Solo or up to 4 members (`Label: Team name (optional, max 4)`).

---

## 2. CRITICAL NDA RULE — `Beta Testers` Track (`FACT` — Team Sarvam Email Verbatim)
From Team Sarvam's official Beta Testers access email:
> *"We encourage you to share your project, **but please don't share the model's name or this link. When you post, just call it "Sarvam's latest TTS model".**"*

**Mandatory Enforcement Across All Repos, Docs, Code, UI & Videos:**
1. Store the unreleased model string **exclusively inside local `.env`** (`SARVAM_TTS_MODEL`) and platform environment secrets (`Render`/`Railway`/host dashboard) — **NEVER commit `.env`**.
2. Publicly (README, UI labels, code comments, X/LinkedIn posts, YouTube video, and `BETA_FEEDBACK.md`) refer to the unreleased preview model **strictly as `"Sarvam's latest TTS model"`**.
3. Wire an automated **`scripts/nda_guard.py`** pre-commit & CI test that fails the build immediately if any file, commit, or built frontend asset contains the confidential model name or preview URL substring.

---

## 3. Official 9 Tracks & Prize Structure (`FACT`)
From portal `TRACKS` & FAQ: **"No 1st, 2nd or 3rd: each track has its own winner and a mystery reward. Each team can win one track."**

| Track ID | Track Name | Subhead | Official Prompt (Verbatim) | Operational Status |
|---|---|---|---|---|
| Track 01 | **Read More Books** | Resolution 01 | *"Build something that helps people read more and remember it."* | Open API access |
| Track 02 | **Hit the Gym** | Resolution 02 | *"Build a fitness or health habit app."* | Crowding surged to `27` GH repos by Dec 26 `13:30 IST`; prior `SahiLoad` paused |
| Track 03 | **Save More Money** | Resolution 03 | *"Build a tool that helps people spend smarter and save more."* | Open API access |
| Track 04 | **Learn a New Skill** | Resolution 04 | *"Build a tutor or practice app for learning something new."* | Open API access |
| Track 05 | **Stop Procrastinating** | Resolution 05 | *"Build an agent that gets everyday tasks done for you."* | Open API access |
| Track 06 | **Call Family More** | Resolution 06 | *"Build something that keeps people close to family and friends."* | Open API access |
| Track 07 | **Post More Online** | Resolution 07 | *"Share your hackathon build journey in the most engaging social post."* | Social-content prize |
| Track 08 | **Open Initiative** | Open Track · Your Idea | *"Have an idea that doesn't fit the other tracks? Build it here, using at least one Sarvam AI product."* | Crowded catch-all |
| **Track 09** | **Beta Testers** *(LOCKED)* | Special Track · Early Preview | *"Get super early exclusive access to unreleased Sarvam AI models before public launch. Push them to the limit, build creative apps or wild test harnesses, and share hands-on product feedback with the Sarvam team."* | **Verified unlocked for Sagar Rathi** |

---

## 4. Exact Submission Mechanics (`FACT` — Extracted from `uForm` & `pForm`)
- **Daily Update / Submission Form (`POST /year-end-hackathon/api/submit`):**
  - Required fields: `Registered email *`, `Public GitHub repo *` (`https://github.com/you/project`), `Products used *` (checked from 11 official tiles: `Sarvam 105B`, `Token Factory`, `Sarvam Prism`, `Saaras`, `Bulbul`, `Dictate`, `Mayura / Sarvam Translate`, `Document AI`, `Voice Agents`, `Content Studio`, `Cowork`). Note: for Beta TTS usage, check `Bulbul` only if `"Sarvam's latest TTS model"` + `Bulbul v4 Flash` are genuinely wired in code.
  - Optional (high-point) fields: `Live link` (`+10` pts), `Demo video` (`+10` pts), `Your name`, `Team name`, `Discord username`.
  - **Review SLA:** Human review runs `08:00 AM – 12:00 AM IST` (~3h turnaround). Overnight submissions queue for `08:00 AM IST`.
- **Social Post Form (`POST /year-end-hackathon/api/post`):**
  - Required tags: `@SarvamAI`, `@SarvamForDevs`, `#SarvamYearEndHackathon`. Cap: `4` pts/post, max `5`/day (`20` pts/day). **Must obey `"Sarvam's latest TTS model"` NDA rule on every post!**
- **Feedback Form (`cp`):** `https://tally.so/r/EqK2bo` — `+10` pts once when submitted with registered email containing genuine product feedback/bugs found while building (`Sannata`'s **Whisper & `</tag>` Leakage Atlas** feeds directly into both Tally and repo `BETA_FEEDBACK.md`).

---

## 5. Strategic Implications for This Pivot (`INFERENCE`)
1. **Why Track 09 (`Beta Testers`) Now Fits Best:** Track 09 is explicitly invitation-gated (`25` GitHub repos audited vs `469+` total recent repos), directly rewards creative showcasing *and* empirical product feedback (`Teen Dabbe qp=45`, `Indic-Break qp=44`, `ChaosVoice qp=43`, `Bulbul-Safe` teammates `43–45`), and plays to Sagar's verified exclusive early-preview access.
2. **Respect Track 09's Two Unforgiving Bars:** Because Day-1 leaders already published basic fuzzer/WER/round-trip suites (`ChaosVoice`, `TagCheck`, `Bulbul-Safe`), a late Track 09 entry wins ONLY by pairing **10-second emotional/playable magic** (`Teen Dabbe` lesson) with **genuinely unclaimed, request-ID-reproducible Beta telemetry**.
3. **Commit Cadence Starting Tonight (`Dec 26`):** Push a real Day-1 repo + working Hour-0–4 Sarvam acoustic spike + `started` leaderboard update tonight before midnight so all 4 remaining streak days (`Dec 26`, `27`, `28`, `29`) register cleanly.
