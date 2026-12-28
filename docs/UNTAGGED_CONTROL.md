# Untagged Control — `[COUGH]` and `<shout>` vs Untagged Speech

> Generated: 2026-12-28T15:33:26.769549+00:00 · Public model label: **Sarvam's latest TTS model** · ASR proxy: `saaras:v4`
> Confidential preview identifiers are never written here; only public labels, measured telemetry, and `request_id`s are published.

## Headline

- **Voices / languages:** `4` (`en-IN`, `hi-IN`, `ta-IN`, `bn-IN` suspense voices)
- **Takes:** `3` tagged + `3` untagged per voice (`24` clips, `24` ok)
- **Pairs evaluated:** `12/12`
- **Mean duration delta (tagged − untagged):** `3.43 s` (median `3.10 s`)
- **Pairs with duration delta >= 0.35 s:** `12/12` (`100.0%`)
- **Pairs with more breathy segments when tagged:** `8/12` (`66.7%`)
- **Pairs with more cough-like transients when tagged:** `10/12` (`83.3%`)
- **Raw clipping:** tagged `4/12` clips vs untagged `2/12` clips
- **ASR proxy detected a spoken tag word:** tagged `0/12` (`0.0%`) vs untagged `0/12` (`0.0%`)
- **Control-calibrated verdict:** Tag effect is supported on this control: duration delta >= 0.35s in 12/12 pairs, breathy-segment increase in 8/12, transient-count increase in 10/12; ASR proxy detected a spoken tag word in 0/12 tagged clips.

## Per-voice summary

| Voice | Lang | Tagged mean s | Untagged mean s | Mean Δ s | Δ >= 0.35 s | Breathy mean tagged/untagged | Transient mean tagged/untagged | Clipped tagged/untagged | Tag spoken (ASR) tagged/untagged |
|---|---|---:|---:|---:|---:|---|---|---|---|
| `varun_en_suspense` | en-IN | 11.41 | 7.41 | 3.99 | 3/3 | 2.00/0.33 | 13.00/6.33 | 1/0 | 0/0 |
| `mukul_hi_suspense` | hi-IN | 9.41 | 6.96 | 2.45 | 3/3 | 1.00/0.33 | 12.00/10.00 | 1/1 | 0/0 |
| `aravind_ta_suspense` | ta-IN | 11.67 | 8.16 | 3.51 | 3/3 | 0.33/0.00 | 12.00/6.33 | 2/1 | 0/0 |
| `bimal_bn_suspense` | bn-IN | 9.73 | 5.97 | 3.75 | 3/3 | 5.00/0.00 | 11.00/9.33 | 0/0 | 0/0 |

## Pair-level results

| Pair | Voice | Lang | Tagged request_id | Untagged request_id | Tagged s | Untagged s | Δ s | Breathy Δ | Transient Δ | Strong transient Δ | Clipped Δ | Tag spoken (tagged) | Tag spoken (untagged) |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `pair_en-IN_1` | `varun_en_suspense` | en-IN | `20261228_2c362463-1a2e-4ea5-a732-0010421d7514` | `20261228_ebc9054f-c60c-4123-905f-b174b9646912` | 13.14 | 7.12 | 6.02 | 4.00 | 6.00 | 5.00 | 0.00 | — | — |
| `pair_en-IN_2` | `varun_en_suspense` | en-IN | `20261228_565caa49-a29b-4ee6-90d1-e183f049ca9a` | `20261228_758748ab-418d-441d-8be2-1486ef3afea2` | 10.34 | 7.76 | 2.58 | -1.00 | 7.00 | 9.00 | 0.00 | — | — |
| `pair_en-IN_3` | `varun_en_suspense` | en-IN | `20261228_0742bd1e-e241-4bba-a36c-8a39c4214f0b` | `20261228_898b22d6-75ae-4bc2-a0c8-abbdc4062bc7` | 10.74 | 7.36 | 3.38 | 2.00 | 7.00 | 4.00 | 1.00 | — | — |
| `pair_hi-IN_1` | `mukul_hi_suspense` | hi-IN | `20261228_3fc8a43e-ab31-40b6-8dc2-e84643c205e8` | `20261228_920df461-5136-40a6-89f2-662f8ded19ac` | 8.98 | 7.44 | 1.54 | -1.00 | 3.00 | 2.00 | 1.00 | — | — |
| `pair_hi-IN_2` | `mukul_hi_suspense` | hi-IN | `20261228_74594cd7-1312-4031-b941-6220662d6cc8` | `20261228_70dbfef3-6005-4dc5-88d7-462292f61f61` | 10.02 | 6.64 | 3.38 | 2.00 | 2.00 | 2.00 | -2.00 | — | — |
| `pair_hi-IN_3` | `mukul_hi_suspense` | hi-IN | `20261228_5054833c-a81b-4d27-bb0f-b76eef3f21d6` | `20261228_1ab665bc-e776-4bc8-a6b1-268749cbfe72` | 9.22 | 6.80 | 2.42 | 1.00 | 1.00 | 5.00 | 0.00 | — | — |
| `pair_ta-IN_1` | `aravind_ta_suspense` | ta-IN | `20261228_5c604615-3038-49e8-810e-f9bbc6e3bd5f` | `20261228_2b6da05f-3ffe-4764-8349-3bef1cb02e4b` | 10.10 | 7.76 | 2.34 | 0.00 | 5.00 | 7.00 | 1.00 | — | — |
| `pair_ta-IN_2` | `aravind_ta_suspense` | ta-IN | `20261228_ab83a554-8cc8-4658-997b-820aa89a759a` | `20261228_5ed12893-18d9-44fc-8475-61215e3429a2` | 12.18 | 8.24 | 3.94 | 1.00 | 8.00 | 5.00 | 0.00 | — | — |
| `pair_ta-IN_3` | `aravind_ta_suspense` | ta-IN | `20261228_431eb849-c9cd-4e82-92e0-3fbe011f18b1` | `20261228_05718c7a-9ab3-48c1-8dee-eefcf91df853` | 12.74 | 8.48 | 4.26 | 0.00 | 4.00 | 5.00 | 0.00 | — | — |
| `pair_bn-IN_1` | `bimal_bn_suspense` | bn-IN | `20261228_4f693d1e-f882-48db-9e0a-442bc7d4997e` | `20261228_ef56812f-7f51-430b-b1bb-0efc413689b0` | 8.34 | 5.52 | 2.82 | 1.00 | 5.00 | 5.00 | 0.00 | — | — |
| `pair_bn-IN_2` | `bimal_bn_suspense` | bn-IN | `20261228_a5091006-f043-40f8-b43c-3a780951ffde` | `20261228_f7c2f288-54be-4ae2-8a60-460aa76210b9` | 11.78 | 6.16 | 5.62 | 13.00 | 0.00 | 4.00 | 0.00 | — | — |
| `pair_bn-IN_3` | `bimal_bn_suspense` | bn-IN | `20261228_5d8edacd-b1f1-49c9-bf38-7e2a0aa43bf4` | `20261228_fce839b7-5b7c-44c5-adcb-3845c63c1f46` | 9.06 | 6.24 | 2.82 | 1.00 | 0.00 | 1.00 | 0.00 | — | — |

## ASR tag-spoken proxy

Saaras v4 transcribed each clip; the table flags tag words (English and Indic equivalents of cough/shout/fear) in the transcript. This is an automated proxy for whether the tag is spoken aloud, not a human listening judgment.

| Clip | Condition | Request ID | Transcript | Detected tag words |
|---|---|---|---|---|
| `bn-IN_bimal_bn_suspense_tagged_take1` | tagged | `20261228_b773585f-b550-4dff-af71-c026f42d1b29` | বাঁচাও! কড়াইয়ের তেলে আগুন লেগেছে, চারদিকে ধোঁয়া। আমি কিছু দেখতে পাচ্ছি না, আমি কি করব? | — |
| `bn-IN_bimal_bn_suspense_tagged_take2` | tagged | `20261228_2ecdd833-bb20-48a2-a275-51f5861416f2` | বাঁচাও! কড়াইয়ের তেলে আগুন লেগেছে, চারদিকে ধোঁয়া। আমি কিছু দেখতে পাচ্ছি না। আমি কি করব? | — |
| `bn-IN_bimal_bn_suspense_tagged_take3` | tagged | `20261228_2827eb55-b4e5-4393-814c-43f836ca186a` | বাঁচাও! কড়াইয়ের তেলে আগুন লেগেছে, চারদিকে ধোঁয়া। আমি কিছু দেখতে পাচ্ছি না। আমি কি করব? | — |
| `bn-IN_bimal_bn_suspense_untagged_take1` | untagged | `20261228_c43dac0d-79fd-4a8c-8a0b-9bc0843bae0b` | বাঁচাও! কড়াইয়ের তেলে আগুন লেগেছে। চারদিকে ধোঁয়া। আমি কিছু দেখতে পাচ্ছি না। আমি কি করব? | — |
| `bn-IN_bimal_bn_suspense_untagged_take2` | untagged | `20261228_9a99870c-ffa2-496a-8689-78f6e574b74e` | বাঁচাও! কড়াইয়ের তেলে আগুন লেগেছে। চারদিকে ধোঁয়া। আমি কিছু দেখতে পাচ্ছি না। আমি কি করব? | — |
| `bn-IN_bimal_bn_suspense_untagged_take3` | untagged | `20261228_d661705e-23c5-488e-9b90-e19d62f3db42` | বাঁচাও! কড়াইয়ের তেলে আগুন লেগেছে, চারদিকে ধোঁয়া। আমি কিছু দেখতে পাচ্ছি না। আমি কি করব? | — |
| `en-IN_varun_en_suspense_tagged_take1` | tagged | `20261228_8e40c26a-fafa-488e-b4f5-698338ffb359` | Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? | — |
| `en-IN_varun_en_suspense_tagged_take2` | tagged | `20261228_09faf90f-b2a9-494f-adbd-a641d0a39c2f` | Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? | — |
| `en-IN_varun_en_suspense_tagged_take3` | tagged | `20261228_88f4d009-5ad0-4432-98d7-8c2a0d5fdca7` | Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? | — |
| `en-IN_varun_en_suspense_untagged_take1` | untagged | `20261228_d84b1cd4-84e7-4d8d-b14d-b8f7f1b915f1` | Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? | — |
| `en-IN_varun_en_suspense_untagged_take2` | untagged | `20261228_c97a4069-d45c-44f6-92a3-2af7081eac70` | Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? | — |
| `en-IN_varun_en_suspense_untagged_take3` | untagged | `20261228_e3669fc5-c355-4a5b-a86a-83094a04b7b3` | Help! The oil in the pan has caught fire. Smoke is everywhere. I cannot see. What do I do? | — |
| `hi-IN_mukul_hi_suspense_tagged_take1` | tagged | `20261228_6f1bc45e-8160-49f2-894a-e44d995c88f9` | बचाओ! कड़ाही में तेल में आग लग गई है। चारों तरफ धुआं है। मुझे कुछ दिख नहीं रहा। मैं क्या करूँ? | — |
| `hi-IN_mukul_hi_suspense_tagged_take2` | tagged | `20261228_37a75dda-49a5-452b-846c-a612946410de` | बचाओ! कड़ाही में तेल में आग लग गई है। चारों तरफ धुआं है। मुझे कुछ दिख नहीं रहा। मैं क्या करूँ? | — |
| `hi-IN_mukul_hi_suspense_tagged_take3` | tagged | `20261228_186c6ad7-8078-4566-8460-468592aa6ad1` | बचाओ! कड़ाही में तेल में आग लग गई है। चारों तरफ धुआं है। मुझे कुछ दिख नहीं रहा। मैं क्या करूँ? | — |
| `hi-IN_mukul_hi_suspense_untagged_take1` | untagged | `20261228_71a8ef97-8d6e-4a69-93a6-37e7b13dd963` | बचाओ! कड़ाही में तेल में आग लग गई है। चारों तरफ धुआं है। मुझे कुछ दिख नहीं रहा। मैं क्या करूँ? | — |
| `hi-IN_mukul_hi_suspense_untagged_take2` | untagged | `20261228_004a43a3-5991-42e3-9feb-c35c66a0e2ef` | बचाओ! कड़ाही में तेल में आग लग गई है। चारों तरफ धुआं है। मुझे कुछ दिख नहीं रहा। मैं क्या करूँ? | — |
| `hi-IN_mukul_hi_suspense_untagged_take3` | untagged | `20261228_29f1a90d-87f4-429c-8819-b69242a83180` | बचाओ! कड़ाही में तेल में आग लग गई है। चारों तरफ धुआं है। मुझे कुछ दिख नहीं रहा। मैं क्या करूँ? | — |
| `ta-IN_aravind_ta_suspense_tagged_take1` | tagged | `20261228_6435ac42-b4bc-49ed-9e2f-7a819279819b` | உதவி! கடாயில் எண்ணெய் தீப்பிடித்து விட்டது. எங்கும் புகை. எனக்கு எதுவும் தெரியவில்லை. நான் என்ன செய்வது? | — |
| `ta-IN_aravind_ta_suspense_tagged_take2` | tagged | `20261228_ed239992-5548-49be-80a1-6c2ff325e895` | உதவி! கடாயில் எண்ணெய் தீப்பிடித்து விட்டது. எங்கும் புகை. எனக்கு எதுவும் தெரியவில்லை. நான் என்ன செய்வது? | — |
| `ta-IN_aravind_ta_suspense_tagged_take3` | tagged | `20261228_4d6c8e8e-dcd7-45da-8bbd-e2b52a2fca70` | உதவி! கடாயில் எண்ணெய் தீப்பிடித்துவிட்டது. எங்கும் புகை. எனக்கு எதுவும் தெரியவில்லை. நான் என்ன செய்வது? | — |
| `ta-IN_aravind_ta_suspense_untagged_take1` | untagged | `20261228_f1bc88f8-7ab7-413b-994c-ccc4cced8cd8` | உதவி! கடாயில் எண்ணெய் தீப்பிடித்துவிட்டது. எங்கும் புகை. எனக்கு எதுவும் தெரியவில்லை. நான் என்ன செய்வது? | — |
| `ta-IN_aravind_ta_suspense_untagged_take2` | untagged | `20261228_be6c3ce4-9153-4367-857d-9217bf4f374f` | உதவி, கடாயில் எண்ணெய் தீப்பிடித்துவிட்டது. எங்கும் புகை. எனக்கு எதுவும் தெரியவில்லை. நான் என்ன செய்வது? | — |
| `ta-IN_aravind_ta_suspense_untagged_take3` | untagged | `20261228_cdcc141b-bd08-42c5-bc5d-ba1ca74212df` | உதவி! கடாயில் எண்ணெய் தீப்பிடித்துவிட்டது. எங்கும் புகை. எனக்கு எதுவும் தெரியவில்லை. நான் என்ன செய்வது? | — |

## Interpretation

- **Tag effect is acoustic, not lexical, in this sample.** Saaras v4 transcribed the same words for tagged and untagged clips and detected no spoken tag words (`0/12` tagged, `0/12` untagged); the tags were not read aloud as words like "cough", "shout", or "fear".
- **Duration and burst evidence:** tagged clips were longer in `12/12` pairs (mean `3.43 s`), with more breathy segments in `8/12` and more cough-like transients in `10/12`; strong transients (`score >= 0.55`) increased in `12/12` pairs.
- **Raw clipping is not exclusive to tagged takes:** tagged `4/12` clips (max `1` clipped sample(s)) vs untagged `2/12` clips (max `2` clipped sample(s)) hit raw `0.0 dBFS`; all clips were mastered to `-1.0 dBTP`.
- **Human listening is still pending:** the blind panel kit is ready; do not treat the acoustic/ASR proxy as a substitute for listener ratings.

## Blind 5-listener panel kit (human ratings pending)

- **Kit:** `data/fixtures/audio/controls/panel.html` (self-contained local HTML; neutral clip filenames under `data/fixtures/audio/controls/panel/`).
- **Instructions:** `data/fixtures/audio/controls/panel_instructions.md`.
- **Design:** 12 blind A/B pairs (4 voices × 3 takes), randomized pair order and A/B swap per listener (`L1`–`L5`). Each listener answers cough identification, shout/urgency, spoken-tag detection, and emergency-drill preference, then exports JSON.
- **Status:** **human ratings pending** — no listener scores have been fabricated or recorded yet. Aggregate returned JSON files with `python scripts/untagged_control.py --aggregate-panel panel_L1.json ...`.

## Methodology

- **Prompt:** the built-in `grease-fire` panic prompt for each language. The **tagged** condition keeps the shipped `<shout>`, `[COUGH]`, and `<fear>` tags; the **untagged** condition uses the exact same words with all tags stripped (`strip_tags`).
- **Pairing:** 3 tagged takes and 3 untagged takes per voice at `pace=1.0`, `loudness=1.0`, `temperature=0.6`, paired by take index. All clips are synthesized with **Sarvam's latest TTS model**.
- **Measurements (raw 24 kHz PCM before mastering):** duration, raw peak/clipped samples, cough-like transient count (`backend.audio_dsp.detect_cough_transients`), strong transient count (`score >= 0.55`), breathy segments (`backend.audio_dsp.breathy_segments`), and raw clipping. Mastered playback clips are saved at `-1.0 dBTP`.
- **Tag spoken aloud:** Saaras v4 ASR transcript is searched for English and Indic tag words; this is a proxy, not a listening test.

## Honest limitations

- **Automated acoustic + ASR evidence only.** No human listening scores exist yet; the 5-listener blind panel kit is ready but ratings are pending.
- **Single prompt per voice, 4 voices.** Results cover the `grease-fire` panic prompt for `en-IN`, `hi-IN`, `ta-IN`, and `bn-IN` suspense voices; they do not establish behavior for every prompt, voice, or language.
- **ASR proxy can miss or hallucinate tag words.** A cough sound may be transcribed as a non-word or omitted, and an untagged breath may be transcribed as a cough word; the panel is the human check.
- **Acoustic heuristics are not ground truth.** Breathy-segment and transient detectors are deterministic heuristics from `backend/audio_dsp.py`; they are calibrated against the untagged control, not against human labels.
- **TTS is stochastic.** Takes vary with `temperature=0.6`; 3 takes per condition is a small sample.

## Reproducibility

```bash
python scripts/untagged_control.py
python scripts/untagged_control.py --build-panel-only
python scripts/untagged_control.py --aggregate-panel panel_L1.json panel_L2.json panel_L3.json panel_L4.json panel_L5.json
python scripts/nda_guard.py
```
