# 基金申请书 manifest

用于研究选题、申报书撰写和评审。需要本地 vibe 仓库及其已初始化的 skill 来源；不隐式联网下载。

```bash
vibe init fund-proposal /path/to/project
vibe update manifest fund-proposal /path/to/project --dry-run
vibe update manifest fund-proposal /path/to/project
```

初始化安装 `skills.txt` 中的四个基金流程 skill、三个调研与审阅基础 skill，`mine/` 的 `z-writing`、`z-humanizer`、`omnidraw`，以及探索规划技能 `intuit-to-idea`、`grill-me` 到 `.agents/skills/`。更新从本地源同步并补装本模板缺失的依赖；其他 manifest 更新策略不变。来源缺失时先初始化对应本地子模块。更新前预览，更新事务提供备份及恢复命令。

工作流：确认申报指南与研究基础 → 查证文献、提出科学问题 → 申请人确认方向 → 大纲与研究方案 → 分节撰写与绘图 → AI 评审及形式检查，不通过则返工 → 申请人确认事实、预算与提交版本 → 交付并记录。指南有歧义、材料缺失或目标改变时暂停相应决策，补齐后从对应阶段继续。`/init` 等名称是对话阶段提示，不保证宿主注册了斜杠命令。

`mine/` 子技能分工：`z-writing` 负责大纲与章节写作，`z-humanizer` 按需做学术语域润色，`omnidraw` 负责图示路由（流程图用随包 `mermaid`，机制示意图按需用 `scientific-schematics`）。它们的子资源随对应 skill 复制；所选外部工具或 MCP 仍需按任务检查。

借鉴 auto-research：按需直觉成题、核对原始文献与新颖性、按章节维护轻量写作计划、按证据审查并局部返工；不继承论文投稿或实验执行的专用门槛。章节计划写入 `outline/skeleton.md`，产物仍只登记在 `MANIFEST.md`。

[工作流图](references/workflow.svg) · [可编辑源](references/workflow.json)

仓库根目录重新生成和只读检查：

```bash
python3 manifests/fund-proposal/scripts/render_workflow.py --source manifests/fund-proposal/references/workflow.json --output manifests/fund-proposal/references/workflow.svg
python3 manifests/fund-proposal/scripts/render_workflow.py --source manifests/fund-proposal/references/workflow.json --output manifests/fund-proposal/references/workflow.svg --check
```

安装后可在项目内使用 `rules/fund-proposal/references/render_workflow.py`，将源和输出参数指向同目录的 `workflow.json` 和 `workflow.svg`。

申报书规则为普通 Markdown：源码 [`rules/fund-proposal.md`](rules/fund-proposal.md)，安装后为 `rules/fund-proposal/rules/fund-proposal.md`。
