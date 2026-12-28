# Sarvam Year-End Hackathon (`Dec 25 – Dec 30, 2026`) — Fresh Track 09 (`Beta Testers`) Gate E Plan

> **Historical planning document (pre-build). Shipped state and verification: [README.md](../README.md).**

> **Current Status:** **HALTED AT GATE E (`0` application code written).** After retiring Track 02 (`SahiLoad`) on crowding and immediately rejecting `Sannata` (`"wtf ai helping to escape warden"`), a fresh 10-concept ideation (`B01`–`B10`), a `469`-repo GitHub collision sweep (`task-7607`), and a fresh 4-agent vote selected **`B05` — `AapdaDrill` (`9 / 12` pts)** with **`B10` — `Sukhan` (`7 / 12` pts)** as clean Hour-4 fallback.  
> **Time Remaining:** **`~80` hours** (`Dec 26 afternoon -> Dec 30 00:00 IST`, capturing all **4 remaining build streak days**: `Dec 26, 27, 28, 29`).  
> **Strict Beta NDA Policy:** Per Team Sarvam's official Beta Testers access email, confidential preview model identifiers and preview documentation hosts live **exclusively in `.env` (`SARVAM_TTS_MODEL`)** and are NEVER written in docs, code, UI, commits, or videos — referenced publicly strictly as **"Sarvam's latest TTS model"**.

---

## 1. What Changed & Why the Fresh Panel Selected **`AapdaDrill`**

1. **Enforced the 15-Second Adult-Credibility & Owner Test (`HACKATHON_LOSS_MEMORY.md` §5):** Dropped `Sannata` cleanly and banned all goofy/juvenile games as well as saturated QA/WER tables (`ChaosVoice`, `indic-break`, `Bulbul-Safe`, `TagCheck`), crayon games (`Teen Dabbe`), and cinema dubbers (`Director's Booth`).
2. **`469`-Repo GitHub Collision Sweep Caught Hidden Clones (`task-7607`):**
   - Eliminated **`B01` MockPanel** (collided with `venkatesh2615/panelcoach-skills-sarvam`, `chmythresh/InterviewIQ-AI`, `tejraghuveer/interview-practice-voice-agent`).
   - Eliminated **`B03` Chitthi** (exact name + 5-API clone of `OMEE-Y/sarvam-hackathon-project` (`Chitthi`) & `PranjalKabra/chitthi`).
   - Eliminated **`B06` BoliBridge** (exact 6-city clone of `xIBBAx/GullyLingo`).
   - Eliminated **`B09` DoPaksh** (`Abhisheknik/debate-the-author` & `Sarvam-VoiceKhata` Debate Arena).
   - **`B05` `AapdaDrill` (`0 / 469` collisions):** Zero safety-poster emergency voice stress-drill trainers exist anywhere in the cohort (`RAK2315/teeka` is a phone-scam call trainer).

---

## 2. Fresh 4-Agent Competitive Ballot (`B01`–`B10`)

Full candidate details in [idea-longlist.md](ideation/idea-longlist.md), sensitivity analysis in [idea-scorecard.md](ideation/idea-scorecard.md), and Red Team audit in [red-team-report.md](ideation/red-team-report.md):

| Rank | Candidate | 15-Second Plain-English Pitch | Judging Panel Analyst | Sponsor Tech Analyst | Idea Scorecard Evaluator | Red Team Challenger | **Total Points (`Max 12`)** | Decision |
|---:|---|---|---|---|---|---|---:|---|
| **#1** | **`B05` — AapdaDrill (`आपदा ड्रिल`)** | Turn any office, hostel, or kitchen safety poster into a 60-second voice emergency drill with realistic shouted panic and smoke coughs so you practice the right call under pressure. | **1st (`3 pts`)** | 3rd (`1 pt`) | **1st (`3 pts`, `4.40/5`)** | 2nd (`2 pts`) | **`9 / 12` pts** | **SELECTED PRIMARY (0 `NO-GO`, 4/4 votes)** |
| **#2** | **`B10` — Sukhan** | Snap or paste Hindi, Devanagari Urdu, Marathi, Tamil, Telugu, or Punjabi poetry, hear `"Sarvam's latest TTS model"` honor *waqfa* breath pauses, sighs & whispers (`Flash` sprints blindly!), and practice cadence. | `0` (`4th`) | 2nd (`2 pts`) | 2nd (`2 pts`, `4.40/5`) | **1st (`3 pts`)** | **`7 / 12` pts** | **HOUR-4 FALLBACK** |
| **#3** | **`B07` — SahajBoli** *(SwarSetu renamed)* | Soft-onset `</whisper>` fluency & presentation pacing practice (`Flash` hard-attacks words). | 3rd (`1 pt`) | **1st (`3 pts`)** | `0` (`4th`, `3.80/5`) | 3rd (`1 pt`) | **`5 / 12` pts** | **3rd (`Hour-2 </whisper>` gated)** |
| **#4** | **`B08` — VarnanAD** | Blind Audio Description gaps (`NO-GO` in Red Team: Sarvam lacks MP4 vision API + `1.98 ch/s` overflow). | 2nd (`2 pts`) | `0` | `0` (`3.60/5`) | **`NO-GO` (`0`)** | `2 / 12` pts | **ELIMINATED** |
| **#5** | **`B04` — HaqBol** | Rental/refund agent pushback (`NO-GO` in Red Team: `<angry>` `7/16` + `Flash` parity + legal regex risk). | `0` | `0` | 3rd (`1 pt`, `4.20/5`) | **`NO-GO` (`0`)** | `1 / 12` pts | **ELIMINATED** |
| **—** | *`B01 MockPanel`, `B02 KathaMap`, `B03 Chitthi`, `B06 BoliBridge`, `B09 DoPaksh`* | — | `0` | `0` | `0` | `0` (`NO-GO`) | `0 / 12` pts | **ELIMINATED** |

---

## 3. Selected Product & Architecture: **`AapdaDrill`** (`<= 2` Runtime Units · `6` Sarvam Products)

Full blueprints: [PRD.md](product/PRD.md) · [architecture.md](engineering/architecture.md) · [pitch-and-demo.md](go-to-market/pitch-and-demo.md)

### How `AapdaDrill` Works (And Why It Stands Out in `Track 09`)
1. **3-Second `Flash Mode` Failure Hook (`Keyless 0ms` Instant Boot):**
   - Landing on `/` immediately loads **3 pre-audited multilingual emergency drills** (*Hostel Kitchen Grease Fire*, *Office/Home Choking First Aid*, *Electrical Short-Circuit*).
   - Toggle **`Flash Mode`** (`Bulbul v4 Flash`): flat polite narration reads *"Grease pan on fire, heavy smoke!"* like an airline notice -> zero stress. Flip to **`Sarvam's latest TTS model`**: erupts in `<fear><shout>` (`16/16` empirically reliable!) + pre-audited smoke `[COUGH]` (`mukul_hi_suspense` / `varun_en_suspense` / `aravind_ta_suspense` / `bimal_bn_suspense`) as the 60s timer starts!
2. **Real Panic Voice Capture & Deterministic Life-Safety (`Dictate` + `Document AI Extract` + `Prism`):**
   - Hold **`Push-to-Call`** (which **immediately `pause()`s drill speakers** so room audio never echoes into Chrome mic!) and speak hurried Hinglish under pressure: *"Paani daalo—no wait, cover with a metal lid and turn off the stove!"*
   - **`Sarvam Dictate` (`/v2/dictate`)** strips panicked backtracks cleanly via raw **`transcript` vs cleaned `text` diff** (`Saaras v4` degraded backup + Chrome Web Speech & 1-tap SOP action cards keyless).
   - For custom uploaded safety posters, **`Document AI Extract` (`sarvam-vision-v1`)** draws `bbox_norm` boxes around `{hazards, critical_dos, critical_donts}` (highlighting negations like *"Do NOT pour water"*!) -> requires explicit **Human SOP Verification (`TOCTOU rule_hash 409` if unverified/stale, PIN `403`, deterministic forbidden-action blocklist overriding any LLM/`Prism` guess)** -> `Sarvam Prism` (`44ms`) + deterministic verifier lock **SAFE CALL** vs **CRITICAL HAZARD**, reading fast `<250ms` debriefs via `Mayura` + `Bulbul v4 Flash`.
3. **Unclaimed `BETA_FEEDBACK.md` Telemetry (`Beta Clipping & Cough Lab`):**
   - **`[COUGH]` Multi-Take Yield:** Documents real success vs silent-miss rates across `hi/en/ta/bn` `suspense` voices w/ unmodified `request_id`s & `warnings` (`[COUGH]` lives strictly in pre-audited built-in packs so countdowns NEVER stall `9.4s`!).
   - **`<shout>` Raw Clipping Headroom Matrix:** Runs `audio_dsp.py` inspecting raw `0.0 dBFS` consecutive clipped samples (`warnings: []` blind spot!) before normalizing drill playback safely to `-1.0 dBTP`.
   - **Panic `Dictate` + Regional Suspense Parity:** Logs `transcript->text` backtrack precision under hurried speech + missing `gu/mr/te/kn/pa/ml/od` `suspense` voice gaps.

---

## 4. Red Team Mitigations & Parallel Hour 0–4 Spike (`~80h` Solo Sprint)

All Red Team findings (`A1`–`A4` in [final-red-team-review.md](engineering/final-red-team-review.md)) are resolved in spec:
- **Hours 0–4 (`Dec 26 15:15–19:15 IST`, [execution-plan.md](engineering/execution-plan.md)):**
  - Build `scripts/nda_guard.py` + run `scripts/spike_beta_aapdadrill.py` (**24 calls**: `12` Spike A `AapdaDrill` `[COUGH]`/`<shout>`/`Dictate`/`Extract`/`Prism` + `/stream` probe + `12` Spike B `Sukhan` backup readiness).
  - **Hour-4 Pivot Rule:** Lock `AapdaDrill` if `[COUGH]` hits `>= 50%` multi-take yield + crisp intelligible `-1.0 dBTP` `<shout>` + working `Dictate`/`Extract`/`Prism`; otherwise pivot cleanly in Hour 4 to **`#2 B10 Sukhan`** (`7/12` pts).
  - **Tonight (`Dec 26` BEFORE `23:30 IST`):** Push Day-1 public repo + spike telemetry + submit Leaderboard `#started` update + `@SarvamAI` post!

---

## 5. Gate E Confirmation Needed to Start Phase 0 Spike

Please confirm **2 items**:
1. **Concept Lock:** Approve **`AapdaDrill` (`Track 09: Beta Testers`)** — with **`Sukhan`** ready for automatic Hour-4 promotion if `[COUGH]`/`<shout>` fails our 12-clip live acoustic spike?
2. **`.env` Credentials Ready:** Confirm `$SARVAM_API_KEY` and your confidential preview `SARVAM_TTS_MODEL` ID are ready to place in untracked `.env` so we execute the Hour 0–4 spike and push Day 1 tonight?
