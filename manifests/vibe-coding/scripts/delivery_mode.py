#!/usr/bin/env python3
"""Check a mode checkpoint against a local Git checkout; render only when opted in."""
from __future__ import annotations

import argparse
from html import escape
import json
from pathlib import Path
import re
import subprocess

from git_collaboration import git


MODES = {
    "design": ("原型与首轮系统设计", {"options": "可选方案", "prototype": "原型与验证", "decision": "取舍与决策"}),
    "demo": ("Demo 展示", {"walkthrough": "演示路径", "environment": "环境与数据", "limitations": "已知限制"}),
    "implement": ("功能实现与更新", {"change": "行为变化", "acceptance": "验收", "rollout": "兼容与发布"}),
    "refactor": ("重构", {"invariants": "行为不变量", "parity": "前后对照", "rollback": "分段与回退"}),
}
STATES = {"in-progress": "进行中", "waiting": "等待决定或前置", "ready": "可交接"}
REQUIRED = {"schema_version", "task", "mode", "goal", "git", "state", "evidence", "next", "details"}
OPTIONAL = {"visual", "decision_ref"}


def fields(value, required, optional=()):
    if not isinstance(value, dict) or required - value.keys() or value.keys() - required - set(optional):
        raise ValueError(f"expected keys: {', '.join(sorted(required))}; optional: {', '.join(optional)}")
    return value


def text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: expected non-empty text")
    return value


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key: {key}")
        result[key] = value
    return result


def read_record(path):
    row = fields(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_duplicates), REQUIRED, OPTIONAL)
    if type(row["schema_version"]) is not int or row["schema_version"] != 1:
        raise ValueError("schema_version: expected 1")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", text(row["task"], "task")):
        raise ValueError("task: expected a stable lowercase task ID")
    mode, state = text(row["mode"], "mode"), text(row["state"], "state")
    if mode not in MODES or state not in STATES:
        raise ValueError("unknown mode or state")
    text(row["goal"], "goal")
    text(row["next"], "next")
    for label, value in fields(row["details"], set(MODES[mode][1])).items():
        text(value, label)
    visual = row.get("visual", False)
    if type(visual) is not bool:
        raise ValueError("visual: expected boolean")
    if "decision_ref" in row:
        text(row["decision_ref"], "decision_ref")
    refs = row["evidence"]
    if not isinstance(refs, list):
        raise ValueError("evidence: expected a list of references")
    for ref in refs:
        text(ref, "evidence reference")
    if state == "ready" and not refs:
        raise ValueError("ready requires at least one evidence reference")
    if state == "ready" and mode == "design" and "decision_ref" not in row:
        raise ValueError("ready design requires a decision reference")
    recorded_git = fields(row["git"], {"branch", "base"})
    text(recorded_git["branch"], "git.branch")
    base = text(recorded_git["base"], "git.base")
    if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", base):
        raise ValueError("git.base: expected full commit SHA")
    return dict(row, visual=visual)


def check_checkout(root, recorded_git):
    branch, base = recorded_git["branch"], recorded_git["base"]
    current = git(root, "symbolic-ref", "--quiet", "HEAD", allowed=(0, 1))
    if current != f"refs/heads/{branch}":
        raise ValueError("current checkout does not match git.branch; inspect or open the task worktree")
    if git(root, "rev-parse", "--verify", "--end-of-options", base + "^{commit}") != base:
        raise ValueError("git.base does not identify a commit")
    # The shared git wrapper diagnoses nonzero exits; make ancestry explicit.
    try:
        git(root, "merge-base", "--is-ancestor", base, "HEAD")
    except ValueError as exc:
        raise ValueError("git.base is not an ancestor of HEAD or ancestry is unavailable") from exc
    return git(root, "rev-parse", "HEAD")


def render(row, head):
    title, labels = MODES[row["mode"]]
    details = "".join(f"<dt>{label}</dt><dd>{escape(row['details'][key])}</dd>" for key, label in labels.items())
    refs = "".join(f"<li>{escape(ref)}</li>" for ref in row["evidence"])
    git_ref = row["git"]
    return f"""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · {escape(row['task'])}</title>
<style>
body{{margin:2.5rem auto;padding:0 1.2rem;max-width:46rem;font:1rem/1.6 system-ui;color:#19221e;background:#f5f6f3}}
h1,h2,p{{margin:0 0 .6rem}} header{{border-block-end:1px solid #bbc7bf;padding-block-end:1rem}}
section{{margin:1.4rem 0}} dl{{margin:0}} dt{{font-weight:bold;margin-top:.6rem}} dd{{margin-inline-start:0}}
dd,li,p,code{{overflow-wrap:anywhere;white-space:pre-wrap}} footer{{border-block-start:1px solid #bbc7bf;padding-top:.65rem}}
</style>
<body><main><header><p>{escape(row['task'])} · {STATES[row['state']]}</p><h1>{title}</h1><p>{escape(row['goal'])}</p></header>
<section><h2>本轮内容</h2><dl>{details}</dl></section>
<section><h2>接下来</h2><p>{escape(row['next'])}</p></section>
<section><h2>证据与决策</h2>
{f'<ul>{refs}</ul>' if refs else '<p>暂无证据引用</p>'}
<p>决定引用：{escape(row.get('decision_ref', '未记录'))}</p></section>
<footer><p>分支 <code>{escape(git_ref['branch'])}</code> · 基线 <code>{git_ref['base']}</code></p>
<p>渲染时 HEAD <code>{head}</code> · 交流视图，不代表验收或批准。</p></footer></main></body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "visualize"):
        action = sub.add_parser(name)
        action.add_argument("record", type=Path)
        action.add_argument("--root", type=Path, default=Path.cwd(), help="Task Git worktree")
        if name == "visualize":
            action.add_argument("--output", required=True, type=Path, help="A new file; existing files are preserved")
    args = parser.parse_args()
    try:
        row = read_record(args.record)
        head = check_checkout(args.root.resolve(), row["git"])
        if args.command == "visualize":
            if not row["visual"]:
                parser.exit(1, "Visualization is off; record an explicit opt-in with visual: true.\n")
            with args.output.open("x", encoding="utf-8", newline="\n") as result:
                result.write(render(row, head))
            print(f"Wrote local snapshot: {args.output}")
        else:
            print(json.dumps({"task": row["task"], "mode": row["mode"], "state": row["state"],
                              "visual": row["visual"], "head": head, "evidence": len(row["evidence"])}))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"Delivery mode: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
