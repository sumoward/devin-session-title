# devin-session-title

Zero-dependency Devin CLI `SessionTitle` lifecycle hook plugin that formats session headers and terminal titles as `<repo>: <title>` (and optionally `<repo>@<branch>: <title>`), stripping redundant `devin: ` prefixes.

Addresses [`CognitionAI/devin-cli#86`](https://github.com/CognitionAI/devin-cli/issues/86) and [`CognitionAI/devin-cli#87`](https://github.com/CognitionAI/devin-cli/issues/87).

## Install

Point Devin CLI at this plugin directory (or copy `hooks/hooks.json` into `~/.config/devin/hooks.json`):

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

## Optional Env Vars
- `DEVIN_TITLE_SEPARATOR` (default `: `)
- `DEVIN_TITLE_INCLUDE_BRANCH=1` (formats as `<repo>@<branch>: <title>`)
- `DEVIN_TITLE_MAX_LEN` (default `72`)

## Test
```bash
pytest -q
```
