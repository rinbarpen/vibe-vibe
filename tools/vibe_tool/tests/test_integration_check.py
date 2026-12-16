"""Version-bound cross-task evidence plus isolated local Git preparation and landing."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from test_codegraph_manifest import MANIFEST, ok, run, snapshot

GATE, PREP = "integration_check.py", "integration_git.py"
EXAMPLE = "references/integration.example.json"


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_TERMINAL_PROMPT", "0")
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        monkeypatch.delenv(key, raising=False)
    root = tmp_path / "通知 app"
    shutil.copytree(MANIFEST / "scripts", root / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    return root


def call(root, script, *args, data=None, code=0):
    write = "--apply" in args
    before = snapshot(root) if not write else None
    result = subprocess.run([sys.executable, root / "scripts" / script, *args], cwd=root.parent,
                            input=json.dumps(data) if data is not None else None, text=True, capture_output=True,
                            env={k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"},
                            timeout=25)
    assert result.returncode == code, (result.stdout, result.stderr)
    if not write:
        assert snapshot(root) == before
    assert "Traceback" not in result.stderr
    return result.stderr if code == 2 else json.loads(result.stdout)


def check(root, plan, *args, code=0):
    return call(root, GATE, "-", *args, data=plan, code=code)


def example():
    return json.loads((MANIFEST / EXAMPLE).read_text(encoding="utf-8"))


def certify(app, plan, *args):
    key = check(app, plan, *args)["combination"]
    for field in ("approvals", "checks"):
        plan[field] = {k: dict(result="pass", evidence=f"evidence:{k}", combination=key)
                       for k in plan["required_" + field]}


@pytest.mark.parametrize("mode", [None, "solo", "team", "cross-team"])
def test_example_and_compatibility(app, mode):
    if mode:
        (app / "VIBE_COLLABORATION").write_text(mode)
    record = example()
    report = check(app, record, "--strict", code=1)
    assert report["mode"] == (mode or "solo") and not report["network_performed"]
    assert report["components_passed"] == ["N-21", "N-22"] and report["status"] == "waiting"
    issue = report["problems"][0]
    assert issue["observed"]["contracts"] == {"delivery-event": "v1"}
    assert issue["expected"]["contracts"] == {"delivery-event": "v2"}
    record["components"]["N-23"]["test"]["contracts"]["delivery-event"] = "v2"
    certify(app, record)
    ready = check(app, record, "--strict")
    assert ready["status"] == "ready" and "expect" not in ready
    assert not ready["evidence_verified"] and not ready["release_authorized"]
    check(app, record, "--apply", "--expect", ready["combination"], code=2)


def test_same_name_wrong_version_or_new_artifact_reopens_only_relevant_tests(app):
    record = example()
    record["components"]["N-23"]["test"]["contracts"]["delivery-event"] = "v2"
    certify(app, record)
    before = check(app, record)
    record["contracts"]["delivery-event"]["version"] = "v3"
    after = check(app, record)
    assert before["combination"] != after["combination"]
    assert after["components_passed"] == ["N-21"]
    assert len(after["problems"]) == 5 and {p["result"] for p in after["problems"]} == {"stale"}
    record["contracts"]["delivery-event"]["version"] = "v2"
    record["components"]["N-23"]["version"] = "mail:r9"
    assert check(app, record)["components_passed"] == ["N-21", "N-22"]
    record["components"]["N-23"]["test"]["version"] = "mail:r9"
    report = check(app, record)
    assert len(report["problems"]) == 3 and report["status"] == "waiting"
    certify(app, record)
    record["candidate"] = "notification:rc4"
    assert {row["result"] for row in check(app, record)["problems"]} == {"stale"}


def test_joint_failure_returns_to_affected_party_and_retest_owner(app):
    plan = example()
    plan["components"]["N-23"]["test"]["contracts"]["delivery-event"] = "v2"
    certify(app, plan)
    check_id = plan["required_checks"][0]
    plan["checks"][check_id].update(result="fail", affected=["N-23"])
    outcome = check(app, plan, "--strict", code=1)
    problem, = outcome["problems"]
    assert len(outcome["components_passed"]) == 3 and outcome["status"] == "failed"
    assert problem["repair"] == {"N-23": "邮件组"} and problem["owner"] == "集成人"
    plan["checks"][check_id]["affected"] = ["missing"]
    check(app, plan, code=2)
    plan["checks"].clear()
    certify(app, plan)
    del plan["approvals"]["邮件组"]
    assert check(app, plan)["problems"][0]["owner"] == "邮件组"
    certify(app, plan)
    plan["blocked"] = {"N-23": ["test database", "contract renewal"]}
    assert len(check(app, plan)["problems"]) == 2
    plan["blocked"]["N-23"].pop()
    assert check(app, plan)["status"] == "waiting"
    del plan["blocked"]
    assert check(app, plan, "--strict")["status"] == "ready"


@pytest.mark.parametrize("error", ["version", "unknown", "approval", "no-checks", "unknown-party",
                                    "empty-evidence", "wrong-task", "self-provider", "empty-components", "flag"])
def test_invalid_evidence_cannot_pass(app, error):
    plan = example()
    if error == "version":
        plan["schema_version"] = True
    if error == "unknown":
        plan["mode"] = "team"
    if error == "approval":
        plan["approvals"]["ghost"] = {}
    if error == "no-checks":
        plan["required_checks"] = []
    if error == "unknown-party":
        plan["contracts"]["preferences"]["consumers"] = ["unknown"]
    if error == "empty-evidence":
        plan["components"]["N-21"]["test"]["evidence"] = " "
    if error == "wrong-task":
        plan["blocked"] = {"unknown": ["needs testing"]}
    if error == "self-provider":
        plan["contracts"]["preferences"]["provider"] = "N-21"
    if error == "empty-components":
        plan["components"] = {}
    if error == "flag":
        plan["components"]["N-22"]["test"]["result"] = True
    check(app, plan, code=2)


def test_upstream_acceptance_and_unrelated_blocks(app):
    plan = example()
    plan["components"]["N-23"]["test"]["contracts"]["delivery-event"] = "v2"
    certify(app, plan)
    par = json.loads((MANIFEST / "references/parallel-check.example.json").read_text(encoding="utf-8"))
    path = app.parent / "upstream.json"
    path.write_text(json.dumps(par))
    args = "--parallel-plan", path, "--strict"
    report = check(app, plan, *args, code=1)
    assert report["status"] == "waiting"
    assert any("await_acceptance" in r["reason"] for r in report["problems"])
    par["facts"]["accepted"].update({k: "E:" + k for k in plan["components"]})
    par["facts"]["contracts"]["delivery-event"] = {"version": "v2", "evidence": "updated"}
    par["facts"]["blocked"] = {"N-25": ["outside current integration"]}
    path.write_text(json.dumps(par))
    assert check(app, plan, *args)["status"] == "ready"
    par["tasks"][1]["owner"] = "new"
    path.write_text(json.dumps(par))
    assert check(app, plan, *args, code=1)["problems"][0]["reason"] == "owner changed"


def git(root, *args):
    result = run(["git", *args], cwd=root)
    ok(result)
    return result.stdout.strip()


def add(root, name, text):
    (root / name).write_text(text, encoding="utf-8")
    git(root, "add", "--", name)
    git(root, "commit", "-q", "-m", name)
    return git(root, "rev-parse", "HEAD")


def setup_git(app, conflict=False):
    (app / "VIBE_COLLABORATION").write_text("team\n")
    git(app, "init", "-q", "-b", "main")
    git(app, "config", "user.name", "Test")
    git(app, "config", "user.email", "test@example.invalid")
    git(app, "add", ".")
    base = add(app, "a", "base")
    git(app, "switch", "-q", "-c", "task/one")
    one = add(app, "a", "client")
    git(app, "switch", "-q", "-c", "task/two", "main")
    two = add(app, "a" if conflict else "b", "server")
    git(app, "switch", "-q", "main")
    return base, one, two


def prepare(app, code=0):
    dest = app.parent / "test worktree"
    args = ["--source", "A=task/one", "--source", "B=task/two", "--target", "main",
            "--candidate", "integration/body", "--worktree", str(dest)]
    preview = call(app, PREP, *args)
    assert not dest.exists() and preview["status"] == "preview"
    assert "expect" in call(app, PREP, *args, "--apply", "--expect", "wrong", code=2)
    assert not dest.exists()
    return call(app, PREP, *args, "--apply", "--expect", preview["expect"], code=code)


def candidate(app):
    base, one, two = setup_git(app)
    prepared = prepare(app)
    assert prepared["included"] == ["A", "B"] and prepared["status"] == "prepared"
    assert prepared["versions"] == {"A": one, "B": two}
    assert git(app, "rev-parse", "HEAD") == base
    plan = dict(schema_version=1, id="AB", integrator="lead", components={}, contracts={},
                required_checks=["delivery"], required_approvals=["product"],
                candidate=prepared["candidate"], git=prepared["git"])
    for key, rev in prepared["versions"].items():
        plan["components"][key] = dict(owner="owner:"+key, version=rev,
                                       test=dict(version=rev, contracts={}, result="pass", evidence="verified"))
    certify(app, plan)
    return plan


def test_preparation_validation_landing_receipt_and_retry(app):
    plan = candidate(app)
    ready = check(app, plan, "--strict")
    assert ready["status"] == "ready" and ready["git"]["problems"] == []
    assert git(app, "rev-parse", "main") == plan["git"]["base"]
    args = "--apply", "--expect", ready["expect"]
    assert check(app, plan, *args)["landing"] == {
        "status": "merged", "branch": "main", "before": plan["git"]["base"], "after": plan["candidate"]}
    assert (app / "a").read_text() == "client" and (app / "b").read_text() == "server"
    assert git(app, "branch", "--show-current") == "main" and not git(app, "remote")
    assert git(app, "rev-parse", "main") == plan["candidate"]
    assert check(app, plan)["git"]["candidate_in_target"]
    check(app, plan, *args, code=2)
    assert git(app, "rev-parse", "main") == plan["candidate"]


@pytest.mark.parametrize("drift", ["target", "source", "candidate", "worktree", "evidence",
                                   "dirty", "mode", "checkout", "missing", "failed"])
def test_stale_landing_never_moves_target(app, drift):
    plan = candidate(app)
    fingerprint = check(app, plan, "--strict")["expect"]
    other = app.parent / "test worktree"
    if drift == "target":
        add(app, "advance", "new")
    if drift == "source":
        git(app, "branch", "-f", "task/two", "task/one")
    if drift == "candidate":
        add(other, "new", "new")
    if drift == "worktree":
        (other / "a").write_text("new")
    if drift == "evidence":
        plan["checks"]["delivery"]["evidence"] = "different"
    if drift == "dirty":
        (app / "unrelated").write_text("user changes")
    if drift == "mode":
        (app / "VIBE_COLLABORATION").write_text("solo")
    if drift == "checkout":
        git(app, "switch", "-q", "task/one")
    if drift == "missing":
        git(app, "branch", "-D", "task/two")
    if drift == "failed":
        plan["checks"]["delivery"]["result"] = "fail"
    before = snapshot(app)
    check(app, plan, "--apply", "--expect", fingerprint, code=2)
    assert before == snapshot(app)


def test_candidate_must_include_all_sources_even_when_checks_claim_pass(app):
    plan = candidate(app)
    git(app, "branch", "partial", "task/one")
    plan["git"]["branch"] = "partial"
    plan["candidate"] = git(app, "rev-parse", "partial")
    certify(app, plan)
    report = check(app, plan, "--strict", code=1)
    assert "B: source not integrated" in report["git"]["problems"] and "expect" not in report


def test_project_policy_not_changed_by_candidate(app):
    plan = candidate(app)
    other = app.parent / "test worktree"
    plan["candidate"] = add(other, "VIBE_COLLABORATION", "cross-team\n")
    certify(app, plan)
    outcome = check(app, plan, "--strict", code=1)
    assert any("VIBE_COLLABORATION" in p["reason"] for p in outcome["problems"])
    assert (app / "VIBE_COLLABORATION").read_text() == "team\n"


def test_conflict_is_confined_to_new_worktree(app):
    base, one, two = setup_git(app, conflict=True)
    report = prepare(app, code=1)
    assert report["status"] == "incomplete" and report["included"] == ["A"]
    other = Path(report["worktree"])
    assert "UU a" in git(other, "status", "--porcelain")
    assert git(app, "rev-parse", "HEAD") == base and not git(app, "status", "--porcelain")
    git(other, "merge", "--abort")
    assert not git(other, "status", "--porcelain")
    assert git(app, "rev-parse", "task/one") == one and git(app, "rev-parse", "task/two") == two


def test_remote_pull_is_evidence_of_identity_not_approval(app):
    plan = candidate(app)
    ref = dict(provider="gitea", repo="org/app", api_base="https://git.local/api/v1")
    plan["pull"] = dict(ref, number="7")
    certify(app, plan)
    assert check(app, plan)["problems"][0]["kind"] == "pull"
    data = dict(schema_version=1, action="pull", network_performed=True,
                pull=dict(number="7", source=ref, branch=plan["git"]["branch"], target="main",
                          head=plan["candidate"], state="open", merged=False))
    path = app.parent / "snapshot.json"
    args = "--pull", path
    path.write_text(json.dumps(data))
    assert check(app, plan, *args)["status"] == "ready"
    plan["approvals"] = {}
    assert check(app, plan, *args)["status"] == "waiting"
    certify(app, plan)
    for key, value in [("head", "0"*40), ("base", "0"*40), ("target", "other"), ("state", "closed")]:
        path.write_text(json.dumps(dict(data, pull=dict(data["pull"], **{key: value}))))
        assert "expect" not in check(app, plan, *args)
    data["pull"]["source"]["repo"] = "unrelated"
    path.write_text(json.dumps(data))
    check(app, plan, *args, code=2)


def test_accepted_upstream_cannot_hide_conflicting_contract_evidence(app):
    plan = example()
    plan["components"]["N-23"]["test"]["contracts"]["delivery-event"] = "v2"
    certify(app, plan)
    par = json.loads((MANIFEST / "references/parallel-check.example.json").read_text(encoding="utf-8"))
    path = app.parent / "upstream.json"
    par["facts"]["accepted"].update({k: "E:" + k for k in plan["components"]})
    path.write_text(json.dumps(par))
    report = check(app, plan, "--parallel-plan", path, "--strict", code=1)
    assert any(p["reason"].get("observed") == "v1" for p in report["problems"])


def test_prepare_rejects_policy_edits_and_unsafe_worktrees(app):
    setup_git(app)
    args = ("--target", "main", "--candidate", "int/check", "--source", "one=task/one")
    call(app, PREP, *args, "--worktree", str(app / "nested"), code=2)
    call(app, PREP, *args, "--worktree", str(app.parent), code=2)
    dest = str(app.parent / "new tree")
    call(app, PREP, *args, "--worktree", dest, "--source", "one=task/two", code=2)
    call(app, PREP, *args, "--worktree", dest, "--candidate", "task/one", code=2)
    preview = call(app, PREP, *args, "--worktree", dest)
    git(app, "switch", "-q", "task/one")
    add(app, "unseen", "changes")
    call(app, PREP, *args, "--worktree", dest, "--apply", "--expect", preview["expect"], code=2)
    add(app, "VIBE_COLLABORATION", "cross-team\n")
    git(app, "switch", "-q", "main")
    assert "VIBE_COLLABORATION" in call(app, PREP, *args, "--worktree", dest, code=2)
    assert not Path(dest).exists()
