"""Render a product review from a bounded, escaped Markdown subset."""
import argparse
import difflib
import os
import re
import tempfile
from html import escape
from pathlib import Path
from string import Template
from check_documents import check


def inline(s):
    return re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>',
                  re.sub(r'`([^`]+)`', r'<code>\1</code>', escape(s)))


def table(rows):
    cells = [line.strip('|').split('|') for line in rows]
    if len(cells) < 2 or not all(re.fullmatch(r':?-{3,}:?', x.strip()) for x in cells[1]):
        return '<pre>' + escape('\n'.join(rows)) + '</pre>'
    if any(len(row) != len(cells[0]) for row in cells):
        raise ValueError('表格列数不一致')
    def row_html(row, tag):
        return '<tr>' + ''.join(f'<{tag}>{inline(c.strip())}</{tag}>' for c in row) + '</tr>'
    return ('<div class="scroll"><table><thead>' + row_html(cells[0], 'th') + '</thead><tbody>' +
            ''.join(row_html(r, 'td') for r in cells[2:]) + '</tbody></table></div>')


def render(text, before=None):
    check(text)
    lines = text.splitlines()
    nav, body = [], []
    i = 1
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip():
            continue
        if line.startswith('```'):
            start = i
            while not lines[i].startswith('```'):
                i += 1
            block = lines[start:i]
            i += 1
            if line.strip() == '```flow':
                for step in block:
                    a, rest = step.split(' -> ', 1)
                    b, label = rest.split(' : ', 1)
                    body.append(f'<div class="flow"><b>{escape(a)}</b><span>→ {escape(label)} →</span><b>{escape(b)}</b></div>')
            else:
                body.append('<pre>' + escape('\n'.join(block)) + '</pre>')
        elif line.startswith('|'):
            start = i-1
            while i < len(lines) and lines[i].startswith('|'):
                i += 1
            body.append(table(lines[start:i]))
        elif line.startswith('## '):
            if nav:
                body.append('</details>')
            title = inline(line[3:])
            nav.append(f'<a href="#s{i}">{title}</a>')
            body.append(f'<details open id="s{i}"><summary>{title}</summary>')
        elif re.match(r'^#{3,6} ', line):
            head, title = line.split(' ', 1)
            body.append(f'<h{len(head)}>{inline(title)}</h{len(head)}>')
        elif line.startswith('- '):
            body.append('<ul>')
            while True:
                body.append('<li>' + inline(lines[i-1][2:]) + '</li>')
                if i == len(lines) or not lines[i].startswith('- '):
                    break
                i += 1
            body.append('</ul>')
        else:
            content = inline(line)
            content = re.sub(r'^(事实|假设|风险|待确认|决定|推断)：', r'<mark>\1</mark> ', content)
            body.append('<p>' + content + '</p>')
    if nav:
        body.append('</details>')
    if before is not None:
        delta = difflib.unified_diff(before.splitlines(), lines, n=1, lineterm='')
        changes = ''.join('<div class="' + {'+':'add','-':'del'}.get(s[:1], '') + '">' +
                          escape(s) + '</div>' for s in list(delta)[2:])
        body.insert(0, '<details id="delta"><summary>对比前稿 · 行级变化</summary><pre>' +
                    (changes or '正文一致') + '</pre></details>')
        nav.insert(0, '<a href="#delta">版本差异</a>')
    template = Path(__file__).resolve().parents[1] / 'templates/html/review.html'
    return Template(template.read_text(encoding='utf8')).substitute(
        title=escape(lines[0][2:]), nav=''.join(nav), body=''.join(body))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--before', type=Path)
    args = p.parse_args()
    try:
        out = args.output
        if out.suffix.lower() != '.html' or out.resolve() in [f.resolve() for f in (args.source,args.before) if f]:
            raise ValueError('请使用独立 .html 输出路径')
        html = render(args.source.read_text(encoding='utf8'),
                      args.before.read_text(encoding='utf8') if args.before else None)
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=out.parent, delete=False, mode='w', encoding='utf8') as tmp:
            tmp.write(html)
        os.replace(tmp.name, out)
        print(out)
    except (OSError, ValueError) as exc:
        p.error(str(exc))
