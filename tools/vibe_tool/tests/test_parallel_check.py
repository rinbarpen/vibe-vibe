"""Black-box checks for offline scheduling and independent hosting choices."""
import json
import os
import shutil
import subprocess
import sys

import pytest

from test_codegraph_manifest import MANIFEST, cli, ok, repo, run, snapshot

SCRIPT = "scripts/parallel_check.py"
EXAMPLE = "references/parallel-check.example.json"


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    root = tmp_path / "offline project"
    (root / "scripts").mkdir(parents=True)
    for name in ("parallel_check", "architecture_delivery", "git_task_plan", "git_collaboration",
                 "collaboration_mode", "collaboration_data"):
        source = MANIFEST / "scripts" / (name + ".py")
        shutil.copy(source, root / "scripts")
    return root


def task(name, **details):
    return {"id": name, "writes": [name], **details}


def plan(*tasks, **facts):
    return {"schema_version": 1, "parallelism": 4, "tasks": tasks, "facts": facts}


def check(root, data, *args, code=0):
    before = snapshot(root)
    result = subprocess.run([sys.executable, root / SCRIPT, "-", *args], cwd=root.parent,
                            text=True, capture_output=True, timeout=15,
                            input=data if isinstance(data, str) else json.dumps(data),
                            env={k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"})
    assert result.returncode == code, (result.stderr, result.stdout)
    assert snapshot(root) == before
    if code == 2:
        assert not result.stdout and "Traceback" not in result.stderr
        return result.stderr
    return json.loads(result.stdout)


def reasons(report, name):
    return {entry["kind"] for entry in report["blocked"][name]}


@pytest.mark.parametrize("mode", [None, "solo", "team", "cross-team"])
def test_example_is_optional_and_read_only_without_git_or_any_client(project, mode, monkeypatch):
    if mode:
        (project / "VIBE_COLLABORATION").write_text(mode)
    monkeypatch.setenv("PATH", "")
    data = json.loads((MANIFEST / EXAMPLE).read_text(encoding="utf-8"))
    report = check(project, data)
    assert report["mode"] == (mode or "solo") and not report["network_performed"]
    assert report["next_batch"] == ["N-21", "N-22", "N-26"]
    assert report["waves"] == [report["next_batch"], ["N-25"]]
    assert reasons(report, "N-23") == {"contract-version"}
    assert reasons(report, "N-24") == {"blocked-dependency"}
    assert report["status"] == "partial"
    data["tasks"].reverse()
    assert check(project, data, "--strict", code=1) == report
    data["facts"]["contracts"]["delivery-event"] = {"version": "v2", "evidence": "E-10"}
    updated = check(project, data, "--strict")
    assert updated["status"] == "planned" and not updated["blocked"]
    assert updated["await_acceptance"]["N-24"] == ["N-21", "N-22", "N-23"]
    assert "N-24" not in updated["next_batch"]


def test_conflicts_are_explained_and_only_exclusive_work_is_staggered(project):
    data = plan(task("A", writes=["Web/ui"], locks=["test-db"], branch="feat/test"),
                task("B", writes=["web/UI/menu"], locks=["test-db"], branch="feat/test"),
                task("C", writes=["web/ui2"]), task("D", writes=[]))
    result = check(project, data, "--strict")
    assert result["waves"] == [["A", "C", "D"], ["B"]]
    conflict, = result["conflicts"]
    assert conflict["tasks"] == ["A", "B"]
    assert [r["kind"] for r in conflict["reasons"]] == ["path", "branch", "resource"]
    data["facts"] = {"active": ["B"], "occupied": {"test-db": "maintenance"}}
    report = check(project, data)
    assert report["next_batch"] == ["C", "D"]
    assert reasons(report, "A") == {"active-conflict", "occupied"}
    assert reasons(report, "B") == {"occupied"}


def test_missing_cancelled_active_and_cycles_have_separate_causes(project):
    data = plan(task("A", after=["B"]), task("B", after=["C"]), task("C", after=["A"]),
                task("D", after=["A"]), task("E", after=["gone", "F", "G"]),
                task("F"), task("G"), task("H"), cancelled=["F"], active=["G"])
    report = check(project, data, "--strict", code=1)
    assert report["next_batch"] == ["H"]
    for name in "ABC":
        assert report["blocked"][name][0]["chain"] == ["A", "B", "C", "A"]
    assert reasons(report, "D") == {"blocked-dependency"}
    assert reasons(report, "E") == {"cancelled-dependency", "missing-dependency", "active-dependency"}


def test_conditions_are_independent_and_capacity_includes_active(project):
    data = plan(task("A"), task("B"), task("C", after=["B"]), task("D"), active=["A"],
                blocked={"B": ["await fixture", "await review"]})
    data["parallelism"] = 2
    report = check(project, data)
    assert len(report["blocked"]["B"]) == 2
    data["facts"]["blocked"]["B"].pop()
    assert check(project, data)["next_batch"] == ["D"]
    data["facts"]["blocked"].clear()
    assert check(project, data)["waves"] == [["B"], ["C"], ["D"]]
    data["parallelism"] = 1
    report = check(project, data)
    assert not report["waves"] and report["status"] == "waiting"
    data["facts"] = {"accepted": {"A": "test A", "B": "review B"}}
    assert check(project, data)["next_batch"] == ["C"]


@pytest.mark.parametrize("access", ["requires", "changes"])
def test_contract_conflict_even_when_files_are_disjoint(project, access):
    key = "marketing.email"
    data = plan(task("A", changes={key: "v2"}), task("B", **{access: {key: "v2"}}),
                task("review", writes=[]), contracts={key: {"version": "v2", "evidence": "old"}})
    report = check(project, data)
    assert report["next_batch"] == ["review"]
    for name in ("A", "B"):
        assert reasons(report, name) == {"resolve-contract-order"}
    data["tasks"][1]["after"] = ["A"]
    report = check(project, data)
    assert report["next_batch"] == ["A", "review"]
    if access == "requires":
        assert reasons(report, "B") == {"recheck-after-change"}
    data["facts"]["accepted"] = {"A": "review A"}
    data["facts"]["contracts"][key]["evidence"] = "new"
    assert check(project, data)["next_batch"] == ["B", "review"]


def test_worktree_occupancy_requires_explicit_opt_in(project):
    def git(*args):
        ok(run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", *args], cwd=project))
    data = plan(task("A", branch="task/feat"), task("B", branch="task/free"))
    assert "Git project" in check(project, data, "--check-worktrees", code=2)
    git("init", "-q", "-b", "main")
    git("commit", "--allow-empty", "-qm", "base")
    git("worktree", "add", "-qb", "task/feat", project.parent / "occupied")
    assert check(project, data)["next_batch"] == ["A", "B"]
    report = check(project, data, "--check-worktrees")
    assert report["next_batch"] == ["B"]
    assert reasons(report, "A") == {"branch-in-use"}


def test_legacy_plans_and_external_facts_are_not_assignment_records(project):
    args = json.loads((MANIFEST / "references/git-task-plan.example.json").read_text())
    assert check(project, args)["waves"] == [["search-index", "search-ui"]]
    data = json.loads((MANIFEST / "references/complex-systems.example.json").read_text(encoding="utf-8"))
    original = run([sys.executable, MANIFEST / "scripts/architecture_delivery.py", "plan",
                    MANIFEST / "references/complex-systems.example.json"], cwd=project)
    ok(original)
    assert check(project, data)["waves"] == json.loads(original.stdout)["waves"]
    facts = project / "facts.json"
    facts.write_text(json.dumps({"accepted": {"notification-contract": "E-1"},
                                 "occupied": {"integration-environment": "reserved"}}))
    report = check(project, data, "--facts", facts)
    assert report["next_batch"] == ["notification-implementation", "reservation-contract"]
    assert reasons(report, "integration") == {"occupied"}
    assert "not both" in check(project, plan(task("A")), "--facts", facts, code=2)


@pytest.mark.parametrize("bad", [
    plan(task("A", writes=["../a"])), plan(task("A", writes=["*.py"])), plan(task("A"), task("A")),
    plan(task("A"), active=["A"], accepted={"A": "ok"}), plan(task("A"), accepted={"A": ""}),
    plan(task("A"), cancelled=["unknown"]), plan(task("A"), contracts={"x": {"version": "v2"}}),
    plan(task("A", requires={"api": 2})), plan(task("A", mode="team")),
    plan(task("A"), blocked={"A": []}), '{"schema_version":1,"schema_version":1}',
    '{"schema_version":true,"tasks":[]}', {"base": "main", "tasks": [{"id": "broken!"}]},
])
def test_invalid_data_never_produces_a_schedule(project, bad):
    assert "error:" in check(project, bad, code=2)


def test_path_aliases_require_review_and_bad_mode_does_not_fall_back(project):
    data = plan(task("A", writes=[".GIT/config"]), task("B", writes=["real/f"]))
    if os.name != "nt":
        (project / "real").symlink_to(project.parent, target_is_directory=True)
    report = check(project, data)
    assert reasons(report, "A") == {"review-path"}
    if os.name != "nt":
        assert reasons(report, "B") == {"review-path"}
    (project / "VIBE_COLLABORATION").write_text("typo")
    assert "VIBE_COLLABORATION" in check(project, data, code=2)


@pytest.mark.parametrize("provider", ["gitea", "gitee", "gitlab", "git", "github"])
def test_setup_provider_is_independent_remembered_and_offline(repo, tmp_path, provider):
    root = tmp_path / "chosen"
    setup = "setup", "vibe-coding", root, "--harness=generic"
    args = [] if provider == "github" else ["--provider", provider]
    ok(cli(repo, *setup, "--collaboration=team", *args))
    ok(cli(repo, *setup))
    ok(cli(repo, *setup, "--check", "--provider", provider))
    assert cli(repo, *setup, "--check", "--provider", "git" if provider != "git" else "github").returncode
    files = {"gitea": ".gitea", "gitee": ".workflow", "gitlab": ".gitlab-ci.yml", "github": ".github"}
    for kind, path in files.items():
        assert (root / path).exists() == (kind == provider)
    assert (root / "VIBE_COLLABORATION").read_text().strip() == "team"
    assert check(root, plan(task("A")))["mode"] == "team"
    if provider in ("gitea", "gitee", "gitlab"):
        ok(run(["git", "init", "-q"], cwd=root))
        ok(run(["git", "remote", "add", "origin", "https://user:private@code.example.invalid:3443/group/repo.git"], cwd=root))
        cmd = [sys.executable, root / "scripts/git_collaboration.py", "inspect", "--mode", "hosted"]
        response = run(cmd, cwd=root)
        ok(response)
        assert "private" not in response.stdout
        state = json.loads(response.stdout)
        assert state["selected_remote"]["provider"] == provider and not state["network_performed"]
        selected = state["selected_remote"]
        assert selected["port"] == 3443 and selected["provider_source"] == "installation"
        assert selected["push_target"]["provider"] == provider
        ok(run(["git", "remote", "set-url", "--push", "origin",
                "https://code.example.invalid:8443/group/repo.git"], cwd=root))
        response = run(cmd, cwd=root)
        ok(response)
        assert any("targets differ" in d for d in json.loads(response.stdout)["decisions"])
        ok(run(["git", "remote", "add", "other", "ssh://git@mirror.invalid/team/repo"], cwd=root))
        assert run([*cmd, "--remote", "other"], cwd=root).returncode == 2
        ok(run([*cmd, "--remote", "other", "--provider", provider], cwd=root))


@pytest.mark.skipif(os.name == "nt", reason="Legacy init uses Bash")
@pytest.mark.parametrize("operation", ["init", "add"])
def test_legacy_repeat_install_does_not_switch_provider_or_mode(repo, tmp_path, operation):
    root = tmp_path / operation
    root.mkdir()
    args = (operation, "vibe-coding", root) if operation == "init" else ("add", "manifest", "vibe-coding", root)
    ok(cli(repo, *args, "--provider=gitea"))
    ok(cli(repo, *args))
    before = snapshot(root)
    assert cli(repo, *args, "--provider=gitee").returncode
    assert snapshot(root) == before
    assert (root / ".gitea").exists() and not (root / ".github").exists()
    assert (root / "VIBE_COLLABORATION").read_text().strip() == "solo"
    assert check(root, plan(task("A")))["mode"] == "solo"


def test_future_contract_target_is_not_the_current_evidence(project):
    data = plan(task("contract", changes={"prefs.enabled": "v3"}),
                task("consumer", after=["contract"], requires={"prefs.enabled": "v2"}),
                contracts={"prefs.enabled": {"version": "v2", "evidence": "E-2"}})
    report = check(project, data)
    assert report["next_batch"] == ["contract"]
    assert report["blocked"]["consumer"] == [
        {"kind": "incompatible-change", "task": "contract", "contract": "prefs.enabled",
         "planned": "v3", "required": "v2"}]


def test_pending_handoff_protects_writes_but_not_a_read_only_review(project):
    data = plan(task("A", branch="topic"), task("B", branch="topic"),
                task("read", writes=[], branch="topic"), active=["A"], blocked={"A": ["await H-7"]})
    report = check(project, data)
    assert report["next_batch"] == ["read"]
    assert reasons(report, "B") == {"active-conflict"}


def test_setup_switch_preserves_old_resources_and_changes_only_platform_tracking(repo, tmp_path):
    root = tmp_path / "switch"
    setup = "setup", "vibe-coding", root, "--harness=generic"
    ok(cli(repo, *setup))
    github = root / ".github/workflows/ci.yml"
    assert github.exists()
    github.write_text("# user edit\n")
    before = snapshot(root)
    ok(cli(repo, *setup, "--provider=gitea", "--dry-run"))
    assert snapshot(root) == before
    ok(cli(repo, *setup, "--provider=gitea"))
    assert (root / ".gitea/workflows/vibe-ci.yml").exists()
    assert github.read_text() == "# user edit\n"
    github.unlink()
    ok(cli(repo, *setup))
    assert not github.exists()
    ok(cli(repo, *setup, "--check", "--provider=gitea", "--collaboration=solo"))
    ok(cli(repo, "project", "update", "switch", "--manifest", "vibe-coding"))
    ok(cli(repo, *setup, "--check", "--provider=gitea", "--collaboration=solo"))


def test_old_setup_that_saved_no_provider_stays_local(repo, tmp_path):
    root = tmp_path / "old"
    setup = "setup", "vibe-coding", root, "--harness=generic"
    ok(cli(repo, *setup, "--provider=git"))
    path = root / ".vibe-setup.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    state["manifests"]["vibe-coding"]["options"].pop("provider")
    path.write_text(json.dumps(state))
    ok(cli(repo, "project", "update", "old", "--manifest", "vibe-coding"))
    ok(cli(repo, *setup))
    ok(cli(repo, *setup, "--check", "--provider=git"))
    assert not (root / ".github").exists()


def test_intermediate_migration_is_not_a_conflicting_final_version(project):
    data = plan(task("first", changes={"api": "v1"}),
                task("second", after=["first"], changes={"api": "v2"}),
                task("consumer", after=["second"], requires={"api": "v2"}),
                contracts={"api": {"version": "v2", "evidence": "prior snapshot"}})
    report = check(project, data)
    assert report["waves"] == [["first"], ["second"]]
    blocker, = report["blocked"]["consumer"]
    assert blocker["kind"] == "recheck-after-change" and blocker["task"] == "second"
