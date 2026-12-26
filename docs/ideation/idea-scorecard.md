# Idea Scorecard & 4-Agent Competitive Vote — Track 09 Fresh Run (`B01`–`B10`)

**Constraints Applied:** `~80h` remaining (`Dec 26 afternoon -> Dec 30 00:00 IST`), solo builder (`Sagar Rathi`), strict NDA (`"Sarvam's latest TTS model"` + `.env` `SARVAM_TTS_MODEL` only), `HACKATHON_LOSS_MEMORY.md` §1 & §5 (zero placement guarantees; 15s Adult-Credible Owner Test).

---

## 1. 7-Gate Audit (`G1`–`G7`) Across `B01`–`B10`

| ID | Candidate | G1 80h/NDA | G2 `Latest TTS` Irreplaceable vs `Flash`? | G3 `469`-GH Overlap & 15s Adult Test | G4 Determ. Engine & Physics | G5 <=2 Units | G6 Multi-Actor / State Lock | G7 20s Hook & Safety | **Verdict** |
|---|---|---|---|---|---|---|---|---|---|
| **`B01`** | **MockPanel** | PASS | WARN (`Flash` keeps ~65% CV drill) | **FAIL (`3` interview clones: `PanelCoach`, `InterviewIQ-AI`, `interview-practice`)** | PASS | PASS | PASS | PASS | **REJECT (`FAIL G3`)** |
| **`B02`** | **KathaMap** | PASS | **FAIL** (`Flash` has `39` South/East + `<250ms`; `Saaras` fails `<whisper>` sync) | WARN (`mana-katha` + `Ink n Lens` shadow) | PASS | PASS | WARN | PASS | **REJECT (`FAIL G2`)** |
| **`B03`** | **Chitthi** | WARN | PASS | **FAIL (`OMEE-Y` Track 06 exact `Chitthi` clone)** | PASS | PASS | WARN | PASS | **REJECT (`FAIL G3`)** |
| **`B04`** | **HaqBol** | PASS | PASS (Cond.: `<angry>` `7/16` risk) | PASS (`0` clones; `Fine Print 44` shadow) | PASS | PASS | PASS | PASS | **SURVIVOR (Gate) -> KILLED IN RED TEAM** |
| **`B05`** | **AapdaDrill** | PASS | **PASS** (`<shout> 16/16`, `<fear>`, pre-audited `[COUGH]`; `Flash` ruins urgency in 3s) | **PASS** (`0 / 469` collisions; instant 15s clarity) | **PASS** (SOP `bbox_norm` rules + `-1.0 dBTP` + `[COUGH]` yield) | PASS | **PASS** (Human SOP Verify Gate + `TOCTOU` + zero `/reset` bypass) | **PASS** (`Push-to-Call` SFX auto-mute + 1-tap backup + non-EMT disclaimer) | **SURVIVOR (`7/7` · #1 SELECTED)** |
| **`B06`** | **BoliBridge** | PASS | **FAIL** (`Flash` owns 39 regional voices + `pace`) | **FAIL (`xIBBAx/GullyLingo` 6-city clone)** | PASS | PASS | WARN | PASS | **REJECT (`FAIL G2, G3`)** |
| **`B07`** | **SwarSetu** *(rename)* | PASS | **PASS** (`</whisper>` soft onset impossible on `Flash`) | Cond. (must rename off `swaram*`/`Setu`) | Cond. (Hour-2 splice risk + chrome mic AGC) | PASS | WARN | Cond. (non-clinical framing) | **SURVIVOR (Gate, Gated Hour-2)** |
| **`B08`** | **VarnanAD** | WARN | PASS | PASS | **FAIL (missing video-vision model; `1.98 ch/s` gap overflow)** | PASS | PASS | PASS | **SURVIVOR (Gate) -> KILLED IN RED TEAM** |
| **`B09`** | **DoPaksh** | PASS | **FAIL** | **FAIL (`debate-the-author` + `VoiceKhata`)** | PASS | PASS | PASS | PASS | **REJECT (`FAIL G2, G3`)** |
| **`B10`** | **Sukhan** | PASS | **PASS** (`Flash` sprints blindly across meter & *waqfa*) | **PASS** (`0 / 469` collisions; 5s audio shock) | **PASS** (NumPy silence + Devanagari `hi-IN` scope) | PASS | WARN | PASS | **SURVIVOR (`7/7` · #2 BACKUP)** |

---

## 2. Anchored `1–5` Quality Scorecard (`Idea Scorecard Evaluator`) & `±25%` Sensitivity

| Rank | Candidate | Q1 Works (`20%`) | Q2 Sarvam + Beta (`20%`) | Q3 Usefulness (`20%`) | Q4 Originality (`20%`) | Q5 80h Polish (`20%`) | **Mean (`1–5`)** | **100-Pt** |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| **=1** | **`B05` AapdaDrill** | `4` | `5` | **`5`** | `4` | `4` | **4.40** | **88.0** |
| **=1** | **`B10` Sukhan** | `4` | `5` | `3` | **`5`** | **`5`** | **4.40** | **88.0** |
| **3** | **`B04` HaqBol** | `4` | `4` | `5` | `4` | `4` | 4.20 | 84.0 |
| **4** | **`B07` SahajBoli** *(renamed)* | `3` | `5` | `4` | `4` | `3` | 3.80 | 76.0 |
| **5** | **`B08` VarnanAD** | `3` | `4` | `4` | `4` | `3` | 3.60 | 72.0 |

### Sensitivity Check (`±25%` Single-Weight Perturbation Around `0.20` Baseline)
- **Baseline `[0.20..0.20]`:** Tied `#1` (`B05 AapdaDrill 4.40 = B10 Sukhan 4.40`).
- **`+25% Q3 (Usefulness)`:** **`B05 AapdaDrill` (`4.4375`)** beats `B10` (`4.3125`) by `+0.1250`.
- **`+25% Q4 (Originality)` or `+25% Q5 (Polish)` or `-25% Q3`:** **`B10 Sukhan` (`4.4375 / 4.4875`)** beats `B05` (`4.3750 / 4.3625`).
- **Sensitivity Classification:** **`FRAGILE`** (`#1` flips cleanly between `B05 AapdaDrill` and `B10 Sukhan`) -> resolved via 4-agent vote + parallel Hour 0–4 live physics falsifiers!

---

## 3. Formal 4-Agent Competitive Vote Tally (`Dec 26, 14:55 IST`)

| Rank | Candidate | Judging Panel Analyst | Sponsor Tech Analyst | Idea Scorecard Evaluator | Red Team Challenger | **Total Points (`Max 12`)** | Final Status |
|---:|---|---|---|---|---|---:|---|
| **#1** | **`B05` — `AapdaDrill`** *(Safety-Poster 60s Voice Stress Drill)* | **1st (`3 pts`)** | 3rd (`1 pt`) | **1st (`3 pts`)** | 2nd (`2 pts`) | **`9 / 12` pts** | **SELECTED PRIMARY (Zero `NO-GO`, 4/4 votes!)** |
| **#2** | **`B10` — `Sukhan`** *(Classical Verse Delivery & Waqfa Studio)* | `0 pts` (`4th`) | 2nd (`2 pts`) | 2nd (`2 pts`) | **1st (`3 pts`)** | **`7 / 12` pts** | **HOUR-4 AUTOMATIC FALLBACK** |
| **#3** | **`B07` — `SwarSetu`** *(Rename req. · Fluency Soft-Onset)* | 3rd (`1 pt`) | **1st (`3 pts`)** | `0 pts` (`4th`) | 3rd (`1 pt`) | **`5 / 12` pts** | **3rd (Gated on Hour-2 `</whisper>` slope)** |
| **#4** | **`B08` — `VarnanAD`** *(Blind Audio Description)* | 2nd (`2 pts`) | `0` | `0` | **`NO-GO` (`0`)** | `2 / 12` pts | **ELIMINATED (Red Team: no MP4 vision API)** |
| **#5** | **`B04` — `HaqBol`** *(Rental/Refund Rehearsal)* | `0` | `0` | 3rd (`1 pt`) | **`NO-GO` (`0`)** | `1 / 12` pts | **ELIMINATED (Red Team: `<angry>` & `Flash` parity)** |
| **—** | *`B01 MockPanel`, `B02 KathaMap`, `B03 Chitthi`, `B06 BoliBridge`, `B09 DoPaksh`* | `0` | `0` | `0` | `0` (`NO-GO`) | `0 / 12` pts | **ELIMINATED** |

---

## 4. Mandatory Parallel Hour 0–4 Falsifier Spikes (`Before Writing UI Code`)

1. **Spike A (`#1 B05 AapdaDrill` — `12` Clips across `hi/en/ta` `suspense` + `edtech` voices):**
   - Synthesize `3` takes × `4` panic prompts (`<shout>` + `<fear>` + `[COUGH]` + `</fear>` dispatcher shift, `loudness=1.0`, `wav 24 kHz`), probe `/text-to-speech/stream` (`200` vs `400`), inspect raw `0.0 dBFS` clipped-sample counts, and test **`POST /v2/dictate`** (using exact `transcript` vs `text` panic backtrack diff) + **`POST /v2/systemone`** (`sarvam-prism`) + `Document AI Extract` on a 1-page safety poster.
   - **PASS Bar:** (a) `[COUGH]` renders audibly (not dropped/literal) in `>= 50%` (`>= 6/12`) takes within `<= 2` retries (confirming pre-audited built-in drill pipeline); (b) `<shout>` + `<fear>` retains crystal-clear urgency after `-1.0 dBTP` normalization (`0` robotic glitches); (c) `Dictate` `transcript -> text` cleanly preserves the corrected SOP action + `Extract` & `Prism` run error-free.
2. **Spike B (`#2 B10 Sukhan` — Parallel Fallback Readiness, `12` Clips):**
   - Test `4` Devanagari `hi-IN` + `mr`/`ta`/`pa` couplets across `latenight_warm` + regional `narration` voices measuring `ms` silence spacing between `,`, `...`, `\n`, and `[SIGH]`, plus `dict_id` *nuqta* rescue (`फ़िराक़`, `तसव्वुर`).
   - **HOUR-4 PIVOT TRIGGER:** If `[COUGH]` fails `> 50%` across takes OR raw `<shout>` clipping badly corrupts verified `suspense` voices OR custom pre-synthesis exceeds `25s` under `429` caps -> **pivot cleanly in Hour 4 to `#2 B10 Sukhan`** (`7/12` pts, zero OCR negation hazard, zero mic-echo hazard)!
