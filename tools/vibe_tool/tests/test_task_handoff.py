"""Responsibility transfers use one coordinator record, never a checkpoint owner."""
from concurrent.futures import ThreadPoolExecutor
import json
import shutil
import sys

import pytest

from test_codegraph_manifest import MANIFEST, cli, ok, repo, run, snapshot
from test_task_context import save


@pytest.fixture
def app(tmp_path):
    root = tmp_path / "project"
    scripts = root / "scripts"
    scripts.mkdir(parents=True)
    for name in ("task_handoff", "task_context", "collaboration_mode", "git_collaboration"):
        shutil.copy(MANIFEST / "scripts" / (name + ".py"), scripts)
    (root / "VIBE_COLLABORATION").write_text("team\n")
    return root


def invoke(app, *args):
    return run([sys.executable, "-B", app / "scripts/task_handoff.py",
                app.parent / "record.json", *args], cwd=app.parent)


def action(app, *args):
    p = invoke(app, *args)
    ok(p)
    return json.loads(p.stdout)


def reject(app, *args):
    before = snapshot(app.parent)
    p = invoke(app, *args)
    assert p.returncode == 2, (p.stdout, p.stderr)
    assert snapshot(app.parent) == before
    return p.stderr


def register(app, *extra):
    cp = app.parent / "start.json"
    ok(save(app, cp, "--state", "review", "--pending", "check errors"))
    return action(app, "register", "--actor", "lead", "--checkpoint", cp, "--scope", "ui", *extra)


def change(verb, actor, rev, *extra):
    return verb, "--actor", actor, "--rev", rev, *extra


def offer(app, rev=2, handoff="H1", actor="Lin", to="Zhou"):
    return action(app, *change("offer", actor, rev, "--id", handoff, "--to", to, "--unshared", "none"))


def accept(rev=3, handoff="H1", actor="Zhou"):
    return change("accept", actor, rev, "--id", handoff, "--verified", "checked UI tests")


def start(app):
    assert register(app, "--artifact", "ui:v2")["owner"] is None
    action(app, *change("claim", "Lin", 1))
    pending = offer(app)
    assert pending["owner"] == "Lin" and pending["pending"]["to"] == "Zhou"


@pytest.mark.parametrize("mode", ["solo", None, "broken"])
def test_no_team_actions_or_side_effects_in_solo(app, mode):
    cp = app.parent / "start.json"
    ok(save(app, cp))
    file = app / "VIBE_COLLABORATION"
    if mode:
        file.write_text(mode)
    else:
        file.unlink()
    reject(app, "register", "--actor", "lead", "--checkpoint", cp, "--scope", "ui", "--artifact", "v2")
    reject(app, "status")
    reject(app, *change("claim", "Lin", 1))


def test_two_claims_same_revision_only_one_wins_and_status_is_read_only(app):
    register(app, "--artifact", "ui:v2")
    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = list(pool.map(lambda who: invoke(app, *change("claim", who, 1)), ("Lin", "Zhou")))
    assert sorted(p.returncode for p in replies) == [0, 2]
    winner = json.loads(next(p.stdout for p in replies if p.returncode == 0))["owner"]
    before = snapshot(app.parent)
    status = action(app, "status")
    assert snapshot(app.parent) == before
    assert status["owner"] == winner and status["revision"] == 2
    assert len(status["events"]) == 2
    reject(app, *change("claim", "someone", 2))
    reject(app, *change("claim", winner, 1))


def test_cross_team_decline_withdraw_and_replay_after_transfer_back(app):
    (app / "VIBE_COLLABORATION").write_text("cross-team")
    start(app)
    reject(app, *accept(actor="Lin"))
    reject(app, *accept(handoff="unknown"))
    reject(app, *change("withdraw", "Zhou", 3, "--id", "H1", "--reason", "change"))
    declined = action(app, *change("decline", "Zhou", 3, "--id", "H1", "--reason", "missing test"))
    assert declined["owner"] == "Lin" and not declined["pending"]
    reject(app, *change("offer", "Lin", 4, "--id", "H1", "--to", "Zhou", "--unshared", "none"))
    offer(app, 4, "H2")
    withdrawn = action(app, *change("withdraw", "Lin", 5, "--id", "H2", "--reason", "new test"))
    assert withdrawn["owner"] == "Lin" and withdrawn["state"] == "review"
    offer(app, 6, "H3")
    reject(app, *accept())
    accepted = action(app, *accept(7, "H3"))
    assert accepted["state"] == "review" and accepted["owner"] == "Zhou"
    assert accepted["revision"] == 8 and not accepted["pending"]
    offer(app, 8, "H4", "Zhou", "Lin")
    action(app, *accept(9, "H4", "Lin"))
    before = snapshot(app.parent)
    replay = action(app, *accept(7, "H3"))
    assert replay["owner"] == "Lin" and replay["replayed_acceptance"] == 8
    assert replay["revision"] == 10 and before == snapshot(app.parent)


def test_exception_needs_coordinator_and_acceptance_then_cancel_requires_recovery(app):
    start(app)
    args = "--id", "H2", "--to", "Lan", "--reason", "D-4", "--unshared", "recover test"
    reject(app, *change("reassign", "Lan", 3, *args))
    proposal = action(app, *change("reassign", "lead", 3, *args))
    assert proposal["owner"] == "Lin" and proposal["pending"]["to"] == "Lan"
    reject(app, *accept())
    assert action(app, *accept(4, "H2", "Lan"))["owner"] == "Lan"
    reject(app, *change("offer", "Lin", 5, "--id", "H3", "--to", "Zhou", "--unshared", "none"))
    offer(app, 5, "H3", "Lan")
    cancel = "--reason", "D-5", "--recovery", "pending"
    reject(app, *change("cancel", "Lan", 6, *cancel))
    closed = action(app, *change("cancel", "lead", 6, *cancel))
    assert closed["state"] == "cancelled" and not closed["pending"] and closed["recovery"] == "pending"
    reject(app, *accept(6, "H3"))
    reject(app, *change("claim", "Lin", 7))
    recovered = action(app, *change("recover", "lead", 7, "--reason", "E-9", "--recovery", "restored"))
    assert recovered["state"] == "cancelled" and recovered["recovery"] == "restored"


def test_real_git_changes_invalidate_offer_until_refreshed(app):
    def git(*args):
        ok(run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", *args], cwd=app))
    git("init", "-q")
    git("add", ".")
    git("commit", "-qm", "start")
    register(app)
    action(app, *change("claim", "Lin", 1))
    offer(app)
    (app / "draft").write_text("unshared")
    assert "Git baseline" in reject(app, *accept())
    git("add", "draft")
    git("commit", "-qm", "additional case")
    assert "Git baseline" in reject(app, *accept())
    cp = app.parent / "next.json"
    ok(save(app, cp, "--owner", "Lin", "--revision", "r19"))
    current = action(app, *change("refresh", "Lin", 3, "--checkpoint", cp))
    assert not current["pending"] and current["owner"] == "Lin"
    reject(app, *accept())
    offer(app, 4, "H2")
    assert action(app, *accept(5, "H2"))["owner"] == "Zhou"


def test_invalid_inputs_and_busy_record_are_preserved(app):
    start(app)
    cp = app.parent / "other.json"
    refresh = change("refresh", "Lin", 3, "--checkpoint", cp, "--artifact", "ui:v3")
    for extra in (["--owner", "Zhou"], ["--task", "N-98"], ["--state", "cancelled"]):
        ok(save(app, cp, *extra))
        reject(app, *refresh)
        cp.unlink()
    lock = app.parent / "record.json.lock"
    lock.touch()
    assert "busy" in reject(app, *accept())
    assert action(app, "status")["revision"] == 3
    lock.unlink()
    record = app.parent / "record.json"
    record.write_text('{"schema_version": 1, "events": [{}]}')
    reject(app, *accept())


def test_setup_rules_and_root_use_same_mode_and_preserve_record(repo, tmp_path):
    root = tmp_path / "example"
    setup = "setup", "vibe-coding", root, "--harness=generic", "--collaboration=team"
    ok(cli(repo, *setup))
    start(root)
    before = (tmp_path / "record.json").read_bytes()
    ok(cli(repo, *setup))
    assert (tmp_path / "record.json").read_bytes() == before
    script = root / "rules/vibe-coding/scripts/task_handoff.py"
    result = run([sys.executable, "-B", script, tmp_path / "record.json", *accept()], cwd=tmp_path)
    ok(result)
    assert action(root, "status")["owner"] == "Zhou"
