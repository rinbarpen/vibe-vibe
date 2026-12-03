---
name: canvas-design
description: Anthropic canvas-design skill for posters, design artifacts, typography-heavy compositions. Reference to the external skill from the anthropics skill collection. Use for visual design with artistic direction.
---


## UI/UX 文案约束

**Avoid unnecessary secondary labels and descriptions. Let the layout do the explaining.** 用位置、分组、对齐和层级表达关系，删除不提供新信息的副标题、重复说明和装饰性小字；保留必要的标签、单位、图例、来源、风险和科学限定。适用于本子技能直接安装或经 Omnidraw 路由调用；按最终媒介检查可读性和信息完整性。
# Canvas Design

Posters and large-format design artifacts with artistic direction. Part of the Anthropic skills collection.

## When to Use

- Posters and large-format design pieces
- Visual design with strong artistic direction
- Typography-heavy compositions
- When you need a design-focused output (not just a diagram)

## Reference

This sub-skill delegates to the `canvas-design` skill from `skills/anthropics/skills/canvas-design/SKILL.md`. Invoke it directly when loaded in the environment.

## Alternatives

| Need | Alternative |
|------|-------------|
| Architecture diagram | [mermaid](../mermaid/SKILL.md) |
| Quick illustration | [gpt-image-2](../gpt-image-2/SKILL.md) |
| Photo-realistic | [nano-banana](../nano-banana/SKILL.md) |
| Infographic | [mermaid](../mermaid/SKILL.md) |
| Data chart poster | [matplotlib](../matplotlib/SKILL.md) |
