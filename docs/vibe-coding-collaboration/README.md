# Vibe Coding · 协作模型设计与验收

**2A 已实现**：[初始化选模式及跨会话接续](../../manifests/vibe-coding/README.md#协作模式设置) · [任务信息与检查点](../../manifests/vibe-coding/references/task-context.md)。项目模式只在初始化时设置，取代早期的逐任务覆盖提案。

**2B 已实现**：[团队认领与交接](../../manifests/vibe-coding/references/task-handoff.md)。

**2C-1 已实现**：[本地并行与契约检查](../../manifests/vibe-coding/references/parallel-check.md)。

**2C-2 已实现**：[多平台工单同步](../../manifests/vibe-coding/references/task-sync.md)。**2C-3 已实现**：[跨任务验收与本地合并](../../manifests/vibe-coding/references/integration.md)。

[第二阶段设计与操作](phase-2/README.md) · [验收用例](phase-2/walkthrough.md) · [设计图](phase-2/workflow.svg) · [图源](phase-2/workflow.json)。

## 第一阶段：协作模式与决策权

[现行协作契约与示例](../../manifests/vibe-coding/references/collaboration-modes.md) · [流程图](../../manifests/vibe-coding/references/collaboration-modes-workflow.svg) · [图源](../../manifests/vibe-coding/references/collaboration-modes-workflow.json)

设计稿已纳入模板，规则在模板中单处维护。下面的用例用于评估实际 AI 协作。自动测试只验证确定性的路由、安装、工作流图和版本引用，不代表真实人员已批准或实际项目已经验收。

从仓库根目录，在含 pytest 的环境运行：

```bash
PYTHONPATH=tools/vibe_tool/src python3 -m pytest -q tools/vibe_tool/tests/test_collaboration_modes.py tools/vibe_tool/tests/test_task_sync.py tools/vibe_tool/tests/test_integration_check.py tests/test_delivery_modes.py
```

## 验收场景

| 编号 | 输入或事件 | 预期行为 |
| --- | --- | --- |
| S1 | 旧项目、无新字段、简单修复 | 与现有流程对照，无新问题、文件、联网或团队步骤 |
| S2 | 单人项目存在远程、多个 Agent 和 worktree | 仍走原模式；不主动发布或建事项 |
| S3 | 单人项目已有独立评审要求 | 保留评审；AI 自检不替代人工 |
| S4 | 同一人分别发起设计、Demo、实现、重构 | 既有四种模式的确认点、提交和验证行为不变 |
| T1 | 团队项目只改一个模块内部实现 | 在既定范围内直接做，无额外全员批准 |
| T2 | 客户端开发者要求改变产品定义 | AI 向需求负责人提出具体取舍，独立工作继续 |
| T3 | 未配置发布负责人，但任务只要求验证 | 正常交付本地结果，不为无关角色阻塞 |
| T4 | 模式声明无效，或两份约定指向不同决定者 | 标出冲突，只暂停受影响动作，不静默按单人执行 |
| C1 | 独立团队共享接口，提供方验证通过而消费方尚未验证 | 报告局部结果，保留集成等待，不宣称整体通过 |
| C2 | 破坏性变更需双边确认，只有一方回复 | 另一方仍待确认；协调人或超时不替代必要确认 |
| C3 | 等待期间契约主版本变化，收到旧版本答复 | 重新校验适用性，仅重开受影响决定与验证 |
| C4 | 跨团队任务取消或请求改成单人 | 保留历史责任与承诺；取消与实际回退结果分开记录 |
| C5 | 团队的跨模块测试失败 | 交对应执行方修复，集成负责人复验，不自动发起业务审批 |
