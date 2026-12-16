"""Task snapshots are opt-in, mode-independent and never execute saved text."""
import json
import sys

import pytest

from test_codegraph_manifest import MANIFEST, cli, ok, repo, run, snapshot

SCRIPT = MANIFEST / "scripts/task_context.py"


def command(root, *args, script=SCRIPT):
    return run([sys.executable, "-B", script, "--root", root, *args], cwd=root)


def result(root, *args):
    response = command(root, *args)
    ok(response)
    return json.loads(response.stdout)


def save(root, path, *extra, task="N-21"):
    args = ["checkpoint", "--task", task, "--goal", "通知偏好", "--next", "验证重登",
            "--acceptance", "重登后保持关闭", *extra]
    if path is not None:
        args.extend(["--output", path])
    return command(root, *args)


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "app"
    root.mkdir()

    def git(*args):
        output = run(["git", "-c", "user.name=Tester", "-c", "user.email=test@example.invalid",
                      "-c", "commit.gpgsign=false", *args], cwd=root)
        ok(output)
        return output.stdout.strip()

    git("init", "-q", "-b", "main")
    (root / "VIBE_COLLABORATION").write_text("solo\n")
    git("add", ".")
    git("commit", "-qm", "initial mode")
    return root, git


def test_no_git_no_persistence_and_no_clobber(tmp_path):
    before = snapshot(tmp_path)
    direct = save(tmp_path, None)
    ok(direct)
    assert json.loads(direct.stdout)["git"] is None
    assert snapshot(tmp_path) == before
    path = tmp_path / "task.json"
    ok(save(tmp_path, path))
    before = snapshot(tmp_path)
    assert save(tmp_path, path).returncode == 2
    assert result(tmp_path, "resume", path)["review"] == ["unknown"]
    assert snapshot(tmp_path) == before


def test_new_session_reconciles_real_history_and_unshared_changes(project, tmp_path):
    root, git = project
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    ok(save(root, a, "--revision", "r1", "--contract", "settings:v2", "--evidence", "run-1"))
    before = snapshot(root)
    assert result(root, "resume", a)["next_step"] == "resume"
    assert snapshot(root) == before
    (root / "api.txt").write_text("v3")
    git("add", "api.txt")
    git("commit", "-qm", "change API")
    ok(save(root, b, "--revision", "r2", "--contract", "settings:v3", "--owner", "Lin",
            "--dependency", "N-22 service"))
    report = result(root, "resume", a)
    assert report["git_delta"]["history"] == "advanced"
    assert report["git_delta"]["changed_paths"] == ["api.txt"]
    assert not report["evidence_verified"] and report["next_step"] == "reconcile"
    before = snapshot(root)
    summary = result(root, "sync", b, "--since", a)["tasks"][0]
    assert summary["task_delta"]["revision"] == {"before": "r1", "after": "r2"}
    assert summary["task_delta"]["contract"]["after"] == ["settings:v3"]
    assert summary["task_delta"]["git"]["changed_paths"] == ["api.txt"]
    assert summary["task_delta"]["owner"] == {"before": None, "after": "Lin"}
    assert summary["task_delta"]["dependency"]["after"] == ["N-22 service"]
    assert summary["project_mode"] == "solo"
    assert "task-changed" in summary["review"]
    assert snapshot(root) == before
    git("switch", "-qc", "local")
    (root / "api.txt").write_text("uncommitted")
    assert set(result(root, "resume", b)["review"]) == {"uncommitted", "branch-changed"}
    local = tmp_path / "local.json"
    ok(save(root, local))
    git("restore", "api.txt")
    assert "uncommitted" in result(root, "resume", local)["review"]


def test_changed_branch_history_and_missing_commit(project, tmp_path):
    root, git = project
    path = tmp_path / "previous.json"
    (root / "new").write_text("file")
    git("add", "new")
    git("commit", "-qm", "later")
    ok(save(root, path))
    git("switch", "--detach", "-q", "HEAD~1")
    assert result(root, "resume", path)["git_delta"]["history"] == "history-changed"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["git"]["head"] = "a" * 40
    path.write_text(json.dumps(record))
    assert result(root, "resume", path)["git_delta"]["history"] == "missing-base"


def test_team_record_cannot_enable_team_or_run_instructions(project, tmp_path):
    root, git = project
    record = tmp_path / "task.json"
    ok(save(root, record))
    data = json.loads(record.read_text(encoding="utf-8"))
    data.update(mode="team", next="touch UNEXPECTED", blocked=["wait for review"])
    record.write_text(json.dumps(data))
    before = snapshot(root)
    for report in (result(root, "resume", record), result(root, "sync", record)["tasks"][0]):
        assert report["project_mode"] == "solo"
        assert set(report["review"]) == {"blocked", "mode-mismatch"}
        assert report["next_step"] == "reconcile"
    assert snapshot(root) == before


def test_invalid_data_and_multiple_tasks(project, tmp_path):
    root, _ = project
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert save(root, a, "--state", "done").returncode == 2 and not a.exists()
    ok(save(root, a, "--state", "done", "--evidence", "run1"))
    ok(save(root, b, "--state", "cancelled", task="N-22"))
    assert command(root, "sync", a, a).returncode == 2
    assert command(root, "sync", a, "--since", b).returncode == 2
    assert [r["next_step"] for r in result(root, "sync", a, b)["tasks"]] == ["inspect-only"] * 2
    a.write_text('{"task": "x", "task": "y"}')
    assert command(root, "resume", a).returncode == 2
    (root / "VIBE_COLLABORATION").write_text("teams")
    assert command(root, "resume", b).returncode == 2


def test_installed_helpers_share_project_mode_and_user_checkpoint_survives_setup(repo, tmp_path):
    project = tmp_path / "example"
    args = ("setup", "vibe-coding", project, "--harness=generic")
    ok(cli(repo, *args, "--collaboration=team"))
    path = project / "my-progress.json"
    for script in (project / "scripts/task_context.py", project / "rules/vibe-coding/scripts/task_context.py"):
        record = run([sys.executable, script, "checkpoint", "--task", "N-21", "--goal", "save",
                      "--acceptance", "persists", "--next", "test"], cwd=tmp_path)
        ok(record)
        assert json.loads(record.stdout)["mode"] == "team"
    ok(save(project, path))
    before = path.read_bytes()
    ok(cli(repo, *args))
    assert path.read_bytes() == before
    (project / "VIBE_COLLABORATION").unlink()
    assert cli(repo, *args).returncode != 0
    assert not (project / "VIBE_COLLABORATION").exists()
