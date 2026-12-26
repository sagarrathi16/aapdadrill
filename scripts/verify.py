"""Bounded verification commands for AapdaDrill.

Usage:
  python scripts/verify.py fast   # nda_guard + pytest + frontend build (< 60s)
  python scripts/verify.py live   # HTTP smoke against the live Vercel URL (< 30s)

The fast checks are meant to run before every push. The live smoke catches
cross-instance state loss and stale-asset problems without the long Playwright
UI run; run the full UI check only when the UI changed, in the background.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIVE_BASE = "https://aapdadrill.vercel.app"
INDIAN_LANGUAGES = {"hi-IN", "bn-IN", "ta-IN", "te-IN", "gu-IN", "kn-IN", "ml-IN", "mr-IN", "pa-IN", "od-IN"}


def _run_step(name: str, command: list[str], cwd: Path, timeout: int) -> bool:
    start = time.perf_counter()
    print(f"[verify] {name} ...", flush=True)
    try:
        proc = subprocess.run(
            command,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        print(f"[FAIL] {name}: timed out after {timeout}s", flush=True)
        return False
    except OSError as exc:
        print(f"[FAIL] {name}: could not start command: {exc}", flush=True)
        return False
    elapsed = time.perf_counter() - start
    if proc.returncode != 0:
        print(f"[FAIL] {name} ({elapsed:.1f}s)", flush=True)
        tail = (proc.stdout or "")[-1200:] + (proc.stderr or "")[-1200:]
        print(tail.strip(), flush=True)
        return False
    print(f"[PASS] {name} ({elapsed:.1f}s)", flush=True)
    return True


def fast() -> int:
    python = sys.executable
    npm = shutil.which("npm") or shutil.which("npm.cmd") or "npm"
    checks = [
        ("nda_guard", [python, "scripts/nda_guard.py"], ROOT, 60),
        ("pytest", [python, "-m", "pytest", "-q"], ROOT, 120),
        ("frontend build", [npm, "run", "build"], ROOT / "frontend", 120),
    ]
    results = [_run_step(name, cmd, cwd, timeout) for name, cmd, cwd, timeout in checks]
    ok = all(results)
    print(f"\nFAST VERIFY: {'PASS' if ok else 'FAIL'} ({sum(results)}/{len(results)})", flush=True)
    return 0 if ok else 1


def _request(method: str, path: str, payload: dict | None = None, timeout: int = 60) -> tuple[int, dict | str]:
    url = f"{LIVE_BASE}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(body)
            except json.JSONDecodeError:
                return resp.status, body
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            return exc.code, json.loads(body)
        except json.JSONDecodeError:
            return exc.code, body


def live() -> int:
    checks: list[tuple[str, bool, str]] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        checks.append((name, bool(condition), detail))
        print(f"[{'PASS' if condition else 'FAIL'}] {name} {detail}", flush=True)

    status, health = _request("GET", "/api/health", timeout=30)
    check("health 200", status == 200, f"status={status}")
    if isinstance(health, dict):
        check("health ok", health.get("status") == "ok", f"mode={health.get('mode')}")
        check("live credentials", bool(health.get("credentials_configured")), f"mode={health.get('mode')}")

    status, drills_payload = _request("GET", "/api/drills", timeout=30)
    drills = drills_payload.get("drills", []) if isinstance(drills_payload, dict) else []
    check("drills list", status == 200 and len(drills) == 3, f"count={len(drills)}")
    all_langs: set[str] = set()
    for drill in drills:
        all_langs.update(drill.get("languages") or [])
    indian = all_langs & INDIAN_LANGUAGES
    check("10 Indian languages", len(indian) >= 10, f"indian={len(indian)} total={len(all_langs)}")

    status, session = _request("POST", "/api/sessions/new", {}, timeout=30)
    session_id = session.get("session_id") if isinstance(session, dict) else None
    check("session created", status == 200 and bool(session_id), f"status={status}")

    status, start = _request("POST", "/api/drills/choking/start", {"session_id": session_id}, timeout=30)
    run_id = start.get("run_id") if isinstance(start, dict) else None
    rule_hash = start.get("rule_hash") if isinstance(start, dict) else None
    run_token = start.get("run_token") if isinstance(start, dict) else None
    check("choking start", status == 200 and bool(run_id) and bool(run_token), f"status={status}")
    if isinstance(start, dict):
        langs = (start.get("drill") or {}).get("languages") or []
        check("choking has regional languages", "te-IN" in langs and "gu-IN" in langs, f"langs={len(langs)}")

    if run_id and rule_hash and run_token:
        status, respond = _request(
            "POST",
            f"/api/drills/{run_id}/respond",
            {
                "rule_hash": rule_hash,
                "action_text": "Give five firm back blows and five abdominal thrusts",
                "response_time_ms": 1800,
                "language_code": "te-IN",
                "mode": "one_tap",
                "run_token": run_token,
            },
            timeout=90,
        )
        verdict = respond.get("verdict") if isinstance(respond, dict) else None
        check("choking respond", status == 200 and verdict in {"SAFE_CORRECT", "PARTIAL"}, f"status={status} verdict={verdict}")

    status, html = _request("GET", "/", timeout=30)
    check("root html", status == 200 and isinstance(html, str) and "index-" in html, f"status={status}")

    failed = [name for name, ok, _ in checks if not ok]
    print(f"\nLIVE VERIFY: {len(checks) - len(failed)}/{len(checks)} checks passed", flush=True)
    if failed:
        print("FAILED: " + ", ".join(failed), flush=True)
        return 1
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    mode = sys.argv[1] if len(sys.argv) > 1 else "fast"
    if mode == "fast":
        return fast()
    if mode == "live":
        return live()
    print("Usage: python scripts/verify.py [fast|live]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
