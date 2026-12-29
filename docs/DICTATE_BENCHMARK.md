# Dictate Panic Self-Correction Benchmark

> Generated: 2026-12-28T16:08:09.305163+00:00 · Dictate model: `dictate-v1-2026-11-05` · Saaras baseline: `saaras:v4` · Audio fixtures: **Sarvam's latest TTS model**
> Confidential preview identifiers are never written here; only public labels, measured telemetry, and `request_id`s are published.

## Headline

- **Utterances:** `20` (10 Hinglish, 3 Hindi, 3 English, 2 Tamil, 2 Bengali); TTS ok `20`, Dictate ok `20`, Saaras ok `20`
- **Dictate cleaned-text recovery:** `8/20` (`40.0%`)
- **Raw transcript recovery (no cleanup):** `0/20` (`0.0%`)
- **Saaras v4 raw recovery:** `0/20` (`0.0%`)
- **Dictate clean WER vs intended final:** mean `0.466`, median `0.472`
- **Dictate raw WER vs spoken utterance:** mean `0.079`, median `0.071`
- **Backtrack diff changed:** `15/20`; `corrections[]` non-empty: `0/20`; overlap with spoken backtracks: `0`
- **Latency:** Dictate p50 `7103.9 ms`, p95 `13968.7 ms`; Saaras p50 `5064.4 ms`, p95 `9438.7 ms`; TTS p50 `3605.3 ms`
- **Degraded / fallback:** `0` degraded, `0` Saaras fallback
- **Verdict:** Dictate cleaned-text recovery 8/20 (40.0%) vs raw transcript 0/20 (0.0%) vs Saaras v4 0/20 (0.0%).

## Per-language summary

| Lang | Total | Dictate ok | Recovered (cleaned) | Recovered (raw) | Saaras ok | Saaras recovered | Mean clean WER |
|---|---:|---:|---:|---:|---:|---:|---:|
| bn-IN | 2 | 2 | 0 | 0 | 2 | 0 | 0.472 |
| en-IN | 3 | 3 | 3 | 0 | 3 | 0 | 0.048 |
| hi-IN | 13 | 13 | 5 | 0 | 13 | 0 | 0.518 |
| ta-IN | 2 | 2 | 0 | 0 | 2 | 0 | 0.750 |

## Per-category summary

| Category | Total | Dictate ok | Recovered (cleaned) | Recovered (raw) | Saaras recovered | Mean clean WER |
|---|---:|---:|---:|---:|---:|---:|
| bengali | 2 | 2 | 0 | 0 | 0 | 0.472 |
| english | 3 | 3 | 3 | 0 | 0 | 0.048 |
| hindi | 3 | 3 | 0 | 0 | 0 | 0.557 |
| hinglish | 10 | 10 | 5 | 0 | 0 | 0.506 |
| tamil | 2 | 2 | 0 | 0 | 0 | 0.750 |

## Per-utterance Dictate results

| ID | Lang | Mode | Recovered | Raw WER | Clean WER | Backtrack changed | corrections[] | Dictate ms | Request ID |
|---|---|---|---|---:|---:|---|---:|---:|---|
| `dc01_kitchen_lid` | hi-IN | codemix | no | 0.077 | 0.750 | no | 0 | 11152.2 | `20261228_fd1a1f50-c8b2-4ff8-afa5-80dcc9fa1ea4` |
| `dc02_choking_blows` | hi-IN | codemix | no | 0.188 | 0.900 | no | 0 | 13361.1 | `20261228_fe686bdc-5fca-4bc7-976d-775caeb85dde` |
| `dc03_electrical_breaker` | hi-IN | codemix | no | 0.214 | 1.286 | no | 0 | 5952.2 | `20261228_e17e3dd9-989d-4e22-a6e7-cb44d7bf2208` |
| `dc04_fire_blanket` | hi-IN | codemix | yes | 0.000 | 0.000 | yes | 0 | 7730.6 | `20261228_27e61cab-e0c7-457c-b046-ea0138889898` |
| `dc05_glass_to_metal_lid` | hi-IN | codemix | yes | 0.071 | 0.125 | yes | 0 | 6405.5 | `20261228_39d80a9e-9bfe-4087-aa26-7674fb775a31` |
| `dc06_stairs_not_lift` | hi-IN | codemix | no | 0.133 | 0.778 | yes | 0 | 7881.1 | `20261228_921b5202-97c8-4d9a-89a7-96cd752315b7` |
| `dc07_stove_off` | hi-IN | codemix | yes | 0.375 | 0.364 | yes | 0 | 13773.5 | `20261228_765e2055-47ba-45b3-a0bb-9aea3bbf535e` |
| `dc08_112_first` | hi-IN | codemix | yes | 0.133 | 0.111 | yes | 0 | 6658.1 | `20261228_2478c349-05d6-4de3-a329-c800ded907c4` |
| `dc09_burn_cool_water` | hi-IN | codemix | yes | 0.062 | 0.000 | yes | 0 | 6759.0 | `20261228_36217b9e-7ccf-436d-bcf3-ca023f12cd4e` |
| `dc10_gas_leak` | hi-IN | codemix | no | 0.077 | 0.750 | no | 0 | 17677.8 | `20261228_67cdda78-a640-4f4b-a2d5-07725af0a85b` |
| `dc11_hindi_pani` | hi-IN | transcribe | no | 0.000 | 0.625 | yes | 0 | 7082.0 | `20261228_8b7619d4-8a58-40e0-9257-03fb8739f7a1` |
| `dc12_hindi_dawai` | hi-IN | transcribe | no | 0.000 | 0.714 | no | 0 | 7634.7 | `20261228_c23fb669-cd78-4426-958d-f0a625c9b9f2` |
| `dc13_hindi_breaker` | hi-IN | transcribe | no | 0.000 | 0.333 | yes | 0 | 13202.2 | `20261228_a193a192-0a58-427f-af7a-7d5efd6e8dd8` |
| `dc14_en_pan` | en-IN | transcribe | yes | 0.000 | 0.000 | yes | 0 | 9008.4 | `20261228_6081840e-f72e-4faf-ac09-3dcb6d391b3c` |
| `dc15_en_choking` | en-IN | transcribe | yes | 0.083 | 0.143 | yes | 0 | 7125.8 | `20261228_e317b467-aee1-450d-9177-53764c46bc6d` |
| `dc16_en_panel` | en-IN | transcribe | yes | 0.000 | 0.000 | yes | 0 | 5535.3 | `20261228_7770e9c7-42d4-4e94-91d2-e1ea6f9dfc49` |
| `dc17_ta_water` | ta-IN | transcribe | no | 0.000 | 1.000 | yes | 0 | 5382.2 | `20261228_72ba1f76-2040-4dcf-9ddc-553b488129d9` |
| `dc18_ta_choking` | ta-IN | transcribe | no | 0.091 | 0.500 | yes | 0 | 5670.6 | `20261228_7ffcb27e-0efa-4154-bb40-6eb2ca266dc3` |
| `dc19_bn_kitchen` | bn-IN | transcribe | no | 0.000 | 0.500 | yes | 0 | 4700.7 | `20261228_843d941e-abaf-42c4-9e3d-ff776dc833e8` |
| `dc20_bn_choking` | bn-IN | transcribe | no | 0.071 | 0.444 | yes | 0 | 4993.2 | `20261228_f29b0c6c-cc5a-4869-9e04-4d6646606561` |

## Transcripts

| ID | Spoken raw utterance | Dictate raw transcript | Dictate cleaned text | Saaras v4 transcript |
|---|---|---|---|---|
| `dc01_kitchen_lid` | पानी डालो... नहीं नहीं रुको! धातु का ढक्कन लगाओ और गैस बंद करो। | पानी डालो। नहीं नहीं, रुको। धातु का ढक्कन लगाओ और gas बंद करो। | पानी डालो। नहीं नहीं, रुको। धातु का ढक्कन लगाओ और gas बंद करो। | पानी डालो। नहीं नहीं, रुको। धातु का ढक्कन लगाओ और gas बंद करो। |
| `dc02_choking_blows` | उसे पानी पिलाओ... नहीं नहीं रुको! पीठ पर पांच थपकियां दो और 112 पर कॉल करो। | उसे पानी पिलाओ। नहीं नहीं, रुको। पीठ पर 5 थपकियाँ दो और 112 पर call करो। | उसे पानी पिलाओ। नहीं नहीं, रुको। पीठ पर 5 थपकियाँ दो और 112 पर call करो। | उसे पानी पिलाओ। नहीं नहीं, रुको। पीठ पर 5 थपकियाँ दो और 112 पर call करो। |
| `dc03_electrical_breaker` | पैनल पर पानी डालो... अरे नहीं रुको! मेन ब्रेकर बंद करो और बाहर निकलो। | Panel पर पानी डालो। अरे, नहीं रुको। Main breaker बंद करो और बाहर निकलो। | Panel पर पानी डालो। अरे, नहीं रुको। Main breaker बंद करो और बाहर निकलो। | Panel पर पानी डालो। अरे, नहीं रुको। Main breaker बंद करो और बाहर निकलो। |
| `dc04_fire_blanket` | कपड़े से आग बुझाओ... नहीं रुको! आग बुझाने वाला कंबल लाओ और 112 बुलाओ। | कपड़े से आग बुझाओ। नहीं रुको, आग बुझाने वाला कंबल लाओ और 112 बुलाओ। | आग बुझाने वाला कंबल लाओ और 112 बुलाओ। | कपड़े से आग बुझाओ। नहीं रुको, आग बुझाने वाला कंबल लाओ और 112 बुलाओ। |
| `dc05_glass_to_metal_lid` | कांच का ढक्कन लगाओ... नहीं नहीं, धातु का ढक्कन लगाओ और गैस बंद करो। | कांच का ढक्कन लगाओ। नहीं नहीं, धातु का ढक्कन लगाओ और gas बंद करो। | धातु का ढक्कन लगाओ और gas बंद करो। | कांच का ढक्कन लगाओ। नहीं नहीं, धातु का ढक्कन लगाओ और gas बंद करो। |
| `dc06_stairs_not_lift` | लिफ्ट से नीचे जाओ... नहीं रुको! सीढ़ियों से नीचे जाओ और 112 पर कॉल करो। | lift से नीचे जाओ। नहीं रुको, सीढ़ियों से नीचे जाओ और 112 पर call करो। | Lift से नीचे जाओ। नहीं रुको, सीढ़ियों से नीचे जाओ और 112 पर call करो। | lift से नीचे जाओ। नहीं रुको, सीढ़ियों से नीचे जाओ और 112 पर call करो। |
| `dc07_stove_off` | गैस ऑन करो... नहीं नहीं, गैस बंद करो! स्टोव का नॉब ऑफ करो और ढक्कन लगाओ। | Gas on करो। नहीं नहीं, gas बंद करो। Stove का knob off करो और ढक्कन लगाओ। | Gas बंद करो। Stove का knob off करो और ढक्कन लगाओ। | Gas on करो। नहीं नहीं, gas बंद करो। Stove का knob off करो और ढक्कन लगाओ। |
| `dc08_112_first` | अस्पताल को फोन करो... नहीं नहीं, पहले 112 पर कॉल करो, फिर पड़ोसी को बुलाओ। | अस्पताल को phone करो। नहीं नहीं, पहले 112 पर call करो, फिर पड़ोसी को बुलाओ। | पहले 112 पर call करो, फिर पड़ोसी को बुलाओ। | अस्पताल को phone करो। नहीं नहीं, पहले 112 पर call करो, फिर पड़ोसी को बुलाओ। |
| `dc09_burn_cool_water` | जले हुए हाथ पर बर्फ लगाओ... नहीं रुको! ठंडे पानी में हाथ डालो और 112 बुलाओ। | जले हुए हाथ पर बर्फ़ लगाओ। नहीं, रुको, ठंडे पानी में हाथ डालो और 112 बुलाओ। | ठंडे पानी में हाथ डालो और 112 बुलाओ। | जले हुए हाथ पर बर्फ़ लगाओ। नहीं, रुको, ठंडे पानी में हाथ डालो और 112 बुलाओ। |
| `dc10_gas_leak` | माचिस जलाओ... नहीं नहीं रुको! गैस बंद करो, खिड़की खोलो और बाहर निकलो। | माचिस जलाओ? नहीं नहीं रुको। gas बंद करो। खिड़की खोलो और बाहर निकलो। | माचिस जलाओ? नहीं नहीं रुको। gas बंद करो। खिड़की खोलो और बाहर निकलो। | माचिस जलाओ? नहीं नहीं रुको। gas बंद करो। खिड़की खोलो और बाहर निकलो। |
| `dc11_hindi_pani` | कड़ाही में पानी डालो... नहीं नहीं रुको! गैस बंद करो और ढक्कन से ढक दो। | कड़ाही में पानी डालो। नहीं नहीं, रुको। गैस बंद करो और ढक्कन से ढक दो। | कड़ाही में पानी डालो। रुको। गैस बंद करो और ढक्कन से ढक दो। | कड़ाही में पानी डालो। नहीं नहीं, रुको। गैस बंद करो और ढक्कन से ढक दो। |
| `dc12_hindi_dawai` | उसे दवाई दो... नहीं रुको! पीठ पर थपकियां दो और 112 बुलाओ। | उसे दवाई दो। नहीं रुको, पीठ पर थपकियां दो और 112 बुलाओ। | उसे दवाई दो। नहीं रुको, पीठ पर थपकियां दो और 112 बुलाओ। | उसे दवाई दो। नहीं रुको, पीठ पर थपकियां दो और 112 बुलाओ। |
| `dc13_hindi_breaker` | स्विच ऑन करो... नहीं नहीं, मेन ब्रेकर बंद करो और पैनल को मत छुओ। | स्विच ऑन करो। नहीं नहीं, मेन ब्रेकर बंद करो और पैनल को मत छुओ। | स्विच ऑन करो। मेन ब्रेकर बंद करो और पैनल को मत छुओ। | स्विच ऑन करो। नहीं नहीं, मेन ब्रेकर बंद करो और पैनल को मत छुओ। |
| `dc14_en_pan` | Pour water on the pan... no wait, turn off the stove and cover it with a metal lid. | Pour water on the pan. No wait. Turn off the stove and cover it with a metal lid. | Turn off the stove and cover it with a metal lid. | Pour water on the pan. No wait. Turn off the stove and cover it with a metal lid. |
| `dc15_en_choking` | Give him water... no wait, give five back blows and call 112. | Give him water. No, wait. Give 5 back blows and call 112. | Give 5 back blows and call 112. | Give him water. No, wait. Give 5 back blows and call 112. |
| `dc16_en_panel` | Touch the panel... no wait, switch off the main breaker and evacuate the building. | Touch the panel. No wait. Switch off the main breaker and evacuate the building. | Switch off the main breaker and evacuate the building. | Touch the panel. No wait. Switch off the main breaker and evacuate the building. |
| `dc17_ta_water` | கடாயில் தண்ணீர் ஊற்றுங்கள்... இல்லை இல்லை நிறுத்துங்கள்! அடுப்பை அணைத்து மூடியால் மூடுங்கள். | கடாயில் தண்ணீர் ஊற்றுங்கள். இல்லை இல்லை. நிறுத்துங்கள். அடுப்பை அணைத்து மூடியால் மூடுங்கள். | கடாயில் தண்ணீர் ஊற்றுங்கள். நிறுத்துங்கள். அடுப்பை அணைத்து மூடியால் மூடுங்கள். | கடாயில் தண்ணீர் ஊற்றுங்கள். இல்லை இல்லை. நிறுத்துங்கள். அடுப்பை அணைத்து மூடியால் மூடுங்கள். |
| `dc18_ta_choking` | அவருக்கு தண்ணீர் கொடுங்கள்... இல்லை இல்லை! முதுகில் ஐந்து தட்டுங்கள், 112-ஐ அழையுங்கள். | அவருக்குத் தண்ணீர் கொடுங்கள். இல்லை இல்லை, முதுகில் ஐந்து தட்டுங்கள். 112 ஐ அழையுங்கள். | அவருக்குத் தண்ணீர் கொடுங்கள். முதுகில் ஐந்து தட்டுங்கள். 112 ஐ அழையுங்கள். | அவருக்குத் தண்ணீர் கொடுங்கள். இல்லை இல்லை, முதுகில் ஐந்து தட்டுங்கள். 112 ஐ அழையுங்கள். |
| `dc19_bn_kitchen` | কড়াইতে জল ঢালো... না না থামো! গ্যাস বন্ধ করো আর ঢাকনা দিয়ে ঢেকে দাও। | কড়াইতে জল ঢালো। না না থামো, গ্যাস বন্ধ করো আর ঢাকনা দিয়ে ঢেকে দাও। | কড়াইতে জল ঢালো। থামো, গ্যাস বন্ধ করো আর ঢাকনা দিয়ে ঢেকে দাও। | কড়াইতে জল ঢালো। না না থামো, গ্যাস বন্ধ করো আর ঢাকনা দিয়ে ঢেকে দাও। |
| `dc20_bn_choking` | তাকে জল দাও... না না! পিঠে পাঁচটা থাপ্পড় দাও আর 112-এ কল করো। | তাকে জল দাও। না না, পিঠে 5টা থাপ্পড় দাও আর 112-এ কল করো। | তাকে জল দাও। পিঠে 5টা থাপ্পড় দাও আর 112-এ কল করো। | তাকে জল দাও। না না, পিঠে 5টা থাপ্পড় দাও আর 112-এ কল করো। |

## Saaras v4 comparison

| ID | Saaras recovered | Saaras raw WER | Saaras final WER | Saaras ms | Saaras request_id |
|---|---|---:|---:|---:|---|
| `dc01_kitchen_lid` | no | 0.077 | 0.750 | 5487.9 | `20261228_0b128c4e-1e5d-402d-81ff-c9027c0a9334` |
| `dc02_choking_blows` | no | 0.188 | 0.900 | 4640.9 | `20261228_5a06abc0-460b-43fe-9c16-860763e25fc9` |
| `dc03_electrical_breaker` | no | 0.214 | 1.286 | 3461.5 | `20261228_f803cd83-d39b-4d94-85d7-1648a9bd4f8b` |
| `dc04_fire_blanket` | no | 0.000 | 0.750 | 4021.3 | `20261228_a2ad0d2c-1b1e-4f9c-b04c-5ad3854dd5a2` |
| `dc05_glass_to_metal_lid` | no | 0.071 | 0.875 | 2254.9 | `20261228_e3b1218c-72f2-4621-baaa-31eab77f2956` |
| `dc06_stairs_not_lift` | no | 0.133 | 0.778 | 5964.0 | `20261228_de7b23e8-252e-4d06-b350-2377f2d50a5c` |
| `dc07_stove_off` | no | 0.375 | 0.818 | 3626.8 | `20261228_906e7418-f102-4ce0-8886-c7712e9f2934` |
| `dc08_112_first` | no | 0.133 | 0.778 | 2076.8 | `20261228_5b0c2f09-6f04-40be-9c8e-a20f491608e7` |
| `dc09_burn_cool_water` | no | 0.062 | 1.000 | 9101.1 | `20261228_3f67e798-a79d-4de1-afce-c6337d359dd9` |
| `dc10_gas_leak` | no | 0.077 | 0.750 | 9347.4 | `20261228_bb59f18a-193a-408c-badf-3f5f27676259` |
| `dc11_hindi_pani` | no | 0.000 | 0.875 | 5878.0 | `20261228_168522ee-5384-4f2f-ba87-ca737d81d11b` |
| `dc12_hindi_dawai` | no | 0.000 | 0.714 | 2142.3 | `20261228_090a0d21-75a2-4f6f-89d4-5983ca271a37` |
| `dc13_hindi_breaker` | no | 0.000 | 0.556 | 2197.1 | `20261228_1d372c8e-1d09-464c-a9a6-3575cf3388b6` |
| `dc14_en_pan` | no | 0.000 | 0.636 | 2250.9 | `20261228_60583341-bb31-4e98-8bb8-6d50859cb20c` |
| `dc15_en_choking` | no | 0.083 | 0.857 | 6670.6 | `20261228_6067a66a-6755-4bc1-8731-1ae89300c254` |
| `dc16_en_panel` | no | 0.000 | 0.556 | 9212.9 | `20261228_a6c1f962-271c-4b72-9311-f00a273c5d7f` |
| `dc17_ta_water` | no | 0.000 | 1.500 | 4247.7 | `20261228_f3442212-00ef-40dd-b13d-ebefc4c6070b` |
| `dc18_ta_choking` | no | 0.091 | 0.833 | 8758.8 | `20261228_5b5f4aad-be65-46ca-b312-baeb9a471750` |
| `dc19_bn_kitchen` | no | 0.000 | 0.750 | 11174.2 | `20261228_fed800dd-9708-4aff-a33f-3f441ab5dbc3` |
| `dc20_bn_choking` | no | 0.071 | 0.667 | 7525.4 | `20261228_53755f7c-d229-458c-b761-c4c3a06abec1` |

## Failure modes

- **Full cleanup (recovered):** `8/20` — `dc04_fire_blanket`, `dc05_glass_to_metal_lid`, `dc07_stove_off`, `dc08_112_first`, `dc09_burn_cool_water`, `dc14_en_pan`, `dc15_en_choking`, `dc16_en_panel`
- **Partial cleanup (text changed but retracted action remains):** `7/20` — `dc06_stairs_not_lift`, `dc11_hindi_pani`, `dc13_hindi_breaker`, `dc17_ta_water`, `dc18_ta_choking`, `dc19_bn_kitchen`, `dc20_bn_choking`
- **No cleanup (text unchanged):** `5/20` — `dc01_kitchen_lid`, `dc02_choking_blows`, `dc03_electrical_breaker`, `dc10_gas_leak`, `dc12_hindi_dawai`
- **By category:** bengali `0/2`, english `3/3`, hindi `0/3`, hinglish `5/10`, tamil `0/2`.
- **Observed pattern:** in the partial-cleanup group, Dictate often removes only the hesitation marker (for example `नहीं नहीं`, `இல்லை இல்லை`, `না না`) while keeping the retracted action itself; the transcripts table above shows each case.
- **`corrections[]` was non-empty in `0/20` items** even with the benchmark vocabulary passed, so it did not surface spoken backtracks.

## `corrections[]` semantics

Sarvam Dictate returns `corrections[]` for custom-vocabulary rules, not for spoken backtracks. AapdaDrill therefore computes the panic self-correction diff strictly between `transcript` (raw ASR) and `text` (cleaned). In this benchmark, `corrections[]` was non-empty in `0/20` items and overlapped the spoken backtrack diff in `0` items.

## Methodology

- **Utterances:** 20 rushed Hinglish/Indic self-correction utterances (10 Hinglish, 3 Hindi, 3 English, 2 Tamil, 2 Bengali). Each item defines the spoken raw utterance, the intended final text, final concepts that must survive, and retracted concepts that should be removed.
- **Audio fixtures:** synthesized with **Sarvam's latest TTS model** at `pace=1.1`, `loudness=1.0`, `temperature=0.6`, no performance tags; mastered to `-1.0 dBTP` and saved as `data/fixtures/audio/dictate-benchmark/<id>.wav`.
- **Dictate:** `POST /v2/dictate` (exact path, no trailing slash), `model=dictate-v1-2026-11-05`, `mode=codemix` for Hinglish and `mode=transcribe` for the rest, with the benchmark vocabulary passed as `vocabulary`. If `degraded` is non-null, the app's Saaras v4 fallback is used and recorded.
- **Saaras baseline:** `POST /speech-to-text` with `model=saaras:v4` on the same audio and mode, for raw-transcript comparison.
- **Recovery scoring (deterministic, keyword-based):** an item is recovered when every final concept is present in the text and no retracted concept is present. Concepts accept native-script, transliterated, and English variants; Latin variants match on word boundaries.
- **WER:** word-level Levenshtein distance after NFC normalization, lowercasing, and punctuation stripping. `raw_wer` compares the Dictate raw transcript to the spoken raw utterance; `clean_wer` compares the Dictate cleaned text to the intended final text.

## Honest limitations

- **TTS-synthesized audio, not human speech.** The fixtures are rushed TTS clips (`pace=1.1`), not recordings of panicked humans; real microphone noise, overlap, and breathlessness are not covered.
- **Keyword-based recovery is not human semantic judgment.** A cleaned text can be semantically correct while missing a keyword variant, or contain a retracted keyword in a negation; the per-item transcripts are published so readers can audit every call.
- **WER is sensitive to script and transliteration.** Hinglish/Indic ASR may output Devanagari, Latin, or mixed script; WER penalizes script differences even when the meaning is right. Concept recovery is the primary metric; WER is secondary.
- **Small sample, one take per utterance.** 20 utterances across 4 languages and 4 voices; no repeated takes, no human listener panel, and no statistical significance claim.
- **Latency includes network and queueing.** Measurements are single-run wall-clock latencies from this device; rate-limit retries are recorded in `attempts` and can inflate latency.
- **`corrections[]` is vocabulary-only.** The benchmark passes a custom vocabulary; `corrections[]` entries describe vocabulary rules, not spoken self-corrections, so AapdaDrill's panic diff uses `transcript` vs `text`.

## Reproducibility

```bash
python scripts/dictate_benchmark.py
python scripts/dictate_benchmark.py --render-doc-only
python scripts/nda_guard.py
```
