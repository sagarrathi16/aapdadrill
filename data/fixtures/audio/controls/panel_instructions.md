# Blind 5-listener panel — instructions

Human ratings are **pending**. Do not invent or estimate listener scores.

## Setup

1. Use headphones in a quiet room. Allow 5–8 minutes per listener.
2. Open `data/fixtures/audio/controls/panel.html` in Chrome, Edge, or Firefox.
   - Double-click works in most browsers. If audio is blocked, run `python -m http.server` from the repo root and open `http://127.0.0.1:8000/data/fixtures/audio/controls/panel.html`.
3. Assign each listener one ID: `L1`, `L2`, `L3`, `L4`, `L5`.
4. Each listener hears 12 blind A/B pairs (4 voices × 3 takes). One clip in each pair is tagged, one is untagged; pair order and A/B swap are randomized per listener.
5. The listener answers all four questions per pair and clicks **Export JSON**. Save the download as `panel_L1.json` … `panel_L5.json`.
6. Do not reveal the condition mapping (`panel_manifest.json`) until all five listeners finish.

## Aggregate

```bash
python scripts/untagged_control.py --aggregate-panel panel_L1.json panel_L2.json panel_L3.json panel_L4.json panel_L5.json
```

The command writes `data/fixtures/audio/controls/panel_results.json` and prints the aggregate. It reports `pending: true` until 5 listener files are present.

## What is collected

- Cough/breathy-burst identification (tagged vs untagged vs both/neither)
- Shout/urgency identification (tagged vs untagged vs same/neither)
- Spoken-tag reports (tagged vs untagged vs both/neither)
- Emergency-drill preference (tagged vs untagged vs same)
- Optional per-pair comments

No personal data beyond the listener ID is required. Do not include confidential preview identifiers in comments.
