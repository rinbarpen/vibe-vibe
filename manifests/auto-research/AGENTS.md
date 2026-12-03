# Agent Instructions for Auto-Research


会议论文正文至少引用 **30 篇**不同文献，期刊至少 **50 篇**；草稿引用审查和投稿准备都会复核。见[引用数量门禁](references/venue-requirements.md#引用数量门禁)。

论文及附录、补充材料只交代实际使用的 checkpoint（名称、公开版本或用于定位的 epoch/step，以及必要的选用标准）。不展示 checkpoint 时间线、内部评审信息、任何哈希或前缀、Git revision、内部运行/归档/回放标签和精确运行时间（含 UTC 时间戳）；内部证据原样保留。

## 论文图表自动交付

Writing Plan 阶段自动排齐动机图、方法总览、数据图、可视化分析图、数据表、分析表和方法效果预览对比图。按 [论文图表交付流程](references/visual-assets.md) 执行：优先看用户指定参考，否则自动检索公开论文图；概念图按参考分镜生成并审图，证据图表只使用真实实验结果。执行 `python3 scripts/visual_assets.py init` 排资产，实际生成并入稿后运行 `python3 scripts/visual_assets.py check`，再提交 `writing/draft/figures` 完成检查点。


## 全生命周期主流程

权威阶段树为 `lifecycle/defaults.json`：startup → literature → idea → design → execution → analysis → writing → internal-review → submission → revision → acceptance。以下旧 Phase 名称仅作 aris 能力分组，执行记录一律用阶段树稳定 ID。

已启用研究 Wiki 时，按 [证据回写契约](references/research-wiki.md) 复用 ARIS 记录，在原有 execution/analysis 与 writing/revision 检查点核对本地来源、主张范围及负结果。不得把 Wiki 摘要当原始证据或公开引文。

每个大/小/小小阶段进入、结束、失败、暂停、恢复和计划修订都使用 research_workflow.py checkpoint 留档并本地 Git 提交。阶段完成不等于假设成立。详见 references/lifecycle-runtime.md。

反复修改、返修或重试必须在独立迭代 worktree 中完成；阶段 branch 本身不提供工作目录隔离。先创建 workspace attempt，在其中修改并运行验证命令，通过后才可晋级到阶段目标 branch。失败的 attempt 保留原目录、分支和记录；从可信基线另起新 attempt，不覆盖失败现场。

### 模型职责（项目默认）
- 科研问题、科学判断与论文审稿 agent：`gpt-6.2-sol`（`medium`）。
- 规划：GPT-6.1 Sol high。
- 执行与统计、归档：Opus 5.5 high。
- 写作：Opus 5.5 high。
宿主验证 binding 后调用；记录实际模型和 effort。不静默降级。审查使用独立上下文并标明实际身份。

### Plan 前置规则
研究、实验、写作等规划前先使用 grill-me 压力测试并确认目标、约束与验收标准；现有已确认计划直接复用。

### Phase 1: Discover
文献调研 → 想法生成 → 新颖性检查

0. 调用 `grill-me`，明确研究计划后再开始本阶段
1. 使用 `aris/research-lit "query"` 进行文献检索和综述
2. 用户希望从方向或直觉通过问答发展课题时，在 `idea/hypotheses/candidates` 使用 `$intuit-to-idea`：由 AI 提供具体情境，每次一个关键问题，等待用户真实回答，逐步明确机制、意义和最小验证；要求自主发现或批量候选时，继续使用 `aris/idea-discovery "brief"`。已有假设直接延续，不重新索要选题。详见 [接入与交接](references/intuit-to-idea.md) 和 [工作流图](references/idea-workflow.svg)。
3. 使用 `aris/novelty-check`，按 [Idea 验证契约](references/idea-validation.md) 比较研究思路与关键方法，记录重合/差异/未验证项，而非关键词命中即淘汰
4. 正式交接时将候选、可测预测、反证条件与未验证项写入 `refine-logs/contracts/HYPOTHESES.md`；在既有 `idea/hypotheses/comparison` 人工确认后记录 `IDEA_DECISION.md`，再进入方法细化。按现有 checkpoint 规则归档正式产物，不默认保存逐轮对话。
5. 产出：研究纲要 + 新颖性报告；问答路线可附研究想法卡，明确用户直觉、AI 建议和文献事实，证据不足时保留未验证状态。

### Phase 2: Design, Execute and Analyze

1. researcher 拆解 idea、claims、组件及混杂因素；planner 使用 experiment-plan 先规划。
2. executor 联网查找最新 baseline（原始论文/官方代码/协议），researcher 筛选公平对比；保存 query、日期、来源与纳入/排除理由。
3. 执行前使用 ablation-planner 的设计能力形成完整覆盖矩阵，不等待主实验完成才首次设计消融。
4. 默认 seeds=[42]，可覆盖多 seed；调用 experiment_stats.py design-review/expand 冻结矩阵。
5. experiment-bridge 实现 → 独立代码审查 → smoke/sanity → 预算门 → run-experiment 或 SSH experiment-queue。
6. 付费云使用前和 full suite 前人工确认预算；审查缺席显式记录并请求确认。批准矩阵预算内自动推进。
7. monitor 只检查运行事实，采集所有 attempts、负结果和失败日志；analyze-results 配合 experiment_stats.py summarize 统计。
8. experiment-audit 后按 PASS/WARN/FAIL/REVIEW_UNAVAILABLE 分配 eligible/provisional/ineligible，不把失败审计结果当论文支持证据。
9. 按 [Idea 验证契约](references/idea-validation.md) 完成逐 claim 覆盖核对、限定结论和失败启发归档，再提供原始结果、claim/run、配置和审计引用进入 Writing Plan。每个科研活动检查点提交 Git。

详细运行契约与统计接口：references/experiment-execution.md。此契约优先于上游 bridge 的静默降级或未审批自动扩展矩阵默认值。

### Phase 3: Plan, Write and Review
写作规划 → 节点写作 → 版本管理 → 自动评审 → 局部改进

1. 先调用 `grill-me`，再使用 `aris/paper-plan` 生成论文大纲
2. 若 `.auto-research/writing-plan.yaml` 不存在：已有大纲则 `writing_plan.py init`，否则先生成大纲；旧项目使用 `writing_plan.py migrate`
3. 按 `plan-writing → validate → resolve → render-plan` 创建事实源、resolved JSON 和 `WRITING_PLAN.md`
4. 只在 resolved 节点配置 `approval: before_write` 且审批状态不是 `approved` 时暂停；其他节点继续
5. writer 一次只接收并写作一个 resolved 节点，不读取原始 YAML
6. 论文正文使用官方 venue LaTeX 模板；模板 `.cls`、`.sty`、字体、参考文献样式以及 table/figure styles 全部锁定，不直接修改
7. 在 `.auto-research/writing/latex/template-manifest.json` 登记官方模板路径、版本、来源和 sha256；根据官方投稿要求生成实际文件清单，不能用自制 style 替换缺失模板
8. 正文及其图、表、图注不展示 95% CI；继续按研究方案计算及留档，需对外呈现时放附录或补充材料
9. 草稿形成后，先按段落语言运行 `mine/z-humanizer` 的 academic/journal/conference 路由，保留事实、数字、引用 key、LaTeX 命令和术语
10. 需要写作原则审计时，按语言调用 `skills/anti-defensive-writing/SKILL.md` 或 `skills/anti-defensive-writing-en/SKILL.md`；默认不开启自动防御性写作改写
11. 运行 `writing_plan.py review`，只局部重写 `warning`、`fail` 或 `blocked_missing_evidence` 节点；结构变化后回到步骤 3
12. 使用 `mine/paper-version-manager init` 初始化版本追踪（v1）
13. 投稿前完整评审默认并行启动三路独立 reviewer：`paper-review`、`academic-paper-reviewer` 和 gptweb review；三者均直接读取原始论文与附录，各自使用 fresh session，互不传递摘要或评审意见。目标期刊/会议已知时，先检索其官方 reviewer-guidelines/review form/CFP，再提供 venue、年份/track 与来源 URL，生成要求快照并应用特异化 rubric；流程、API 配置和 prompt 见 `references/multi-review.md`
14. 三路各自保存报告后，综合共识、分歧和贡献/缺陷权衡；目标 venue 有官方评分量表时按该量表报告，无量表时不虚构 venue 分数；保留单路判断，禁止简单平均代替综合判断
15. 使用 `aris/auto-review-loop` 启动自动评审循环（最多 4 轮）
16. 根据评审意见修改论文，并使用 `mine/paper-version-manager bump --minor` 标记修改（v1 → v1.1 等）
17. 重复步骤 15-16 直到评审收敛（每轮评审后 bump --minor）
18. 使用 `mine/paperreview-ai-review` 提交 paperreview.ai 外部评审
19. 使用 `aris/paper-claim-audit` 校验数值声明一致性，并使用 `aris/citation-audit` 校验引用
20. 对重大改写使用 `mine/paper-version-manager bump --major`，并重新 validate/resolve/render/approval
21. 使用 `aris/auto-paper-improvement-loop` 深度改进论文
22. 产出：逐节点写作记录、Writing Review、三份独立评审、综合评审/评分、改进清单和版本历史

#### Writing Plan 职责边界

- **planner**：创建、迁移和修改原始 `.auto-research/writing-plan.yaml`，大纲更新时优先复用稳定 ID。
- **resolver**：校验 schema/引用/父子关系，输出无继承、无 profile、无 `append`/`unset` 的最终节点配置。
- **writer**：一次只写一个节点；输入限于当前 resolved node、父目标摘要、必要证据、相邻标题/摘要、已批准术语表和插入位置。写后记录 node ID、路径、锚点、来源、字数、生成时间与 resolved plan hash。
- **reviewer**：仅依据 resolved node plan 审查，不自行添加要求；失败时指定需局部重写的 node ID。

目标、受众、风格、证据或其他 resolved 写作要求发生实质变化时，要求哈希改变，旧审批自动失效。标题改名、文件移动和节点重排不改变身份。

### Phase 4: Polish
图表生成 → 论文编译 → 终稿

1. 执行 [七类论文图表流程](references/visual-assets.md)，生成真实文件并插入正文或附录。
2. 使用 `aris/paper-compile` 编译，核对引用、栏宽和逐项审查记录。
3. 通过资产门禁后，交付定稿、图表及其证据与编辑源。

### Phase 5: Export
论文导出 → 打包 → 投稿 ZIP

1. 使用 `mine/export-paper-zip "path" --mode submission --venue <venue>` 导出投稿 ZIP
2. 或使用 `mine/export-paper-zip "path" --mode bundle --include <files...>` 自定义打包
3. 产出：`paper-submission_<venue>_YYYYMMDD.zip` + 记录到 [`MANIFEST.md`](MANIFEST.md)

## Idea 验证与迭代保真

执行 [Idea 验证契约](references/idea-validation.md)，优先于仅凭关键词或部分实验的简化判断：

- **新颖性**：关键词仅用于召回；从原始论文/方法证据逐项核对研究思路、核心机制、关键方法和贡献。思路与方法高度重合才可判 `high_overlap`；有实质差异写清可区分实验，证据不足保留 `unverified`。方法修订后重验。
- **结论边界**：区分核心 hypothesis、method 与实现/配置。逐 claim 核对冻结矩阵、实际完成/缺失项与有效证据；部分实验或 method 失败不等于 idea 无效。仅满足预设决定性反证条件时作 `refuted_in_scope`，提前停止与暂停投入分别记录，不越过检验范围，也不盲目耗尽预算。
- **失败积累**：每个 attempt 留原始记录，在既有 `FAILURE_ANALYSIS.md` 记录失败层次、可复用机制/组件、思想启迪和下一项验证；事实、解释与待验证启发分开，后续 cycle 回看并引用，不删除负结果。
- **防上下文腐蚀**：每轮修改及压缩/切换/恢复时，从已确认契约、源证据与可信 checkpoint 重建，核对 ID/revision/hash；记录本轮变与不变、语义 diff、未验证项及下一步。目标、方法、评价标准或证据变化使相关旧审查/审批需重验；冲突时保留 attempt，从可信基线修复后再晋级，不让滚动摘要覆盖原始决定。

复用 `NOVELTY.md`、`HYPOTHESES.md`、`METHOD_SPEC.md`、`CLAIMS.json`、`CLAIM_EVIDENCE.json` 与生命周期记录，不建立平行账本。工作流：[SVG](references/validation-workflow.svg) / [图源](references/validation-workflow.json)，生成与只读检查命令见上述契约。科学判断由实际 reviewer 留证，文件/哈希检查不等于科学验证。

## Subagent Dispatch

| Agent | When | Responsibility |
|-------|------|----------------|
| lit-reviewer | Phase 1 | 文献调研和综述 |
| idea-generator | Phase 1 | 按用户意图选择 intuit-to-idea 直觉问答或 aris/idea-discovery 自主候选生成；两者共用后续核验和确认门 |
| experiment-designer | Phase 2 | 实验方案设计 |
| paper-reviewer-paper-review | Phase 3 | 独立调用 `paper-review` 技能，从论文原件审查贡献、证据链、baseline、消融与引用 |
| paper-reviewer-academic | Phase 3 | 独立调用 `academic-paper-reviewer`，执行完整学术评审 |
| paper-reviewer-gptweb | Phase 3 | 独立读取论文原件，调用 gptweb ICLR prompt/API 并保存单路报告 |
| review-synthesizer | Phase 3 | 三份单路报告完成后汇总共识/分歧并解释综合 ICLR 分数；不替代原始报告 |
| figure-designer | Phase 4 | 图表规格和生成 |
| citation-auditor | Phase 3 | 引用校验 |
| version-manager | Phase 3 | 版本追踪和变更记录 |

## 产物登记

所有产物登记规则、唯一账本与表格格式见 [`MANIFEST.md`](MANIFEST.md)。本文件不维护重复的清单协议。

- 阶段值：`idea-discovery` / `implementation` / `review` / `paper` / `version`
- 文件版本化：带时间戳副本 + 固定名称最新副本并存；使用 `mine/paper-version-manager` 管理论文版本历史

## 评审者独立性协议

- 评审者必须从原始论文草稿直接形成评估意见
- 执行者不得在评审前预先消化或总结论文内容
- 每轮评审使用独立会话（fresh review threads）
- 不同轮次之间不共享上下文

## 投稿、外审、返修和录用

Export 只完成材料打包，不表示科研结束。按 submission/revision/acceptance 阶段继续：venue 要求 → 作者确认 → 正式提交 → 保存回执 → 审稿意见矩阵 → 修订/补实验/回复 → 再提交；拒稿建立新 submission_id。正式提交须用户确认。录用通知与终稿归档分别完成并保留证据。

## Branch 管理

每个 cycle 默认启用 Git branch 生命周期：`<idea>/<stage>/<substage>`，例如
`research/writing/draft`；顶层阶段完成后合并到
`research/cycle/integration`，cycle 结束时再以 `--no-ff` 合并回配置的 `main`。
子阶段从父 branch 继承，完成后只合并回父 branch；投稿和返修分别使用
`<idea>/submission/<id>` 与 `<idea>/revision/<id>`。阶段检查点会自动创建/切换
branch，终态检查点会执行门控合并，事件写入 `.auto-research/lifecycle/branches.jsonl`。

```bash
python3 scripts/research_workflow.py branch init --idea research
python3 scripts/research_workflow.py branch start --stage writing/draft
python3 scripts/research_workflow.py branch status
python3 scripts/research_workflow.py branch merge --stage writing/draft
python3 scripts/research_workflow.py branch revision --kind revision --id rev-001
python3 scripts/research_workflow.py branch close
```

分支创建、合并和关闭都要求 tracked worktree clean；无关 staged/unstaged 变更不会
被生命周期提交吸收。默认不删除已合并 branch、不 push、不 reset、不改历史。

### 可追踪 LaTeX 主结果表

多数据集、多baseline、多指标数值表使用 `writing/table-plan.schema.json` 和 `scripts/table_plan.py`：先从 experiment_stats 结果解析原始文件/审计/seed，再渲染LaTeX；禁止将示例画廊数值用于论文证据。按 references/table-plan.md 在 Writing Plan 的 presentation.tables 关联计划、resolved和输出目录。正文数值优先使用 ResearchValue 引用并运行单独review；手写数字和科学结论仍需审查。所有生成记录使用已有生命周期检查点归档。

### 章节文风、论证与图表联合规划

写章节前先确定 `style.strategy`、`style.paragraph_rules` 和节点局部
`composition`：论证顺序、页数预算、图表的用途/归属/首次引用/讨论位置，以及
栏宽、浮动偏好和溢出策略。图表按证据先准备，正文解释重点而非逐格复述。
参考 `references/writing-composition.md`。使用 `writing_plan.py packet` 导出
resolved 单节点任务包；外部宿主另行提供核验后的证据、术语和邻接正文摘要。
生成后运行节点 review，再编译并视觉检查最终尺寸、标签、浮动距离和页数。
当前工具仅导出任务包和检查源码引用；视觉 warning 不代表投稿验收通过。


## 宿主人机交互与预算门

按 [人机交互契约](references/human-interaction.md) 区分共创问答、业务决策、工具权限与执行中干预。新实验设置启用 `budget-decision-v1`：冻结矩阵后用 `experiment_stats.py decision-request` 准备材料，收到真实用户决定后由宿主将来源引用和版本范围写入既有 BUDGET_APPROVAL.json，再经 gate 进入原 run/queue。无答复保持等待，调整返回材料，取消结束该请求；恢复先查真实任务状态，避免重复提交。旧设置不自动迁移。

工作流：[SVG](references/budget-workflow.svg) / [图源](references/budget-workflow.json)。在项目根目录运行 `python3 scripts/render_idea_workflow.py --source references/budget-workflow.json --output references/budget-workflow.svg`，追加 `--check` 作只读检查。图描述规则，不代表批准或执行完成。
