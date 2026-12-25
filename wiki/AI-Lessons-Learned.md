# AI Lessons Learned — `devin-session-title`

- **Use `git rev-parse --show-toplevel` instead of raw `cwd`:** When Devin runs inside a nested subdirectory (`packages/web`), `cwd.name` is just `web`, whereas `--show-toplevel` reliably gives the repository root name.
- **Guard against double-prefixing:** Devin can re-run `SessionTitle` hooks on title updates; recognize an existing repository or repository-and-branch prefix, including the configured separator.
