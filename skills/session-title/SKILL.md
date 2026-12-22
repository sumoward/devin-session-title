---
name: devin-session-title
description: "Format Devin CLI and Agent View session titles as '<repo>: <title>' using the SessionTitle lifecycle hook."
---

# devin-session-title

This plugin registers a `SessionTitle` lifecycle hook (`hooks/format_title.py`) that prefixes generated session titles with the active git repository name (e.g. `my-app: Fix OAuth redirect`) and strips redundant `devin: ` prefixes.

## Configuration (Optional Environment Variables)
- `DEVIN_TITLE_SEPARATOR` — separator between repo and title (default `: `).
- `DEVIN_TITLE_INCLUDE_BRANCH=1` — include the current git branch (`<repo>@<branch>: <title>`).
- `DEVIN_TITLE_MAX_LEN` — maximum character length before ellipsis truncation (default `72`).
