#!/usr/bin/env python3
"""Devin CLI SessionTitle lifecycle hook: format titles as '<repo>: <title>'.

Reads the SessionTitle hook JSON payload from stdin, resolves the current git
repository (or directory basename) from `cwd` / `DEVIN_PROJECT_DIR`, strips any
redundant leading 'devin: ' prefix, and outputs the formatted title JSON.

Environment overrides:
  DEVIN_PROJECT_DIR       Working directory if cwd is not provided
  DEVIN_TITLE_SEPARATOR   Separator between repo and title (default ': ')
  DEVIN_TITLE_MAX_LEN     Maximum title length (default 72; 0 disables)
  DEVIN_TITLE_INCLUDE_BRANCH  Set to '1', 'true', 'yes', or 'on' to include branch
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

REDUNDANT_PREFIX_RE = re.compile(r"^(?:\s*devin\s*:\s*)+", re.IGNORECASE)
TERMINAL_ESCAPE_RE = re.compile(
    r"(?:\x1b\[|\x9b)[0-?]*[ -/]*[@-~]"
    r"|(?:\x1b[\]PX^_]|[\x90\x98\x9d-\x9f]).*?(?:\x07|\x1b\\|\x9c|\Z)"
    r"|\x1b[ -/]+[0-~]|\x1b[@-Z\\-_]",
    re.DOTALL,
)
CONTROL_OR_SPACE_RE = re.compile(r"[\s\x00-\x1f\x7f-\x9f\ud800-\udfff]+")


def _sanitize(text: str) -> str:
    return CONTROL_OR_SPACE_RE.sub(" ", TERMINAL_ESCAPE_RE.sub("", text))


def _git_output(cwd: Path, *args: str) -> str | None:
    try:
        res = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=2,
            check=False,
        )
        out = res.stdout.removesuffix("\n")
        return out if res.returncode == 0 and out else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def resolve_repo_name(cwd: Path) -> str:
    top = _git_output(cwd, "rev-parse", "--show-toplevel")
    if top:
        return Path(top).name
    try:
        return cwd.resolve().name or "workspace"
    except (OSError, ValueError, RuntimeError):
        return cwd.name or "workspace"


def resolve_branch(cwd: Path) -> str | None:
    return _git_output(cwd, "symbolic-ref", "--quiet", "--short", "HEAD")


def format_session_title(
    raw_title: str,
    cwd: Path,
    *,
    separator: str = ": ",
    max_len: int = 72,
    include_branch: bool = False,
) -> str:
    cleaned = REDUNDANT_PREFIX_RE.sub("", _sanitize(raw_title or "").strip())
    repo = _sanitize(resolve_repo_name(cwd)).strip() or "workspace"
    separator = _sanitize(separator)
    prefix = repo
    if include_branch:
        branch = _sanitize(resolve_branch(cwd) or "").strip()
        if branch:
            prefix = f"{repo}@{branch}"

    existing_prefixes = [f"{repo}:"]
    if separator:
        existing_prefixes.append(f"{prefix}{separator}")
    if separator.strip():
        existing_prefixes.append(f"{repo}{separator}")
    lowered = cleaned.casefold()
    if lowered == prefix.casefold() or lowered.startswith(
        tuple(marker.casefold() for marker in existing_prefixes)
    ):
        formatted = cleaned
    elif cleaned:
        formatted = f"{prefix}{separator}{cleaned}"
    else:
        formatted = prefix

    if 0 < max_len < len(formatted):
        formatted = formatted[: max_len - 1].rstrip() + "…"
    return formatted


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        event = json.loads(raw) if raw else {}
    except (ValueError, OSError, RecursionError):
        event = {}

    if not isinstance(event, dict):
        event = {}

    raw_title = event.get("title")
    if not isinstance(raw_title, str) or not raw_title:
        raw_title = event.get("sessionTitle")
    if not isinstance(raw_title, str):
        raw_title = ""
    cwd_str = event.get("cwd")
    if not isinstance(cwd_str, str) or not cwd_str:
        cwd_str = os.environ.get("DEVIN_PROJECT_DIR") or os.getcwd()
    separator = os.environ.get("DEVIN_TITLE_SEPARATOR", ": ")
    include_branch = os.environ.get("DEVIN_TITLE_INCLUDE_BRANCH", "").strip().lower() in {
        "1", "true", "yes", "on",
    }
    try:
        max_len = int(os.environ.get("DEVIN_TITLE_MAX_LEN", "72"))
    except ValueError:
        max_len = 72

    title = format_session_title(
        raw_title,
        Path(cwd_str),
        separator=separator,
        max_len=max_len,
        include_branch=include_branch,
    )
    output = {
        "hookSpecificOutput": {"hookEventName": "SessionTitle", "sessionTitle": title},
    }
    sys.stdout.write(json.dumps(output) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
