"""Deterministic project task views. No host, network or diagram runtime required."""
from __future__ import annotations

from html import escape
import re
from textwrap import wrap
from xml.sax.saxutils import quoteattr

COLORS = {'pending': '#475569', 'running': '#1d4ed8', 'review': '#92400e',
          'blocked': '#b91c1c', 'done': '#047857'}


def tree(tasks):
    children = {}
    for t in tasks:
        children.setdefault(t.get('parent'), []).append(t)
    todo = [(t, 0) for t in reversed(children.get(None, []))]
    while todo:
        t, depth = todo.pop()
        yield depth, t
        todo.extend((c, depth + 1) for c in reversed(children.get(t['id'], [])))


def label(t):
    return ' · '.join(str(v) for v in (t['id'], t['title'], t['status'],
                                      t.get('owner'), t.get('reason') if t['status'] == 'blocked' else '') if v)


def edges(tasks):
    for t in tasks:
        if t.get('parent'):
            yield t['parent'], t['id'], 'parent'
        for dep in t['depends_on']:
            yield dep, t['id'], 'requires'


def mermaid(tasks):
    ids = {t['id']: f'n{i}' for i, t in enumerate(tasks)}
    out = ['flowchart TD', '  %% parent: decomposition; requires: prerequisite -> dependent']
    for t in tasks:
        # Only generated IDs are Mermaid syntax. Encode punctuation inside quoted labels.
        title = re.sub(r'[^\w .·-]', lambda m: f'#{ord(m[0])};', label(t))
        out.append(f'  {ids[t["id"]]}["{title}"]:::{t["status"]}')
    for a, b, kind in edges(tasks):
        link = '-. parent .->' if kind == 'parent' else '-->|requires|'
        out.append(f'  {ids[a]} {link} {ids[b]}')
    for name, color in COLORS.items():
        out.append(f'  classDef {name} fill:{color},color:#fff')
    return '\n'.join(out) + '\n'


def svg(tasks):
    # Keep dependency arcs to the right, hierarchy to the left. Reuse lanes only
    # for non-overlapping spans so long links never pass through another card.
    positions, cards = {}, []
    y = 92
    for depth, t in tree(tasks):
        lines = wrap(label(t), width=44) or ['']
        h = 22 + 23 * len(lines)
        positions[t['id']] = y + h // 2
        cards.append((y, h, lines, depth, t))
        y += h + 12
    routes = []
    lanes = {'parent': [], 'requires': []}
    for a, b, kind in sorted(edges(tasks), key=lambda e: min(positions[e[0]], positions[e[1]])):
        start, end = sorted((positions[a], positions[b]))
        ends = lanes[kind]
        lane = next((i for i, last in enumerate(ends) if last < start), len(ends))
        if lane == len(ends):
            ends.append(end)
        else:
            ends[lane] = end
        routes.append((a, b, kind, lane))
    left = 52 + len(lanes['parent']) * 14
    right = left + 850
    width = right + 52 + len(lanes['requires']) * 14
    done = sum(t['status'] == 'done' for t in tasks)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{y + 20}" '
           f'viewBox="0 0 {width} {y + 20}" font-family="sans-serif" font-size="16">',
           '<rect width="100%" height="100%" fill="#f8fafc"/>',
           f'<text x="28" y="36" font-size="23" font-weight="bold">任务图 · {done}/{len(tasks)} 已完成</text>',
           '<text x="28" y="68">左侧虚线：父任务 → 子任务　　右侧实线：前置 → 后续　　L = 拆分层级</text>',
           '<defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto">'
           '<path d="M0 0L6 3L0 6Z" fill="#334155"/></marker></defs>']
    for a, b, kind, lane in routes:
        x, sign, dash = (left, -1, ' stroke-dasharray="5 4"') if kind == 'parent' else (right, 1, '')
        via = x + sign * (26 + lane * 14)
        out.append(f'<path data-kind="{kind}" data-from={quoteattr(a)} data-to={quoteattr(b)} '
                   f'd="M{x} {positions[a]-7} H{via} V{positions[b]+7} H{x}" fill="none" '
                   f'stroke="#334155" stroke-width="1.8"{dash} marker-end="url(#arrow)"/>')
    for y, h, lines, depth, t in cards:
        out.append(f'<rect x="{left}" y="{y}" width="850" height="{h}" rx="8" fill="{COLORS[t["status"]]}"/>')
        out.append(f'<text x="{left+14}" y="{y+28}" fill="white">L{depth}</text>')
        for i, line in enumerate(lines):
            out.append(f'<text x="{left+76}" y="{y+28+i*23}" fill="white">{escape(line)}</text>')
    return '\n'.join(out + ['</svg>', ''])
