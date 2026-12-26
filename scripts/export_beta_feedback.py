"""Regenerate BETA_FEEDBACK.md from the spike fixtures and SQLite telemetry."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend import db, feedback  # noqa: E402
from backend.config import get_settings  # noqa: E402
from backend.main import _seed_telemetry_from_fixtures  # noqa: E402


def main() -> int:
    settings = get_settings()
    db.init_db(settings.db_path)
    conn = db.connect(settings.db_path)
    try:
        _seed_telemetry_from_fixtures(conn, settings)
        markdown = feedback.generate_beta_feedback_md(conn, settings)
    finally:
        conn.close()
    out = ROOT / "BETA_FEEDBACK.md"
    out.write_text(markdown, encoding="utf-8")
    print(f"Wrote {out} ({len(markdown.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
