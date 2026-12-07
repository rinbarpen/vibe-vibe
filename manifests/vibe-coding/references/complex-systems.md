# 按功能拆分复杂系统并行交付

当一个请求跨越多个业务职责、部署节点或团队时，先定子系统的职责、数据所有权和接口，再分派实现。目标不是“服务越多越好”：如果隔离、独立伸缩、发布或可用性要求未证明有必要，优先保留清晰的模块边界而非引入网络。

## 先跑一次拆分检查

从模板目录或安装后的项目根目录运行：

```bash
python3 scripts/architecture_delivery.py plan references/complex-systems.example.json
```

示例以订单、库存与通知为三块，输出先定库存预约和订单事件契约，再并行实现各自功能，最终集成验证。复用已有 ADR/任务记录；把示例改成当前项目的数据并另存，例如 `architecture/delivery.json`。该项目文件不是模板生成资源，也不因更新而重置。计划不代替 [代码结构契约](code-structure.md) 的真实文件和依赖检查。

## 用跨节点示例验证规划

[订单 → 库存 → 通知示例](../examples/multi-node-order/START-HERE.md)随模板安装：用
[同一份计划](../examples/multi-node-order/delivery-plan.json)先验证契约、各组件实现与集成的依赖顺序，再从项目或模板根目录运行验收：

```bash
python3 scripts/architecture_delivery.py plan examples/multi-node-order/delivery-plan.json
python3 examples/multi-node-order/verify.py --output /tmp/vibe-order-verification.json
```

第二条命令需要本机 Docker、Go、Python 和本地镜像，输出路径须尚不存在。它使用三个私有网络容器运行 Go 和 Node.js，实测库存不可用与同 ID 重试、并发抢库存、通知重放、v2→v1 兼容回退及数据保持。仓库 CI 在渲染后的项目执行相同检查并保存证据。静态拆分通过与运行通过分别记录；这是单宿主机的跨容器验证，既不验证物理多机，也不是新项目的默认拓扑。

## 拆分与验收

| 决策 | 要写清的事实 | 例子 |
| --- | --- | --- |
| 功能边界 | 业务职责、负责人、部署位置、谁能写哪类事实；分开业务模块与进程拓扑 | 订单负责订单状态；库存负责保留量；通知只消费确认事件 |
| 跨边界调用 | 提供方、消费方、版本契约、兼容策略、故障语义和可运行的契约测试 | 预约超时时保持待确认，用同一业务操作标识查询或重试；不视为成功 |
| 运行故障 | 每条网络边的超时、重试预算/停止条件、重复/乱序处理、局部故障降级和观测；选择一致性与恢复目标 | 通知延迟独立告警；订单确认不等邮件；消费者重启后重复事件不重复发信 |
| 工作包 | 依赖、负责人、写入路径、共享资源锁、验收与回退，协调者维护集成顺序 | 冻结契约后库存和订单分别实现，集成包待双方验证后才运行 |

项目若已跨进程：明确同步和异步边界，验证超时、进程重启、重复和乱序、部分部署、兼容的前滚/回退，以及达成业务不变量。按真实节点和配置测试；进程内单元测试不证明这种行为。持久数据变更适用时验证备份恢复或补偿，不仅是恢复代码。应用增量兼容变更时先部署兼容读取方/提供方，核实双方可交叉运行，再移除旧路径。测试目标和阈值来自项目承诺，不用模板硬编码服务数量或 SLA。

## 计划文件如何读

- `schema_version: 1`；`topology` 为 `modular` 或 `distributed`，后者需至少两个不同的部署节点标识；`parallelism` 是单批并行上限。
- `subsystems`：每项写 `id`、`owner`、`responsibility`、`node` 和 `owned_data`。每个数据写入权只登记一次；只读消费者由接口说明。不同子系统可同进程部署。
- `interfaces`：每项写 `id`、`provider`、`consumer`、`contract`、`compatibility`、`failure_handling`、`test`；连到两个已命名的不同子系统。检验者要核对实际契约文件、版本以及执行证据。
- `packages`：每项写 `id`、`subsystem`、`owner`、`after`、`writes`、`locks`、`acceptance`、`rollback`。写路径须为完整项目相对字面路径，父/子路径、大小写冲突及同名锁不进同批（共享环境、数据库迁移等各给一个锁）；空写入范围用于只读工作。
- 就绪包按 ID 排序并贪心组成无冲突波次，检测循环、引用与声明冲突；这是保守计划，不追求最短任务耗时。工具不创建工单、分支或代理，不确认真实路径映射、文件链接、依赖语义、进程锁或生产环境；负责人重新核对实际写域和外部资源，再交给宿主并行功能。没有宿主支持时串行保留同一依赖关系。
- 每包真实验收后才解除依赖。独立验证先核契约和证据；失败返回该负责人。人只决定新业务边界、不兼容变更、生产高影响门或新增风险；等待期间只暂停受影响路径，旧目标下的独立工作继续。答复后核对适用版本、更新计划并从契约恢复；取消时验证拥有范围内的恢复或补偿。

高性能热点用 [性能实测契约](performance-modules.md)；涉及支付或认证用 [敏感模块审查](sensitive-modules.md)。一个项目可能同时触发多个检查，未运行任何一项时要如实标记。

[流程图](complex-systems-workflow.svg) · [可编辑源](complex-systems-workflow.json)；图不是执行状态。生成和只读检查：

```bash
python3 scripts/render_codegraph_workflow.py --source references/complex-systems-workflow.json --output references/complex-systems-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/complex-systems-workflow.json --output references/complex-systems-workflow.svg --check
```
