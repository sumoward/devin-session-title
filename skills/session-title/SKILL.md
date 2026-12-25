---
name: devin-session-title
description: "Format Devin CLI and Agent View session titles as '<repo>: <title>' using the SessionTitle lifecycle hook."
---

# devin-session-title

This plugin registers a `SessionTitle` lifecycle hook (`hooks/format_title.py`) that prefixes generated session titles with the active git repository name (e.g. `my-app: Fix OAuth redirect`) and strips redundant `devin: ` prefixes.

If Git cannot resolve the checkout, the hook uses the working directory name (or `workspace` if no usable name is available). It removes terminal escape sequences, collapses control characters and whitespace, and checks for an existing prefix case-insensitively. A missing or cleaned-empty title produces just the prefix, subject to the length limit. See the [README](../../README.md) for installation and the JSON input/output contract.

## Configuration (Optional Environment Variables)
- `DEVIN_PROJECT_DIR` — working directory when the payload has no non-empty string `cwd`; defaults to the hook process's working directory.
- `DEVIN_TITLE_SEPARATOR` — separator between the prefix and title (default `": "`); whitespace runs are collapsed to one space.
- `DEVIN_TITLE_INCLUDE_BRANCH` — include the current Git branch (`<repo>@<branch>: <title>`) with `1`, `true`, `yes`, or `on` (case-insensitive). Detached HEAD omits the branch.
- `DEVIN_TITLE_MAX_LEN` — maximum character length including any truncation ellipsis (default `72`, also used for invalid values). Set to `0` or a negative integer to disable truncation.
