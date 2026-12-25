# AI Lessons Learned — `devin-session-title`

- **Use `git rev-parse --show-toplevel` instead of raw `cwd`:** When Devin runs inside a nested subdirectory (`packages/web`), `cwd.name` is just `web`, whereas `--show-toplevel` reliably gives the repository root name.
- **Guard against double-prefixing:** Devin can re-run `SessionTitle` hooks on title updates. Compare prefixes case-insensitively, recognizing the plain repository name followed by a colon or the current prefix followed by the configured separator. Don't use an empty separator as a prefix marker: a title such as `Application startup` in an `app` checkout is not already prefixed.
- **Normalize before comparing or displaying:** Strip terminal escape sequences before collapsing control characters and whitespace in titles, repository names, branches, and separators. This keeps formatting on one line and makes comparisons use the same text as the output.
