# Vibe Coding 项目模板

给 AI 编码助手提供开发规则、场景配置与验证入口，适用于新项目，也可增量加入已有项目。

本模板安装的是协作上下文，不是已经完成的业务应用。已有项目的业务约定、数据和运行状态需要保留。

## 开始使用

在已配置本仓库来源的 `vibe` CLI 中，先预览再创建项目：

```bash
vibe init vibe-coding ./my-app --scenario=fullstack-web --provider=git --dry-run
vibe init vibe-coding ./my-app --scenario=fullstack-web --provider=git
```

完成后，`my-app` 中会有 `MANIFEST.md`、指向它的 `AGENTS.md` / `CLAUDE.md`、规则、命令与必需技能。进入项目目录，把具体开发任务交给 AI 助手。首次使用 Matt Pocock 工程技能前，运行 `/setup-matt-pocock-skills` 完成项目设置。

已有项目使用 `vibe add manifest vibe-coding <项目目录>`；已有模板副本使用 `vibe update manifest vibe-coding <项目目录> --dry-run` 预览更新，不重复初始化。

## 按需要使用

| 任务 | 入口 |
| --- | --- |
| 自动拆分本地分支、记录协作、按需 PR / Issue | [协作契约](references/git-collaboration.md)；先预览 worktree 计划，再按需要启用远程操作 |
| 管理模块、依赖和结构变更 | [代码结构治理](references/code-structure.md)；项目契约、只读检查与可审查存量基线 |
| 讨论原型、展示 Demo、推进功能或重构 | [四种交付模式](references/delivery-modes.md)；Git 和文档留痕共用，可视化逐任务开启 |
| 日常功能与修复 | [项目协作规则](MANIFEST.md)；按任务规模选择直接修改或实现流程 |
| 设计或评审产品界面与交互 | 使用 `ui-interaction-design`，给出实际使用者、任务和环境；先判断适用要求，再决定布局、状态与恢复。 |
| 开发 AI 生成的动态组件界面 | 使用 `openui`；常规界面无需引入 OpenUI。交互与可用性仍按 `ui-interaction-design` 验收。 |
| 简化界面、验证真实操作 | [UI/UX 契约](references/ui-usability.md) |
| 理解需求和用户行为 | [产品发现与行为证据](references/product-discovery.md) · [可交互 UI 模板](templates/product-ui/START-HERE.md) |
| 整理 README、切换写作流程、治理过时文档 | [面向读者的写作约定](references/readme-guide.md) · [文档生命周期](references/docs-lifecycle.md) |
| 拆分复杂系统、验证高性能或敏感模块 | [系统设计](references/complex-systems.md) · [性能预算和验收](references/performance-modules.md) · [支付与认证专项](references/sensitive-modules.md) |
| 查场景、参数、托管与依赖 | [安装与配置参考](references/setup-guide.md) |

示例：「使用 `ui-interaction-design` 评审值班员在断网后确认设备状态的流程，列出必选与条件必选要求及验收方法。」旧项目若尚未安装该技能，更新模板后再运行 `vibe add manifest vibe-coding <项目目录>`（不加 `--force`），补齐新增依赖。

新项目会安装 OpenUI 技能。已有项目的 manifest 更新只刷新已安装的必需技能；若缺少 OpenUI，可运行 `vibe add skill openui <项目目录>` 单独安装。来源仓库需已检出 `skills/thesys-skills` 子模块。

UI/UX 文案约束：**Avoid unnecessary secondary labels and descriptions. Let the layout do the explaining.** 保留必要标签、错误和风险说明。

```text
/frontend-check usability
/frontend-check interaction
/update-docs README.md
```

`/frontend-check all` 包含六类前端检查。命令指南使用项目实际工具，不自动安装测试环境；未执行的检查如实标注。

## 文档与流程图

首页只保留使用入口；完整参数与流程说明按需查阅。以下图都是规则，不代表任务已经完成。

- [按用户群体进行 UI 设计与迭代](references/ui-usability.md)：从任务分群和基线出发，用逐群体验收找出退化并调整设计。
- [UI 操作验收流程图](references/ui-usability-workflow.svg) · [图源](references/ui-usability-workflow.json)
- [重构模式](references/refactor-mode.md) · [流程图](references/refactor-mode-workflow.svg) · [图源](references/refactor-mode-workflow.json)
- [功能实现与更新模式](references/implement-mode.md) · [流程图](references/implement-mode-workflow.svg) · [图源](references/implement-mode-workflow.json)
- [Demo 展示模式](references/demo-mode.md) · [流程图](references/demo-mode-workflow.svg) · [图源](references/demo-mode-workflow.json)
- [首轮设计模式](references/design-mode.md) · [流程图](references/design-mode-workflow.svg) · [图源](references/design-mode-workflow.json)
- [多模式交付流程图](references/delivery-modes-workflow.svg) · [图源](references/delivery-modes-workflow.json)
- [文档生命周期流程图](references/docs-lifecycle-workflow.svg) · [图源](references/docs-lifecycle-workflow.json)
- [复杂系统交付流程图](references/complex-systems-workflow.svg) · [图源](references/complex-systems-workflow.json)
- [文档写作与验收流程图](references/docs-readability-workflow.svg) · [图源](references/docs-readability-workflow.json)
- [本地多分支与可选 PR / Issue 流程图](references/git-collaboration-workflow.svg) · [图源](references/git-collaboration-workflow.json)
- [代码结构治理流程图](references/code-structure-workflow.svg) · [图源](references/code-structure-workflow.json)
- [CodeGraph 查询流程图](references/codegraph-workflow.svg) · [图源](references/codegraph-workflow.json)

### 可选 CodeGraph

[CodeGraph](https://github.com/colbymchenry/codegraph) 仅在项目已经有 `.codegraph/` 时优先使用 CLI；没有索引就直接普通搜索。安装和更新不会自动装工具、建立索引或改全局配置。用户决定启用时，按上游安装说明手动执行 `codegraph init`，详见 [查询规则](MANIFEST.md#code-navigation-cli-first-codegraph)。

<details>
<summary>流程图再生成与只读检查命令</summary>

从本模板目录或安装后的项目根目录运行，复用同一个[标准库渲染器](scripts/render_codegraph_workflow.py)：

```bash
python3 scripts/render_codegraph_workflow.py --source references/ui-usability-workflow.json --output references/ui-usability-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/ui-usability-workflow.json --output references/ui-usability-workflow.svg --check
python3 scripts/render_codegraph_workflow.py --source references/docs-lifecycle-workflow.json --output references/docs-lifecycle-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/docs-lifecycle-workflow.json --output references/docs-lifecycle-workflow.svg --check
python3 scripts/render_codegraph_workflow.py --source references/complex-systems-workflow.json --output references/complex-systems-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/complex-systems-workflow.json --output references/complex-systems-workflow.svg --check
python3 scripts/render_codegraph_workflow.py --source references/docs-readability-workflow.json --output references/docs-readability-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/docs-readability-workflow.json --output references/docs-readability-workflow.svg --check
python3 scripts/render_codegraph_workflow.py --source references/codegraph-workflow.json --output references/codegraph-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/codegraph-workflow.json --output references/codegraph-workflow.svg --check
python3 scripts/render_codegraph_workflow.py --source references/git-collaboration-workflow.json --output references/git-collaboration-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/git-collaboration-workflow.json --output references/git-collaboration-workflow.svg --check
python scripts/render_codegraph_workflow.py --source references/code-structure-workflow.json --output references/code-structure-workflow.svg
python scripts/render_codegraph_workflow.py --source references/code-structure-workflow.json --output references/code-structure-workflow.svg --check
```

只读文档结构检查：

```bash
python3 .cursor/commands/update-docs/update_docs.py --root . README.md
```

此检查入口位于安装后的项目。在模板源目录，把脚本路径换成 `commands/update-docs/update_docs.py`。检查工具只读，不证明文档已经好读或示例命令已经运行。

</details>
