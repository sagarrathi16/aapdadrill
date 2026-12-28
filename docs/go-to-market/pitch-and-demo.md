# Go-To-Market, Pitch & Live Demo Script — **AapdaDrill (`आपदा ड्रिल`)** (`Track 09: Beta Testers`)

> **NDA Policy Reminder:** Never type, display `.env`, speak, or show preview documentation URLs or confidential model IDs anywhere in the video, UI, README, or social posts! Always say **"Sarvam's latest TTS model"**.

---

## 1. Zero-Jargon Title & 20-Second First-Wow Hook (`judge-demo-pitch`)
- **Project Name:** **AapdaDrill (`आपदा ड्रिल`)** — *Practice the Right Call Under Panic.*
- **1-Sentence Plain-English Pitch (15-Second Adult Test):**
  *"Turn any office, hostel, or kitchen safety poster into a 60-second voice emergency drill with realistic shouted panic and smoke coughs so you practice calling the right step before the clock runs out."*
- **20-Second Video Hook:**
  > **0:00–0:20:** *"Every hostel, kitchen, and office hangs a fire or first-aid poster on the wall—and nobody remembers a word of it when smoke fills the room. Plain text-to-speech doesn't help either: listen to standard TTS read a fire emergency like an airline announcement (`click the implemented Flash Mode compare button`). Now switch to **Sarvam's latest TTS model** (`click Live`), and meet **AapdaDrill**."*

---

## 2. Live Click-by-Click Demo Script (`2:25` Total — Cleanly Under `2:30`)

- **`0:20–0:50` | Scene 1: 3-Second `Flash Mode` Contrast + Live 60s Drill (`Push-to-Call` Panic Recovery)**
  - Show **Drill #1: Hostel Kitchen Grease Fire** (`0ms` keyless load, `360px` responsive layout verified beside desktop).
  - Flip the implemented **`Flash Mode` compare button** (`Bulbul v4 Flash`): flat polite readout of *"Grease pan on fire, heavy smoke!"* -> visibly zero tension.
  - Flip to **`Sarvam's latest TTS model`**: erupts in authentic `<fear><shout>` + smoke `[COUGH]` (`mukul_hi_suspense` / `varun_en_suspense`) as the 60s countdown starts!
  - Hold **`Push-to-Call`** (drill audio auto-pauses cleanly—zero echo!) and speak fast mixed Hinglish: *"Paani daalo—nahi wait, metal lid se dhak do and stove band karo!"*
  - Point straight to the implemented **Panic Self-Correction Card** (`Sarvam Dictate` `transcript` vs `text`): `"Paani daalo"` struck out -> **`metal lid se dhak do`** -> deterministic SOP + `Sarvam Prism` (~0.2–0.7s typical live measured, varies with load; 44ms is the vendor median, not end-to-end) flashes **`SAFE CALL — Fire Contained`**, followed by a calm `Bulbul v4 Flash` Hindi/Tamil debrief (~2.4s live measured, varies with load; full respond ~8s; the vendor `<250ms` median is not end-to-end)! **Say the caveat out loud:** cleaned-text recovery was `8/20` (`40.0%`) in our benchmark and `0/7` for Hindi/Tamil/Bengali, so the card shows the Dictate transcript next to the cleaned text ("confirm before acting") and keeps the raw transcript as the record — do not claim automatic cleanup.
- **`0:50–1:30` | Scene 2: Safety Poster Upload + `bbox_norm` Negation Gate + Lethal Block Proof**
  - Upload/open a real safety poster image -> **`Document AI Extract`** highlights **`Do NOT pour water on oil fire`** (`bbox_norm` crop box) and requires clicking **Confirm Safety Rules** before unlocking the drill (`shows 409 blocked if unconfirmed!`).
  - Demonstrate a 1-tap intentional bad reflex (**`"Pour water on pan"`**) -> instant deterministic **`CRITICAL HAZARD`** alert (proving zero LLM safety hallucination!) + `112` simulation disclaimer visible.
- **`1:30–2:00` | Scene 3: Unclaimed `Beta Feedback Lab` (`[COUGH]` Yield & Raw `<shout>` Clipping Matrix)**
  - Open **Beta Lab** tab showing live empirical artifacts logged for Team Sarvam:
    1. Multi-take `[COUGH]` emergence table across `hi/en/ta/bn` `suspense` voices (with unmodified `request_id`s & `warnings: []`).
    2. Raw `<shout>` `0.0 dBFS` sample clipping chart comparing `suspense` vs `edtech` voices before & after `-1.0 dBTP` mastering.
    3. Honest regional `suspense` parity disclosure (`gu/mr/te/kn/pa/ml/od` `Flash` fallback).
  - Click **Export `BETA_FEEDBACK.md`** -> open clean markdown preview.
- **`2:00–2:25` | Scene 4: 11-Language Debrief, `pytest` / NDA CI & Clean Close**
  - Switch language selector (`Hindi -> Tamil -> Bengali`), show passing adversarial `pytest` + `nda_guard.py` (`0` confidential leaks!), and close cleanly:
    *"AapdaDrill puts all 6 Sarvam voice, document, and fast decision APIs under real emergency pressure—and hands Sarvam empirical cough and clipping telemetry no other Beta project measured. Try the live link now."*

---

## 3. Clean Reset & Unforgiving Video Retake Checklist (`HACKATHON_LOSS_MEMORY.md` §5.3)
- **Reset Protocol:** Click **New Drill Session** (`POST /api/sessions/new` — fresh `session_id`, zero deletion of `drill_audit` or `beta_telemetry`).
- **Reject Video Take Immediately If ANY Occur:**
  1. Any confidential model string, preview URL, or `.env` snippet visible on screen.
  2. Speaker audio leaks into mic transcript during `Push-to-Call`, or ASR mis-parses `"water"` vs `"lid"` without re-recording cleanly.
  3. Audio/video desync > `0.4s`, raw clipped speaker crackle, or red mic/key error overlays.
  4. Skipped proof tabs (MUST open Poster `bbox_norm` Verify Gate + `Flash` Contrast + Panic Diff + Beta Clipping Lab + `pytest`/`nda_guard`).

---

## 4. Build-in-Public Social Posts (`@SarvamAI @SarvamForDevs #SarvamYearEndHackathon`)
*(Strict NDA: Use strictly `"Sarvam's latest TTS model"` in every post!)*
1. **Day 1 (`Dec 26`):** *"Testing Sarvam's latest TTS model for #SarvamYearEndHackathon (Beta Testers)! Running a 4h spike checking multi-take `[COUGH]` yield, raw `<shout>` sample clipping across suspense voices, and `Sarvam Dictate` recovery under panicked speech—building **AapdaDrill** next!"*
2. **Day 2 (`Dec 27`):** *"Switch AapdaDrill to flat TTS and a grease-fire drill sounds like an airline notice. Switch to Sarvam's latest TTS model and `<fear><shout> [COUGH]` puts you on a real 60-second clock (`Document AI` safety poster verify + `Dictate` panic recovery + `Prism` ~0.2–0.7s live check). Live link up ->"*
3. **Day 3 (`Dec 28`):** *"Logged raw `<shout>` clipping headroom & multi-take `[COUGH]` yields across hi/en/ta/bn voices for Sarvam's latest TTS model, plus echo-free Push-to-Call & 15+ adversarial SOP safety tests. Full `BETA_FEEDBACK.md` + CI badge in repo!"*
4. **Day 4 (`Dec 29`):** *"Shipped **AapdaDrill (`आपदा ड्रिल`)** for Track 09 Beta Testers 🚀 Turn any workplace/kitchen safety poster into a 60s voice stress drill—keyless live demo, clean <2:30 video & `BETA_FEEDBACK.md` below!"*
