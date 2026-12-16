# 哪些任务现在可以并行？

告诉 AI：“核对通知设置的依赖，列出可以一起做的任务、要错开的任务和还缺的证据。先不派工。”AI 应从已有计划和任务来源整理**一次性的输入**，返回候选批次和具体原因，不要求团队再维护一套看板。Solo 仍可直接做小改动；只有主动拆分工作时才用这个检查。

## 先跑一次离线示例

在模板目录或安装后的项目根目录运行。只需要 Python 3.10+ 标准库，不需要 Git 仓库、GitHub、平台账号或网络。

```bash
python3 scripts/parallel_check.py references/parallel-check.example.json
```

[示例输入](parallel-check.example.json)描述通知设置的一次分工。先看输出的 `next_batch`，再看 `conflicts` 和 `blocked`：

| 任务 | 本轮判断 | 理由 |
| --- | --- | --- |
| N-21 设置页、N-22 偏好接口、N-26 只读评审 | 第一批候选 | 偏好契约 v2 已有证据，写入范围和资源不冲突 |
| N-25 错误提示 | 第二批候选 | 与 N-21 写入父子路径，又与 N-22 共用 test-db |
| N-23 邮件消费 | 等待 | 需要 delivery-event v2，现有证据只覆盖 v1。偏好接口的 v2 不是邮件事件的 v2 |
| N-24 联调 | 等待 | 依赖 N-23，也需要 N-21 和 N-22 的实际验收 |

`waves` 是预估顺序。**第二批出现不代表第一批已完成。** 每批开始前重新核对依赖验收、实际版本、职责和资源。只请求预览时到此结束。检查不建分支、不派工、不持有锁、不更新工单。

需要核实工单变化时，先按约定[读取任务来源](task-sync.md)；一批完成后再[核实实际联调和合并条件](integration.md)。只有验收通过才能更新依赖事实，工单关闭或排到下一批都不能代替验收。

## 使用项目现有计划

以下入口接受[复杂系统工作包](complex-systems.md)和 [Git 写入计划](git-task-plan.example.json)，无需改旧格式。它们没有声明的契约不作已核实处理。读取 Git 计划仅检查分工；实际分支和基线仍由 [Git 协作工具](git-collaboration.md)核对。

```bash
python3 scripts/parallel_check.py references/complex-systems.example.json
python3 scripts/parallel_check.py references/git-task-plan.example.json
```

需要额外约束时，用示例格式提交本轮任务；路径参数用 `-` 可直接从标准输入读 JSON，不用落盘。顶层为 `schema_version: 1`、正整数 `parallelism`（并行上限）、非空 `tasks` 和可选 `facts`。任务 ID 大小写敏感，重复 ID、重复 JSON 键、未知字段和不合法路径会报错。

| 任务字段 | 说明 |
| --- | --- |
| `id`、`writes`（必填） | 稳定任务编号和仓库相对字面路径列表；不写文件用空列表。父子路径、大小写重叠要错开。符号链接路径和 Git 内部路径需复核 |
| `after` | 上游任务编号列表。缺失、取消、未验收或循环依赖不能当作完成 |
| `locks`、`branch` | 独占资源名列表和写入分支名。同一资源、同一分支或分支名前缀冲突要错开。资源名应统一，区分大小写 |
| `requires` | 依赖的契约名到所需版本的映射，例如 `{"preferences":"v2"}`；逐项核对，不比较版本字符串大小 |
| `changes` | **改变定义**的字段、接口或业务规则及其目标版本。仅按既定契约实现的双方填 `requires`，不填 `changes`。不同文件修改同一含义也要使用同一个名称 |
| `owner` | 可选的责任人说明，不代替认领。多人模式下先核实[权威记录](task-handoff.md)，个人无需填写 |

两个任务都改变同一定义，或一方改变另一方依赖的定义，且没有明确的先后关系时，两者都暂停相关变更。先由 AI 核对既有约定，已有兼容策略就拆分或明确先后；涉及新的业务取舍才找决定者。先变更、再消费时，目标版本不同报告 `incompatible-change`；即使版本号相同，也须重新取得变更后的证据再放行。工具按声明比对，不从源码自动推断未声明的业务语义。

## 从验收和占用记录复核

可直接用 `facts`，也可用 `--facts 文件路径` 单独传同样的对象，两者只选一个。后者也适用于旧计划。不要将已过期的交接或本地分支名当成验收。

- `accepted`：已验收的任务编号到证据引用的映射。`active`、`cancelled`：进行中和已取消的编号列表。三者互斥，未列出的任务按待安排计算。进行中的任务占用名额及所声明的写入范围和资源。
- `occupied`：其他工作占用的独占资源名到占用说明的映射。没有声明占用不等于核实了空闲；执行前核对实际预约或锁。
- `contracts`：按名称提供 `version` 和 `evidence`，两者必须非空。验收引用和契约证据由使用者核实，脚本不下载、不执行证据中的内容。
- `blocked`：任务编号到阻塞原因列表的映射。例如交接 H-7 尚未接收时，列出该范围的等待条件，并用 `active` 保留原占用。解除一项后保留其他项。上游受阻只暂停相关下游。过期事实应从唯一任务来源重新读取。

可加 `--check-worktrees`，只读核对本机 Git worktree 已占用的分支。发现占用时先确认是否为同一任务并复用，不能抢占或重置。其他机器上的占用需另行核对。托管平台和内网 remote 的选择见[安装与配置](setup-guide.md)，与排程独立。

`await_acceptance` 列出仍待验收的直接依赖；顺着编号追查原因，`cycle` 给出实际闭环。`status` 为 planned（已排批）、partial（部分可排）或 waiting（有阻塞且没有候选批次）。正常报告退出 0；加 `--strict` 时尚有阻塞退出 1，已分批消解的路径或资源冲突不算阻塞；输入或检查错误退出 2。退出 0 不等于批准实施或发布。

## 流程图

[并行检查流程](parallel-check-workflow.svg) · [可编辑图源](parallel-check-workflow.json)。图表示规则，不是实际进度。预览无写入，无需回滚。已经执行的变更按各工作包约定恢复并复验。从项目根目录生成或只读检查：

```bash
python3 scripts/render_codegraph_workflow.py --source references/parallel-check-workflow.json --output references/parallel-check-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/parallel-check-workflow.json --output references/parallel-check-workflow.svg --check
```
