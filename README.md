# vibe-vibe

**简体中文** | [English](README_EN.md)

为 AI 编码、科研、写作和办公任务安装所需技能与项目规则。

只需要某项能力，安装一个 **Skill**；需要项目级工作约定，选择一个 **Manifest**。安装到目标项目后，由你的 AI 助手按这些规则工作。

## 让 AI 一句话配好项目

已有能读写项目文件、执行命令的 AI harness（例如 Codex、Claude Code）？在目标项目中告诉它：

> 请读取 https://github.com/rinbarpen/vibe-vibe/blob/main/BOOTSTRAP.md，为当前目录配置项目：我要做【项目目标】；自动选择或生成 manifest、安装所需 skills，使用通用 Markdown 项目规则并完成验证。

AI 会按 [配置契约](BOOTSTRAP.md) 识别环境、选择或编写项目规则、预览并安装，再核对结果与回退入口。配置入口使用 Python 3.10+ 标准库，面向 Windows、macOS、Linux，不要求 Bash 或全局安装 CLI；Git/Python 缺失时由 AI 先处理前置条件。业务代码、实验和文稿仍按你的实际任务继续完成。

## Vibe Coding：初始化时选择协作模式

`vibe-coding` 默认 **Solo（单人）**。首次用 `vibe setup`、`vibe init` 或 `vibe add manifest` 安装时，可加 `--collaboration=team`（团队分工）或 `--collaboration=cross-team`（跨团队契约）。选择保存在项目根目录的 `VIBE_COLLABORATION`。重复安装、更新、换 AI 或读取团队任务都不会把 Solo 自动切成 Team。

**托管平台单独选。** 新项目默认 GitHub；团队用内网 Gitea 可运行 `vibe setup vibe-coding ./team-app --collaboration=team --provider=gitea`。也可选 `gitee`、`gitlab` 或纯本地 `git`。平台选择不改变单人模式。

**哪些任务能一起做？** [本地并行检查](manifests/vibe-coding/references/parallel-check.md)按依赖、写入范围、共享资源和契约版本排批。支持单人多 AI，不联网、不派工。

**明天还想接着做？** 说“给我一份接续摘要，不写文件”，或按需保存检查点。新会话可以核对实际代码、查看变化并从上次的下一步继续。单人开发不用建工单。

**要把任务交给同事？** Team 和 Cross-team 可[查询、认领和交接任务](manifests/vibe-coding/references/task-handoff.md)。查询只读；接收人明确接受、登记并回读成功后才换人。优先沿用现有工单。

**任务有变化，能合并了吗？** [工单同步](manifests/vibe-coding/references/task-sync.md)默认离线；按需联网查看 Issue、PR/MR，写回前先预览。[跨任务验收](manifests/vibe-coding/references/integration.md)核对同一组版本的联调和确认记录，明确要求后才合入本地分支。关闭工单不代表验收通过。

[初始化示例](manifests/vibe-coding/README.md#协作模式设置) · [保存、恢复与进度同步](manifests/vibe-coding/README.md#跨会话接续) · [四种交付模式](manifests/vibe-coding/references/delivery-modes.md)

## 推荐的多模型协作方式

所有模板默认让主代理按依赖拆分任务。宿主允许且资源足够时，至少两个独立任务会同批交给多个子代理，主代理再集成验收。比如评审需求时，一路核对用户证据，另一路查找验收缺口。简单任务直接处理；没有委派工具时串行执行。实际派工由宿主执行。

**先看待办，再派工。** 各模板的 `AGENTS.md` 和 `CLAUDE.md` 都指向 `VIBE.md` 里的 [To-Do List 规则](docs/todo-contract.md)。在项目根运行 `vibe todo` 查看 `VIBE.todo.json` 中的任务、验收标准和就绪项。主代理负责更新清单，命令只读。设置 [VIBE.settings.json](VIBE.settings.json) 的 `subagent_max_depth`：`0` 禁止委派，`1`（默认）允许主代理同时派出多个子代理，`2` 允许再向下派一层。仓库设置用于首次创建项目设置；后续直接修改项目内的同名文件，更新模板保留本地值和待办。

**中断后继续工作。** 首次接单或更换会话先运行 `vibe todo resume`。每次更新任务后运行 `vibe todo checkpoint`，在 `.vibe/graph/tasks.svg` 查看任务图。交付前用 `vibe todo verify` 核对文件指纹，用 `vibe todo --check` 确认逐项完成。[查看操作示例与恢复步骤](docs/task-memory.md)。

如需跨模型协作，推荐由 **Gemini-Neon 或 Opus-5.5 负责统筹，GPT 负责执行**：统筹模型明确目标、约束和验收标准，拆分工作并检查结果；GPT 在实际项目环境中读取规则、修改文件、运行检查，交回变更、命令、结果和未验证项。最终事实、关键取舍及提交决策仍由用户确认。模型名称按你的客户端实际提供的名称选择；这里是角色建议，不表示本仓库提供这些模型或运行调度服务。

1. 在具备项目文件与所需工具访问权限的环境中，让统筹模型读取项目规则，给 GPT 一项具体任务，包括目标、范围、验收条件及不可覆盖的内容。
2. 在支持调用 GPT 的客户端中委派执行；如果客户端不支持跨模型委派，可用同模型子代理。确需 GPT 时，可手动交接给 GPT 会话，再把实际结果和验证证据交回统筹模型。
3. 统筹模型按验收条件检查结果；发现问题时附上具体反馈交给 GPT 修复并复验。需要更改目标或缺少关键权限时，由用户决定后继续。

例如验证 Word 公式和宏时，GPT 必须实际连接安装桌面 Word 的 Windows 或 macOS 环境；统筹模型与 GPT 位于不同机器时，需明确传递文件和结果。Linux 上的文件结构检查不能当作 Word 中的公式编辑或 VBA 运行验证。涉及未公开申请材料时，先确认各客户端及模型服务的数据处理方式。 所有 Manifest 的共同配置与交互规则见[多模型协作约定](docs/multi-llm-contract.md)和[流程图](docs/multi-llm-workflow.svg)。

## 手动使用 CLI

需要 Git、Python 3.10+ 和 [uv](https://docs.astral.sh/uv/)。在终端运行：

```bash
git clone --recurse-submodules https://github.com/rinbarpen/vibe-vibe
cd vibe-vibe
uv tool install -e tools/vibe_tool
vibe list manifests
```

最后一条命令应列出可用模板，例如 `vibe-coding`、`ui-testing`。如果已经克隆仓库，可跳过前两行；没有全局 CLI 时，见 [直接使用本地 Python 入口](docs/cli-reference.md#无需安装-cli-即可更新)。

## 选择你要做的事

| 你要做什么 | 入口 |
| --- | --- |
| 给已有项目增加单项能力 | `vibe add skill <名称> <项目目录>` |
| 为新项目配置开发规则 | `vibe setup <模板> <项目目录> --harness generic` |
| 为已有项目增加一套规则 | `vibe add manifest <模板> <项目目录>` |
| 同步已安装的规则或技能 | [更新、备份与回退](docs/cli-reference.md#同步项目中已安装的-skill--manifest) |
| 管理多个项目、按名称更新配置 | [项目登记与更新](docs/cli-reference.md#管理多个项目) |

例如，为新项目配置全栈开发规则，先预览再执行：

```bash
vibe setup vibe-coding ../my-project --harness generic --scenario=fullstack-web --provider=git --dry-run
vibe setup vibe-coding ../my-project --harness generic --scenario=fullstack-web --provider=git
```

执行后，`../my-project` 中会出现 `PROJECT_RULES.md`、普通 `AGENTS.md` 导入入口、技能与 `rules/<模板>/` 规则包。规则不依赖 Cursor；其他 harness 可直接读取 `PROJECT_RULES.md`。需要 Codex / Claude 的专用入口时使用 `--harness codex|claude|both`，见 [规则分发说明](docs/cli-reference.md#harness-无关的规则)。这是项目上下文，不是已经实现或部署好的业务应用；接下来在该目录中让 AI 助手完成具体任务。

`--provider=git` 只配置本地 Git 工作流。其他托管平台、场景与命令选项见 [CLI 参考](docs/cli-reference.md)。

## 按任务查资料

- **找技能或模板**：[能力目录](docs/catalog.md)；完整技能名以 `vibe list skills` 为准。
- **做软件界面**：[Vibe Coding 模板](manifests/vibe-coding/README.md)，包含 UI/UX 与真实操作验收规则。
- **画图或做可视化**：[按场景选择工具](mine/omnidraw/references/visualization-scenarios.md)。
- **浏览全部技能**：[中文技能索引](skills/ANNOTATIONS.md)。
- **维护或创建模板**：[工作流交付规范](docs/manifest-workflow.md)。
- **了解各模板的 GPT 模型协作约定**：[完整规则](docs/collaboration-contract.md)与[协作流程图](docs/collaboration-workflow.svg)。

科研、学习、写作、办公和游戏制作等模板都在[能力目录](docs/catalog.md)中；不必一次安装全部技能。

## 常见问题

**提示缺少 Skill 来源？** 先确认子模块已初始化：

```bash
git submodule update --init --recursive
```

**源仓库更新了，已有项目为什么没变？** 安装资源是副本。`vibe setup` 创建的项目请先用 `vibe project list` 查项目名，再运行 `vibe project update <项目名> --manifest <模板名> --dry-run` 预览，确认后去掉 `--dry-run` 更新。Codex 用户在项目根 `AGENTS.md` 检查“请使用 subagents”，然后新开会话。历史 init/add 项目沿用 `vibe update manifest`；单独更新技能用 `vibe update skill`。更新范围、旧项目参数与恢复命令见 [更新说明](docs/cli-reference.md#同步项目中已安装的-skill--manifest)。

**想接入 MCP 或 Hook？** 它们按需安装，不随普通技能自动启用。查看 [MCP 与配套工具](docs/catalog.md#mcp-服务)。

## 维护这个仓库

[开发与验证命令](docs/cli-reference.md#开发与验证) · [仓库结构](docs/catalog.md#项目结构) · [Manifest 工作流规范](docs/manifest-workflow.md)

仓库原名 `vibe-coding`。CLI 仍叫 `vibe`，软件工程模板仍叫 `vibe-coding`，已有命令无需改名。

## 许可证

仓库自身采用 [MIT License](LICENSE)。外部技能和工作流遵循各自项目的许可证。
