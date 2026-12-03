"""Black-box verification of local branch planning and creation."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "manifests/vibe-coding/scripts/git_task_plan.py"


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-b", "main")
    git(root, "config", "user.name", "Fixture")
    git(root, "config", "user.email", "fixture@example.invalid")
    (root / "tracked").write_text("baseline\n")
    git(root, "add", "tracked")
    git(root, "commit", "-m", "fixture")
    sibling = tmp_path / "worktrees"
    sibling.mkdir()
    return root, sibling


def run_plan(repo, tasks, *args, base="main"):
    root, sibling = repo
    plan = root.parent / "plan.json"
    plan.write_text(json.dumps({"base": base, "tasks": tasks}))
    result = subprocess.run([sys.executable, str(SCRIPT), str(plan), "--root",
                             str(root), "--worktree-root", str(sibling), *args],
                            capture_output=True, text=True, check=False,
                            env=dict(os.environ, PYTHONUTF8="1"))
    return result.returncode, json.loads(result.stdout)


TASKS = [{"id": "ui", "writes": ["src/ui"]}, {"id": "api", "writes": ["src/api"]}]


def test_preview_then_create_without_touching_dirty_main(repo):
    root, sibling = repo
    sha = git(root, "rev-parse", "HEAD")
    (root / "tracked").write_text("unsaved local work\n")
    before = git(root, "status", "--porcelain")
    code, preview = run_plan(repo, TASKS)
    assert code == 0 and preview["base_sha"] == sha and preview["created"] == []
    assert not list(sibling.iterdir())
    assert git(root, "branch", "--list", "task/*") == ""
    code, result = run_plan(repo, TASKS, "--apply", "--expect-base", sha)
    assert code == 0 and result["created"] == ["ui", "api"]
    for row in result["tasks"]:
        checkout = Path(row["worktree"])
        assert git(checkout, "rev-parse", "HEAD") == sha
        assert git(checkout, "branch", "--show-current") == row["branch"]
        assert (checkout / "tracked").read_text() == "baseline\n"
    assert git(root, "status", "--porcelain") == before
    assert git(root, "branch", "--show-current") == "main"
    code, result = run_plan(repo, TASKS, "--apply", "--expect-base", sha)
    assert code == 2 and "already exists" in result["error"]


@pytest.mark.parametrize(("other", "error"), [
    ({"id": "nested", "writes": ["SRC/UI/View.md"]}, "overlaps"),
    ({"id": "ui", "writes": ["independent"]}, "duplicate"),
    ({"id": "invalid", "writes": ["../other"]}, "Invalid repository-relative"),
    ({"id": "invalid", "writes": ["src/*.py"]}, "Invalid repository-relative"),
])
def test_invalid_batch_does_not_create_first_branch(repo, other, error):
    root, sibling = repo
    code, result = run_plan(repo, [TASKS[0], other], "--apply", "--expect-base", git(root, "rev-parse", "HEAD"))
    assert code == 2 and error in result["error"]
    assert not list(sibling.iterdir())
    assert git(root, "branch", "--list", "task/*") == ""


def test_stale_base_and_occupied_destination_are_rejected(repo):
    root, sibling = repo
    sha = git(root, "rev-parse", "HEAD")
    git(root, "commit", "--allow-empty", "-m", "new base")
    code, result = run_plan(repo, TASKS, "--apply", "--expect-base", sha)
    assert code == 2 and "unchanged" in result["error"]
    (sibling / "api").mkdir()
    code, result = run_plan(repo, TASKS)
    assert code == 2 and "already exists" in result["error"]
    assert not (sibling / "ui").exists()
