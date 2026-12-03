# 四种交付模式

先判断这轮要交付**决定、演示、功能，还是内部结构改进**。模式决定本轮产物与验收，不替代项目技术场景（scenario），也不是每轮必经的四个阶段。清楚的小改动仍走轻量流程；涉及模式交接时，把下面的最小信息写进现有任务记录即可。

| 模式 | 该做什么 | 可交接的条件 | 可选可视化 |
| --- | --- | --- | --- |
| **原型与首轮系统设计** `design` | 按[首轮设计契约](design-mode.md)先提交方向草案，原型由用户选择，详细设计须统一确认。涉及多子系统时先定职责、数据所有权和接口。原型不默认为生产实现。 | 留下候选方案、原型验证、未决事项。首轮方向有实际决定后，记录决定来源及适用版本；新开实现任务承接。 | 用户路径、线框、方案对照、首轮系统边界图。 |
| **Demo 展示** `demo` | 按 [Demo 契约](demo-mode.md) 默认内部评审、真实操作与如实展示问题；新增数据或入口先确认，演示后修复已确认范围缺陷。 | 按路径实际演练，注明限制、失败备用路径和反馈；新需求进任务，不把认可演示当作上线批准。 | 交互演示、截图、录屏、版本对照。即使关闭可视化辅助，也能用现有产品或终端演示。 |
| **功能实现与更新** `implement` | 按 [功能实现契约](implement-mode.md) 推荐探索或构建；用户确认后执行，模式切换亦须确认。 | 通过适用验收与回归；记录用户可见变化、证据、迁移和回退。发布是独立动作。 | 新旧路径对照、端到端链路或变更影响图。 |
| **重构** `refactor` | 按 [重构契约](refactor-mode.md) 先确认方案、建立行为基线，再分阶段验证并提交。 | 对照用例与适用性能指标通过，记录迁移／回退。若要改变原有行为或公共契约，单列功能任务，不夹带在重构中。 | 模块依赖前后对照、重构阶段与回退路径。 |

[复杂系统设计](complex-systems.md)、[产品需求与行为取证](product-discovery.md)、[UI 操作验收](ui-usability.md) 是按需入口。原型、实现和重构可分别迭代；Demo 可以在任一轮后单独安排，不是部署前的强制阶段。若同一请求跨模式，按输出拆分任务和写入范围；已有分支只有在确属同一任务、范围一致时复用。

## Git 与留痕：四种模式都适用

1. 保持当前工作区的已有修改。先用 [本地优先的 Git 契约](git-collaboration.md) 核对基线、分支和 worktree；并行任务复用其批次规划。设计原型、Demo 脚本、功能和重构均有任务分支或已明确的既有分支。只做未落盘讨论时可先读现有资料；进入交付时补入任务文档并随分支管理。
2. 用 [变更记录模板](git-change-record.example.md) 或项目原有 ADR、规格、验收、变更日志或 PR 记录，保存模式、目标、起始 SHA、交付提交、关键决定来源、影响范围、验证结果和下一步。实际等待时写明**等待对象、暂停范围、恢复点**；人回应后核对版本与适用范围。只记对结果有影响的摘要和引用，不复制整段对话、凭据或敏感数据。
3. 同一批相关代码与文档定向暂存，按真实验收分段提交。讨论中的方案、已接受决定和被替代版本分开标记；相关文档更新或归档走 [文档生命周期](docs-lifecycle.md)。合并、远程 Issue / PR、公开分享和发布沿项目原有要求，Git 本地留痕不等于授权任何远程动作。
4. 验证失败回到原任务返工；暂停或取消不等于已回退。需恢复时按既有 Git 契约撤回本轮范围并复验，共享提交走项目既有 revert 规则。保留决策历史和未受影响改动。

## 可选的检查与交流视图

**可视化默认关闭，逐任务明确启用。** 默认用文字与 Git 记录完成交接，不为沟通额外生成图、截图或 HTML，也不因这个开关自动打开浏览器、启动服务或发布。产品本身的展示和验收仍按任务需要执行。需要可视化时，可使用该模式对应的图或 UI，也可从任务记录生成一页本地 HTML，供讨论或评审；选择展示对象、受众及可公开范围。视图是派生件，不是事实来源，不代表批准；未明确请求时不加入 Git。需要长期归档的证据保留源与版本引用。

已有任务系统无需另造账本；需要可检查的结构或 HTML 时，从 [示例记录](delivery-mode.example.json) 复制到**任务自己的路径**，替换分支和基线为真实值，首次试用可保持 `state: waiting`。从当前任务工作树运行：

```bash
python3 scripts/delivery_mode.py check docs/tasks/notification-settings.json
# 用户选择为本轮开启时，在记录中写入 "visual": true，再生成新的本地文件：
python3 scripts/delivery_mode.py visualize docs/tasks/notification-settings.json --output /tmp/notification-settings.html
```

输出路径按本机选一个尚不存在的文件，目录需已存在；工具不覆盖文件。省略 `visual` 或设为 `false` 时渲染退出 1，且不创建输出；其他参数、记录或 Git 错误退出 2。检查只读，核对当前分支和本地基线祖先关系。它不会自动提交、更改分支、查远程、验证证据内容或批准人身份。

- 每种 `mode` 对应三条必填摘要：`design` 是 `options / prototype / decision`；`demo` 是 `walkthrough / environment / limitations`；`implement` 是 `change / acceptance / rollout`；`refactor` 是 `invariants / parity / rollback`。
- `state` 可为 `in-progress / waiting / ready`；`evidence` 存非敏感的本地路径、日志或 PR/CI 引用，`ready` 至少有一项。设计进入 `ready` 还需 `decision_ref`；待决时保留 `waiting`，不用占位批准。证据真实性及决定适用范围由人和项目检查独立核实。
- 归档后可直接回读已有记录；检查命令用于对应的任务工作树，不要求归档记录仍适配合并后的主分支。HTML 所示 HEAD 是渲染时的检出版本，不能把未提交的文本或图片误称为该提交的一部分。

## 可维护的流程图

[流程图 SVG](delivery-modes-workflow.svg) · [可编辑源](delivery-modes-workflow.json)。它是模板规则，不是默认生成的任务视图或实际运行记录。

```bash
python3 scripts/render_codegraph_workflow.py --source references/delivery-modes-workflow.json --output references/delivery-modes-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/delivery-modes-workflow.json --output references/delivery-modes-workflow.svg --check
```
