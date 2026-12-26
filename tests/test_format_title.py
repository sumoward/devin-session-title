from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parents[1]
HOOK = PROJECT / "hooks" / "format_title.py"
sys.path.insert(0, str(HOOK.parent))
import format_title  # noqa: E402


def test_prefixes_repo_name_and_strips_devin_prefix(tmp_path: Path):
    repo = tmp_path / "billing-api"
    repo.mkdir()
    assert format_title.format_session_title("devin: Fix invoice rounding", repo) == "billing-api: Fix invoice rounding"
    assert format_title.format_session_title("Fix invoice rounding", repo) == "billing-api: Fix invoice rounding"


def test_avoids_double_prefix_and_truncates(tmp_path: Path):
    repo = tmp_path / "billing-api"
    repo.mkdir()
    assert format_title.format_session_title("billing-api: Already prefixed", repo) == "billing-api: Already prefixed"
    out = format_title.format_session_title("A" * 100, repo, max_len=20)
    assert len(out) == 20
    assert out.endswith("…")


def test_includes_git_branch_when_requested(tmp_path: Path):
    repo = tmp_path / "demo-repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "feat/oauth"], cwd=repo, check=True, capture_output=True)
    out = format_title.format_session_title("Fix login", repo, include_branch=True)
    assert out == "demo-repo@feat/oauth: Fix login"


@pytest.fixture
def git_repo(tmp_path):
    repo = tmp_path / "demo-repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "feature"], cwd=repo, check=True, capture_output=True)
    return repo


def test_nested_directory_uses_repo_root(git_repo):
    nested = git_repo / "src" / "api"
    nested.mkdir(parents=True)
    assert format_title.format_session_title("Fix", nested) == "demo-repo: Fix"


def test_detached_head_omits_branch(git_repo):
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
         "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-m", "Initial commit"],
        cwd=git_repo,
        check=True,
        capture_output=True,
    )
    subprocess.run(["git", "checkout", "--detach"], cwd=git_repo, check=True, capture_output=True)
    assert format_title.format_session_title("Fix", git_repo, include_branch=True) == "demo-repo: Fix"


@pytest.mark.parametrize("title", ["", " \t\n ", "Devin: devin: "])
def test_empty_title_uses_only_prefix(title, git_repo):
    assert format_title.format_session_title(title, git_repo) == "demo-repo"
    assert (
        format_title.format_session_title(title, git_repo, include_branch=True)
        == "demo-repo@feature"
    )


def test_strips_repeated_devin_prefixes(git_repo):
    assert format_title.format_session_title("Devin:\tdevin : Fix", git_repo) == "demo-repo: Fix"


@pytest.mark.parametrize(("separator", "include_branch"), [
    (" — ", False), (": ", True), (" — ", True), (" ", True),
])
def test_formatted_title_can_be_run_through_hook_again(git_repo, separator, include_branch):
    options = {"separator": separator, "include_branch": include_branch}
    prefix = "demo-repo@feature" if include_branch else "demo-repo"
    formatted = format_title.format_session_title("Fix", git_repo, **options)
    assert formatted == f"{prefix}{separator}Fix"
    assert format_title.format_session_title(formatted, git_repo, **options) == formatted


def test_empty_separator_does_not_confuse_a_title_with_a_prefix(tmp_path):
    repo = tmp_path / "app"
    repo.mkdir()
    assert format_title.format_session_title(
        "Application startup", repo, separator=""
    ) == "appApplication startup"


@pytest.mark.parametrize("title", ["DEMO-REPO — Fix", "DEMO-REPO: Fix", "DEMO-REPO@FEATURE — Fix"])
def test_recognizes_existing_prefixes_case_insensitively(git_repo, title):
    assert format_title.format_session_title(
        title, git_repo, separator=" — ", include_branch=True
    ) == title


def test_sanitizes_terminal_sequences_and_collapses_whitespace(tmp_path, monkeypatch):
    repo = tmp_path / "demo\t repo "
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    monkeypatch.setattr(format_title, "resolve_branch", lambda cwd: "\x1b[32mtest\x1b[0m\x7ffix")
    title = "devin:\x00Fix\x1b[31m\x1b]0;hidden title\x07\tlogin\x1b]8;;hidden link\x1b\\\r\nnow\x9b0m"
    assert format_title.format_session_title(
        title, repo, separator="\x1b[1m\t|\x1b[0m\r\n", include_branch=True
    ) == "demo repo@test fix | Fix login now"


def test_drops_unterminated_terminal_string(git_repo):
    assert format_title.format_session_title(
        "Fix\x1b]0;hidden\nmore hidden", git_repo
    ) == "demo-repo: Fix"


def run_hook(payload, cwd, **overrides):
    env = {
        key: value for key, value in os.environ.items()
        if key != "DEVIN_PROJECT_DIR" and not key.startswith("DEVIN_TITLE_")
    }
    result = subprocess.run(
        [sys.executable, str(HOOK)], input=payload, cwd=cwd, text=True,
        env={**env, **overrides}, check=True, capture_output=True,
    )
    assert result.stderr == ""
    title = json.loads(result.stdout)["hookSpecificOutput"]["sessionTitle"]
    assert isinstance(title, str)
    assert result.stdout == json.dumps({
        "hookSpecificOutput": {"hookEventName": "SessionTitle", "sessionTitle": title},
    }) + "\n"
    return title


def test_cli_session_title_event(git_repo):
    assert run_hook(
        json.dumps({
            "hook_event_name": "SessionTitle",
            "session_id": "session-1",
            "prompt_id": "prompt-1",
            "title": "Devin: Fix",
            "prompt": "Please fix it",
        }),
        git_repo,
        DEVIN_PROJECT_DIR=str(git_repo),
    ) == "demo-repo: Fix"


def test_cli_explicit_cwd_wins_over_environment(git_repo, tmp_path):
    assert run_hook(
        json.dumps({"cwd": str(git_repo), "title": "devin: Fix", "sessionTitle": "Ignore"}),
        tmp_path, DEVIN_PROJECT_DIR=str(tmp_path),
    ) == "demo-repo: Fix"


@pytest.mark.parametrize("primary", ["", [], {}, 3])
def test_cli_uses_session_title_when_primary_is_unusable(git_repo, tmp_path, primary):
    assert run_hook(
        json.dumps({"cwd": ["ignored"], "title": primary, "sessionTitle": "Fix"}),
        tmp_path, DEVIN_PROJECT_DIR=str(git_repo),
    ) == "demo-repo: Fix"


@pytest.mark.parametrize("payload", [
    "", " \n", "{invalid", "[]", '{"title": 42, "sessionTitle": {}, "cwd": 42}',
])
def test_cli_invalid_or_missing_fields_fall_back(payload, git_repo):
    assert run_hook(payload, git_repo) == "demo-repo"


@pytest.mark.parametrize("setting", ["1", "true", "YES", " On "])
def test_cli_branch_and_separator_overrides(git_repo, setting):
    assert run_hook(
        '{"title":"Fix", "cwd":""}', git_repo,
        DEVIN_TITLE_INCLUDE_BRANCH=setting, DEVIN_TITLE_SEPARATOR=" | ",
    ) == "demo-repo@feature | Fix"


@pytest.mark.parametrize("setting", ["0", "-1"])
def test_cli_nonpositive_limit_disables_truncation(git_repo, setting):
    title = "A" * 100
    assert run_hook(
        json.dumps({"title": title}), git_repo, DEVIN_TITLE_MAX_LEN=setting,
    ) == f"demo-repo: {title}"


@pytest.mark.parametrize(("setting", "limit"), [("invalid", 72), ("1", 1), ("16", 16)])
def test_cli_applies_length_limit(git_repo, setting, limit):
    full_title = f"demo-repo: {'A' * 100}"
    assert run_hook(
        json.dumps({"title": "A" * 100}), git_repo, DEVIN_TITLE_MAX_LEN=setting,
        DEVIN_TITLE_INCLUDE_BRANCH="false",
    ) == full_title[:limit - 1].rstrip() + "…"


def test_plugin_json_registers_session_title_hook():
    manifest = json.loads((PROJECT / ".devin-plugin" / "plugin.json").read_text(encoding="utf-8"))
    hooks = json.loads((PROJECT / manifest["hooks"]).read_text(encoding="utf-8"))
    [registration] = hooks["hooks"]["SessionTitle"]
    [hook] = registration["hooks"]
    assert hook["type"] == "command"
    assert "hooks/format_title.py" in hook["command"]
