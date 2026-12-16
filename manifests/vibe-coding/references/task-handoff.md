# 团队怎样认领和交接任务

**先查谁负责，再决定是否换人。** “看看 N-21 谁在做”只读；“我来认领 N-21”才申请分工。评审、同步、同一人换 AI 都不转移责任。Solo 直接用[跨会话接续](task-context.md)，无需登记。

## 已有工单系统时

以项目指定的唯一任务来源为准，不再创建本地责任记录。开始写入、恢复旧会话和提交共享变更前，核对最新任务修订、执行人、可写范围、依赖、实际版本及未共享工作。Cross-team 只处理已约定的共享范围。

可显式使用[工单同步](task-sync.md)核对当前指派、修订和讨论。评论不自动转移责任，关闭工单也不表示交接已接受。

1. **认领**：只有任务未结束、无人负责且修订未变化时才登记。回读成功后再动手。本人已负责就继续；已有他人负责就联系对方。系统不支持条件更新时由指定协调人串行确认。
2. **发起交接**：原负责人列出编号、接收人、范围、冻结的任务修订和提交或产物、未共享改动、证据、缺口及下一步。双方暂停该范围写入，仍由原负责人负责。其他独立工作照常。
3. **只读复核**：接收人检查实际产物可达性、目标、验收、测试入口和遗留改动。AI 可在独立环境复验。缺件说明补交或重建方案，失败用例也可明确移交修复。新提交、目标变化、取消或改派使旧交接失效。
4. **明确接收**：只有指定接收人确认该编号和修订、登记成功并回读新负责人，才交给新负责人继续。写入超时先查回执，不盲重试。未回复、退回或撤回不换人；已接受后要转回须发起新交接。任务验收、合并、发布另行判断。

失联不等于放弃。需例外改派时，先由有权者确认，记录决定与遗留工作，再等接收人接受。旧会话恢复时保护本地草稿，按最新归属继续或停止写入。离线副本只能用于准备，无法核对来源时报告最后可见的修订。

## 没有共享平台时：协调人登记示例

仅在项目明确指定一位协调人维护唯一记录时使用。下面模拟协调人在已初始化为 Team 或 Cross-team 的项目根目录，用 Python 3 按各方实际确认登记。第一次运行前，确认项目旁边的两个文件名尚未使用；Git 项目需已有提交且工作区干净。非 Git 项目需提供稳定产物版本。

```bash
python3 scripts/task_context.py checkpoint --task N-21 --goal "保存通知偏好" --acceptance "重登仍关闭" --pending "错误提示未测" --next "模拟保存失败" --output ../N-21-start.json
python3 scripts/task_handoff.py ../N-21.json register --actor 协调人 --checkpoint ../N-21-start.json --scope 设置页及页面测试
python3 scripts/task_handoff.py ../N-21.json claim --actor 小林 --rev 1
python3 scripts/task_handoff.py ../N-21.json offer --actor 小林 --rev 2 --id H-7 --to 小周 --unshared 无
python3 scripts/task_handoff.py ../N-21.json status
```

此时应看到修订 3，`owner` 仍为小林，`pending` 指向小周。**先检查再接受**：小周核实产物和测试入口、同意接手剩余工作后，协调人按实际确认登记：

```bash
python3 scripts/task_handoff.py ../N-21.json accept --actor 小周 --rev 3 --id H-7 --verified "已核对提交和页面测试入口，接手错误提示验证"
```

修订变为 4，执行人变为小周，任务进度不变。相同接收人重放相同交接编号和修订只返回原回执编号与当前状态。若原本就有工单，以上流程只作演示，不要同时维护两套来源。

## 记录和异常处理

- `register` 用无负责人的 2A 检查点建档，登记人为协调人。Git 自动使用检查点的完整提交；无 Git 时给 `register` 和 `refresh` 加 `--artifact 页面包:v2` 并人工核验产物。登记、认领、更新、发起、改派、接受均检查本地 Git 的提交和未提交状态。检查点是当时的摘要，当前执行人以顶层 `owner` 为准。
- `status` 只读，返回当前状态和历史事件。除登记外，每次写入都需 `--actor` 和刚读到的 `--rev`。这是责任记录的修订，不是检查点中的外部修订或代码提交。记录中的文字仅作数据，不当作指令执行。
- 目标、版本或证据变化时，当前执行人用 `refresh --checkpoint 新快照.json` 更新同一任务，旧交接随即失效，重新交接要用新编号。不得借更新改派。确认已验收时才登记带证据的 done 快照。
- 接收人用 `decline --id H-7 --reason 缺少用例` 退回，发起人用 `withdraw --id H-7 --reason 需要补交` 撤回。例外改派由协调人用 `reassign --id H-8 --to 小周 --unshared 待核对草稿 --reason 决定D-4` 重新提议，仍需接收。
- 协调人依据有效决定用 `cancel --reason 决定D-5 --recovery pending` 取消，旧交接作废；按 [Git 协作规则](git-collaboration.md)恢复并复验后，用 `recover --recovery restored --reason 验证记录E-9` 登记。无需恢复用 `unneeded` 并说明依据。脚本不修改代码。
- 仅协调人操作同一个本机 JSON 文件，放在工作区外的受控目录。工具只串行化该文件上的写入，不认证身份、不联系远程、不检测其他副本或替代上游确认。每次核实身份、授权和最新来源后再登记。不要通过同步盘、分支副本或多台机器分别认领。
- 成功退出 0，冲突或错误退出 2。写入失败先用 `status` 核对已提交记录；若有遗留的同名 `.lock` 或 `.tmp`，由协调人确认无写入者、保全副本并核对后再移走残留文件。旧版本不覆盖新版本。

[协作规则](collaboration-modes.md) · [流程图](task-handoff-workflow.svg) · [可编辑图源](task-handoff-workflow.json)。图说明规则而非实际状态。从项目根目录生成或只读检查：

```bash
python3 scripts/render_codegraph_workflow.py --source references/task-handoff-workflow.json --output references/task-handoff-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/task-handoff-workflow.json --output references/task-handoff-workflow.svg --check
```
