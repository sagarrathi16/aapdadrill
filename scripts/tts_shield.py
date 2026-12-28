#!/usr/bin/env python3
"""CLI for the deterministic TTS preflight shield.

Examples:
  python scripts/tts_shield.py --text "<shout>Help!</shout> <sarcasm>Calm</sarcasm>"
  python scripts/tts_shield.py --json --file prompt.txt
  python scripts/tts_shield.py --benchmark 1000 --text "<shout>Help! Fire!</shout> [COUGH]"

Exit code is 0 when the sanitized prompt is usable, 1 when the shield rejects
it (empty or tags-only), and 2 on usage errors.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.tts_shield import DEFAULT_MAX_CHARS, shield_tts_text  # noqa: E402

DEFAULT_BENCHMARK_TEXT = (
    "<shout>Help! The oil in the pan has caught fire! Smoke is everywhere!</shout> "
    "[COUGH] <fear>I can't see! What do I do?!</fear>"
)


def _read_text(args: argparse.Namespace) -> str:
    if args.text is not None:
        return args.text
    if args.file:
        return Path(args.file).read_text(encoding="utf-8")
    if not sys.stdin.isatty():
        return sys.stdin.read()
    return ""


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Deterministic preflight shield for TTS text.")
    parser.add_argument("--text", default=None, help="Raw TTS text to sanitize")
    parser.add_argument("--file", default=None, help="Read raw TTS text from a UTF-8 file")
    parser.add_argument("--json", action="store_true", help="Print the full ShieldResult as JSON")
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS, help="Hard character ceiling")
    parser.add_argument("--model-slot", default="latest_tts", help="latest_tts or bulbul_v4_flash")
    parser.add_argument("--benchmark", type=int, default=0, metavar="N", help="Run N iterations and report latency")
    args = parser.parse_args(argv)

    text = _read_text(args)
    if args.benchmark > 0:
        sample = text or DEFAULT_BENCHMARK_TEXT
        timings: list[float] = []
        result = None
        for _ in range(args.benchmark):
            start = time.perf_counter()
            result = shield_tts_text(sample, max_chars=args.max_chars, model_slot=args.model_slot)
            timings.append((time.perf_counter() - start) * 1_000_000.0)
        timings.sort()
        p95 = timings[min(len(timings) - 1, int(len(timings) * 0.95))]
        payload = {
            "iterations": args.benchmark,
            "avg_us": round(statistics.fmean(timings), 2),
            "p95_us": round(p95, 2),
            "max_us": round(timings[-1], 2),
            "ok": bool(result and result.ok),
            "warnings": list(result.warnings) if result else [],
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(
                f"shield benchmark: {payload['iterations']} iterations, avg {payload['avg_us']} us, "
                f"p95 {payload['p95_us']} us, max {payload['max_us']} us"
            )
        return 0 if payload["avg_us"] < 1000.0 else 1

    result = shield_tts_text(text, max_chars=args.max_chars, model_slot=args.model_slot)
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(result.text)
        if result.warnings:
            print(f"warnings: {', '.join(result.warnings)}", file=sys.stderr)
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
