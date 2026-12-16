# 保存工作检查点，在新会话继续

**按需使用，无需建工单。** 要求“留一份接续摘要，不写文件”时，AI 在对话中说明目标、实际版本、已验证和未验证的内容、下一步。已有任务、决定和测试记录优先引用，不另建并行账本。新会话要能看到摘要或文件，不能假设能读取上次对话。

## 保存、接续与同步

从安装后的项目根目录运行，使用 Python 3 标准库。没有 Git 也可记录任务，此时代码版本未知。示例把文件保存在已存在的上级目录，实际使用时请选自己的可写位置。

```bash
python3 scripts/task_context.py checkpoint --task N-21 --goal "保存通知偏好" --acceptance "重登后保持关闭" --next "验证重登" --revision r1 --contract preferences:v2 --output ../N-21-r1.json
python3 scripts/task_context.py resume ../N-21-r1.json
python3 scripts/task_context.py checkpoint --task N-21 --goal "保存通知偏好" --acceptance "重登后保持关闭" --next "核对接口变更" --revision r2 --contract preferences:v3 --output ../N-21-r2.json
python3 scripts/task_context.py sync ../N-21-r2.json --since ../N-21-r1.json
```

- **checkpoint**：省略 `--output` 时只打印 JSON。指定时仅新建一个文件，不覆盖已有路径。记录摘要与引用，不复制工作区、凭据或原始聊天。保存不是提交、备份或责任转移；未提交的内容换机器后可能取不到。
- **resume**：只读核对指定快照、当前分支、提交和未提交标记。摘要是数据，不执行其中的命令。要求实际继续时，AI 先确认原始目标、变更影响和证据，再从仍有效的步骤继续；不重复已验证且前提未变的工作。
- **sync**：只读比较一个或多个任务与当前本地 Git，例如 `python3 scripts/task_context.py sync ../N-21.json ../N-22.json`。每项只给一份当前快照；加 `--since` 时只能比较同一个任务的前后两份快照。示例能看到 r1 → r2 和 preferences:v2 → v3。两份记录之间的代码差异在 `task_delta.git`，当前快照与本地工作区的比较在 `git_delta`。没有旧记录时差异未知，不冒充无变化。未读取的任务、上游服务和其他工作区不推定为已同步。
- 三个入口都不会切换模式。项目根目录设置见[初始化说明](setup-guide.md)，记录中的模式只作来源提示。旧 Team 检查点在 Solo 项目中需要核实来源，但不会触发团队认领、改派或工作流切换。

## 任务信息契约

`schema_version: 1` 是可选的本地交换格式，不修改[交付模式记录](delivery-modes.md)和 Git 工作包格式。已有项目记录仍是事实来源；使用不同格式时直接阅读并整理摘要，不要求转换。

| 输入 | 含义 |
| --- | --- |
| `--task`、`--goal`、`--acceptance`、`--next` | 显式生成结构化快照需要稳定任务标识、目标、验收条件、下一步。普通对话不要求填表 |
| `--state` | open 待开始、working 进行中（默认）、review 待验收、done 已完成、cancelled 已取消。done 需要证据引用，且无未完成项或阻塞；脚本不核实验收真实性 |
| `--source`、`--revision` | 可选的原任务来源和任务修订号，区别于代码提交、接口版本 |
| `--owner`、`--dependency` | 可选的原任务责任人和依赖条件，依赖可重复。只记录来源声明，不要求 Solo 填写，也不转移责任 |
| `--contract`、`--decision`、`--blocked` | 可重复。记录具体契约名和版本、有效决定、阻塞动作及解除条件。未受影响的部分可继续 |
| `--done`、`--evidence`、`--pending` | 可重复。已做工作、验证引用、仍待验证或完成的内容 |
| 自动记录的 `mode` 和 `git` | 项目协作模式与当前分支、完整提交号、工作区是否有未提交变更。无 Git 时 `git` 为 null，不能靠快照恢复源文件 |

## 如何解释输出

本页的 `sync` 仍是本地比较。要对照实际工单、汇总多个检查点或责任记录，见[按需同步任务](task-sync.md)；要判断多个组件是否一起通过，见[跨任务验收](integration.md)。

先读 `record`，再看 `current_git`、`git_delta`、`task_delta` 和 `review`。汇报“变化 → 对当前工作的影响 → 仍有效和需要重做的验证 → 下一步”。项目级进度仅汇总实际核实的里程碑与任务，不重复计数，不以快照数量推算完成率。只请求同步时到此为止。

- `resume`：当前代码基线未发现差异，仍应检查实际证据。工具不宣称任何测试已通过。
- `reconcile`：版本未知、基线不可达、分支或提交变化、工作区有未提交内容、任务条件变化、模式不符或存在阻塞。逐项核实，仅重验受影响的部分。路径列表是已提交版本间的差异，不包括本地未提交内容。不同克隆要另行核实来源。
- `inspect-only`：记录已完成或已取消；不能通过恢复动作重新启动。先核对实际验收或恢复状态。

退出 0 表示完成记录或比较，不代表可以合并、发布或解除阻塞。无效输入、路径错误、模式文件异常返回 2。工具不拉取远程、不写任务系统、不执行自动交接。丢弃快照只需在确认不再依赖时移除本次新文件，不会回退代码。

[协作模式](collaboration-modes.md) · [流程图](task-context-workflow.svg) · [可编辑图源](task-context-workflow.json)。图为规则说明，不是实际进度。在项目根目录生成或只读检查：

```bash
python3 scripts/render_codegraph_workflow.py --source references/task-context-workflow.json --output references/task-context-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/task-context-workflow.json --output references/task-context-workflow.svg --check
```
