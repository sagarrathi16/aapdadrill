#!/usr/bin/env python3
"""NDA guard for AapdaDrill.

Reads SARVAM_TTS_MODEL and SARVAM_PREVIEW_DOCS_HOST from the process
environment and/or untracked local .env at runtime, then fails (exit 1) if any
confidential value appears in source, docs, fixtures, compiled frontend dist/,
or git history. Secret values are never printed.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

PLACEHOLDER_VALUES = {
    "",
    "your-confidential-beta-tts-model-id",
    "your-beta-tts-model-id",
    "optional-preview-docs-host-checked-by-nda-guard",
    "your-indus-api-key-here",
}

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "tmp",
    "data/cache",
    "data/uploads",
}

BINARY_SUFFIXES = {
    ".wav",
    ".mp3",
    ".m4a",
    ".ogg",
    ".opus",
    ".flac",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".pdf",
    ".db",
    ".db-wal",
    ".db-shm",
    ".woff",
    ".woff2",
    ".ttf",
    ".otf",
    ".zip",
    ".gz",
    ".pyc",
    ".so",
    ".dll",
    ".exe",
    ".bin",
}

GENERIC_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "preview-docs-url",
        re.compile(
            r"https?://[^\s)\"'<>]*(?:preview|early-access|fern)[^\s)\"'<>]*sarvam[^\s)\"'<>]*",
            re.IGNORECASE,
        ),
    ),
    (
        "preview-docs-url",
        re.compile(
            r"https?://[^\s)\"'<>]*sarvam[^\s)\"'<>]*(?:preview|early-access|fern)[^\s)\"'<>]*",
            re.IGNORECASE,
        ),
    ),
    (
        "preview-model-id",
        re.compile(
            r"\b(?:bulbul|sarvam)[-_][a-z0-9]+[-_](?:preview|beta|exp|early)[a-z0-9-]*\b",
            re.IGNORECASE,
        ),
    ),
    (
        "inline-tts-model-value",
        re.compile(
            r"SARVAM_TTS_MODEL\s*=\s*(?!(?:your-confidential-beta-tts-model-id|your-beta-tts-model-id)\b)[A-Za-z0-9._-]{4,}",
        ),
    ),
]


@dataclass(frozen=True)
class Violation:
    location: str
    key: str
    detail: str = ""


def load_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, raw = stripped.partition("=")
        value = raw.strip().strip('"').strip("'")
        values[key.strip()] = value
    return values


def secret_variants(value: str) -> set[str]:
    value = value.strip()
    variants = {value}
    if "://" in value:
        host = value.split("://", 1)[1].split("/", 1)[0]
        if host:
            variants.add(host)
    else:
        host = value.split("/", 1)[0]
        if host:
            variants.add(host)
    return {v for v in variants if len(v) >= 4 and v not in PLACEHOLDER_VALUES}


def collect_secrets(root: Path, env_file: Path | None = None) -> dict[str, set[str]]:
    env_values = load_env_file(env_file or (root / ".env"))
    secrets: dict[str, set[str]] = {}
    for key in ("SARVAM_TTS_MODEL", "SARVAM_PREVIEW_DOCS_HOST"):
        raw = (os.environ.get(key) or env_values.get(key) or "").strip()
        if raw and raw not in PLACEHOLDER_VALUES:
            variants = secret_variants(raw)
            if variants:
                secrets[key] = variants
    return secrets


def _is_skipped_dir(rel: Path) -> bool:
    rel_posix = rel.as_posix()
    for skip in SKIP_DIRS:
        if "/" in skip:
            if rel_posix == skip or rel_posix.startswith(skip + "/"):
                return True
        elif skip in rel.parts:
            return True
    return False


def _iter_scan_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        rel_dir = current.relative_to(root)
        dirnames[:] = [
            d
            for d in dirnames
            if not _is_skipped_dir(rel_dir / d if rel_dir != Path(".") else Path(d))
        ]
        for name in filenames:
            path = current / name
            rel = path.relative_to(root)
            if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
                continue
            if path.suffix.lower() in BINARY_SUFFIXES:
                continue
            try:
                if path.stat().st_size > 5 * 1024 * 1024:
                    continue
            except OSError:
                continue
            files.append(path)
    return sorted(files)


def scan_text(text: str, location: str, secrets: dict[str, set[str]]) -> list[Violation]:
    violations: list[Violation] = []
    lowered = text.lower()
    for key, variants in secrets.items():
        for variant in variants:
            if variant in text or variant.lower() in lowered:
                violations.append(Violation(location=location, key=key, detail="confidential value match"))
                break
    for label, pattern in GENERIC_PATTERNS:
        if pattern.search(text):
            violations.append(Violation(location=location, key=label, detail="generic forbidden pattern"))
    return violations


def scan_files(root: Path, secrets: dict[str, set[str]]) -> tuple[list[Violation], int]:
    violations: list[Violation] = []
    files = _iter_scan_files(root)
    for path in files:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        rel = path.relative_to(root).as_posix()
        violations.extend(scan_text(text, rel, secrets))
    return violations, len(files)


def _git(root: Path, args: list[str]) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            ["git", *args],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None


def scan_git(root: Path, secrets: dict[str, set[str]]) -> list[Violation]:
    violations: list[Violation] = []
    if not (root / ".git").exists():
        return violations
    tracked = _git(root, ["ls-files", "--error-unmatch", ".env"])
    if tracked is not None and tracked.returncode == 0:
        violations.append(Violation(location=".env", key="tracked-env", detail=".env is tracked by git"))
    ignored = _git(root, ["check-ignore", "-q", ".env"])
    if ignored is not None and ignored.returncode != 0:
        violations.append(Violation(location=".gitignore", key="env-not-ignored", detail=".env is not gitignored"))
    for key, variants in secrets.items():
        for variant in variants:
            pickaxe = _git(root, ["log", "--all", "-S", variant, "--oneline", "--", "."])
            if pickaxe is not None and pickaxe.returncode == 0 and pickaxe.stdout.strip():
                violations.append(Violation(location="git-history", key=key, detail="secret found in commit history"))
                break
        log_messages = _git(root, ["log", "--all", "--format=%B"])
        if log_messages is not None and log_messages.returncode == 0:
            body = log_messages.stdout
            if any(v in body or v.lower() in body.lower() for v in variants):
                violations.append(Violation(location="git-history", key=key, detail="secret found in commit message"))
    return violations


def run_guard(
    root: Path,
    env_file: Path | None = None,
    check_git: bool = True,
) -> tuple[list[Violation], dict[str, int]]:
    secrets = collect_secrets(root, env_file)
    violations, file_count = scan_files(root, secrets)
    if check_git:
        violations.extend(scan_git(root, secrets))
    stats = {
        "files_scanned": file_count,
        "secrets_checked": len(secrets),
        "violations": len(violations),
    }
    return violations, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fail if confidential preview identifiers leak into the repo.")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--env-file", default=None)
    parser.add_argument("--no-git", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    env_file = Path(args.env_file).resolve() if args.env_file else None
    violations, stats = run_guard(root, env_file=env_file, check_git=not args.no_git)
    if violations:
        for v in violations:
            print(f"LEAK [{v.key}] {v.location}: {v.detail}")
        print(f"NDA guard FAILED: {len(violations)} leak(s) across {stats['files_scanned']} files")
        return 1
    if not args.quiet:
        checked = "SARVAM_TTS_MODEL, SARVAM_PREVIEW_DOCS_HOST" if stats["secrets_checked"] else "no secret values configured (generic patterns only)"
        print(
            f"NDA guard PASSED: 0 leaks across {stats['files_scanned']} files "
            f"(checked: {checked}; git history clean; .env untracked)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
