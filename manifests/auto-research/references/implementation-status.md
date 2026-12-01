# 实现状态与下一步

## 已实现
- 生命周期：11 大阶段、24 小阶段、71 叶节点。子阶段输入、操作、输出、验收、角色、审批与回退契约齐全。
- 新项目叶节点完成门：输出存在且非空、JSON 可解析、契约与产物哈希绑定、逐项审查声明、指定节点人工批准字段、检查点登记和Git快照。
- 原有 Writing Plan、实验矩阵/统计、阶段记录与Git恢复工具保留。
- Research 写作规则：LaTeX 引擎、正文及其图表不展示 95% CI、防御性写作默认关闭、中英文路由、官方模板 style 不可变。
- `anti-defensive-writing` 以 Git 子模块管理，包含中文/英文目录；`mine/z-humanizer` 已接入 research 写作节点。
- `latex_template_gate.py` 可从官方 venue requirements 生成模板哈希清单并验证必需文件与 `.cls`/`.sty`/`.bst` 完整性。

## 检查边界
- stage_contract.py 验证结构和声明，不证明内容科学正确或审查者身份真实。
- 计划输出使用 refine-logs/contracts/ 作为交接记录；可引用真实原始数据、日志、正文、图表和哈希，不应复制大文件进Git。
- 输入存在性、来源真实性和每条科学验收由审查者核实并记录证据。
- 默认新项目启用严格门；旧settings须显式迁移，不自动覆盖自定义阶段和路径。

## 尚未集成（不是已完成）
1. 真实模型宿主绑定与调用。默认bindings仍为空。
2. 远程实验进程/队列连接、成本采集、断点恢复的真实后端集成。
3. Table Plan v1 已接通审计运行到多数据集主结果矩阵、来源映射、LaTeX与显式正文数值引用检查；其余消融/文本/长表布局与样式库生产接入仍待完成。
4. 新增dataset overview、data/result visualization及具体期刊视觉preset的生产接入。
5. 已支持LaTeX注释节点、原生table存在检查和ResearchValue显式数字引用；bib证据核验、手写数字及跨文件语义一致性仍待接入。
6. 科学语义审查、实际writer/reviewer执行与受限重写引擎。
7. 特定venue/年份官方模板的实际获取与编译、匿名/元数据检查、投稿表单和回执接入；通用模板清单与 style 完整性 gate 已具备。
8. 真实研究任务从问题到返修的端到端验证；当前测试主要使用明确标注的fixture。

## 接续顺序
先接统计结果→Table Plan→LaTeX→正文一致性；再接模型/执行宿主；逐项接通评审、投稿、返修。每项完成必须附真实工具日志、固定夹具回归和对应Git检查点，不以补充说明文档替代集成。

### Paired ablation tables
- Implemented four validated designs (removal, additive, single-factor choices,
  full two-factor interaction), paired contrasts, derived-cell manuscript references,
  factor/results/contrast native LaTeX floats and installer inclusion.
- Synthetic aggregation fixtures test SD covariance, controls, incomplete designs,
  missing evidence, stale hashes and compilation. They are not training results.
- Still pending: automatic width/layout selection, multi-factor choice blocks,
  significance testing and actual venue-template integration. No causal or synergy
  conclusion is inferred from a contrast sign.

### Chapter composition and writer handoff
- Implemented optional inherited strategy/paragraph rules, node-local composition,
  stable asset/prose links, schema and semantic validation, hash-based invalidation,
  deterministic packet export and node/ancestor approval gate checks.
- Source review checks explicit labels and references, retaining a layout warning.
- Not implemented: automatic prose generation, global first-reference/include-tree
  analysis, page budget measurement, semantic discussion/style assessment, actual
  compilation/visual feedback ingestion or automatic layout repair.
