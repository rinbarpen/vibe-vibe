"""Render the manifest's milestone table as a standalone, local HTML board."""

import argparse
from html import escape
from pathlib import Path
import re
import sys


HEADER = ("ID", "窗口", "预期成果", "状态", "验收条件", "任务 / 证据")
LANES = ("现在", "接下来", "以后")
STATES = {"计划中": "planned", "进行中": "active", "受阻": "blocked",
          "已完成": "done", "已取消": "cancelled"}
CSS = """
:root { color-scheme: light; color: #15283d; background: #eef3f7;
  font: 16px/1.55 system-ui, sans-serif; }
* { box-sizing: border-box; }
body { max-width: 1280px; padding: clamp(20px, 5vw, 64px); margin: auto; }
header { border-bottom: 1px solid #bdcbd7; padding-bottom: 20px; margin-bottom: 28px; }
h1 { font-size: clamp(2rem, 5vw, 3.4rem); letter-spacing: -.04em; margin: .02em 0; }
h2, h3 { line-height: 1.25; }
h2 { font-size: 1.15rem; margin: 0 0 16px; }
h3 { margin: 10px 0 16px; }
.hint, dt, .meta { color: #495d71; font-size: .875rem; }
.hint { margin: 0; }
.board { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; align-items: start; }
.lane { border-top: 4px solid var(--band, #617b90); background: #e3ebf2;
  border-radius: 4px 4px 12px 12px; padding: 16px; min-width: 0; }
.lane:nth-child(1) { --band: #007876; }
.lane:nth-child(2) { --band: #335ca0; }
.lane:nth-child(3) { --band: #6f5393; }
.lane:nth-child(4) { grid-column: 1 / -1; }
.count { float: right; color: #495d71; font-variant-numeric: tabular-nums; }
article { background: white; border: 1px solid #d0dae4; border-radius: 9px;
  padding: 16px; overflow-wrap: anywhere; }
article + article { margin-top: 10px; }
.meta { display: flex; flex-wrap: wrap; gap: 8px; align-items: baseline; }
.badge { border-radius: 99px; padding: 2px 9px; background: #e8eef4; font-weight: 650; }
.active { background: #d9e8ff; color: #254c83; }
.blocked { background: #ffe5c6; color: #783d07; }
.done { background: #d3f0e2; color: #155542; }
.cancelled { background: #eee4f5; color: #64477a; }
dl { margin: 0; padding-top: 10px; border-top: 1px solid #e6edf2; }
dt { font-weight: 650; margin-top: 5px; }
dd { margin: 2px 0 8px; }
dd:last-child { margin-bottom: 0; }
@media (max-width: 780px) { .board { grid-template-columns: minmax(0, 1fr); } }
"""


def cells(line):
    # Support backslash-escaped pipes in the template's Markdown table.
    return tuple(re.sub(r"\\([|\\])", r"\1", value.strip())
                 for value in re.split(r"(?<!\\)\|", line.strip()[1:-1]))


def read_board(source):
    lines = source.splitlines()
    title = next((line[2:].strip() for line in lines if line.startswith("# ")), "项目路线图")
    section = next((i for i, line in enumerate(lines) if line.strip() == "## 里程碑"), None)
    if section is None:
        raise ValueError("缺少模板的「## 里程碑」章节")
    for i in range(section + 1, len(lines)):
        line = lines[i].strip()
        if line.startswith("#"):
            break
        if line.startswith("|") and line.endswith("|") and cells(line) == HEADER:
            break
    else:
        raise ValueError("缺少模板的里程碑表头")
    if not (line.startswith("|") and line.endswith("|") and cells(line) == HEADER):
        raise ValueError("缺少模板的里程碑表头")
    separator = lines[i + 1].strip() if i + 1 < len(lines) else ""
    if (not separator.startswith("|") or not separator.endswith("|")
            or len(cells(separator)) != len(HEADER)
            or any(not re.fullmatch(r":?-{3,}:?", cell) for cell in cells(separator))):
        raise ValueError(f"第 {i + 2} 行：里程碑表缺少分隔行")
    groups = {lane: [] for lane in (*LANES, "未分组")}
    seen = set()
    for number, raw in enumerate(lines[i + 2:], i + 3):
        row = raw.strip()
        if not row.startswith("|"):
            break
        fields = cells(row) if row.endswith("|") else ()
        if len(fields) != len(HEADER):
            raise ValueError(f"第 {number} 行：需要 6 列，单元格内的竖线请写成 \\|")
        key, window, outcome, status, criteria, evidence = fields
        if not key or key in seen or not outcome or status not in STATES or not criteria:
            raise ValueError(f"第 {number} 行：请核对唯一 ID、预期成果、状态与验收条件")
        seen.add(key)
        lane = window.split("/", 1)[0].strip()
        groups[lane if lane in LANES else "未分组"].append(fields)
    return title, groups


def render(source):
    title, groups = read_board(source)
    sections = []
    for lane, rows in groups.items():
        if lane == "未分组" and not rows:
            continue
        cards = []
        for key, window, outcome, status, criteria, evidence in rows:
            cards.append(
                f'<article><div class="meta"><strong>{escape(key)}</strong>'
                f'<span>{escape(window or "窗口待定")}</span>'
                f'<span class="badge {STATES[status]}">{escape(status)}</span></div>'
                f'<h3>{escape(outcome)}</h3><dl><dt>验收条件</dt><dd>{escape(criteria)}</dd>'
                + (f'<dt>任务 / 证据</dt><dd>{escape(evidence)}</dd>' if evidence else "")
                + '</dl></article>'
            )
        cards_html = "\n".join(cards) or '<p class="hint">暂无里程碑</p>'
        sections.append(f'<section class="lane"><h2>{lane} <span class="count">{len(rows)}</span></h2>'
                        f'{cards_html}</section>')
    return (f'<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{escape(title)}</title><style>{CSS}</style></head><body>'
            f'<header><p class="hint">里程碑看板 · 源自路线图 Markdown</p><h1>{escape(title)}</h1></header>'
            f'<main class="board">{"".join(sections)}</main></body></html>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, default=Path("ROADMAP.md"))
    parser.add_argument("--output", required=True, type=Path, help="New HTML file; parent directory must exist")
    args = parser.parse_args()
    try:
        html = render(args.source.read_text(encoding="utf-8-sig"))
        with args.output.open("x", encoding="utf-8", newline="\n") as output:
            output.write(html)
    except (OSError, ValueError) as exc:
        print(f"Roadmap rendering failed: {exc}", file=sys.stderr)
        return 1
    print(f"Created {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
