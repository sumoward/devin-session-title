# devin-session-title

Zero-dependency Devin CLI `SessionTitle` lifecycle hook plugin that formats session headers and terminal titles as `<repo>: <title>` (and optionally `<repo>@<branch>: <title>`), stripping redundant `devin: ` prefixes.

Addresses [`CognitionAI/devin-cli#86`](https://github.com/CognitionAI/devin-cli/issues/86) and [`CognitionAI/devin-cli#87`](https://github.com/CognitionAI/devin-cli/issues/87).

## Install

The hook requires Python 3.10 or newer. Inside a Git checkout, even in a nested directory, the hook uses the checkout's root directory name. If Git cannot resolve the checkout, it uses the working directory name, or `workspace` if there is no usable name.

Point Devin CLI at this plugin directory. To register the hook manually instead, add this entry to `~/.config/devin/hooks.json`:

```json
{
  "hooks": {
    "SessionTitle": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"/path/to/devin-session-title/hooks/format_title.py\""
          }
        ]
      }
    ]
  }
}
```

Replace the example script path with the absolute path to your checkout and keep any other hooks already configured in the file.

## Hook input and output

The hook reads one JSON object from stdin. It uses a string `title` (or `sessionTitle` if `title` is absent, empty, or not a string) and an optional non-empty string `cwd`. It writes one JSON object with a `title` string to stdout, followed by a newline. With no usable title, including on empty, malformed, or non-object input, it writes only the repository or directory prefix as the title, subject to the length limit.

Run this from the plugin directory to try it without Devin CLI:

```bash
echo '{"title":"devin: Fix bug"}' | python3 hooks/format_title.py
```

The hook strips terminal escape sequences and collapses control characters and whitespace in titles, repository names, branches, and separators to keep displayed titles on one line.

To avoid adding the prefix twice, the hook recognizes an existing `<repo>:` prefix or the current prefix followed by the configured separator, using a case-insensitive comparison. It also recognizes `<repo>` followed by a custom separator that contains a non-space character, even when branch prefixes are enabled. An empty separator is not used as a prefix marker.

## Optional environment variables

- `DEVIN_PROJECT_DIR` — fallback when the hook payload lacks a non-empty string `cwd`. If neither is set to a non-empty string, the hook uses its process's working directory.
- `DEVIN_TITLE_SEPARATOR` — separator between the prefix and title (default `": "`); whitespace runs are collapsed to one space.
- `DEVIN_TITLE_INCLUDE_BRANCH` — include the current Git branch as `<repo>@<branch>: <title>` with `1`, `true`, `yes`, or `on` (case-insensitive). Detached HEAD omits the branch.
- `DEVIN_TITLE_MAX_LEN` — maximum title length in characters, including the ellipsis when truncated (default `72`, also used for invalid values). Set to `0` or a negative integer to disable truncation.

## Test

Install pytest, then run:

```bash
pytest -q
```
