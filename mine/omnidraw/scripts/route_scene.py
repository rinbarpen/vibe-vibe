#!/usr/bin/env python3
"""Route explicitly classified visual requirements; never executes a drawing tool.

This is a decision aid, not a natural-language classifier or capability probe.
"""
from __future__ import annotations

import argparse
import json
import sys

ROUTES = {
    'data': ('matplotlib', '真实数据、坐标、单位及聚合代码；误差和统计结论来自输入', '同图型和数据编码的统计图'),
    'relationship': ('mermaid', '文本图源；核对节点、箭头、方向和分支', '相同关系类型与阅读方向的结构图'),
    'structure': ('editable-vector (SVG or native editor)', '核对构成、边界和层级；只为材料支持的关系使用箭头；设备图核对真实空间结构', '同领域、同结构子类型与交付尺寸的结构示意图'),
    'process': ('mermaid', '核对步骤、顺序、输入输出与条件；箭头表示已确认的流程方向', '同领域、同阶段和阅读方向的技术路线或流程图'),
    'uml': ('plantuml', 'UML 图源；核对图型与关系语义', '相同 UML 类型与复杂度的图'),
    'architecture': ('mermaid', '文本或矢量图源；核对组件、边界与数据流', '同类系统与边界的技术架构图'),
    'scientific': ('ccf-visual-composer', '科学对象、箭头、实验条件与证据边界；先定义视觉契约', '同领域、图型及版面用途的论文图'),
    'illustration': ('available-image-generation', '遵循生成和素材使用约定；明确哪些是合成内容', '同主题、媒介与构图的插画或摄影'),
    'map': ('geopandas', '地理数据和可复现代码；核对坐标系、空间操作和许可', '同地区、投影与任务类型的地图'),
    'network': ('networkx', '节点与边表、图模型和代码；核对方向、权重与来源', '同关系类型、规模和布局目的的网络图'),
    'patent': ('chinese-patent-drawer', '以技术交底为准核对部件编号和关系；按适用专利格式验收', '同类型专利附图，仅参考布局与线条'),
    'existing-panel': ('matplotlib (panel reconstruction)', '已有图只能参考外观；如需准确数值，需原始数据或可靠提取依据', '优先用户提供的目标 panel'),
    'table': ('omnisheet', '保留单元格可编辑性，核对值、单位与合计', '相同用途与信息粒度的表格'),
    'dashboard': ('creating-dashboards', '可运行页面；核对指标定义、筛选、空值、错误与刷新', '同任务、指标与交互复杂度的仪表盘'),
    'explanation': ('visual-explainer', '面向读者的说明与事实来源；交付指定格式而不默认 HTML', '同读者任务与解释结构的信息设计'),
}


def route(request):
    parts = request['parts']
    output = []
    for part in parts:
        tool, evidence, reference = ROUTES[part]
        if part == 'data' and request['interactive']:
            tool = 'scientific-visualization (Plotly)'
        if part == 'architecture' and request['scientific']:
            tool = 'ccf-visual-composer'
            evidence = ROUTES['scientific'][1]
            reference = ROUTES['scientific'][2]
        if request['explicit_tool']:
            tool = request['explicit_tool']
        missing = part in {'data', 'map', 'network', 'table'} and request['data'] == 'missing'
        content_status = request['content'] if part in {'structure', 'process'} else None
        action = 'request-data' if missing else 'check-capability-and-produce'
        if content_status == 'missing':
            action = 'request-content'
        elif content_status == 'unknown':
            action = 'check-content-and-capability'
        row = {
            'part': part, 'tool_candidate': tool,
            'data_status': 'missing' if missing else request['data'],
            'action': action,
            'checks': evidence, 'reference_criteria': reference,
        }
        if content_status is not None:
            row['content_status'] = content_status
        if part == 'structure':
            row['structure_kind'] = request['structure_kind']
        output.append(row)
    return {
        'parts': output,
        'format': request['format'],
        'editable': request['editable'],
        'interaction_required': request['interactive'],
        'reference_handling': ('inspect-user-reference-first' if request['user_reference'] else 'find-task-matched-reference'),
        'reference_status': 'not-searched-or-inspected',
        'reference_query_context': request['topic'] or None,
        'availability': 'not-checked',
        'notes': [
            '图型、图示内容与数据状态由调用者声明，未核验；混合图按 panel 分别选型，不能把示意内容当实测数据。',
            '结构表现构成、空间布局或关系；流程表现步骤顺序。根据材料确认具体子类型，别因基金、箭头或某种工具强行转成流程。',
            '参考只提取适配的视觉编码、构图与样式；科学事实和数值来自用户材料。',
            '工具及格式需实际验证；缺能力时保留格式约束，不静默改成截图或其他工具。',
            '若交互性或原生可编辑性与指定静态格式冲突，分别交付源文件/预览或澄清，不宣称冲突已解决。',
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--part', action='append', required=True, choices=ROUTES,
                        help='One explicitly classified part; repeat for mixed figures')
    parser.add_argument('--format', required=True, help='User-requested delivery format; retained verbatim')
    parser.add_argument('--data', choices=('ready', 'missing', 'not-needed'), required=True)
    parser.add_argument('--content', choices=('ready', 'missing', 'unknown'), default='unknown',
                        help='Source material for structure/process; caller-declared, not verified')
    parser.add_argument('--structure-kind', choices=('research', 'device', 'system', 'other', 'unknown'),
                        default='unknown', help='Explicit structural subtype, only with --part structure')
    parser.add_argument('--interactive', action='store_true')
    parser.add_argument('--scientific', action='store_true')
    parser.add_argument('--editable', action='store_true')
    parser.add_argument('--user-reference', action='store_true')
    parser.add_argument('--explicit-tool', default='', help='A tool explicitly requested by the user')
    parser.add_argument('--topic', default='', help='Topic or domain for reference search, not a source')
    args = parser.parse_args(argv)
    if not args.format.strip():
        parser.error('format must not be empty')
    if len(args.part) != len(set(args.part)):
        parser.error('each part may occur once; group equivalent panels separately in project notes')
    if args.data == 'not-needed' and any(part in {'data', 'map', 'network', 'table'} for part in args.part):
        parser.error('data/map/network/table parts need real data or an explicit missing-data status')
    if args.structure_kind != 'unknown' and 'structure' not in args.part:
        parser.error('--structure-kind requires --part structure')
    result = route({'parts': args.part, 'format': args.format, 'data': args.data,
                    'interactive': args.interactive, 'scientific': args.scientific,
                    'editable': args.editable, 'user_reference': args.user_reference,
                    'explicit_tool': args.explicit_tool, 'topic': args.topic,
                    'content': args.content, 'structure_kind': args.structure_kind})
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if any(row['action'] in {'request-data', 'request-content'} for row in result['parts']) else 0


if __name__ == '__main__':
    sys.exit(main())
