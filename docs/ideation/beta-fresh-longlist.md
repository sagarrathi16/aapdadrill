# Track 09 (`Beta Testers`) — 10 Fresh, Adult-Credible Concept Candidates (`B01`–`B10`)

> **Event:** Sarvam Year-End Hackathon (`Dec 25 – Dec 30, 2026`, `~80h` remaining (`Dec 26 afternoon -> Dec 30 00:00 IST`))  
> **Builder:** Solo (`Sagar Rathi` · verified `Beta Testers` email access)  
> **NDA Rule (Strict):** The confidential model ID string and preview documentation URL live **exclusively in `.env`** (`SARVAM_TTS_MODEL`) and are never written anywhere in docs, code, UI, READMEs, or videos. Publicly referenced strictly as **"Sarvam's latest TTS model"**.  
> **Quality & Anti-Loss Standard:** Every concept obeys `HACKATHON_LOSS_MEMORY.md` §5, passes an **Adult-Credibility + 15-Second Plain-English Test**, respects empirical Beta model physics (`p95 = 9.4s`, `500`-char ceiling, `4`-concurrency `429`, `39`-voice `400`, tag separability variance), and avoids all `10` retired/previously scored ideas and all `25+` Track 09 competitor territories.

---

## 0. Hard Bans & Empirical Physics Baseline (Enforced Across `B01`–`B10`)

### A. Banned Territories & Retired Concepts (`Zero Reuse`)
- **Retired / Previously Scored (10):** `Sannata`, `ElanSahi`, `GullyCast`, `MeriAwaaz`, `NaamSahi`, `Thehrav`, `AsliMatlab`, `Sakshi8K`, `BoliSpot`, `AsliKhabar` (plus their core premises: stealth warden-escape games, station/OPD PA consoles, cricket scorebooks, AAC phraseboards, stage-roster readers, 2 AM panic breathers, chat subtext decoders, 8 kHz detective games, 15s shop flyers, WhatsApp rumour bulletins).
- **Competitor BAN 1 (Dry QA / WER / Fuzzer / Tag-Leak Benches & Textbook Readers):** `ChaosVoice`, `Indic-Break`, `Bulbul-Safe` (including `DrishtiBook` textbook reader), `TagCheck`, `BossBench`, `TTS-Bench`, `Sodhanai`, `Bulbul Arena`, `Voice-Breaker`, `VaaniOps`, `Sarvam Voice Lab`.
- **Competitor BAN 2 (Crayon Comics / Cinema Dubbing / Emotion Polls / Radio Drama):** `Teen Dabbe`, `Director's Booth`, `BhaavCheck`, `Prosody`, `DubSync Studio`, `Sarvam-VoiceKhata` (Radio-Drama tab).
- **Competitor BAN 3 (Scam Shields / Sign Language / Infra Routers / Multi-Tab Kitchen Sinks):** `KavachCall`, `KavachVoice`, `VaaniKavach`, `Vaani` (ISL), `VaniStream`, `Sarvam-VoiceKhata`, `Niptara`, `Homework Saathi`.

### B. Empirical Beta Physics Guardrails Applied to Every Candidate
1. **No Sub-Second Live Turn-Taking Over REST (`p95 = 9.4s`):** Built-in scenarios ship pre-rendered (`<50ms` playback); custom user uploads run **upfront batch synthesis** (`asyncio.Semaphore(2)`, `timeout=90`) or naturally asynchronous archival/production flows, probing `/text-to-speech/stream` capability gracefully with REST fallback.
2. **Tag Variance Respect (`TagCheck` `noise_eval`):** Never expect `<sad>` (`1/16`), `<happy>` (`4/16`), or `<angry>` (`7/16`) to carry emotion on flat neutral text. Anchor dynamic contrasts on **`<whisper>` (`16/16`), `<shout>` (`16/16`), `</tag>` mid-sentence turn closure, `[SIGH]`, `[LAUGH]`, `[COUGH]` (multi-take audited), `...` hesitation pauses, `pace`/`pitch` shaping, emotionally written copy, and specialized Beta persona banks**.
3. **Whole-Clip `dBFS` Trap (`VaniStream #11` & `Bulbul-Safe #10`):** Never score audio expressiveness solely by RMS `dBFS` (since `<whisper> + [SIGH]` jumps `+10.5 dB` while remaining whispered); lock `loudness=1.0` and inspect speaker-normalized voiced-share, duration/pause timing, and transient crests where DSP is used.
4. **Regional Parity & `500`-Char Safety:** Split inputs cleanly between sentences at `<= 420` chars, use native scripts (`वाराणसी`) + spelled-out numbers (`3 November`) + `dict_id`, avoid `opus @ 22050 Hz` (`400`), and map the `39` December South/East `400` voices (plus `ml-IN`/`od-IN` `0`-voice cases) transparently with `Bulbul v4 Flash` fallbacks.

---

## `B01` — **MockPanel**: Resume-Grounded Tough Interview & Hesitation Coach

1. **Codename & 1-Sentence Plain-English Hook:**  
   **MockPanel** — Upload your resume PDF, face realistic skeptical interview follow-ups aimed directly at your career gaps, and see exactly where your spoken answer hesitated or backtracked before the real boardroom.
2. **Who Uses It & Exact Real-World Need or Creative Payoff:**  
   UPSC/State PSC aspirants, MBA/campus job candidates, and visa applicants in India who sound polished talking to polite AI chatbots — then freeze when a real panelist interrupts skeptically, sighs at a vague answer, or presses on a short stint on their CV.
3. **Why `"Sarvam's latest TTS model"` Is Irreplaceable (`Flash` Counterfactual Test):**  
   - Switching to **`Bulbul v4 Flash`** turns the tough panelist into a polite customer-care voice reading questions evenly — eliminating vocal skepticism, impatience, and conversational tension.  
   - `"Sarvam's latest TTS model"` activates two completely untouched Beta personas — **`sanchita_hi_interview`** and **`sanchita_hi_feedback`** — paired with **`<confused>Wait—two role switches in eight months? </confused><angry>Walk me through what actually broke.</angry>`**, dismissive **`[SIGH]`** interjections, loaded **`...`** silences, and warm **`</confused><happy> [LAUGH]`** when a candidate finally lands a crisp defense.
4. **How It Handles Real Beta Constraints:**  
   - **`p95 = 9.4s` & `4`-Cap `429`:** Built-in interview boards (*UPSC DAF Panel*, *Senior SWE Gap Check*, *F-1 Visa Counter*) play pre-synthesized clips in `<50ms`. On custom PDF upload, while the candidate spends ~20s reviewing highlighted CV focus areas, an upfront `asyncio.Semaphore(2)` batch (`timeout=90`) pre-generates the 4 pressure questions + 2 reactive clips so live Q&A runs with zero dead air.  
   - **`500`-Char & Tag Variance:** Keeps every panel turn `<= 380` chars, pairs `<confused>` / `<angry>` strictly with sharp skeptical wording rather than flat text, and pre-audits `[SIGH]` cues.  
   - **`39`-Voice `400`:** Pins English/Hindi/Hinglish panel tracks to verified Beta `_interview`/`_feedback` and `_documentary` voices, routing unsupported South/East voices cleanly to `Bulbul v4 Flash` when regional panels are toggled.
5. **Unclaimed Beta Feedback Artifact (`BETA_FEEDBACK.md`):**  
   - **First Empirical Benchmark of `sanchita_hi_interview` & `sanchita_hi_feedback` (`0/25` Track 09 repos tested either persona):** Measures mid-sentence `<confused> -> </confused><angry>` closure timing, `[SIGH]` RMS jump (`+10.5 dB` vs human-perceived exasperation), Hinglish CV acronym/degree pronunciation via `dict_id` (`B.Tech`, `DRDO`, `CGPA`), and `Sarvam Dictate` `corrections[]` reliability under fast defensive speech — complete with unmodified `request_id`s and `warnings` arrays.
6. **Sarvam Stack (`<=2` Runtime Units + Keyless First-Run Pack) & Collision / Self-Critique:**  
   - **Runtime Units (`2`):** `1` FastAPI + SQLite WAL backend + `1` React Resume-Panel SPA (served by FastAPI in production).  
   - **Sarvam Stack:** `"Sarvam's latest TTS model"` (`SARVAM_TTS_MODEL`), `Bulbul v4 Flash` (polite-bot counterfactual), `Document AI Extract` (`bbox_norm` pinpoints exact CV timeline gaps), `Sarvam Dictate` (`corrections[]` quantifies mid-sentence self-corrections & filler backtracks deterministically!), `Sarvam Prism` (`44ms` gate routing `evasive` vs `specific` follow-up clip), `Saaras v4` (word timestamps for pause/ramble duration), `dict_id`.  
   - **Keyless First-Run Pack:** 3 pre-rendered multi-language panels (`en-IN`, `hi-IN`, Hinglish) with real `Latest Model` vs `Flash` toggle + Chrome `Web Speech` / typed response fallback.  
   - **Collision Check:** Distinct from `BAN 3` (`Support-Rep Roleplay`) and `Niptara` — CV `bbox_norm` grounding + `Dictate` `corrections[]` stutter audit + untouched `_interview`/`_feedback` personas.  
   - **Self-Critique:** *Weakness:* If custom PDF pre-synthesis takes >15s before starting round 1, impatient users might bounce. *Mitigation:* Start Round 1 immediately with Question 1 (`~2.4s p50` or instant stream if enabled) while Questions 2–4 pre-fetch in background inside the `max=2` semaphore!

---

## `B02` — **KathaMap**: Plaque-Synced Interactive Heritage & Museum Companion

1. **Codename & 1-Sentence Plain-English Hook:**  
   **KathaMap** — Snap any museum plaque or monument signboard and hear a regional story synced word-by-word to the stone text, dropping into hushed whispers in dark chambers and dramatic pauses at key moments.
2. **Who Uses It & Exact Real-World Need or Creative Payoff:**  
   Domestic travelers, cultural tourists, school/college heritage tours, and families across India who walk past dense, sun-faded English plaques or skip overpriced, monotone museum audio wands.
3. **Why `"Sarvam's latest TTS model"` Is Irreplaceable (`Flash` Counterfactual Test):**  
   - Switching to **`Bulbul v4 Flash`** reduces historic spaces into dry municipal notices read at uniform pitch and speed.  
   - `"Sarvam's latest TTS model"` unlocks **`documentary` (6)**, **`mythology and devotional` (6)**, and **regional narration (`mr`, `ta`, `te`, `kn`, `pa`)** voices acting the space itself: **`<whisper>`** inside acoustic wonders (*Golconda Whispering Gallery*, *Cellular Jail*), **`[SIGH]`** and **`...` pauses** over memorial inscriptions, **`</whisper><shout>`** dramatic battle/revolt reveals, and crisp native-script historical names (`हम्पी`, `तंजौर`, `वाराणसी`) inline inside English or Hindi narration.
4. **How It Handles Real Beta Constraints:**  
   - **`500`-Char Cap & `<whisper>` Fade:** Splits multi-paragraph plaque narratives cleanly between sentences (`<= 420` chars), re-prepends `<whisper>` or mood tags per chunk so whisper never fades after Sentence 1, joins WAVs with `60ms` crossfade, and runs `Saaras v4` word-timestamp alignment to highlight the corresponding `Document AI` `bbox_norm` line on the plaque photo.  
   - **`p95 = 9.4s` & `4`-Cap `429`:** Pre-rendered flagship plaques (*Golconda*, *Hampi*, *Konark*) start in `<50ms`. Custom plaque scans queue sequentially (`max=2` concurrent) behind an animated stone-rubbing scanner card and play Chunk 1 as soon as it lands (~2.4s `p50`).  
   - **`39`-Voice `400`:** Maps `mr/ta/te/kn/pa` to verified Beta narration voices (`gokul_ta_narration`, `mrunal_mr_narration`, etc.) while documenting and routing `od-IN` / `ml-IN` cleanly via catalog voices or `Bulbul v4 Flash`.
5. **Unclaimed Beta Feedback Artifact (`BETA_FEEDBACK.md`):**  
   - **Multi-Chunk Cross-Script Documentary & Regional Narration Continuity Atlas:** Evaluates prosody seam jumps across `3+` joined `500`-char chunks (`wav` vs `mp3`), compares all `5` untouched regional narration voices (`mr/ta/te/kn/pa`) + `6` `documentary` voices, logs exact `od-IN` / `ml-IN` + `39`-voice `400` fallbacks, and quantifies `Saaras v4` timestamp alignment drift caused by `...` and `[SIGH]` pauses.
6. **Sarvam Stack (`<=2` Runtime Units + Keyless First-Run Pack) & Collision / Self-Critique:**  
   - **Runtime Units (`2`):** `1` FastAPI + SQLite WAL backend + `1` Mobile Plaque-Viewer SPA.  
   - **Sarvam Stack:** `"Sarvam's latest TTS model"`, `Bulbul v4 Flash` (dry museum-wand counterfactual), `Document AI Extract` (`bbox_norm` anchors photo regions), `Saaras v4` (word timestamps driving visual line highlight), `Mayura` (`colloquial` regional rendering), `Sarvam Dictate` (ask a follow-up question about a carving), `dict_id`.  
   - **Keyless First-Run Pack:** 3 pre-rendered monument plaques (`en-IN`, `hi-IN`, `ta-IN`, `mr-IN`, `od-IN`) + interactive `bbox_norm` tap-to-jump + `Flash` toggle + Chrome Web Speech Q&A.  
   - **Collision Check:** Zero overlap with `DrishtiBook` (`Bulbul-Safe` textbook QA reader) or `Teen Dabbe`; echoes Sarvam Epoch winner `WireVoice` / `Ask the Document` visual-to-audio grounding.  
   - **Self-Critique:** *Weakness:* Outdoor monument plaques often have glare/skewed stone text. *Mitigation:* `Document AI Extract` confidence check highlights uncertain spans in amber + lets user tap preloaded museum cards seamlessly.

---

## `B03` — **Chitthi**: Handwritten Family Postcard, Recipe & Script Bridge

1. **Codename & 1-Sentence Plain-English Hook:**  
   **Chitthi** — Snap an old handwritten family postcard, recipe notebook, or blessing letter in an Indian script you can't read, and hear it translated and read aloud with the warm sighs, chuckles, and quiet postscripts written between the lines.
2. **Who Uses It & Exact Real-World Need or Creative Payoff:**  
   Millions of younger Indian adults and diaspora families who speak Hindi, Tamil, Marathi, Punjabi, Telugu, Kannada, or Bengali with parents and grandparents, yet cannot read aging handwritten scripts (`Devanagari`, `Tamil`, `Gurmukhi`, `Kannada`, `Telugu`, `Bengali`) inside family keepsakes.
3. **Why `"Sarvam's latest TTS model"` Is Irreplaceable (`Flash` Counterfactual Test):**  
   - Switching to **`Bulbul v4 Flash`** reads a 1982 postcard or grandmother's monsoon letter like a bank OTP notification — stripping all human warmth, pauses, and intimacy.  
   - `"Sarvam's latest TTS model"` pairs **`ratan_hi_latenight_warm`**, **`simran_hi_latenight`**, and **`regional narration` (`mr`, `ta`, `te`, `kn`, `pa`)** voices with **`[SIGH]`** on nostalgic lines, **`<whisper>`** on affectionate postscripts (*"P.S. Don't tell Babuji I packed extra sweets"*), **`[LAUGH]`** on gentle teasing, **`...`** ink-pause beats, and **`</whisper>`** closing warmth.
4. **How It Handles Real Beta Constraints:**  
   - **`p95 = 9.4s` & Async Fit:** Converting an heirloom paper letter into an archival keepsake naturally tolerates a 10–18s *"Inking Audio Keepsake"* progress card (`semaphore=2`, `timeout=90`), while built-in letters play instantaneously (`<50ms`).  
   - **Tag Variance & `500`-Char Cap:** Sends each emotional beat (`<= 380` chars) as its own request so `<whisper>` never fades across paragraphs, never uses bare `<sad>` (`1/16`), and pre-auditions `[LAUGH]`/`[SIGH]` cues on curated packs.  
   - **`39`-Voice `400` & Cursive OCR Risk:** `Sarvam Prism` (`44ms`) gates low-confidence handwritten words (`Document AI Extract` `bbox_norm`) for quick human edit before synthesis; `ml-IN`/`od-IN` route cleanly through documented fallbacks.
5. **Unclaimed Beta Feedback Artifact (`BETA_FEEDBACK.md`):**  
   - **Colloquial `Mayura` Translation + Warm Regional Narration Keepsake Audit:** Measures whether `Mayura` (`colloquial` vs `formal`) phrasing changes `[SIGH]`/`<whisper>` delivery quality across `mr/ta/te/kn/pa` and `latenight_warm` voices, logs handwritten-cursive `Document AI` -> `dict_id` surname rescue rates, and records every `od-IN`/`ml-IN` fallback `request_id`.
6. **Sarvam Stack (`<=2` Runtime Units + Keyless First-Run Pack) & Collision / Self-Critique:**  
   - **Runtime Units (`2`):** `1` FastAPI + SQLite WAL backend + `1` Mobile Heirloom-Letter SPA.  
   - **Sarvam Stack:** `"Sarvam's latest TTS model"`, `Bulbul v4 Flash` (cold-OTP counterfactual), `Document AI Extract` (`bbox_norm` syncs highlighted handwriting lines), `Mayura` (`colloquial`), `Sarvam Prism` (cursive ink ambiguity gate), `Sarvam Dictate` (record a spoken voice reply back in your elder's language), `dict_id` (family nicknames & hometowns).  
   - **Keyless First-Run Pack:** 3 pre-rendered archival keepsakes (*1984 Varanasi Postcard*, *Tamil Grandmother's Recipe Letter*, *Punjabi Wedding Note*) + `Flash` toggle + Chrome Web Speech reply.  
   - **Collision Check:** Zero overlap with `Teen Dabbe` (5yo crayon drawing poll), `DrishtiBook` (textbooks), or `BhaavCheck`; deeply personal adult cultural preservation.  
   - **Self-Critique:** *Weakness:* Very messy 40-year-old cursive ink can defeat OCR. *Mitigation:* Highlight uncertain `bbox_norm` boxes for 1-tap user correction before audio generation + showcase crisp high-contrast archival samples in the keyless pack.

---

## `B04` — **HaqBol**: Agreement-Grounded Deposit & Refund Dispute Rehearsal

1. **Codename & 1-Sentence Plain-English Hook:**  
   **HaqBol** — Upload your rental agreement or refund policy, practice standing your ground against a pushy landlord or claims officer's voice pushback, and walk away with calm clause-backed talking points and a written notice.
2. **Who Uses It & Exact Real-World Need or Creative Payoff:**  
   Tenants fighting withheld `₹40,000+` security deposits, travelers contesting denied flight/hotel refunds, and gig or salaried workers challenging unfair deductions — who cave or lose composure when the other side sighs dismissively or argues aggressively on a call.
3. **Why `"Sarvam's latest TTS model"` Is Irreplaceable (`Flash` Counterfactual Test):**  
   - Switching to **`Bulbul v4 Flash`** makes the simulated landlord or claims agent sound politely neutral — failing completely to recreate conversational friction.  
   - `"Sarvam's latest TTS model"` unleashes `22` untouched commercial/friction personas (**`banking and insurance` [7]**, **`payment reminder and recovery` [7]**, **`customer care` [8]**) delivering **`[SIGH]`** brush-offs (*"Look, [SIGH] nobody gets 100% back..."*), **`<confused>`** stonewalling, **`</confused><angry>`** escalation, and guarded **`<whisper>`** asides.
4. **How It Handles Real Beta Constraints:**  
   - **`p95 = 9.4s` & `4`-Cap `429`:** Built-in 3 dispute scenarios (*Bengaluru Rental Deposit*, *Denied Airline Refund*, *Health Claim Deduction*) play pre-baked objection decks at `0ms`. Custom PDF agreements extract rupee/day clauses (`bbox_norm`), then batch-pre-generate 4 clause-specific counter-objections (`semaphore=2`, `timeout=90`) before Round 1 begins.  
   - **Deterministic Truth & Tag Reliability:** Never asks an LLM to invent law! Deterministic regex/math locks rupee totals & notice windows directly to uploaded `bbox_norm` text; `<angry>`/`<confused>` are written with sharp confrontational dialogue (`<= 350` chars/turn); `Sarvam Prism` (`44ms`) classifies whether the user stayed firm on the exact clause vs got baited into yelling.
5. **Unclaimed Beta Feedback Artifact (`BETA_FEEDBACK.md`):**  
   - **22-Voice Commercial / Recovery / Banking Adversarial Tone Matrix:** First empirical benchmark of Sarvam's `banking`, `recovery`, and `customer care` persona families (`0/25` Track 09 repos touched them!), documenting `[SIGH]` + `<confused> -> </confused><angry>` credibility, currency/date pronunciation (`₹45,000`, `14 October` vs `14/10`), and `Sarvam Dictate` `corrections[]` capture under defensive pushback.
6. **Sarvam Stack (`<=2` Runtime Units + Keyless First-Run Pack) & Collision / Self-Critique:**  
   - **Runtime Units (`2`):** `1` FastAPI + SQLite WAL backend + `1` React Dispute-Prep SPA.  
   - **Sarvam Stack:** `"Sarvam's latest TTS model"`, `Bulbul v4 Flash` (polite-bot counterfactual), `Document AI Extract` (`bbox_norm` clause anchoring), `Sarvam Dictate` (`corrections[]` catches number backtracks), `Sarvam Prism` (escalation vs calm-citation classifier), `Mayura`, `dict_id`.  
   - **Keyless First-Run Pack:** 3 pre-rendered Indian consumer/tenant disputes + deterministic clause checker + exportable formal email draft + Chrome Web Speech fallback.  
   - **Collision Check:** Zero overlap with `Niptara` (static legal/tax notice explainer), `KavachCall` (scam blocker), or `Setu` (industrial metal quoting).  
   - **Self-Critique:** *Weakness:* Legal-advice liability if users treat generated notices as binding counsel. *Mitigation:* Display an explicit *"Preparation & clause-citation rehearsal only — not legal advice"* banner and restrict exported email templates strictly to verbatim `bbox_norm` facts.

---

## `B05` — **AapdaDrill**: 60-Second Safety-Poster Emergency Stress Drill

1. **Codename & 1-Sentence Plain-English Hook:**  
   **AapdaDrill** — Turn any office, hostel, or Red-Cross safety poster into a 60-second voice emergency drill with realistic shouted panic and coughing cues so you practice calling the right step before the clock runs out.
2. **Who Uses It & Exact Real-World Need or Creative Payoff:**  
   Office floor marshals, hostel RAs, commercial kitchen teams, drivers, and parents who glance at wall safety posters once a year — then freeze during an actual grease fire, choking incident, or electrical shock because reading a PDF never simulates urgent human panic.
3. **Why `"Sarvam's latest TTS model"` Is Irreplaceable (`Flash` Counterfactual Test):**  
   - Switching to **`Bulbul v4 Flash`** reads *"Smoke is pouring out of the kitchen, he can't breathe!"* like an airline boarding announcement — destroying real stress-inoculation training.  
   - `"Sarvam's latest TTS model"` uses its highest-reliability tags — **`<shout>` (`16/16`)**, **`<fear>`**, **`[COUGH]`**, **`...`** breathless pauses, and **`</fear>`** transitions into calm **`edtech` / `documentary`** dispatcher instructions across `horror and suspense` voices (`varun_en_suspense`, `mukul_hi_suspense`, `aravind_ta_suspense`, `bimal_bn_suspense`).
4. **How It Handles Real Beta Constraints:**  
   - **`p95 = 9.4s` & `[COUGH]` Retry Physics:** During a 60-second timed drill, even a 3-second stall ruins realism; therefore all 3 built-in drills (*Kitchen Grease Fire*, *Office Choking*, *Electrical Shock*) use **pre-audited multi-take clips (`0ms` lag)**, and custom uploaded Safety SOP PDFs (`Document AI Extract`) pre-render audio branches upfront (`semaphore=2`) with automatic `[COUGH]` retry logging before `Start Drill` unlocks!  
   - **`<shout>` Peak Clipping Guard:** Applies `-1.0 dBTP` WAV peak normalization after capturing raw clipping telemetry (avoiding `ashwin_en_sports_energetic` harsh distortion).  
   - **Life-Safety Determinism:** Never lets an LLM improvise medical/fire steps — right/wrong outcomes (*"Pour water on oil"* -> FAIL vs *"Cover with metal lid"*) bind deterministically to uploaded SOP `bbox_norm` rules, scored in `44ms` by `Sarvam Prism` + rule engine after `Sarvam Dictate` strips panicked self-corrections (*"Throw water—no wait, smother with lid!"*).
5. **Unclaimed Beta Feedback Artifact (`BETA_FEEDBACK.md`):**  
   - **High-Arousal `<shout>`, `<fear>` & `[COUGH]` Stress-Drill Audit:** Logs exact multi-take `[COUGH]` emergence rates across `hi/en/ta/bn` `suspense` voices, measures `<shout>` `0.0 dBFS` clipping incidence vs safe `-1.0 dBTP` mastering, and benchmarks `Sarvam Dictate` `corrections[]` recovery under hurried, breathless speech.
6. **Sarvam Stack (`<=2` Runtime Units + Keyless First-Run Pack) & Collision / Self-Critique:**  
   - **Runtime Units (`2`):** `1` FastAPI + SQLite WAL backend + `1` Interactive 60s Drill SPA.  
   - **Sarvam Stack:** `"Sarvam's latest TTS model"`, `Bulbul v4 Flash` (placid-voice counterfactual), `Document AI Extract` (`bbox_norm` binds drill rules to real SOP poster), `Sarvam Dictate`, `Sarvam Prism` (`44ms` safety action gate), `Saaras v4`, `Mayura`.  
   - **Keyless First-Run Pack:** 3 pre-audited multilingual emergency drills playable end-to-end with `Flash` comparison toggle + tap/Web Speech responses.  
   - **Collision Check:** Zero overlap with Track 02 gym/yoga apps or Track 09 `KavachCall`/`TagCheck`/`Bulbul-Safe`.  
   - **Self-Critique:** *Weakness:* Overlapping simulated alarm SFX + TTS could obscure `Web Speech` browser mic in keyless mode. *Mitigation:* Mute drill SFX automatically while user push-to-talk mic is held (`Push-to-Call`), and show clean 1-tap SOP choices as instant backup.

---

## `B06` — **BoliBridge**: Real-Emotion Cross-State Street & Everyday Listening Gym

1. **Codename & 1-Sentence Plain-English Hook:**  
   **BoliBridge** — Stop practicing Indian languages on polite robotic sentences and train your ear on rushed, amused, tired, and impatient everyday conversations across six regional languages before you relocate.
2. **Who Uses It & Exact Real-World Need or Creative Payoff:**  
   Engineers, students, doctors, and service professionals relocating across Indian states (*Delhi -> Bengaluru*, *Pune -> Chennai*, *Kochi -> Mumbai*) who memorize textbook phrases in apps — only to miss what locals say in real autos, pharmacies, or apartment offices because emotion and speed change the cadence completely.
3. **Why `"Sarvam's latest TTS model"` Is Irreplaceable (`Flash` Counterfactual Test):**  
   - Switching to **`Bulbul v4 Flash`** plays every local scenario at the exact same calm classroom pace — hiding how real fatigue, haste, sarcasm, or laughter alter rhythm and clarity.  
   - `"Sarvam's latest TTS model"` activates all `7` untouched **`edtech`** voices alongside **`regional narration` (`ta`, `te`, `kn`, `mr`, `pa`)** to replay the same everyday encounter across 3 live emotional intensities: warm **`<happy> [LAUGH]`**, distracted **`<confused>`** (`pace=1.22` + `...`), and impatient **`[SIGH]` / `<angry>`** — paired with **`Mayura` `colloquial`** wording and **`dict_id`** local landmarks.
4. **How It Handles Real Beta Constraints:**  
   - **Tag Variance (`<angry> 7/16`, `<happy> 4/16`):** Never applies tags to bland identical textbook phrasing; generates authentically distinct colloquial phrasings (*warm banter* vs *distracted hurry* vs *curt brush-off*) paired with `[LAUGH]`, `[SIGH]`, `<whisper>` side-comments, and `pace` changes (`0.9` -> `1.25`), pre-auditioned across 2–3 takes on flagship packs!  
   - **`p95 = 9.4s` & `39`-Voice `400`:** Ships 4 pre-baked relocation city packs (`Bengaluru`, `Chennai`, `Pune`, `Chandigarh`) at `0ms`; custom phrase packs synthesize asynchronously (`semaphore=2`). Enforces Beta-verified regional voices and routes the 39 Flash-only voices cleanly with explicit error-avoidance logs.
5. **Unclaimed Beta Feedback Artifact (`BETA_FEEDBACK.md`):**  
   - **`7`-Voice `edtech` + Regional Colloquial Speed/Emotion Benchmark:** Audits every untouched `edtech` persona (`shruti_hi_edtech`..`kalpit_en_edtech`) + `mr/ta/te/kn/pa` voices across `pace=0.90..1.25`, measuring whether `Mayura colloquial` triggers noticeably better prosodic naturalness than `formal` text, plus `Saaras v4` learner comprehension grading across regional code-switching.
6. **Sarvam Stack (`<=2` Runtime Units + Keyless First-Run Pack) & Collision / Self-Critique:**  
   - **Runtime Units (`2`):** `1` FastAPI + SQLite WAL backend + `1` Mobile City-Mission SPA.  
   - **Sarvam Stack:** `"Sarvam's latest TTS model"`, `Bulbul v4 Flash` (robotic-textbook counterfactual), `Mayura` (`colloquial`), `Sarvam Dictate` (captures learner's spoken reply), `Saaras v4` (word timestamps + pronunciation feedback), `Sarvam Prism` (`44ms` meaning-comprehension check), `dict_id`.  
   - **Keyless First-Run Pack:** 4 pre-rendered city listening missions (*Bengaluru Auto*, *Chennai Chemist*, *Pune Society*, *Amritsar Market*) + `Flash` compare button + Web Speech mic.  
   - **Collision Check:** Zero overlap with `Sodhanai` (Tamil numbers WER), `BhaavCheck` (blind Tamil survey), `Homework Saathi` (school homework), or retired `NaamSahi`.  
   - **Self-Critique:** *Weakness:* Regional Tamil/Kannada/Telugu currently expose only 1–2 Beta narration voices (`gokul_ta_narration`, `suchitra_kn_narration`, `kavitha_te_narration`) because the 39 Dec voices work only on `Flash`. *Mitigation:* Turn that constraint into an interactive toggle inside the UI & headline finding in `BETA_FEEDBACK.md`!

---

## `B07` — **SwarSetu**: Soft-Onset (`<whisper> -> </whisper>`) Fluency & Speech-Pacing Coach

1. **Codename & 1-Sentence Plain-English Hook:**  
   **SwarSetu** — Uses gentle whispered word starts and audible exhale pauses to model smooth, unhurried speech initiation for adults managing stutters or vocal strain, comparing their spoken rhythm directly against the model curve.
2. **Who Uses It & Exact Real-World Need or Creative Payoff:**  
   Adults managing stuttering/cluttering, post-illness vocal fatigue, or fast-breathless presentation anxiety — who practice **Easy Vocal Onset** (a real speech-language technique starting tough syllables softly before engaging full voice) and need gentle audible breath cues instead of cold metronome ticks.
3. **Why `"Sarvam's latest TTS model"` Is Irreplaceable (`Flash` Counterfactual Test):**  
   - Switching to **`Bulbul v4 Flash`** hard-attacks every plosive word at full crisp volume with zero `[SIGH]` exhale release — making Easy-Onset modeling impossible.  
   - `"Sarvam's latest TTS model"` turns mid-sentence **`</whisper>` tag closure** (`<whisper>Good </whisper>morning, nice to meet you`) — an overlooked doc quirk! — plus **`[SIGH]`** diaphragmatic exhale anchors, **`...`** phrase-pacing gaps, and **`simran_en_therapist` / `aparna_en_companion` / `roopa_hi_companion`** voices into a genuine gentle-initiation cadence model.
4. **How It Handles Real Beta Constraints:**  
   - **Whole-Clip `dBFS` Trap (`VaniStream #11`):** Because `<whisper> + [SIGH]` spikes RMS `+10.5 dB`, `SwarSetu` locks `loudness=1.0` and builds a **frame-level Voiced-Share & Energy-Slope Overlay (NumPy DSP)** plotting the soft-to-voiced transition ramp across the first word boundary (`</whisper>`) rather than naive whole-clip RMS!  
   - **`p95 = 9.4s` & `500`-Char Cap:** Ships 15 pre-audited Easy-Onset & Pausing drills (`en-IN`, `hi-IN`, `ta-IN`, `mr-IN`) at `0ms`; custom user "tricky phrases" (`<= 220` chars) generate 1 sentence per request (`timeout=90`).  
   - **Safety Framing:** Explicit *"Daily fluency & vocal-pacing practice tool, not clinical diagnosis"* notice; deterministic DSP + `Saaras` word timing own all pacing metrics.
5. **Unclaimed Beta Feedback Artifact (`BETA_FEEDBACK.md`):**  
   - **`</whisper>` Mid-Sentence Soft-Onset Slope & `simran_en_therapist` Breath Telemetry:** Quantifies exact millisecond acoustic transition across `<whisper>onset </whisper>body`, `[SIGH]` exhale duration at `pace=0.75–0.95`, and whether `simran_en_therapist` vs `aparna_en_companion` sustain smooth mid-word/mid-phrase transitions without audible splice artifacts or silent `warnings`.
6. **Sarvam Stack (`<=2` Runtime Units + Keyless First-Run Pack) & Collision / Self-Critique:**  
   - **Runtime Units (`2`):** `1` FastAPI + SQLite + NumPy DSP backend + `1` Waveform Pacing Studio SPA.  
   - **Sarvam Stack:** `"Sarvam's latest TTS model"`, `Bulbul v4 Flash` (hard-attack counterfactual), `Saaras v4` (word timestamps tracking pause length & onset duration), `Sarvam Dictate` (`corrections[]` tracks restarts/blocks cleanly), `Mayura`, `dict_id` (personal tricky words/names).  
   - **Keyless First-Run Pack:** 15 pre-baked Easy-Onset drills + live waveform comparison + Chrome Web Speech/mic recording fallback.  
   - **Collision Check:** Completely distinct from `MeriAwaaz` (retired AAC phraseboard), `Thehrav` (retired 2 AM panic), and `phir-se-bolo` (slurred STT).  
   - **Self-Critique:** *Weakness:* Mid-sentence `</whisper>` snapback can occasionally jump abruptly rather than ramping smoothly on certain speakers. *Mitigation:* Audition and rank speakers by onset-slope smoothness in `BETA_FEEDBACK.md` and lock curated packs to the smoothest verified voices!

---

## `B08` — **VarnanAD**: Mood-Matched, Gap-Timed Audio Description Studio for Blind Viewers

1. **Codename & 1-Sentence Plain-English Hook:**  
   **VarnanAD** — Automatically finds silent gaps in short films or educational videos and fills them with whispered, tense, or lighthearted audio descriptions for blind viewers without talking over the actors.
2. **Who Uses It & Exact Real-World Need or Creative Payoff:**  
   Indie filmmakers, NGOs, educators, and accessibility teams across India making YouTube videos, short films, and visual reels accessible to blind and low-vision audiences — who currently hear jarring, robotic screen-reader voices destroy tense or emotional scenes.
3. **Why `"Sarvam's latest TTS model"` Is Irreplaceable (`Flash` Counterfactual Test):**  
   - Switching to **`Bulbul v4 Flash`** plays flat neutral narration right over whispered tension or comedic moments — breaking scene immersion identically to legacy screen readers.  
   - `"Sarvam's latest TTS model"` adapts each Audio Description cue to match the visual mood inside tight dialogue pauses: **`<whisper>`** (`"She reaches silently for the latch..."`) on `horror and suspense` voices, **`<fear>`**, **`<happy> [LAUGH]`**, **`[SIGH]`**, and **`pace` calibration (`1.0–1.30`)** so every cue lands and finishes cleanly before the next actor speaks.
4. **How It Handles Real Beta Constraints:**  
   - **Cross-Closed Slowdown Risk (`VaniStream #8–9`):** Because cross-closing `3+` emotions slows rate down to `1.98 ch/s` (fatal for a `3.5s` dialogue gap!), `VarnanAD` enforces **1 emotion tag max per gap cue** + automatic character-budget clamping (`<= 14 chars/sec * gap_seconds`) + post-synthesis WAV duration verification (`<= gap_seconds - 0.15s`!).  
   - **`p95 = 9.4s` & `4`-Cap `429`:** Audio Description authoring is an offline creator/editor workflow (`semaphore=2` background synthesis with per-gap progress), while the Keyless Pack includes **3 pre-timed Indian short-film/storyboard scenes** (*Suspense Corridor*, *Kitchen Comedy*, *Documentary Field Shot*) with instant `Latest Model` vs `Flash` dual-track playback!
5. **Unclaimed Beta Feedback Artifact (`BETA_FEEDBACK.md`):**  
   - **Tight-Gap (`2.5s–6.0s`) Speaking-Rate & Mood-Budget Calibration Report:** Measures real-world duration variance (`ch/s` scatter) across `<whisper>`, `<fear>`, `<happy>`, and `pace=1.0–1.30` in `hi/en/ta/mr`, proving exactly why multi-tag cues overflow accessibility timing windows and logging `Saaras v4` gap-detection boundaries alongside `request_id`s.
6. **Sarvam Stack (`<=2` Runtime Units + Keyless First-Run Pack) & Collision / Self-Critique:**  
   - **Runtime Units (`2`):** `1` FastAPI + SQLite + WAV-gap mixer backend + `1` Accessibility AD Timeline SPA.  
   - **Sarvam Stack:** `"Sarvam's latest TTS model"`, `Bulbul v4 Flash` (robotic screen-reader counterfactual), `Saaras v4` (`word` timestamps on original track locate exact silent intervals), `Document AI Extract` (optional storyboard/script PDF `bbox_norm`), `Sarvam Prism` (`44ms` cue-mood selector + gap safety check), `Mayura` (`11`-language AD dub export).  
   - **Keyless First-Run Pack:** 3 pre-timed multi-track video/storyboard scenes + `Screen Reader (Flash)` vs `Mood AD (Latest Model)` instant toggle + Web Speech cue dictation.  
   - **Collision Check:** Distinct from `Director's Booth` & `DubSync Studio` (cinema dialogue dubbing/ADR) and `AwaazSaathi` (indoor cane walking). Lead clearly with **Blind Accessibility Audio Description (`Saaras` gap-finder + AD track)**.  
   - **Self-Critique:** *Weakness:* Judges might confuse a video timeline UI with `Director's Booth`. *Mitigation:* Design the UI around **Accessibility Gap Slots + Blind Screen-Reader A/B Toggle + Timed `AD` Track Export (VTT/WAV)** — zero ADR loudness mixers or cinema dubbing jargon!

---

## `B09` — **DoPaksh**: Source-Grounded Two-Voice Steelman Debate & Rebuttal Arena

1. **Codename & 1-Sentence Plain-English Hook:**  
   **DoPaksh** — Upload two opposing articles or pick a live policy debate, hear both sides argue their sharpest points with honest sighs and candid concessions, then jump in by voice to test whether your own rebuttal holds up.
2. **Who Uses It & Exact Real-World Need or Creative Payoff:**  
   Law/UPSC students, policy researchers, founders, and thoughtful readers tired of echo chambers or bland LLM "Pro vs Con" bullet lists — letting them hear two distinct voices wrestle seriously with trade-offs before challenging their own argument live.
3. **Why `"Sarvam's latest TTS model"` Is Irreplaceable (`Flash` Counterfactual Test):**  
   - Switching to **`Bulbul v4 Flash`** turns a lively clash of ideas into one monotone encyclopedia reading bullet points aloud.  
   - `"Sarvam's latest TTS model"` pairs contrasting anchor/documentary voices (`anand_hi_documentary` vs `shreya_hi_news`; `dev_en_conversational` vs `simran_en_customer`) with **`<confused>` candid concessions** (*"Look, I'll admit... [SIGH] the upfront cost really stings..."*), **`</confused><angry>` sharp rebuttals**, **`[LAUGH]`** skeptical pushback, and **`...`** thoughtful pauses.
4. **How It Handles Real Beta Constraints:**  
   - **`p95 = 9.4s` & `4`-Cap `429`:** Curated civic/tech debates (*Urban Auto-Fines*, *4-Day Workweek in India*, *Nuclear vs Grid Batteries*) fire instantaneously (`<50ms`). Custom dual-PDF uploads extract key claims (`Document AI Extract` `bbox_norm`) and pre-generate 4 paired turns (`semaphore=2`, `<= 400` chars/turn) before launching the debate player.  
   - **Tag Variance & Anti-Hallucination:** Every speech act stays tied to uploaded `bbox_norm` passages; tags pair strictly with rhetorical turns (concession + `[SIGH]`, incredulity + `<confused>`/`[LAUGH]`). When the user jumps in via mic (`Sarvam Dictate` strips self-corrections), **`Sarvam Prism`** (`44ms`) gates whether the user directly addressed the cited `bbox_norm` trade-off vs dodged it.
5. **Unclaimed Beta Feedback Artifact (`BETA_FEEDBACK.md`):**  
   - **Multi-Persona Conversational Friction & Concession Benchmark:** Evaluates `documentary` vs `news` vs `conversational` speaker pairings under rapid `<confused> -> [SIGH]` self-concession vs `</confused><angry>` challenge, quantifying `...` rhetorical pause durations and `Dictate` `corrections[]` tolerance during spontaneous multi-clause spoken rebuttals.
6. **Sarvam Stack (`<=2` Runtime Units + Keyless First-Run Pack) & Collision / Self-Critique:**  
   - **Runtime Units (`2`):** `1` FastAPI + SQLite WAL backend + `1` Two-Column Citation & Audio Debate SPA.  
   - **Sarvam Stack:** `"Sarvam's latest TTS model"`, `Bulbul v4 Flash` (encyclopedia counterfactual), `Document AI Extract` (`bbox_norm` grounds every claim in uploaded PDFs), `Sarvam Dictate` (live user rebuttal + `corrections[]`), `Sarvam Prism` (`44ms` rebuttal-engagement gate), `Mayura` (`hi/en/ta/mr` debate localization).  
   - **Keyless First-Run Pack:** 3 pre-baked source-cited debates + interactive `"Jump In With Your Mic"` Web Speech / text rebuttal box + instant `Flash` contrast toggle.  
   - **Collision Check:** Distinct from `AsliKhabar` (retired WhatsApp fake-news debunker), `BossBench` (dry model battle leaderboard), and `Niptara`.  
   - **Self-Critique:** *Weakness:* Without live speaker turn cues, two TTS voices can feel like a generic "PDF to Podcast" clone. *Mitigation:* Differentiate sharply around **1-Click `bbox_norm` Claim Cards + Live Mic Interruption ("Challenge This Point") + `Prism` Engagement Check**, NOT passive podcast summaries!

---

## `B10` — **Sukhan**: Classical Shayari, Kavita & Regional Verse Delivery + Waqfa Studio

1. **Codename & 1-Sentence Plain-English Hook:**  
   **Sukhan** — Snap or paste Hindi, Urdu, Marathi, Tamil, Telugu, or Punjabi poetry, hear why normal AI voices butcher couplets while Sarvam's latest TTS model honors every *waqfa* breath pause, sigh, and whispered setup, then practice reciting it yourself.
2. **Who Uses It & Exact Real-World Need or Creative Payoff:**  
   Poetry lovers, campus cultural clubs, theatre/open-mic performers, and diaspora learners across India who want to hear and learn the proper cadence, *nuqta* pronunciation (*क़/ख़/ग़/ज़/फ़*), and emotional breath of *shayari*, *kavita*, *abhang*, and *Thirukkural* instead of hearing AI blast through verse like a train timetable.
3. **Why `"Sarvam's latest TTS model"` Is Irreplaceable (`Flash` Counterfactual Test):**  
   - Switching to **`Bulbul v4 Flash`** gives instant 5-second proof of failure: `Flash` sprints blindly across couplet line breaks with zero breath, zero sigh, and zero hushed setup before the punchline!  
   - `"Sarvam's latest TTS model"` activates **`ratan_hi_latenight_warm`**, **`mrunal_mr_narration`**, **`gokul_ta_narration`**, **`kavitha_te_narration`**, and **`harpreet_pa_narration`** with **`<whisper>`** opening setup lines -> **`</whisper>`** full-voice release on the final *misra*, **`[SIGH]`** (*aah*), **`...` / `\n` *waqfa* silences**, tuned **`pace=0.82–0.92`**, and **`dict_id`** *nuqta*/classical vocabulary rescue.
4. **How It Handles Real Beta Constraints:**  
   - **`p95 = 9.4s` & Tag Reliability:** Pre-auditioned 3-take anthology (*Mir/Ghalib*, *Gulzar*, *Bharathiyar*, *Kusumagraj*, *Waris Shah*) plays instantaneously at `0ms`. Custom verse runs 1 couplet/stanza per call (`<= 300` chars, `timeout=90`), avoiding `<sad>` (`1/16`) and relying strictly on verified `<whisper>` (`16/16`), `</whisper>`, `[SIGH]`, `...`, `\n`, and `pace`.  
   - **Deterministic Recitation Feedback:** Users record their own recitation (`Saaras v4` word timestamps + NumPy silence detector) to compare their *waqfa* pause placement (`ms`) side-by-side against the model's acoustic contour (`0` subjective LLM scoring!).
5. **Unclaimed Beta Feedback Artifact (`BETA_FEEDBACK.md`):**  
   - **Indic Verse *Waqfa* Punctuation Timing & *Nuqta* (`dict_id`) Audit:** Quantifies exact millisecond silence generated by `,` vs `...` vs `\n` vs `[SIGH]` (`preview_tts_doc.md` explicitly claims punctuation controls timing!), documents `dict_id` + native-script fixes for *nuqta*/classical words (`फ़िराक़`, `तसव्वुर`, Tamil/Marathi classical meter), and tests `<whisper> -> </whisper>` transition naturalness on slow `pace=0.82–0.92` poetic speech.
6. **Sarvam Stack (`<=2` Runtime Units + Keyless First-Run Pack) & Collision / Self-Critique:**  
   - **Runtime Units (`2`):** `1` FastAPI + SQLite + NumPy pause-contour backend + `1` Minimalist Poetry-Stage SPA.  
   - **Sarvam Stack:** `"Sarvam's latest TTS model"`, `Bulbul v4 Flash` (timetable-butchery counterfactual), `Document AI Extract` (`bbox_norm` scans printed verse pages), `dict_id` (*nuqta* & classical meter lexicon), `Saaras v4` (word timestamps comparing user recitation pauses), `Sarvam Dictate` (clean voice lookup/correction), `Mayura` (prose meaning card in user's language).  
   - **Keyless First-Run Pack:** 5 pre-auditioned multilingual poetry stages (`hi/ur`, `mr`, `ta`, `te`, `pa`) + `Flash` compare switch + live mic recitation pause check.  
   - **Collision Check:** Zero overlap with `BAN 1` (`Sodhanai` Tamil numbers), `BAN 2` (`Teen Dabbe` / `Director's Booth` / `Radio-Drama`), or `BAN 3`.  
   - **Self-Critique:** *Weakness:* Judges focused strictly on "practical B2B/civic utility" might view poetry as niche unless human skill/cultural payoff lands fast. *Mitigation:* Pair the instant 5-second `Flash vs Latest Model` shock with real cultural-learning utility (meaning card + *nuqta* pronunciation + live recitation pause meter!).

---

## 11. Compact Decision Summary (`B01`–`B10`)

| ID | Codename | Domain & Key Untouched Persona(s) | 15-Sec Hook & Adult Credibility | `Flash` Counterfactual Strength | `p95=9.4s` & Physics Safety | Unclaimed `BETA_FEEDBACK.md` Hook | Solo 80h Fit |
|---|---|---|---|---|---|---|---|
| **`B01`** | **MockPanel** | Interview Prep (`sanchita_hi_interview` / `_feedback`) | High — CV gap pushback + stutter diff | **Strong** (`Flash` sounds polite) | Pre-baked + upfront Q1..Q4 batch | `0/25` repos tested `_interview`/`_feedback` | **Very High** |
| **`B02`** | **KathaMap** | Heritage Plaques (`documentary` + `mr/ta/te/kn/pa`) | High — plaque `bbox` synced audio | **Strong** (`Flash` reads like signboard) | Pre-baked plaques + async `420`-ch stitch | Cross-chunk `500`-char drift + `Saaras` align | **High** |
| **`B03`** | **Chitthi** | Heirloom Letters (`latenight_warm` + `mr/ta/te/kn/pa`) | **Very High** — unreadable script -> warm voice | **Very Strong** (`Flash` reads like OTP) | Async keepsake native + 3 instant packs | `Mayura colloquial` + regional `[SIGH]`/`<whisper>` | **Very High** |
| **`B04`** | **HaqBol** | Tenant/Refund Disputes (`banking`/`recovery`/`care`) | High — practice vs pushy agent | **Strong** (`Flash` lacks pushback friction) | Pre-baked objections + upfront custom batch | First audit of `22` commercial/recovery voices | **High** |
| **`B05`** | **AapdaDrill** | 60s Safety Drills (`suspense` + `edtech`) | **Very High** — instant tension under clock | **Very Strong** (`<shout>`/`[COUGH]` vanish) | Pre-audited `[COUGH]`/`<shout>` drills (`0ms`) | `[COUGH]` retry yield + `<shout>` clipping + `Dictate` | **Very High** |
| **`B06`** | **BoliBridge** | Relocation Listening (`edtech` [7] + regional) | High — street speed/emotion ear gym | **Medium-Strong** (rely on `pace` + phrasing) | Pre-baked 4-city packs + async custom | `7`-voice `edtech` + `39`-voice `400` matrix | **High** |
| **`B07`** | **SwarSetu** | Fluency Soft-Onset (`simran_en_therapist`) | **Very High** — clinical `</whisper>` onset | **Irreplaceable** (`Flash` hard-attacks all words) | 15 pre-baked drills + NumPy onset-slope DSP | `</whisper>` soft-onset ramp + `therapist` breath | **Very High** |
| **`B08`** | **VarnanAD** | Blind Audio Description (`suspense`/`doc`) | High — mood cues fit dialogue gaps | **Very Strong** (`Flash` = cold screen reader) | Offline AD authoring + 3 pre-timed clips | Gap-fit `ch/s` scatter (`1.98 ch/s` overflow) | **Med-High** |
| **`B09`** | **DoPaksh** | Two-Voice Debate (`documentary` vs `news`) | Med-High — cited trade-off arena | **Medium-Strong** (`Flash` = flat pro/con list) | Pre-baked debates + upfront batch | Multi-speaker `<confused>`/`[SIGH]` friction | **High** |
| **`B10`** | **Sukhan** | Shayari & Verse *Waqfa* (`latenight_warm` + regional) | **Very High** — 5s visceral audio shock | **Irreplaceable** (`Flash` sprints over meter) | Pre-auditioned anthology + couplet async | `,`/`...`/`\n`/`[SIGH]` ms silence + *nuqta* `dict_id` | **Very High** |

---

## 12. Top-3 Highest-Conviction Recommendations (Solo ~80h Build)

1. **`B03` — `Chitthi` (Best Overall Human Resonance + Async Architecture + Regional Depth)**  
   Delivers *`Teen Dabbe`*-caliber 10-second emotional warmth with **100% adult cultural dignity**: scanning an unreadable handwritten family postcard (`Document AI` `bbox_norm` + `Prism` cursive check), translating naturally (`Mayura colloquial`), and hearing `ratan_hi_latenight_warm` / regional narration voices perform `[SIGH]`, `<whisper>` postscripts, `[LAUGH]`, and `...` pauses (`Flash` immediately fails as an emotionless OTP reader). Naturally async (`p95=9.4s` feels organic), showcases `5` untouched regional voices, and gives Sarvam's team an unmatched `BETA_FEEDBACK.md` on `Mayura colloquial` -> expressive TTS & `od-IN`/`ml-IN` fallback telemetry.

2. **`B01` — `MockPanel` (Best Practical Adult Utility + Completely Unclaimed `_interview`/`_feedback` Personas + Killer `Dictate` Synergy)**  
   Taps **`sanchita_hi_interview`** and **`sanchita_hi_feedback`** (`0/25` Track 09 repos even touched them!), pairs them with **CV `bbox_norm` gap targeting** and **`Sarvam Dictate` `corrections[]`** (literally turning `Dictate`'s self-correction metadata into a deterministic hesitation/backtrack meter!), solves `p95=9.4s` via upfront Q1..Q4 batching, and generates a benchmark report Sarvam's product engineers actually want to read.

3. **`B07` — `SwarSetu` (Most Technically Clever Use of Beta Physics + Meaningful Accessibility Impact)**  
   Converts mid-sentence **`</whisper>` closure** (an obscure Beta doc behavior everyone else treated as a glitch!) + **`[SIGH]`** + **`simran_en_therapist`** into a real **Easy Vocal Onset fluency & speech-pacing trainer**. `Bulbul v4 Flash` physically cannot demonstrate soft-onset transitions, `VaniStream`'s `+10.5 dB` `[SIGH]` trap is solved cleanly with **NumPy Voiced-Share & Onset-Slope DSP** rather than naive `dBFS`, and `BETA_FEEDBACK.md` delivers surgical acoustic evidence nobody else in Track 09 has measured.

*(Honorable Runner-Up if preferring instant high-adrenaline countdown energy over archival/coaching formats: **`B05` — `AapdaDrill`**, anchored on `16/16` `<shout>` + `[COUGH]` reliability and `Prism` `44ms` deterministic SOP scoring.)*
