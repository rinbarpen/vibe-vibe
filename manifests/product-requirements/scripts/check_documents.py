"""Read-only checks for the documented product Markdown subset."""
import argparse
import re
from pathlib import Path


def check(text):
    lines = text.splitlines()
    if not lines or not re.match(r'^# \S', lines[0]):
        raise ValueError('首行需要一级标题')
    code = None
    level = 0
    for n, line in enumerate(lines, 1):
        if line.startswith('```'):
            code = line[3:].strip() if code is None else None
        elif code == 'flow' and not re.fullmatch(r'[^:]+ -> [^:]+ : .+', line):
            raise ValueError(f'{n}: 流程应写作 起点 -> 终点 : 条件')
        elif code is None:
            heading = re.match(r'^(#+)\s', line)
            if heading:
                depth = len(heading[1])
                if depth > level + 1 or depth > 6 or (depth == 1 and level) or not line[depth:].strip():
                    raise ValueError(f'{n}: 标题层级或内容有误')
                level = depth
            if '[填写' in line or '[主题]' in line or '[版本]' in line or '[对象]' in line:
                raise ValueError(f'{n}: 尚有模板占位')
    if code is not None:
        raise ValueError('代码围栏未关闭')
    if not any(s.strip() and not s.startswith('#') for s in lines):
        raise ValueError('缺少正文')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('files', nargs='+', type=Path)
    for f in p.parse_args().files:
        try:
            check(f.read_text(encoding='utf8'))
            print('OK', f)
        except (ValueError, OSError) as exc:
            p.error(f'{f}: {exc}')
