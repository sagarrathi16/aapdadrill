#!/usr/bin/env python3
"""Generate clean safety poster PNGs plus layout bbox_norm fixtures."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "fixtures" / "posters"
W, H = 900, 1200

FONT_CANDIDATES_BOLD = [
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FONT_CANDIDATES_REG = [
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in FONT_CANDIDATES_BOLD if bold else FONT_CANDIDATES_REG:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        box = draw.textbbox((0, 0), trial, font=font)
        if box[2] - box[0] <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _draw_block(
    draw: ImageDraw.ImageDraw,
    text: str,
    x: int,
    y: int,
    max_width: int,
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int],
    line_gap: int = 8,
) -> tuple[int, int, int, int]:
    lines = _wrap(draw, text, font, max_width)
    top = y
    max_x = x
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        box = draw.textbbox((x, y), line, font=font)
        max_x = max(max_x, box[2])
        y = box[3] + line_gap
    return (x, top, max_x, y - line_gap)


def build_poster(
    slug: str,
    title: str,
    subtitle: str,
    accent: tuple[int, int, int],
    hazards: list[str],
    dos: list[str],
    donts: list[str],
) -> dict:
    img = Image.new("RGB", (W, H), (250, 247, 240))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, W, 170], fill=accent)
    draw.text((48, 38), title, font=_font(46, bold=True), fill=(255, 255, 255))
    draw.text((48, 106), subtitle, font=_font(24), fill=(255, 245, 230))
    draw.rectangle([0, 170, W, 182], fill=(20, 20, 20))

    regions: list[dict] = []
    y = 214
    draw.text((48, y), "HAZARDS ON THIS POSTER", font=_font(26, bold=True), fill=(40, 40, 40))
    y += 44
    for idx, item in enumerate(hazards):
        box = _draw_block(draw, f"!  {item}", 64, y, W - 128, _font(25), (120, 40, 20))
        regions.append(
            {
                "field": "hazards",
                "index": idx,
                "text": item,
                "bbox_norm": [round(box[0] / W, 4), round(box[1] / H, 4), round(box[2] / W, 4), round(box[3] / H, 4)],
                "confidence": 0.96,
            }
        )
        y = box[3] + 14

    y += 14
    draw.rounded_rectangle([40, y, W - 40, y + 46], radius=10, fill=(22, 120, 70))
    draw.text((60, y + 8), "DO — SAFE ACTIONS", font=_font(28, bold=True), fill=(255, 255, 255))
    y += 62
    for idx, item in enumerate(dos):
        box = _draw_block(draw, f"OK  {item}", 64, y, W - 128, _font(25), (18, 70, 42))
        regions.append(
            {
                "field": "critical_dos",
                "index": idx,
                "text": item,
                "bbox_norm": [round(box[0] / W, 4), round(box[1] / H, 4), round(box[2] / W, 4), round(box[3] / H, 4)],
                "confidence": 0.95,
            }
        )
        y = box[3] + 14

    y += 14
    draw.rounded_rectangle([40, y, W - 40, y + 46], radius=10, fill=(176, 32, 32))
    draw.text((60, y + 8), "DON'T — NEVER DO THIS", font=_font(28, bold=True), fill=(255, 255, 255))
    y += 62
    for idx, item in enumerate(donts):
        box = _draw_block(draw, f"X  {item}", 64, y, W - 128, _font(25), (130, 20, 20))
        regions.append(
            {
                "field": "critical_donts",
                "index": idx,
                "text": item,
                "bbox_norm": [round(box[0] / W, 4), round(box[1] / H, 4), round(box[2] / W, 4), round(box[3] / H, 4)],
                "confidence": 0.97,
            }
        )
        y = box[3] + 14

    draw.rectangle([0, H - 74, W, H], fill=(20, 20, 20))
    draw.text(
        (48, H - 54),
        "Training simulation poster — Dial 112 in any real emergency.",
        font=_font(22),
        fill=(255, 255, 255),
    )
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{slug}.png"
    img.save(path)
    return {
        "slug": slug,
        "title": title,
        "subtitle": subtitle,
        "image": f"posters/{slug}.png",
        "hazards": hazards,
        "critical_dos": dos,
        "critical_donts": donts,
        "bbox_regions": regions,
    }


POSTERS = [
    build_poster(
        "grease_fire_poster",
        "KITCHEN SAFETY: GREASE FIRE",
        "Hostel & Office Kitchen — Emergency Poster",
        (196, 70, 24),
        ["Burning oil in pan", "Heavy kitchen smoke", "Open flame near stove"],
        [
            "Turn off the stove and gas knob immediately",
            "Cover the pan with a metal lid or metal tray",
            "Switch off the kitchen exhaust fan if safe",
            "Evacuate everyone and call 112 if fire spreads",
        ],
        [
            "Do NOT pour water on a grease or oil fire",
            "Do NOT carry the burning pan outside",
            "Do NOT use a glass lid or cloth to cover the pan",
        ],
    ),
    build_poster(
        "choking_poster",
        "FIRST AID: CHOKING",
        "Office / Hostel Dining Area — Emergency Poster",
        (26, 96, 160),
        ["Person choking", "Unable to breathe or speak", "Airway blocked"],
        [
            "Ask them to cough forcefully if they can",
            "Give five firm back blows between the shoulder blades",
            "Give five abdominal thrusts if back blows fail",
            "Call 112 immediately if they cannot breathe",
        ],
        [
            "Do NOT give water or food to a choking person",
            "Do NOT put your fingers blindly into their mouth",
            "Do NOT leave them alone",
        ],
    ),
    build_poster(
        "electrical_panel_poster",
        "ELECTRICAL SAFETY: SHORT CIRCUIT",
        "Corridor / Office Panel — Emergency Poster",
        (214, 150, 20),
        ["Sparking electrical panel", "Burning wire insulation", "Risk of electric shock"],
        [
            "Switch off the main circuit breaker from a dry, safe distance",
            "Use a CO2 or dry powder fire extinguisher if safe",
            "Evacuate the area and call 112",
            "Keep everyone away from the panel",
        ],
        [
            "Do NOT pour water on an electrical fire",
            "Do NOT touch the panel or bare wires with wet hands",
            "Do NOT use a metal object on the panel",
        ],
    ),
]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "poster_layout.json").write_text(
        json.dumps(POSTERS, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Wrote {len(POSTERS)} posters to {OUT_DIR}")


if __name__ == "__main__":
    main()
