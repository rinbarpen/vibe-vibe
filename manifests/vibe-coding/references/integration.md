# 哪些版本一起通过了验收？

**分别通过，不等于组合通过。** 设置页能保存、账户服务能读出、邮件服务单测也通过，仍要用同一组版本验证“重登后营销邮件关闭，交易通知照常送达”。AI 先核实已有证据，只补缺失的验证。Solo 小改动沿用原流程，只有需要组合验收或多分支集成时才使用本工具。

## 先读一个未通过的例子

在安装后的项目根目录或模板目录运行。只读检查使用 Python 3.10+ 标准库，示例无需 Git、平台或账号。

```bash
python3 scripts/integration_check.py references/integration.example.json
python3 scripts/integration_check.py references/integration.example.json --parallel-plan references/parallel-check.example.json
```

[示例](integration.example.json)会返回 `waiting`。`components_passed` 保留 N-21、N-22；`problems` 指出邮件组 N-23 提供的是 `delivery-event:v1`，要求的是 `delivery-event:v2`。即使偏好接口也是 v2，它也不能替代邮件事件。组合测试和双方确认仍待补齐。第二条命令还核对[并行计划](parallel-check.md)中的上游验收、阻塞和职责。

- **项目只要求核对现状**：报告各项证据、缺口、负责人和下一步，到此结束。
- **要求实际联调**：取得目标版本，运行项目规定的真实测试，核对结果与适用确认。模拟测试不替代规定的真实投递。失败反馈给对应执行人修复，集成人用修复后的组合复验。
- **另有明确的合并请求**：在核对真实权限、检查和评审后，才按下文准备或合入本地代码。无需 Git 的产物集成可以跳过整个分支流程。

## 怎样记录这一次组合

复用已有任务、报告和决定，按需整理一次性的输入，不维护第二套看板。外部团队只需提供双方约定的版本和证据引用。可从上面的例子开始，或用 `-` 从标准输入读取 JSON。

1. `id` 是集成任务，`integrator` 是集成人，`candidate` 是待验收的不可变产物标识或完整提交号。`components` 按任务编号列出 `owner`、`version`，`contracts` 逐项声明 `version`、唯一提供方 `provider` 和消费方 `consumers`。没有共享契约用 `{}`。已有阻塞用可选的 `blocked`，例如 `{"N-23":["等测试邮箱恢复","等事件样本"]}`，逐项解除。
2. 各组件的 `test` 填**实际测试的** `version`、所涉 `contracts` 名称与版本、`result` 和 `evidence`。缺少测试就省略该项。结果用 `pass`、`fail`、`pending`；`evidence` 指向对应报告、失败记录或等待依据。版本或契约不符会显示 `stale`，保留其他有效结果。
3. `required_checks` 列出至少一项实际组合检查，`required_approvals` 只列项目约定的必要决定者，无人工要求时显式填 `[]`。初次检查可先留空 `checks`、`approvals`，取得 `combination`。它标识本次任务、候选版本、组件版本、契约、检查与确认要求及可选 Git/PR 目标，**不表示已通过**。
4. 在受测组合上跑完测试并核实适用确认后，分别按检查名和决定者填入记录。每条包含 `combination`、`result`、`evidence`，例如下方的失败记录。必须使用取得证据时对应的完整指纹；不要给旧记录换上新指纹。仍需确认的角色不要代填。目标版本变化后重新验证组合，不用重做未受影响的局部测试。

```json
{
  "combination": "受测时输出的完整组合指纹",
  "result": "fail",
  "evidence": "联调记录 E-24：营销邮件仍被发送",
  "affected": ["N-23"]
}
```

`affected` 只用于失败的组合测试，指向需要修复的组件；报告同时给出修复人与集成人。`failed` 表示存在当前版本的失败，`waiting` 表示缺件、阻塞、未确认或版本已变，`ready` 表示**所提供的记录**一致且通过。脚本不运行记录中的命令，不下载证据，也不认证人员身份。AI 仍要核对原始报告和决定，不能用手填的 `pass` 代替测试。

`--parallel-plan` 适合使用 2C-1 计划的项目。计划要包含集成任务和涉及的组件，解除依赖看 `facts.accepted`，不能用预计批次代替。可选 `pull` 对象含 `provider`、`api_base`、`repo`、字符串 `number`。声明后，用[工单同步工具](task-sync.md)将 `pull --online` 的最新结果保存为 JSON，核对时追加 `--pull 文件路径`。工具比对实例、项目、编号、分支与提交，不把快照当作实时检查或评审。GitLab 的共同祖先不作为目标分支当前提交。

## 从多个本地分支生成待测版本

已有精确候选提交时，可直接进入下一节。否则先确认源分支、实际提交、执行职责与工作区。下面的分支需要已经存在，集成分支和工作区必须是新的；新工作区的父目录要存在，且位于所有工作区之外。用实际名称替换示例：

```bash
python3 scripts/integration_git.py --target main --candidate integration/N-24 --worktree ../notification-check --source N-21=task/settings --source N-22=task/preferences
```

默认只打印计划，包括源分支的 `versions`、目标基线、合并顺序和预览指纹 `expect`。准备候选也会写入 Git，只有确认要执行后才在同一命令末尾加 `--apply --expect 本次预览指纹`。

- 工具从指定基线新建本地分支和独立 worktree，按顺序合并已确认的完整提交。只包含已提交内容；不切换当前分支，不更新目标分支，不推送。使用项目正常 Git 配置和钩子，需在可信仓库运行。
- `prepared` 后，在新工作区实际运行组合测试。将返回的 `candidate`、`git` 及 `versions` 中每个组件的版本用于本次核对。其他仓库或非代码组件按实际产物版本补充，无需硬塞进当前 Git。
- `incomplete` 表示中途停止。先看 `included` 和候选区的 `git status`。已有成功合并和冲突文件都会保留。仅在确认该区确有进行中的本次合并时用 `git merge --abort`，或处理冲突、完成提交，再按最终提交重新测试。不要重置其他分支，也不要直接重跑创建命令。

## 合入已验证的精确提交

本地合并的输入要包含 `git` 对象。`target` 为目标分支，`base` 为开始时的完整目标提交，`branch` 为候选分支，`sources` 映射任务编号到本地分支，如 `{"N-21":"task/settings","N-22":"task/preferences"}`。映射组件的 `version` 和 `candidate` 均须为完整提交号。**在目标分支的项目根目录运行**，输入文件放到工作区外；核对时保持相关工作区干净。

```bash
python3 scripts/integration_check.py ../N-24.json --strict
```

只有 `ready` 且本地合并条件齐备时才输出 `expect`。它绑定此次输入和核对结果，不是 `combination`。工具检查来源分支没有移动、候选包含所有已声明源提交、目标仍在原基线且可快进、相关工作区无未提交或未结束操作；拒绝借集成修改 `VIBE_COLLABORATION`。

明确要求合并且满足项目规则时，在同一命令后加 `--apply --expect 本次预览指纹`。工具再次核实并仅执行本地快进，成功后 `landing.status` 为 `merged`，给出 `before` 和 `after`。核对目标分支实际行为。它不推送、删除分支、关闭工单、批准远程合并或发布。远程保护规则和正式 PR/MR 合并仍按 [Git 协作流程](git-collaboration.md)办理。

**恢复**：预览无写入。废弃独立候选时先保全未共享工作，仅清理确认干净且不再需要的本次工作区。已合入的变更先核实基线、实际历史和其他人的后续提交；按项目约定逐项反向提交。若本轮均为专用合并提交，核实第一父提交是集成主线后，可以从最新一项开始分别 `git revert -m 1 合并提交号`，然后复验。不要把普通提交当作合并提交，也不要因工单取消就重写历史。

退出码：`0` 正常返回，单纯报告可以包含等待项；`1` 准备中断或 `--strict` 未通过；`2` 输入错误、预览失效或不符合执行条件；`3` 合并后状态待核实，先查 HEAD、目标分支和工作区，不盲目重试。

## 流程图与维护

[集成流程图](integration-workflow.svg) · [可编辑图源](integration-workflow.json)。图表示规则，不是实际进度。在模板或安装后的项目根目录运行：

```bash
python3 scripts/render_codegraph_workflow.py --source references/integration-workflow.json --output references/integration-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/integration-workflow.json --output references/integration-workflow.svg --check
```
