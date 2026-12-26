# Execution Plan — **AapdaDrill (`आपदा ड्रिल`)** (`~80h` Remaining: Dec 26 `14:55 IST` -> Dec 30 `00:00 IST`)

## 1. Timeline, Streaks & Urgent Day-1 Goal (`FACT`)
- **Hard Deadline:** `2026-12-30T00:00:00+05:30` (Midnight IST Dec 29 -> Dec 30).
- **Remaining Streak Days:** **4 Days (`Dec 26`, `Dec 27`, `Dec 28`, `Dec 29`)** (`4 × 5 = 20` streak pts).
- **Immediate Priority:** Execute the parallel Hour 0–4 Beta TTS Spike (`AapdaDrill` vs backup `Sukhan`) tonight (`Dec 26`), push Day-1 commits + README header before midnight IST, and submit Leaderboard Update #1 (`started` stage)!

---

## 2. Phase-Wise Sprint Schedule (`80`-Hour Solo Budget)

### Phase 0: Parallel 4-Hour Beta TTS Physics & Provisioning Spike (`Dec 26 15:15 – 19:15 IST`, Hours 0–4) — **CRITICAL GATE**
- **Deliverables:**
  1. `scripts/nda_guard.py` (reads `$SARVAM_TTS_MODEL` & `$SARVAM_PREVIEW_DOCS_HOST` from `.env` at runtime -> exits non-zero on any leak).
  2. `scripts/spike_beta_aapdadrill.py` (**24 live API calls**, `timeout=90`, `asyncio.Semaphore(2)`):
     - **Provisioning Check:** Verify `SARVAM_TTS_MODEL` (`200` on `/text-to-speech`, probe `/text-to-speech/stream` `200` vs `400`), `POST /v2/dictate` (`transcript` vs `text`), `POST /v2/systemone` (`sarvam-prism`), and `POST /doc-ai/v1/job/extract` (`sarvam-vision-v1`) on 1 safety poster image.
     - **Spike A (`B05 AapdaDrill` — 12 clips):** `3` takes × `4` panic prompts across `varun_en_suspense`, `mukul_hi_suspense`, `aravind_ta_suspense`, `bimal_bn_suspense` + `edtech` voices (`<shout>` + `<fear>` + `[COUGH]` + `</fear>` dispatcher step) + `Flash` baselines. Run `audio_dsp.py` measuring raw clipped samples (`±1.0`), audible `[COUGH]` success rate, and listen to `-1.0 dBTP` mastered audio.
     - **Spike B (`B10 Sukhan` Backup — 12 clips):** `4` Devanagari `hi-IN` + `mr/ta/pa` couplets testing `<whisper> -> </whisper>`, `[SIGH]`, and `,`/`...`/`\n` `ms` silence spacing + `dict_id` *nuqta* rescue.
- **Accept / Hour-4 Pivot Trigger:**
  - **LOCK `B05 AapdaDrill`:** `[COUGH]` emerges audibly on **`>= 50%` (`>= 6/12`)** takes (`<=2` retries), `<shout> + <fear>` remains intelligible cleanly after `-1.0 dBTP` normalization (`varun`/`mukul`/`aravind`/`bimal`), and `Dictate` `transcript -> text` cleanly retains panicked rule corrections alongside `Extract` & `Prism`.
  - **PIVOT IMMEDIATELY AT HOUR 4 (`19:15 IST`) TO `#2 B10 Sukhan`:** If `[COUGH]` fails `> 50%` of takes OR `<shout>` clipping badly corrupts verified `suspense` voices -> execute cleanly using Spike B's validated couplets!
- **Day 1 Repo Milestone (`Dec 26` BEFORE `23:30 IST`):** Push initial public repo (`chore: scaffold + nda_guard`, `feat(spike): beta panic & clipping telemetry`, `README.md` skeleton) -> submit `#update` (`started` stage) + Social Post #1 (calling it strictly **"Sarvam's latest TTS model"**!).

### Phase 1: Backend Core, Pre-Audited Drill Packs & Safety Tests (`Dec 26 20:00 – Dec 27 12:00 IST`, Hours 5–20)
- Implement FastAPI + SQLite WAL (`posters`, `drill_runs`, `drill_audit`, `beta_telemetry`), deterministic `critical_donts` blocklist + `Prism` gate, `TOCTOU` `rule_hash` verification locks (`409`), Coordinator PIN (`403`), `New Drill` isolated `session_id`, `Dictate` (`transcript` vs `text` diff + `Saaras v4` degraded backup), and `Mayura` (`11`-lang validated) + `Bulbul v4 Flash` debrief.
- Synthesize, human-audition (`2–3` takes each), and bundle **3 Pre-Audited Multilingual Built-In Drills** (*Hostel Kitchen Grease Fire*, *Office/Home Choking First Aid*, *Electrical Panel Short-Circuit*) + captured `Document AI Extract` `bbox_norm` poster fixtures w/ unmodified `request_id`s & `warnings`.
- Complete adversarial `pytest` suite (`15+` tests covering: unverified poster `409`, stale `rule_hash TOCTOU` `409`, `"pour water"` forced block despite mocked `Prism`, unauth coordinator `403`, raw PCM clipping detector, `Dictate` `transcript/text` backtrack diff + no trailing slash, `New Drill` audit log preservation, and `nda_guard` clean pass).

### Phase 2: 60s Interactive Stress UI, Poster Verify Modal & Deploy (`Dec 27 13:00 – Dec 28 01:00 IST`, Hours 21–33)
- Build `360px+` responsive React/Vite SPA:
  - Instant keyless drill launcher + **`Flash Mode` 3-second counterfactual toggle**,
  - `Document AI` `bbox_norm` Safety Poster Highlighter + **Human SOP Rule Verify Gate** (flagging negations like `Do NOT` clearly!),
  - 60s visual pressure countdown + audio waveform meter + **`Push-to-Call`** (`pause()`-locks drill audio immediately!) + 1-tap SOP fallback buttons + Panic Self-Correction Diff card (*"Throw water —> **Cover w/ metal lid**"*),
  - **Beta Clipping & Cough Yield Lab** drawer with 1-click **`BETA_FEEDBACK.md`** export.
- Deploy backend+static SPA to Render/Railway (`$SARVAM_API_KEY` + `$SARVAM_TTS_MODEL` in cloud secrets only!).
- **Day 2 Update (`Dec 27` Night):** Submit `#update` (`building` stage w/ live deploy URL) + Social Post #2 (`15s` video contrasting `Flash` monotone fire warning vs `<fear><shout> [COUGH]` + `Dictate` panic correction!).

### Phase 3: Cross-Voice Telemetry Sweep, Tally Feedback & CI Polish (`Dec 28`, Hours 34–57)
- Run systematic telemetry sweep across `suspense` + `edtech` voices (`hi/en/ta/bn` + regional `Flash` fallback logs for `gu/mr/te/kn/pa/ml/od`) -> populate **`BETA_FEEDBACK.md`** with exact clipping counts, `[COUGH]` yield matrix, `Dictate` panic speech accuracy, and unmodified `request_id`s.
- Verify live deployed site in incognito browser (`0` console errors, zero mic-echo loops, `360px` clean, `11`-lang debrief switch).
- Submit **Sarvam Feedback Form (`https://tally.so/r/EqK2bo`, `+10` pts)** with concrete Beta findings (`COUGH` yield + raw `<shout>` sample clipping + `Dictate` panic recovery).
- **Day 3 Update (`Dec 28`):** Push GitHub Actions CI (`pytest + nda_guard` badge) + polish commits -> submit `#update` + Social Post #3 (clipping telemetry chart!).

### Phase 4: Demo Recording, Unforgiving Retake Audit & Final Shipped Lock (`Dec 29`, Hours 58–80)
- **Feature Freeze:** `Dec 29 12:00 IST`.
- Record **`<= 2:30` `1080p` YouTube Demo**: verify crisp voice contrast (`Flash` vs `Latest Model`), echo-free `Push-to-Call` Hinglish self-correction, custom safety poster `bbox_norm` + Human Verify step, Beta Clipping Lab + `pytest`/`nda_guard`, ZERO leaked model names/URLs in video/URLs/tabs! Retake immediately on any lag or mis-parse.
- **Final Day 4 Milestone (`Dec 29` BEFORE `20:00 IST`):** Set GitHub `description`, `homepage` live URL, crisp above-the-fold screenshot/GIF + `BETA_FEEDBACK.md` link in top 20 lines of README -> re-run `pytest` + `nda_guard.py` after last edit -> submit `#update` (`shipped`!) + Launch Post #4 + confirm Track 09 (`Beta Testers`) lock!

---

## 3. Scope-Cut Ladder (`80h` Solo Guardrails)
1. **Cut First (Hour 36):** Drop Drill 3 (`Electrical Panel`) if tight — keep **2 polished multi-language drills** (*Grease Fire* + *Choking*) + full custom poster `Extract` pipeline.
2. **Cut Second (Hour 48):** Restrict custom uploaded poster TTS generation to `<= 2` audio cues (victim panic `<shout><fear>` + outcome debrief) rather than 4 branching audio lines (`saves 50%` batch latency & `429` budget!).
3. **Never Cut:** Turn-1 `Flash Mode` counterfactual, pre-audited `[COUGH]`/`<shout>` drills (`0ms` lag), `Document AI` `bbox_norm` + Human SOP Verify Gate (`TOCTOU` hash lock + deterministic blocklist), echo-free `Push-to-Call` + `Dictate` `transcript/text` diff + 1-tap backup, `BETA_FEEDBACK.md` (`request_id`s + clipping counts), `nda_guard.py`, or clean `<=2:30` video.
