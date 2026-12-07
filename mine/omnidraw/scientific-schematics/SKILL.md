---
name: scientific-schematics
description: Publication-quality scientific diagrams and schematics via claude-scientific-skills MCP. Mechanism diagrams, experimental setups, research proposals. Journal-specific formatting for Nature, Science, Cell, and Chinese journals.
---


## UI/UX 文案约束

**Avoid unnecessary secondary labels and descriptions. Let the layout do the explaining.** 用位置、分组、对齐和层级表达关系，删除不提供新信息的副标题、重复说明和装饰性小字；保留必要的标签、单位、图例、来源、风险和科学限定。适用于本子技能直接安装或经 Omnidraw 路由调用；按最终媒介检查可读性和信息完整性。
# Scientific Schematics

Publication-quality scientific diagrams via the `claude-scientific-skills` MCP server.

## Dependency

- **MCP server**: `claude-scientific-skills` is optional; check whether the current host actually exposes the needed tool. A repository configuration alone does not establish availability.

## When to Use

- Mechanism diagrams for papers and proposals
- Experimental setup illustrations
- Research proposal figures (NSFC, NIH, etc.)
- Journal-specific formatted schematics
- When publication conventions matter (Nature, Science, Cell, etc.)

**Not for**: data charts (use [matplotlib](../matplotlib/SKILL.md)), architecture diagrams (use [mermaid](../mermaid/SKILL.md)).

## Quick Start

Use the MCP tools from `claude-scientific-skills` to generate schematics. Describe the scientific concept, mechanism, or setup in natural language.

```
Generate a scientific schematic showing [mechanism/concept]. Include [key components]. Journal-ready formatting for [target journal].
```

## Journal Conventions

| Journal | Style | Notes |
|---------|-------|-------|
| Nature | Minimal, clean lines | Sans-serif, limited colors |
| Science | Clean, high-contrast | Bold labels |
| Cell | Colorful but restrained | Consistent palette |
| PNAS | Professional, clear | Grayscale-compatible |
| NSFC (国自然) | 学术规范, 结构清晰 | 中英文标注 |

## Templates

```
Mechanism diagram:
  Generate a scientific schematic of [biological/chemical/physical mechanism]: [steps/components]. Journal-quality, clean lines, consistent labeling. Export as vector graphic.

Experimental setup:
  Generate a schematic of [experiment]: [apparatus], [samples], [measurement points]. Include scale bars or dimensions where relevant.

Research proposal figure:
  Generate an NSFC-style technical roadmap schematic: [research plan phases], [connections between phases], [key scientific questions at each stage]. Clean academic style, Chinese/English bilingual labels.
```

## Related

- [mermaid](../mermaid/SKILL.md) — Fallback for general diagrams
- [matplotlib](../matplotlib/SKILL.md) — Data charts for papers
- [chinese-patent/drawio](../../chinese-patent/drawio/SKILL.md) — Patent-specific diagram conventions
