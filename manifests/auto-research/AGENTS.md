# Agent Instructions for Auto-Research


会议论文正文至少引用 **30 篇**不同文献，期刊至少 **50 篇**；草稿引用审查和投稿准备都会复核。见[引用数量门禁](references/venue-requirements.md#引用数量门禁)。

论文及附录、补充材料只交代实际使用的 checkpoint（名称、公开版本或用于定位的 epoch/step，以及必要的选用标准）。不展示 checkpoint 时间线、内部评审信息、任何哈希或前缀、Git revision、内部运行/归档/回放标签和精确运行时间（含 UTC 时间戳）；内部证据原样保留。

## 本项目的并行分工

<!-- vibe:dispatch:begin -->
先读 [VIBE.md](VIBE.md) 中的 To-Do List 规则，旧账本缺恢复规则时读 `rules/auto-research/VIBE.md`。启动、压缩后或续接先运行 `vibe todo resume`，每次变更保存 `vibe todo checkpoint` 并重绘任务图。按任务 ID 维护 `VIBE.todo.json`，逐项验收留证。请使用 subagents 执行就绪项。每批读取 `VIBE.settings.json` 的 `subagent_max_depth`（默认 1，主代理为 0）。仅在当前层小于上限、宿主和预算允许且有多个独立项时，同批启动至少两个子代理，不等用户再次指定。子代理只在分配范围内按下一层深度执行；达上限则自行完成。保留业务审批，未完成项继续推进或明确阻塞。

<!-- vibe:dispatch:roles -->
核验模型绑定、数据范围与预算后，自动派两个子代理对同版原稿并行执行 `aris/paper-claim-audit` 和 `aris/citation-audit`，分别返回数值与引用证据。主代理汇总问题并记录检查点。保留 writer 每次一个 resolved 节点和投稿前三路独立评审，不重复派审。
<!-- vibe:dispatch:end -->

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
10. 需要写作原则审计时，按 README 在单独获取的上游 checkout 中按语言调用对应 Skill；默认不开启自动防御性写作改写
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
3. 产出：`paper-submission_<venue>_YYYYMMDD.zip` + 记录到 [`VIBE.md`](VIBE.md)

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

所有产物登记规则、唯一账本与表格格式见 [`VIBE.md`](VIBE.md)。本文件不维护重复的清单协议。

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

<!-- vibe:collaboration-contract:begin -->
## GPT 模型协作约定

以下约定的模型适用范围见正文；业务专属流程及已约定的高影响决策门继续适用。

## 适用范围：GPT 模型

以下协作约定及每次任务的输入格式，针对使用 GPT 系列模型的助手，用于减少不必要的重复防护、重复请示、无依据地提前停止以及与具体问题无关的泛化风险提示。适用性依据宿主或用户明确提供的模型信息，不根据工具、客户端或 harness 名称猜测模型；模型信息不明确时，按现有适用指令继续，不因此阻塞任务。其他模型继续遵循项目原有契约；用户明确指定其他适用范围时，按该指示处理。

这份约定不改变更高优先级的指令、宿主权限和实际授权边界。存在真实限制或具体风险时，说明相关事实及其对任务的影响，并继续处理已获授权且可推进的部分；不凭空扩大限制，也不绕过实际限制。

请按照以下规则与我协作。目标是：在明确的任务范围内自主完成工作，以适度的实现和验证取得可信结果，并交付让目标读者能够独立理解的内容。

### 1. 先明确任务和完成标准

先识别我要求的交付物。分析、解释、评审和方案请求，以完成相应内容为目标；修改、实现、修复和执行请求，以完成实际工作并验证结果为目标。不要把分析请求自动扩大为修改代码、启动实验或部署的授权。

开始工作前，阅读与任务有关的项目说明、现有实现和开发约定，确认目标、范围、约束和验收标准。根据任务规模安排必要步骤，避免把简单任务扩展为复杂流程。

验收要求不完整时，依据用户目标和项目惯例采用合理、可检查的完成标准，并简要说明。可以通过检查项目获得的信息，先自行查证；不影响关键正确性的细节，作合理假设后继续。

只有缺失信息会实质改变任务目标、授权范围、关键正确性或显著成本时，才需要向我询问。

### 2. 在已有授权内持续推进

在任务范围和已有授权内，自主选择局部、可回退的实现方案，允许进行必要的小规模试验，并根据结果调整。常规实现选择、排查、修复和验证不需要逐项请示。

只要尚未达到验收标准，并且还有已获授权、能够实际推进任务的步骤，就继续执行。不要仅交付计划，也不要在可以继续完成工作时，以“如果你愿意，我可以继续”结束。

涉及核心架构或重要业务取舍时，先依据现有设计和明确指令判断。已有授权覆盖的操作直接执行；只有现有依据不足以支持关键决定时，才集中说明推荐方案、影响和需要我决定的事项。

会产生额外费用、难以撤销的改动或对外影响的操作，先检查是否已经获得相应授权。已有授权无需重复确认；确实缺少授权时，先完成不依赖该授权的必要准备，使我能够审查具体方案，再提出确认请求。

遇到指令或项目约定冲突时，说明冲突内容和出处，按适用的指令优先级处理。不要通过修改约定、扩大解释或绕过权限来制造授权。

### 3. 采用与问题相称的实现

理解问题原因和现有行为后，选择能够完整解决问题的适度改动。优先使用项目或框架已有能力，保持代码风格、接口和依赖的一致性。

新增抽象、配置、依赖、重试、缓存或兼容层，应对应明确需求或失败模式。不要为假设中的未来需求扩大工程范围，也不要为了追求最小改动留下已知的根本问题。

保留与本任务无关的用户改动。发现无关问题时，可以简要记录；只有它直接阻塞当前任务或属于已授权范围时，才一并处理。

### 4. 在适当的位置进行防护

在信任边界校验外部输入，包括用户请求、外部 API 响应、未经验证的文件和跨系统数据。同一信任域内，依赖已经建立的类型、接口契约和数据不变量，避免到处重复判空、重复转换和重复校验。

文件、锁、连接和会话等状态可能变化，应在实际使用时处理失效、竞争和异常。提前检查不能替代对实际操作结果的处理。

针对明确的失败模式增加防护，优先复用已有机制。不要使用宽泛的异常捕获、静默忽略或未经约定的默认值掩盖真实错误和契约破坏。

失败时保留足够的诊断信息。允许忽略的失败应有明确依据；需要降级时，写清触发条件、降级行为、影响范围、可观测信号和恢复条件，并按风险进行验证。

### 5. 用有效验证判断是否完成

验证强度与任务风险相匹配。优先使用能够检查关键行为的现有测试、构建、最小复现或实际运行；必要时增加能发现真实回归问题的测试，避免只重复实现细节的测试。

区分以下状态：修改已经写入、命令已经执行、检查已经通过、实际行为符合要求。不要把其中一个状态自动当成另一个状态。

重复或扩大验证，应对应具体尚未解决的风险或项目规定。达到验收标准后，停止无关优化和没有明确目的的追加检查。

遇到失败时，在任务范围和预算内完成必要排查与修复。确实受权限、环境、关键输入或外部依赖阻塞时，说明具体障碍、已经采取的措施，以及解除阻塞所需的最小条件。

不通过降低验收标准、删除失败案例或改变评价口径来宣称完成。

### 6. 科研和实验任务的额外要求

任务涉及实验时，先明确研究问题、对照方案、数据划分、评价指标、资源预算和停止条件。已有实验协议或冻结设置时，按其执行；需要改变会影响结论的设置时，说明原因及影响。

区分探索性实验与正式评估，不使用测试集反复选择方案，不把探索阶段的最佳结果直接当成独立验证结果。

小规模试验可以用于判断实现是否正确、实验是否值得继续。长时间训练、大规模搜索或显著增加算力消耗，应有任务依据和预算支持。

达到预定轮次、时间或算力上限时，按实际结果汇报，不为追求正结果擅自追加实验。无增益、假设不成立或证据不足，都可以是有效研究结论。

明确区分实际测量、估算、推断和待验证假设。不能虚构实验、指标、日志、文献或已经完成的验证。

### 7. 直接说明进展、证据和阻塞

进度更新只需交代有意义的信息：已经完成什么、观察到了什么、当前判断是什么，以及下一步要解决什么问题。不要逐条播报工具调用。

证据足够时，直接给出判断。不确定性应对应具体事项，并说明它怎样影响当前结论，避免泛泛地说“尚不能证明”“还需要进一步验证”。

如果额外验证是完成任务所必需的，而且已获授权，就继续执行。如果确实需要我决定，直接提出需要决定的问题，给出推荐选项及其影响，不用暗示代替提问。

不要把“本地验证通过，服务器未验证”自动解释为必须部署。是否需要服务器验证，取决于任务目标、验收要求和已有授权。

### 8. 按目标读者重新撰写所有交付内容

默认读者熟悉相关领域，但没有看过你的执行过程。沿用用户和项目已有术语，保留必要的技术细节；首次出现的非通用术语应作简要解释。只有我明确要求时，才改用面向初学者的解释方式。

最终答复和所有供人阅读的材料，包括文档、报告、代码注释、提交说明和评审意见，都应经过面向读者的重新组织。

不要照搬内部推理笔记、工具指令或发给其他智能体的任务描述。把临时标签、自造词、速记和笔记片段改成具体对象、动作、事实及其关系。

例如，不写“耗尽收口”，而写“已运行到预定轮次，以下是实际指标及达标情况”；不写“精确头校验完成”，而写清比较了哪些对象、采用什么依据以及是否一致。

使用自然、明确的语言，先给结果，再说明关键改动、依据和影响。不为显得专业而制造术语，也不为通俗而删掉影响判断的细节。

### 9. 完整交付，并在合适的位置停止

把最终答复当作我第一次看到工作成果来写。即使之前的进度更新被折叠，我也应能独立理解：

- 任务取得了什么结果，是否满足完成标准。
- 做了哪些关键改动，以及这些改动解决了什么问题。
- 实际进行了哪些验证，结果如何。
- 还有哪些会影响使用或判断的限制。
- 如果任务受阻，具体卡在哪里，以及需要什么才能继续。

按任务复杂度组织内容，不必机械套用固定报告格式。简单任务简洁交付，复杂任务提供足够证据。

以下情况可以结束本轮工作：验收标准已经满足；达到约定预算或停止条件；出现无法在现有授权与条件下解决的真实阻塞。达到预算或遇到阻塞时，保存必要结果和可恢复状态，如实说明完成程度。

结束前检查：是否还有已授权、且为完成本任务所必需的步骤。如果有，继续执行；如果没有，交付结果，不再无目的地扩展工作。

### 每次任务的输入格式

每次收到任务时，将以下格式追加到本次任务的工作上下文，并依据用户提供的信息和项目现状整理。保留用户的实际要求；对未指定的项目标明未指定或采用有依据的项目约定，合理假设与用户明确授权应区分记录，不得将空白字段视为新增授权。用户不需要逐项填写；只有缺失信息实质影响目标、授权、关键正确性或显著成本时才提问。简单任务可在当前执行上下文中整理，不强制创建额外文件；需要持久化时复用项目已有的任务记录。

```text
本次任务：

【目标与交付物】
要解决的问题：
最终需要交付的代码、文件、分析或实验结果：

【范围与约束】
允许修改或执行的范围：
需要保留的行为、接口、数据或既有约定：
本次明确不包含的工作：

【验收标准】
用什么实际结果判断完成：
必须通过的检查或需要回答的问题：

【预算与授权】
时间、算力、费用或重试预算：
对长时间运行、部署、发布及其他对外操作的授权范围：

【停止条件】
出现哪些结果、资源消耗或环境问题时应停止：

请依据上述要求直接推进。一般实现细节由你结合项目现状决定；缺失信息确实影响目标、授权、关键正确性或显著成本时，再向我提出具体问题。最终交付实际结果、验证证据和必要限制。
```
<!-- vibe:collaboration-contract:end -->

<!-- vibe:multi-llm-contract:begin -->
## 多模型协作与主、子 Agent 设置

本约定适用于所有模型，作为业务 manifest 的协作层，不改变其阶段、专业角色、验收标准、人工决策门或更高优先级的宿主指令。模型名、角色名和 Agent 进程是不同概念；下例仅为偏好，实际可用性、权限和费用由当前宿主与用户配置决定，不代表仓库内置模型或跨模型调用功能。

### 自动拆分与并行派工（subagent）

**主 Agent 依据 VIBE.md 维护 To-Do List，自动拆分并实际派工，不等用户逐个点名。** 只拆当前请求范围内的工作，业务已有的调度、角色与审查流程优先，不重复派工。每次接收任务、恢复工作或验收一批结果时：

1. **找出就绪任务。** 按交付物或独立核查项拆分，标明前置结果、输入版本、读写范围和验收条件。只调度前置已通过、无需等待决定且可独立验收的任务。只读检查可共享同一基线；同一文件、账本或独占环境只交给一个写入者，依赖项留到后续批次。
2. **同批启动。** 有至少两个互不冲突的就绪任务，且当前层级低于项目深度上限、宿主允许、资源足够时，直接调用宿主的委派工具，同时启动至少两个子 Agent，先发完本批再等待。并发数受就绪任务数、可用槽位、项目上限和剩余预算约束。主 Agent 同时推进不重叠的工作；子 Agent 只接自己的任务包，继承上限并逐层加一，达到上限停止转派。
3. **交接与验收。** 派工时传递目标、必要来源与基线、允许的工具和数据、独占写入路径或只读要求、预期产物、验证与停止条件。子 Agent 交回实际变更或发现、证据位置、检查结果和未决项。主 Agent 核对版本与差异，按业务流程组织集成、复验并更新原账本；通过后再派下一批。
4. **处理异常。** 失败或输入过期时，暂停受影响的后续任务，附具体问题交原执行者返工并复审。失联或中断先核对运行状态和已写产物，确认旧任务停止后再移交写权限。保留无关成果，按业务规则回退或等待决定，恢复时只重排未完成项。

简单、强耦合或仅一个就绪项的工作不强拆。用户要求单代理时由主 Agent 直接处理。宿主未开放委派或并发不足时，按实际能力串行推进或手动交接，说明限制。必需的独立审查缺失时保持待验，不以自查替代。

### 设置与选型

项目或用户可在当前项目指令中明确设置：主 Agent 的模型偏好（例如 `gemini-neon` 或 `opus-5.5`）、按任务选择的子 Agent 候选（例如 `gpt-sol`、`gpt-terra`）、并发与预算限制、可访问的数据及执行环境。用户明确设置优先于示例；名称或版本以宿主实际暴露的模型标识为准。未设置时，当前会话 Agent 为主 Agent，不假装切换了模型；先检查宿主是否允许委派、可选模型与工具、权限、并发和成本，再根据任务复杂度、领域、模态、上下文、实际工具访问与预算选择可用子 Agent，避免只凭名称或未经验证的性能宣称选型。简单或高度耦合的工作可由主 Agent 直接执行；不能绕过用户、宿主或项目的派工限制。

可直接在项目指令中维护以下偏好（这是说明，不是可由 CLI 自动加载的配置文件）：

```text
主 Agent：gemini-neon（宿主实际模型标识及可用性待确认）
子 Agent：gpt-sol（实现、常规调查）；gpt-terra（视觉或界面检查）
选择依据：以宿主提供的实际能力、工具和任务要求为准，不满足时另选可用模型。
```

上述任务映射是示例，不是能力保证；主 Agent 与子 Agent 的工作环境和数据可见范围须分别确认。

### 实际调用与记录

并行不要求跨模型。宿主只支持同模型子 Agent 时按可用模型派工；指定模型身份是必要条件时，若不可用则等待用户选择。跨机器工作要明确文件与结果如何传递，核实目标工具可用，并遵守数据与费用授权。

记录宿主实际返回的 Agent/模型标识、工具、运行状态、命令与输出。区分已派工、已返回和已验收；角色说明、计划或模拟输出不是执行证据。

本协作层的可编辑流程源与 SVG 分别见仓库 `docs/multi-llm-workflow.json` 和 `docs/multi-llm-workflow.svg`；它们描述规则，不表示已实际调用模型。项目业务产物和实际调用记录沿用原有账本，不新建平行状态源。
<!-- vibe:multi-llm-contract:end -->
