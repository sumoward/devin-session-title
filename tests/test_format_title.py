from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))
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
