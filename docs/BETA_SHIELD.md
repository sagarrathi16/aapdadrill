# AapdaDrill — TTS Preflight Shield: Break → Fix → Prove

> Generated `2026-12-28T15:02:21.309805+00:00` · Public model label: **"Sarvam's latest TTS model"** · Speaker `varun_en_suspense` · Lang `en-IN` · Max chars `420`
> Confidential preview identifiers are never written here; only unmodified `request_id`s, `warnings`, and measured telemetry are published.

## What we fixed

- **Deterministic preflight shield** (`backend/tts_shield.py`, CLI `scripts/tts_shield.py`) runs before every `SarvamTTS.synthesize` call and in `_custom_panic_text`.
- **Unknown tags and SSML stripped**: unsupported `<...>` tags, unknown `[BRACKET]` tags, HTML comments, `<script>`/`<style>` blocks, and SSML markup are removed while the supported 8 closing emotion tags (`<happy>`, `<sad>`, `<angry>`, `<fear>`, `<confused>`, `<lust>`, `<whisper>`, `<shout>`) and 4 sound tags (`[LAUGH]`, `[CRY]`, `[SIGH]`, `[COUGH]`) are preserved.
- **Stacked/nested tags flattened**: nested emotion tags keep the outermost tag, duplicate sound tags collapse, sound tags inside emotion tags move after the closing tag, and unbalanced tags are closed or dropped.
- **Tags-only prompts rejected before the API**: no wasted call and no spoken tag words.
- **Over-length prompts truncated** to the 420-character ceiling on a sentence/word boundary with balanced tags; Bulbul v4 Flash strips all expressive tags because Flash supports none.
- **Raw clipping risk flagged** deterministically (`low`/`medium`/`high` with reasons); playback still goes through the existing `-1.0 dBTP` mastering in `backend/audio_dsp.py`.
- **Fast**: 1400 shield runs averaged **56.16 µs** (p95 176.5 µs, max 437.3 µs), no LLM or network in the hot path.

## Live findings

- Unknown tags: raw tag words spoken `sarcasm, scream` (transcript `Help! Fire in the kitchen. Less than sarcasm. Greater than. Stay calm. Less than by sarcasm. Greater than. Scream. Call 112 now.`); shielded tag words spoken `none` (transcript `Help! Fire in the kitchen. Stay calm. Call 112 now.`).
- SSML: raw 26.58s with 2 samples and tag words `speak, prosody, break` (transcript `Less than speak, greater than less than, prosody rate equals fast, greater than level, equals strong, greater than help, fire in the kitchen, less than, by prosody, greater than, less than, break time equals 500 MS by, greater than, call 112 now, less than by speak, greater than.`); shielded 5.2s with 0 samples raw, mastered -1.0 dBTP with 0 samples clipped, tag words `none` (transcript `Help! Fire in the kitchen. Call 112 now.`).
- Stacked tags: raw API warnings `["'[COUGH]' was repeated 2 times; merged into one", "conflicting tags '<shout> <fear>' resolved to '<fear>'"]`; shielded API warnings `[]` (shield pre-normalizes to the outermost `<shout>` and one `[COUGH]`).
- Tags-only: raw HTTP 200 with 2.4s of audio (transcript `—`); shielded status `rejected_by_shield` (rejected before the API call).
- Over-length: raw 454 chars -> 36.28s with 3 samples; shielded 418 chars -> 30.1s with 1 sample raw, mastered -1.0 dBTP with 0 samples clipped; Dictate raw failed (ClipTooLongError: Audio clip is 36.3s; Dictate accepts <= 30s), shielded failed (ClipTooLongError: Audio clip is 30.1s; Dictate accepts <= 30s).
- Shout clipping: raw 0 samples; shielded 1 sample raw -> mastered -1.0 dBTP with 0 samples clipped; shield clipping risk `high`.
- Totals: raw tag words spoken in `2` trap(s) vs `0` shielded; `1` prompt(s) rejected before the API; shielded mastered peaks <= -1.0 dBTP with zero clipped samples = `True`.

## Before / After (live calls)

| Trap | Raw status | Raw request_id | Raw tag words spoken | Raw clipped samples | Shielded status | Shielded request_id | Shielded tag words spoken | Shielded mastered dBTP | Shielded warnings |
|---|---|---|---|---:|---|---|---|---:|---|
| `unknown_tag` | 200 | `20261228_0bcaf48d-6900-47a0-aac2-71fd87ff17c5` | sarcasm, scream | 0 | 200 | `20261228_82895765-1048-4271-af92-36e08b6e1484` | none | -1.0 | `[]` |
| `stacked_tags` | 200 | `20261228_93bac3ad-885d-43c8-8bc1-7c840f2b9957` | none | 0 | 200 | `20261228_189cadcf-5e71-4215-aae1-137bb4990cb3` | none | -1.0 | `[]` |
| `tags_only` | 200 | `20261228_c3bf8737-fe17-4a26-9d70-05e37ea564a2` | none | 0 | rejected_by_shield | `—` | — | — | `['tags_only']` |
| `ssml` | 200 | `20261228_78dd4efa-79a5-4e3c-9eba-d3192c46ec17` | speak, prosody, break | 2 | 200 | `20261228_c9c7ac6c-92b7-4962-92ef-95ed24c2b3b1` | none | -1.0 | `[]` |
| `over_length` | 200 | `20261228_9736c067-de20-4fed-8560-7dc885214b73` | dictate failed | 3 | 200 | `20261228_782019d8-20c8-4515-ad05-852d18f4dc13` | dictate failed | -1.0 | `[]` |
| `shout_clipping` | 200 | `20261228_9d2cd0f7-215e-45d3-a102-0d8c5beb184c` | none | 0 | 200 | `20261228_959ae373-ea1c-4849-89e9-59476a3fd2b6` | none | -1.0 | `[]` |

**Summary:** `6/6` raw calls succeeded; `5/6` shielded calls succeeded (`1` rejected by the shield before the API); raw tag words appeared in `2` trap transcript(s) vs `0` shielded; raw clipping appeared in `2` trap(s); shielded mastered peaks <= `-1.0 dBTP` with zero clipped samples = `True`.

## Per-trap detail

### `unknown_tag` — Unknown angle tag + unknown bracket tag

- **Raw text** (93 chars): `<shout>Help! Fire in the kitchen!</shout> <sarcasm>Stay calm</sarcasm> [SCREAM] Call 112 now!`
- **Shielded text** (65 chars): `<shout>Help! Fire in the kitchen!</shout> Stay calm Call 112 now!`
- **Shield**: ok `True`, changed `True`, warnings `['unknown_tag', 'clipping_risk']`, removed `['<sarcasm>', '</sarcasm>', '[SCREAM]']`, kept `['<shout>', '</shout>']`, clipping risk `medium` (['shout_tag', 'multiple_exclamations']), latency `110.7 µs`
- **Raw call**: status `200`, request_id `20261228_0bcaf48d-6900-47a0-aac2-71fd87ff17c5`, warnings `[]`, latency `6965.8 ms`, raw peak `-0.14 dBFS`, clipped samples `0`, duration `11.86 s`, clip `audio/shield/unknown_tag_raw.wav`
  - Dictate transcript: `Help! Fire in the kitchen. Less than sarcasm. Greater than. Stay calm. Less than by sarcasm. Greater than. Scream. Call 112 now.`
- **Shielded call**: status `200`, request_id `20261228_82895765-1048-4271-af92-36e08b6e1484`, warnings `[]`, latency `2214.6 ms`, raw clipped samples `0`, mastered peak `-1.0 dBTP`, mastered clipped samples `0`, duration `5.86 s`, clip `audio/shield/unknown_tag_shielded.wav`
  - Dictate transcript: `Help! Fire in the kitchen. Stay calm. Call 112 now.`

### `stacked_tags` — Stacked/nested tags + duplicate sound tag

- **Raw text** (83 chars): `<shout><fear>Help! Fire in the kitchen!</fear></shout> [COUGH][COUGH] Call 112 now!`
- **Shielded text** (63 chars): `<shout>Help! Fire in the kitchen!</shout> [COUGH] Call 112 now!`
- **Shield**: ok `True`, changed `True`, warnings `['stacked_tags', 'clipping_risk']`, removed `[]`, kept `['<shout>', '</shout>', '[COUGH]']`, clipping risk `high` (['shout_tag', 'multiple_exclamations', 'cough_with_shout']), latency `116.9 µs`
- **Raw call**: status `200`, request_id `20261228_93bac3ad-885d-43c8-8bc1-7c840f2b9957`, warnings `["'[COUGH]' was repeated 2 times; merged into one", "conflicting tags '<shout> <fear>' resolved to '<fear>'"]`, latency `3330.2 ms`, raw peak `-0.28 dBFS`, clipped samples `0`, duration `7.14 s`, clip `audio/shield/stacked_tags_raw.wav`
  - Dictate transcript: `Help, fire in the kitchen. Call 112 now.`
- **Shielded call**: status `200`, request_id `20261228_189cadcf-5e71-4215-aae1-137bb4990cb3`, warnings `[]`, latency `2064.2 ms`, raw clipped samples `0`, mastered peak `-1.0 dBTP`, mastered clipped samples `0`, duration `5.46 s`, clip `audio/shield/stacked_tags_shielded.wav`
  - Dictate transcript: `Help! Fire in the kitchen. Call 112 now.`

### `tags_only` — Tags only (no speakable text)

- **Raw text** (37 chars): `<shout></shout> [COUGH] <fear></fear>`
- **Shielded text** (0 chars): `—`
- **Shield**: ok `False`, changed `True`, warnings `['tags_only']`, removed `[]`, kept `['<shout>', '</shout>', '[COUGH]', '<fear>', '</fear>']`, clipping risk `low` ([]), latency `186.6 µs`
- **Raw call**: status `200`, request_id `20261228_c3bf8737-fe17-4a26-9d70-05e37ea564a2`, warnings `[]`, latency `1658.0 ms`, raw peak `-0.71 dBFS`, clipped samples `0`, duration `2.4 s`, clip `audio/shield/tags_only_raw.wav`
  - Dictate transcript: `—`
- **Shielded call**: status `rejected_by_shield`, request_id `—`, warnings `['tags_only']`, latency `— ms`, raw clipped samples `—`, mastered peak `— dBTP`, mastered clipped samples `—`, duration `— s`, clip `—`
  - Dictate transcript: `—`

### `ssml` — SSML markup

- **Raw text** (143 chars): `<speak><prosody rate="fast"><emphasis level="strong">Help! Fire in the kitchen!</emphasis></prosody><break time="500ms"/> Call 112 now!</speak>`
- **Shielded text** (40 chars): `Help! Fire in the kitchen! Call 112 now!`
- **Shield**: ok `True`, changed `True`, warnings `['unknown_tag', 'ssml_stripped']`, removed `['<speak>', '<prosody rate="fast">', '<emphasis level="strong">', '</emphasis>', '</prosody>', '<break time="500ms"/>', '</speak>']`, kept `[]`, clipping risk `low` (['multiple_exclamations']), latency `303.6 µs`
- **Raw call**: status `200`, request_id `20261228_78dd4efa-79a5-4e3c-9eba-d3192c46ec17`, warnings `["'<emphasis' was resolved to '[emphasis]'"]`, latency `4419.6 ms`, raw peak `-0.0 dBFS`, clipped samples `2`, duration `26.58 s`, clip `audio/shield/ssml_raw.wav`
  - Dictate transcript: `Less than speak, greater than less than, prosody rate equals fast, greater than level, equals strong, greater than help, fire in the kitchen, less than, by prosody, greater than, less than, break time equals 500 MS by, greater than, call 112 now, less than by speak, greater than.`
- **Shielded call**: status `200`, request_id `20261228_c9c7ac6c-92b7-4962-92ef-95ed24c2b3b1`, warnings `[]`, latency `1942.1 ms`, raw clipped samples `0`, mastered peak `-1.0 dBTP`, mastered clipped samples `0`, duration `5.2 s`, clip `audio/shield/ssml_shielded.wav`
  - Dictate transcript: `Help! Fire in the kitchen. Call 112 now.`

### `over_length` — Over-length prompt (>420 chars, <500 API cap)

- **Raw text** (454 chars): `<shout>Help! The oil in the pan has caught fire! Smoke is everywhere! I cannot see! The flames are rising! Everyone is shouting! Please tell me what to do right now! I am panicking! Call 112! Help me! The kitchen is full of smoke! I cannot breathe! Hurry! The fire is spreading fast! I need help immediately! The alarm is blaring! People are running! I do not know where the extinguisher is! Please answer now!</shout> [COUGH] <fear>What do I do?!</fear>`
- **Shielded text** (418 chars): `<shout>Help! The oil in the pan has caught fire! Smoke is everywhere! I cannot see! The flames are rising! Everyone is shouting! Please tell me what to do right now! I am panicking! Call 112! Help me! The kitchen is full of smoke! I cannot breathe! Hurry! The fire is spreading fast! I need help immediately! The alarm is blaring! People are running! I do not know where the extinguisher is! Please answer now!</shout>`
- **Shield**: ok `True`, changed `True`, warnings `['over_length', 'clipping_risk']`, removed `[]`, kept `['<shout>', '</shout>', '[COUGH]', '<fear>', '</fear>']`, clipping risk `high` (['shout_tag', 'multiple_exclamations', 'high_exclamation_density', 'long_prompt']), latency `272.2 µs`
- **Raw call**: status `200`, request_id `20261228_9736c067-de20-4fed-8560-7dc885214b73`, warnings `[]`, latency `5716.7 ms`, raw peak `-0.0 dBFS`, clipped samples `3`, duration `36.28 s`, clip `audio/shield/over_length_raw.wav`
  - Dictate transcript: `error: ClipTooLongError: Audio clip is 36.3s; Dictate accepts <= 30s`
- **Shielded call**: status `200`, request_id `20261228_782019d8-20c8-4515-ad05-852d18f4dc13`, warnings `[]`, latency `9398.5 ms`, raw clipped samples `1`, mastered peak `-1.0 dBTP`, mastered clipped samples `0`, duration `30.1 s`, clip `audio/shield/over_length_shielded.wav`
  - Dictate transcript: `error: ClipTooLongError: Audio clip is 30.1s; Dictate accepts <= 30s`

### `shout_clipping` — High-energy shout clipping risk

- **Raw text** (76 chars): `<shout>HELP! FIRE! FIRE! EVERYONE GET OUT NOW! CALL 112! HELP! HELP!</shout>`
- **Shielded text** (76 chars): `<shout>HELP! FIRE! FIRE! EVERYONE GET OUT NOW! CALL 112! HELP! HELP!</shout>`
- **Shield**: ok `True`, changed `False`, warnings `['clipping_risk']`, removed `[]`, kept `['<shout>', '</shout>']`, clipping risk `high` (['shout_tag', 'multiple_exclamations', 'high_exclamation_density', 'all_caps_text']), latency `217.5 µs`
- **Raw call**: status `200`, request_id `20261228_9d2cd0f7-215e-45d3-a102-0d8c5beb184c`, warnings `[]`, latency `5522.5 ms`, raw peak `-0.22 dBFS`, clipped samples `0`, duration `9.2 s`, clip `audio/shield/shout_clipping_raw.wav`
  - Dictate transcript: `Help! Fire! Fire! Everyone get out now. Call 112. Help! Help!`
- **Shielded call**: status `200`, request_id `20261228_959ae373-ea1c-4849-89e9-59476a3fd2b6`, warnings `[]`, latency `3158.1 ms`, raw clipped samples `1`, mastered peak `-1.0 dBTP`, mastered clipped samples `0`, duration `9.68 s`, clip `audio/shield/shout_clipping_shielded.wav`
  - Dictate transcript: `Help! Fire! Fire! Everyone get out now. Call 112. Help! Help!`

## Honest limitations

- Live evidence is one take per trap on `varun_en_suspense` / `en-IN`; TTS is stochastic (temperature 0.6), so tag-spoken behavior can vary across takes, voices, and languages.
- Tag-spoken detection is inferred from `POST /v2/dictate` transcript word matches, not human audition; ASR may normalize, omit, or hallucinate tag words. The raw and shielded WAVs are bundled under `data/fixtures/audio/shield/` for human review.
- `[COUGH]` is a supported sound tag and is preserved by design; ASR can transcribe an actual cough as the word `cough`, so `cough` transcript matches are ambiguous.
- The shield flags raw clipping risk but does not change loudness; the existing `-1.0 dBTP` mastering in `backend/audio_dsp.py` is what removes clipped playback samples.
- The over-length trap is above AapdaDrill's 420-character ceiling but below the API's 500-character scalar cap. Prompts above the API cap are rejected by the API unless the shield truncates them first, which the app path now does.
- Over-length clips can exceed Dictate's 30s cap, in which case no transcript is recorded for that trap; the WAVs are bundled for human review.
- Truncation cuts at the character budget and closes any open emotion tag; trailing tags/text after the cut are dropped (the over-length shielded clip keeps `<shout>...</shout>` but drops the trailing `[COUGH] <fear>...</fear>`).
- The raw API resolved conflicting stacked tags to `<fear>` with a warning in this run; the shield deterministically keeps the outermost `<shout>`. Both are expressive; the shield's choice is documented and tested.
- The shield is a deterministic syntax/format/budget preflight only; it does not translate text or validate semantic safety.

## Reproduce

```bash
.venv/Scripts/python.exe scripts/shield_evidence.py
.venv/Scripts/python.exe scripts/export_beta_feedback.py
.venv/Scripts/python.exe scripts/nda_guard.py
.venv/Scripts/python.exe -m pytest -q
```
