# Judges, Historical Winners, Live Reviewer Calibration & Rubric

## 1. Official Judging Weights & Rubric (`FACT` — Portal `DEF`, `QS`, `RUBRIC`)
- **Final Score Split:** **`10%` Live Leaderboard + `90%` Judge Review** (`.wt = 10`, `.wt2 = 90`).
- **Winner Selection:** 1 winner per track across 9 tracks (9 winners total). Earliest approved update breaks ties on the leaderboard.

### A. Judge Quality Score (`QS` — `qp`, 5 Equal Criteria × 0–10 pts = `0–50`, Drives 90% Final Selection)
1. **Does it work?** — *"Someone can use the main feature from start to finish."*
2. **Sarvam depth** — *"Sarvam is at the heart of the project, not one small call."*
3. **Usefulness** — *"It solves a real problem for a New Year resolution or your track."* *(In Track 09 `Beta Testers`, judges reward pairing immediate human clarity/utility with empirical product feedback for Sarvam.)*
4. **Originality** — *"It is a fresh idea, or a new take on a known one."*
5. **Polish** — *"It is easy to use, with a clear README and demo."*

### B. Leaderboard Progression (`10%` Weight — Exact Constants Verified from `DEF`)
- **Stage (`st`):** `none` = `0`, `started` = `10`, `building` = `30`, `shipped` = `50`.
- **Products (`prods`):** `10` pts each for first `3` products, `5` pts each additional (`70` max). *Reviewers dock `qp` if checked products lack real working code paths.*
- **Streak (`dp`):** `5` pts/active build day (max `5` days = `25` + `15` all-5 bonus). Remaining Dec 26–29 sprint captures up to `4 × 5 = 20` pts.
- **Extras (`xp`):** `2` pts per Indian language (`10` max = `20`) + `10` live link + `10` demo video + `5` README = `45` pts max.
- **Reviewer Quality (`qp`):** `0–50` pts (`max_qp = 45` observed Dec 26 `13:30 IST`).
- **Approved Posts (`pts`):** `4` pts/post (`max 5/day`); **Feedback (`cp`):** `10` pts (`https://tally.so/r/EqK2bo`).

---

## 2. Empirical Calibration From Dec 26 `13:30 IST` Live Board & Top Beta Repos (`FACT`)
From `board_dec26_1330.json` (`6,427` registrants, `1,181` active `>0 pts`, `977` scored `qp > 0`, `max_tot = 249`, `max_qp = 45`):

| Team / Project | Leaderboard Snapshot (`Dec 26 13:30 IST`) | What They Built & Why Reviewers Rated It High | Critical Strategic Takeaway for Our Track 09 Entry |
|---|---|---|---|
| **Prashant-thakur77 / `teen-dabbe`** | `qp = 45` (`tot = 170`, `rk = 182`, `building`, `5` products) | Child draws 3 crayon boxes -> `"Sarvam's latest TTS model"` expresses angry/sad/laugh/whisper across languages + `docs/EVAL.md` counterfactual. **Strict NDA clean.** | **5-Second Emotional Contrast + Strict NDA + Counterfactual** wins top `qp=45` with just 5 real products. |
| **Arsh-Pathan / `Bulbul-Safe`** | Teammates **`Harshit Sharma qp = 45` (`tot=200`), `Harshith qp = 43` (`tot=223`)** | Reliability SDK + `DrishtiBook` reader + `10` live probes w/ `request_id`s: 4-cap `429`, `<shout>` `70`-sample clipping (`ashwin_en_sports_energetic`), `rustom_en_suspense` `<whisper>`, `39`-voice `400`. | Shows raw `<shout>` clipping exists (`warnings: []`) — **`AapdaDrill` benchmarks raw `<shout>` clipping headroom across `suspense` voices while safely normalizing playback (`-1.0 dBTP`)!** |
| **adit-excelsior / `indic-break`** & **Gourav-Shetty / `ChaosVoice`** | `qp = 44` (`tot=244`) & `qp = 43` (`tot=241`, `172` tests) | Automated adversarial harnesses + `<1ms shield(text)` + crisp launch videos + `Tests passing` top badge. | Sets the engineering & README polish bar (`pytest` CI badge, clean film, strict NDA). |
| **Alafedoyinsola / `TagCheck`** | `qp = 40` (`tot=204`, `409` clips, `8` bugs) | Proved **only `<whisper>` (`16/16`) and `<shout>` (`16/16`) separate reliably** from neutral variance (`<angry> 7/16`, `<happy> 4/16`, `<sad> 1/16`); unsupported tags leak silently. | Validates betting **`AapdaDrill`** directly on **`<shout>` (`16/16`) + `<fear>` + pre-audited `[COUGH]`** instead of fragile `<sad>`/`<happy>` neutral differences. |
| **shambhavi . (`The Fine Print`, Rank #1) & Bollavaram (`Ink n Lens`, Rank #2)** | Both `qp = 44`, `tot = 249` | Sharp real-world paper/PDF grounding + instant plain-English visual clarity. | Confirms grounding real safety posters (`Document AI Extract` `bbox_norm`) elevates `Q3 Usefulness` cleanly (`WireVoice` lesson). |

---

## 3. Historical Sarvam Winners & Cross-Hackathon Synthesis (`FACT`)
1. **WireVoice (`Sarvam Epoch Buildathon Winner`) & Ask the Document (`Epoch`):** Voice grounded to exact visual document spans (`bbox_norm`, page/sheet rules) outperforms generic chat wrappers.
2. **Workspace Loss Memory (`HACKATHON_LOSS_MEMORY.md` §1–§5):**
   - **Never repeat:** Silly/unrelatable premises that fail the Owner Test (`Sannata` rejected cleanly!), `GuardrailPilot` missing auth/`/reset`/`TOCTOU`/concurrency tests, `Setu` B2B jargon, `ShadowTwin` synthetic numbers.
   - **Emulate winners (`Mandi Nyay`, `OrderSuno`, `SurveySphere`, `WhoSaid`, `Flag Guardian`, `Mr. Smith`):** Deterministic rule/safety engines (zero LLM life-safety verdicts!), 15-second plain-English adult clarity, instant keyless playability, `Push-to-Call` mic UX + 1-tap fallback, atomic Dec 26–29 commits, and unforgiving video retake gates.

---

## 4. Published vs. Scorecard Translation Map (`AapdaDrill` — Track 09 `Beta Testers`)

| Official Question (`QS`) | Weight (`90%` Pool) | Track 09 (`AapdaDrill`) Testable Standard | Mandatory Proof Inside Repo, Live Site & Video |
|---|---|---|---|
| **Q1: Does it work?** | `20%` of `90%` | Can any judge open `/` with zero setup and run a full 60s drill end-to-end (and verify/run a custom SOP poster cleanly)? | Pre-audited NDMA/Red-Cross drills play at `0ms` lag; auto-mute SFX on `Push-to-Call` + Web Speech + 1-tap SOP fallback buttons; custom upload waits upfront before timer begins. |
| **Q2: Sarvam depth** | `20%` of `90%` | Does removing `"Sarvam's latest TTS model"` collapse the core experience, and do all checked Sarvam APIs pull real weight? | **3-second `Flash Mode` Counterfactual** plays panic lines flatly like a routine notice vs `<shout>` (`16/16`) + `<fear>` + `[COUGH]`; plus **`Document AI Extract` (`bbox_norm`)**, **`Sarvam Dictate` (`transcript` vs `text` panic diff)**, **`Sarvam Prism` (`44ms` SOP gate)**, **`Saaras v4`**, & **`Mayura`**. |
| **Q3: Usefulness** | `20%` of `90%` | Does it deliver unmistakable real-world human utility AND unclaimed Beta telemetry? | Practical high-stakes training (grease fires, choking, electrical shock w/ verified SOP rules & `Follow 112` guardrail) + **`BETA_FEEDBACK.md`** reporting multi-take `[COUGH]` yield across `hi/en/ta/bn` `suspense` voices, raw `<shout>` `0.0 dBFS` clipping tables, and `Dictate` recovery under hurried speech. |
| **Q4: Originality** | `20%` of `90%` | `0` clones across `469` recent repos & `25` Beta repos? | **Verified `0 / 469` collisions** (`RAK2315/teeka` is scam-call defense; Track 09 has 0 emergency SOP stress-drill apps). |
| **Q5: Polish** | `20%` of `90%` | Strict NDA compliance, `1080p <=2:30` video, top-20-line visual README, passing `pytest` + CI badge, atomic commits? | `scripts/nda_guard.py` (`0` leaks), clean hero screenshot, clickable `BETA_FEEDBACK.md`, `15+` passing adversarial tests (`TOCTOU`, auth, negation guard, echo-free mic). |
