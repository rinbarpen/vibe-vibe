# Vibe Coding

**给项目一套清晰的 AI 协作方式。** 从想法到交付，团队和 AI 在同一个仓库里约定目标、推进任务，并留下可追查的验收证据。

[开始使用](#开始使用) · [协作模式设置](#协作模式设置) · [跨会话接续](#跨会话接续) · [项目路线图](#项目路线图) · [按任务选流程](#按任务选流程) · [文档与流程图](#文档与流程图)

> **路线图**定方向，**任务**管实施，**验收证据**决定何时完成。小改动直接做，不必走全套流程。

## 开始使用

安装 `vibe` 并将来源配置为本仓库后，在新项目的父目录运行：

```bash
vibe init vibe-coding ./my-app --scenario=fullstack-web --provider=git --dry-run
vibe init vibe-coding ./my-app --scenario=fullstack-web --provider=git
```

进入 `my-app`，让 AI 助手读取项目指令，再交给它第一个开发任务。你会得到 `VIBE.md`、指向它的 `AGENTS.md` / `CLAUDE.md`、规则、命令和必需技能；**装好的是协作配置，不是业务应用**。首次使用 Matt Pocock 工程技能前，运行 `/setup-matt-pocock-skills`。

- 已有项目：`vibe add manifest vibe-coding <项目目录>`。
- 已用 init/add 安装：用 `vibe update manifest vibe-coding <项目目录> --dry-run` 预览更新；用 setup 安装的项目沿用原 setup 命令。
- 场景、跨平台安装和托管选择：[安装与配置](references/setup-guide.md)。

## 协作模式设置

**单人使用直接运行上面的命令**，默认 `solo`。首次用 `vibe init`、`vibe add manifest` 或 `vibe setup` 安装时选定模式，写入项目根目录的 `VIBE_COLLABORATION`。技术场景、Git 托管和[交付模式](references/delivery-modes.md)与它相互独立。

| 首次安装选项 | 适合谁 | 如何工作 |
| --- | --- | --- |
| `--collaboration=solo`（可省略） | 一人使用一个或多个 AI | 原流程，无团队登记、认领或交接确认 |
| `--collaboration=team` | 多人维护同一项目 | 按执行、模块和集成责任分工 |
| `--collaboration=cross-team` | 独立团队共用接口 | 只协调共享契约、版本和联调验收 |

**托管平台独立选择**：新项目默认 GitHub，`--provider=git` 只用本地 Git。内网可选 `gitea`、`gitee` 或 `gitlab`。[配置与切换](references/setup-guide.md#托管平台与内网实例)

例如，团队用内网 Gitea：`vibe setup vibe-coding ./team-app --harness generic --provider=gitea --collaboration=team`。

在项目根目录运行 `python3 scripts/collaboration_route.py` 查看生效模式。请将模式文件与项目规则一起纳入版本控制。重复安装省略参数即沿用原值；显式冲突时停止，`--force` 也不改模式。旧项目缺少模式文件时按 Solo，不从聊天、任务或检查点升级。详见[协作规则](references/collaboration-modes.md) · [流程图](references/collaboration-modes-workflow.svg) · [图源](references/collaboration-modes-workflow.json)。

按需要选入口，普通单人任务不用走团队流程：

- **谁在做？** [认领与交接](references/task-handoff.md)：查询只读，指定接收人接受且回读确认后才换人。[流程图](references/task-handoff-workflow.svg) · [图源](references/task-handoff-workflow.json)
- **哪些任务能并行？** [本地检查](references/parallel-check.md)：`python3 scripts/parallel_check.py references/parallel-check.example.json` 按依赖、写入路径、资源和契约排批。[流程图](references/parallel-check-workflow.svg) · [图源](references/parallel-check-workflow.json)
- **工单有变化吗？** [同步工单与 PR/MR](references/task-sync.md)：`python3 scripts/task_sync.py read 42 --remote origin` 先核对目标；内网加 `--api-base`，联网加 `--online`，写回另需预览确认。[流程图](references/task-sync-workflow.svg) · [图源](references/task-sync-workflow.json)
- **可以合并了吗？** [联调与本地合并](references/integration.md)：`python3 scripts/integration_check.py references/integration.example.json` 显示页面和账户验证通过，但邮件事件版本不符，暂缓合并。[流程图](references/integration-workflow.svg) · [图源](references/integration-workflow.json)

## 跨会话接续

说“总结当前进度，不写文件”即可。需要换会话时把摘要粘贴过去，或从项目根目录显式保存一份检查点。下面将新文件保存在项目旁边：

```bash
python3 scripts/task_context.py checkpoint --task N-21 --goal "保存通知偏好" --acceptance "重登后保持关闭" --next "验证重登" --output ../N-21.json
python3 scripts/task_context.py resume ../N-21.json
python3 scripts/task_context.py sync ../N-21.json
```

`resume` 核对恢复点，`sync` 只读比较本地进度。它们不切换分支、不执行保存的文字，也不改项目模式。[任务字段与多任务示例](references/task-context.md) · [流程图](references/task-context-workflow.svg) · [图源](references/task-context-workflow.json)

## 项目路线图

跨多个任务推进一个目标时，先把目标写成可验收的里程碑。已有路线图直接沿用；没有的话，在安装后的项目根目录运行：

```bash
python3 scripts/init_roadmap.py
```

该命令创建空白的 `ROADMAP.md`。安装、更新和重复运行都保留已有路线图。请 AI 按“现在 / 接下来 / 以后”整理已确认目标，每个里程碑写一个可观察的验收条件，未定日期标为“待定”。

例如，把「做通知设置」写成「用户关闭邮件通知后，重登仍保持关闭」。实现步骤留在任务里；验收通过后，再把证据挂回里程碑。详见[路线图维护指南](references/roadmap.md)与[工作流图](references/roadmap-workflow.svg)。

**把实际里程碑画出来：**填好路线图后，在项目根目录执行下面的命令，再用浏览器打开 `roadmap.html`。它按「现在 / 接下来 / 以后」分栏，显示每项的状态、验收条件和证据。可以先看[演示看板](references/roadmap-demo.html)。

```bash
python3 scripts/render_roadmap.py ROADMAP.md --output roadmap.html
```

## 按任务选流程

| 你现在要做什么 | 从这里开始 |
| --- | --- |
| 改一个功能或修复一个问题 | [项目协作规则](VIBE.md)按任务规模决定直接改，还是先拆解再实现 |
| 做原型、演示、功能交付或重构 | [四种交付模式](references/delivery-modes.md)说明各自的产物与验收条件 |
| 在本地拆分分支或 worktree | [Git 协作](references/git-collaboration.md)先预览本地计划，再按需使用 PR / Issue |
| 校对模块边界、依赖或性能 | [代码结构](references/code-structure.md) · [复杂系统](references/complex-systems.md) · [性能](references/performance-modules.md) · [支付与认证](references/sensitive-modules.md) |
| 设计界面并验证真实操作 | [产品发现](references/product-discovery.md) · [可交互 UI 模板](templates/product-ui/START-HERE.md) · [可用性验收](references/ui-usability.md) |
| 改写 README 或归档过时文档 | [面向读者的写作约定](references/readme-guide.md) · [文档生命周期](references/docs-lifecycle.md) |

<details>
<summary>界面与文档命令</summary>

用 `ui-interaction-design` 评审真实使用者、环境和操作；只有需要 AI 生成动态组件时才引入 `openui`。界面由布局承担解释，保留必要标签、状态和风险说明。

```text
/frontend-check usability
/frontend-check interaction
/update-docs README.md
```

`/frontend-check all` 包含六类前端检查。命令使用项目已有工具，不自动安装测试环境；未执行的检查应如实标注。

新项目会安装 OpenUI 技能。已有项目更新只刷新已安装的必需技能；缺少 OpenUI 时，先确认来源仓库已检出 `skills/thesys-skills`，再执行 `vibe add skill openui <项目目录>`。如需补齐其他必需技能，可再次运行 `vibe add manifest vibe-coding <项目目录>`，不加 `--force`。

</details>

## 文档与流程图

图描述协作规则；实际进展看项目记录。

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

[CodeGraph](https://github.com/colbymchenry/codegraph) 仅在项目已经有 `.codegraph/` 时优先使用 CLI；没有索引就直接普通搜索。安装和更新不会自动装工具、建立索引或改全局配置。用户决定启用时，按上游安装说明手动执行 `codegraph init`，详见 [查询规则](VIBE.md#code-navigation-cli-first-codegraph)。

<details>
<summary>流程图再生成与只读检查命令</summary>

从本模板目录或安装后的项目根目录运行，复用同一个[标准库渲染器](scripts/render_codegraph_workflow.py)：

```bash
python3 scripts/render_codegraph_workflow.py --source references/collaboration-modes-workflow.json --output references/collaboration-modes-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/collaboration-modes-workflow.json --output references/collaboration-modes-workflow.svg --check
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

此命令适用于 `vibe init` / `vibe add manifest` 的安装布局。在模板源目录，把脚本路径换成 `commands/update-docs/update_docs.py`。检查工具只读，不证明文档已经好读或示例命令已经运行。

</details>
