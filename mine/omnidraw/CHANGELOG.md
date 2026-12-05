# Changelog

## [0.1.0] - 2026-12-05

### Added
- 新增科研主图去 AI 味规范与 2022–2025 顶会 Best Paper 五大视觉范式参考（`references/academic-figure-craft.md`），覆盖有效信息压缩、语义图元分化、HSV 色彩分工与 GPT-Image 可见文字白名单编译规则。
- 新增随包分发的黑白灰度验收脚本（`scripts/grayscale_check.py`），自动生成纯灰度图、彩色/灰度并排验收板与明度分布摘要。

### Changed
- 更新 `SKILL.md`、`gpt-image-2/SKILL.md` 与 `gpt-image-2/templates/gpt-image-prompts.md`，将顶会范式匹配、白名单约束与灰度层级验收接入科研主图默认工作流。
