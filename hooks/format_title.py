#!/usr/bin/env python3
"""Devin CLI SessionTitle lifecycle hook: format titles as '<repo>: <title>'.

Reads the SessionTitle hook JSON payload from stdin, resolves the current git
repository (or directory basename) from `cwd` / `DEVIN_PROJECT_DIR`, strips any
redundant leading 'devin: ' prefix, and outputs the formatted title JSON.

Environment overrides:
  DEVIN_TITLE_SEPARATOR   Separator between repo and title (default ': ')
  DEVIN_TITLE_MAX_LEN     Optional maximum title length (default 72)
  DEVIN_TITLE_INCLUDE_BRANCH  Set to '1' to format as '<repo>@<branch>: <title>'
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

REDUNDANT_PREFIX_RE = re.compile(r"^\s*devin\s*:\s*", re.IGNORECASE)


def _git_output(cwd: Path, *args: str) -> str | None:
    try:
        res = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        out = res.stdout.strip()
        return out if res.returncode == 0 and out else None
    except (OSError, subprocess.SubprocessError):
        return None


def resolve_repo_name(cwd: Path) -> str:
    top = _git_output(cwd, "rev-parse", "--show-toplevel")
    if top:
        return Path(top).name
    return cwd.resolve().name or "workspace"


def resolve_branch(cwd: Path) -> str | None:
    return _git_output(cwd, "symbolic-ref", "--short", "HEAD") or _git_output(
        cwd, "rev-parse", "--abbrev-ref", "HEAD"
    )


def format_session_title(
    raw_title: str,
    cwd: Path,
    *,
    separator: str = ": ",
    max_len: int = 72,
    include_branch: bool = False,
) -> str:
    cleaned = REDUNDANT_PREFIX_RE.sub("", (raw_title or "").strip()).strip()
    repo = resolve_repo_name(cwd)
    prefix = repo
    if include_branch:
        branch = resolve_branch(cwd)
        if branch and branch != "HEAD":
            prefix = f"{repo}@{branch}"

    # Avoid double-prefixing if the title already starts with "<repo>:"
    if cleaned.lower().startswith(f"{repo.lower()}:"):
        formatted = cleaned
    elif cleaned:
        formatted = f"{prefix}{separator}{cleaned}"
    else:
        formatted = prefix

    if max_len > 3 and len(formatted) > max_len:
        formatted = formatted[: max_len - 1].rstrip() + "…"
    return formatted


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        event = json.loads(raw) if raw else {}
    except Exception:
        event = {}

    if not isinstance(event, dict):
        event = {}

    raw_title = str(event.get("title") or event.get("sessionTitle") or "")
    cwd_str = event.get("cwd") or os.environ.get("DEVIN_PROJECT_DIR") or os.getcwd()
    separator = os.environ.get("DEVIN_TITLE_SEPARATOR", ": ")
    include_branch = os.environ.get("DEVIN_TITLE_INCLUDE_BRANCH", "") == "1"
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
    sys.stdout.write(json.dumps({"title": title}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
