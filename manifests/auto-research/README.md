# Auto-Research Manifest

面向自动化学术研究的独立 manifest 包。

## 场景

整合研究编排、证据审查、图表生成与中英文论文写作规则，并用版本化 Writing Plan 连接研究结果与节点级写作：
- **intuit-to-idea** — 直觉成题：AI 一次提出一个具体问题，沿用户真实判断形成研究机制，再核对相关工作与可行性；按需调用，不替换自主发现
- **aris** — 研究编排框架（文献调研、想法发现、实验规划、论文写作）
- **paper-review** — 证据驱动的 ML/AI 论文评审与投稿前自审（由根目录 `skills/paper-review` Git 子模块管理）
- **paperreview** — 自动论文评审（4 轮自主评审循环、数值声明校验、引用校验）
- **p-accept** — 与目标会议历史录用论文做匿名比较，独立于 PaperReview。模板安装技能说明，首次使用按 `.agents/skills/p-accept/SKILL.md` 配置 [上游引擎](https://github.com/mikutyan4/P-Accept)。示例：“用 P-Accept 对标 ICLR 2027，评估 draft.pdf。”
- **autofigure** — 自动图表生成（确定性 SVG 架构图、AI 插图、数据驱动图表）
- **nature-figure** — `skills/nature-skills` 上游子模块中的 Nature 级论文绘图技能，依赖同仓库 `nature-shared`；用于高质量数据图、多面板结果图和 venue-aware figure QA
- **anti-defensive-writing** — 中英文 anti-defensive writing skill，作为可选写作审计器，按需单独获取，默认安装不包含
- **z-humanizer** — `mine/z-humanizer` 的中英文 academic/journal/conference humanization，先接入 research 写作节点

## 使用方式

```bash
# 初始化到目标研究项目
./scripts/init-auto-research.sh /path/to/your/research-project
```

## 直觉成题与 Idea 工作流

通过 `vibe init auto-research <target>` 或 `vibe add manifest auto-research <target>` 安装时，`skills.txt` 会将完整的 `intuit-to-idea` skill 安装到目标项目的 `.agents/skills/`。直接运行 shell 初始化器只复制 manifest 资源，依赖 skills 应由 vibe 安装。

仅有研究方向、希望通过问答发展直觉时，可以这样开始：

```text
$intuit-to-idea 我想研究程序分析，但还没有具体想法。请给出具体情境，每次问一个关键问题，并沿我的回答继续。
```

需要自主发现或批量候选时仍使用 `aris/idea-discovery`。既有假设直接延续；两条路线均需完成文献、机制与可行性核验，并经过现有方案确认门。完整交接见 [接入说明](references/intuit-to-idea.md)。

- [Idea 工作流 SVG](references/idea-workflow.svg) / [可编辑 JSON 源](references/idea-workflow.json)
- [随包渲染器](scripts/render_idea_workflow.py)：复用仓库标准库渲染器，不依赖模型、网络或额外 Python 包。

从本 manifest 根目录或安装后的研究项目根目录运行：

```bash
python3 scripts/render_idea_workflow.py --source references/idea-workflow.json --output references/idea-workflow.svg
python3 scripts/render_idea_workflow.py --source references/idea-workflow.json --output references/idea-workflow.svg --check
```

此图仅描述 Idea 子流程规则，不表示科研阶段已完成、文献已核验或用户已批准。完整生命周期仍以 `lifecycle/defaults.json` 为准。

## 研究 Wiki 与证据回写

用 ARIS Wiki 复用论文、想法和失败经验；用 [证据索引](references/research-wiki.md) 在现有研究检查点回写主张范围、原件定位和负结果。可在模板或项目根目录直接校验并查询随包的合成示例：

```bash
python3 scripts/research_wiki.py --ledger templates/RESEARCH_WIKI_LEDGER.json.example check
python3 scripts/research_wiki.py --ledger templates/RESEARCH_WIKI_LEDGER.json.example query --relation contradicts retry
```

[证据回写工作流 SVG](references/research-wiki-workflow.svg) · [可编辑源](references/research-wiki-workflow.json)。Wiki 不替代原始证据、Writing Plan 和投稿引用审查。

## Idea 验证与迭代记录

关键词相近只表示相关，判定“已做过”还要核对研究思路、机制与关键方法是否高度重合。部分实验不佳或 method 失败也不等于完整 idea 无效：逐 claim 记录已测范围、缺项和有效反证；允许按预设决定性条件提前停止，或因资源暂停，但结论严格限定范围。

从 [Idea 验证契约](references/idea-validation.md) 开始，将最相近工作对照写入既有 `NOVELTY.md`，将失败层次、思想启迪与后续验证写入 `FAILURE_ANALYSIS.md`；模板见 [新颖性对照](templates/NOVELTY.md.example) 和 [失败分析](templates/FAILURE_ANALYSIS.md.example)。每轮迭代重新核对已确认目标、方法/claim 版本、源证据和 checkpoint，记录语义 diff，防止多次修改后的上下文腐蚀。旧项目需显式合并阶段契约，更新模板不自动迁移运行记录。

[验证与迭代工作流 SVG](references/validation-workflow.svg) / [可编辑 JSON](references/validation-workflow.json)，复用随包渲染器：

```bash
python3 scripts/render_idea_workflow.py --source references/validation-workflow.json --output references/validation-workflow.svg
python3 scripts/render_idea_workflow.py --source references/validation-workflow.json --output references/validation-workflow.svg --check
```

## 快速开始

1. 在每次制定研究、实验或论文计划前调用 `grill-me`；也可在任意阶段直接调用
2. 创建一个研究方向 issue
3. 运行 `aris/research-pipeline "topic"` 启动全流程
4. 大纲确定后初始化计划：`uv run scripts/writing_plan.py init --outline PAPER_OUTLINE.md --output .auto-research/writing-plan.yaml`
5. 依次运行 `validate`、`resolve`、`render`，仅将 resolved node plan 交给 writer
6. 在计划中选择 `venue.profile`，刷新官方 author guide/CFP 和 `checked_at`
7. 按 `writing/figure-types.yaml` 为架构图、流程图、对比图、消融图、曲线、热力图、定性图和概念图创建 figure node
8. 写作后运行 `review`，只局部修订未通过节点，再运行 `aris/auto-review-loop`
9. 需要投稿前自审时调用 `paper-review`，将问题绑定到论文中的表格、公式、实验设置或引用
10. 投稿前完整评审默认并行启动 `paper-review`、`academic-paper-reviewer` 与 gptweb review 三路独立 reviewer；每路直接读取原始论文及附录。已知目标 venue 时，提供官方 reviewer-guidelines，保存 venue 要求快照并按其 rubric 特异化评审；无官方评分量表时不虚构 venue 分数。见 [`references/multi-review.md`](references/multi-review.md)
11. 按 `CLAUDE.md` 的图表路由选择 `nature-figure`、`aris/figure-spec`、`aris/paper-figure` 或 `aris/paper-illustration`；Nature 级数据图、多面板结果图和 venue-aware QA 优先读取 `nature-figure`
12. 论文正文使用官方 venue LaTeX 模板；锁定 `.cls`/`.sty`/字体/参考文献/table/figure styles，不修改模板样式文件
13. 正文和正文图表不展示 95% CI；保留计算和记录，需对外呈现时放附录或补充材料
14. 先运行 `mine/z-humanizer` 的中英文 research 写作路由；需要时再运行 `anti-defensive-writing` 的中英文审计目录

完整写作顺序：

`research → outline → plan-writing → validate → resolve → render-plan → approval-gates → write → review → revise`

字段、继承、稳定 ID、审批哈希和迁移说明见 [`writing/README.md`](writing/README.md)。
投稿要求和图生成规则见 [`references/venue-requirements.md`](references/venue-requirements.md)。
`nature-figure` 随根目录 `skills/nature-skills` Git 子模块提供；更新时保留整个子模块，以满足 `nature-shared` 等相对资源依赖。
写作默认规则、LaTeX 模板锁定和中英文 skill 接入见 [`references/research-writing-rules.md`](references/research-writing-rules.md)。

## 全生命周期运行契约

从启动到录用使用三层科研阶段树，而非仅实验阶段。权威流程见 `references/research-lifecycle.md`，检查点/Git/模型规则见 `references/lifecycle-runtime.md`，实验设计与自动统计见 `references/experiment-execution.md`。这三份契约优先于简化流水线示意。

项目首次启用：`python3 scripts/research_workflow.py init`。模型角色默认：研究与论文审稿 agent gpt-6.2-sol medium、规划 GPT-6.1 Sol high、执行 Opus 5.5 high、写作 Opus 5.5 high；显式核验实际宿主绑定。实验默认 seeds=[42]。baseline 必须联网检索；消融在执行前完成覆盖矩阵；预算审批后由已有 aris 后端自动执行。

### paper-review 子模块

根目录 `skills/paper-review/` 是上游仓库的完整 checkout，不复制或改写其中的 `SKILL.md` 与参考资料。首次获取或更新：

```bash
git submodule update --init -- skills/paper-review
vibe update
```

`vibe list skills` 会递归发现该 skill；`vibe update` 会把它纳入批量更新。评审产物应写入研究项目的 `outputs/`，不要写回子模块目录。

### ARIS 依赖与工具定位

默认依赖使用 `aris/skills/<名称>` 精确路径，安装目录名称为 `aris-skills-<名称>`，避免与 ARIS 的其他宿主版本同名冲突。Skill 的前置元数据名称仍以随包 `SKILL.md` 为准，具体调用方式取决于 AI 宿主；可查看 `.agents/skills/aris-skills-<名称>/SKILL.md`。这些依赖要求本仓库已按项目配置初始化 ARIS 子模块；安装只复制 Skill，不启动实验或安装 ARIS 的运行工具。Skill 若需要上游 `tools/` 辅助脚本，按 ARIS 约定将 `ARIS_REPO` 指向实际可访问的 `skills/aris` checkout，或按其说明配置工具路径；不同宿主分别确认该路径可访问。

### 可选写作审计器

`anti-defensive-writing` 是可选外部审计器，不属于默认必需依赖。本仓库没有该路径的 Git 子模块；需要时，在项目外单独克隆上游，按段落语言读取其 `skills/anti-defensive-writing/SKILL.md` 或 `skills/anti-defensive-writing-en/SKILL.md`，并按实际本地路径调整 Writing Plan。默认不开启自动改写：

```bash
git clone https://github.com/Adkid-Zephyr/anti-defensive-writing-Skill.git /path/to/anti-defensive-writing
```

使用实际目标路径替换命令中的 `/path/to/anti-defensive-writing`；勿覆盖已有目录。审计不代替证据审查，不擅自扩张结论或删除合理局限。

内部工具：research_workflow.py 的 init/status/route/checkpoint/resume；experiment_stats.py 的 design-review/expand/gate/summarize。不新增 vibe 公共命令。每个阶段事件 Git 留档，中间规划与日志持续保存；投稿回执、评审、返修、转投及录用记录纳入同一周期。初始化只安装资源，不启动云资源、模型或正式投稿。


## Harness 人机交互与预算试点

[交互契约与命令](references/human-interaction.md)说明宿主提问、真实回答来源、预算绑定、等待与恢复。新设置显式启用 `budget-decision-v1`；旧项目保持原语义，迁移需重新冻结矩阵和批准。此机制复用原审批/阶段账本，不增加后台调度器，也不直接运行实验。

- [预算交互 SVG](references/budget-workflow.svg) / [可编辑源](references/budget-workflow.json)
- 复用已有 `scripts/render_idea_workflow.py`；模板与安装后项目根目录的再生成/检查命令：

```bash
python3 scripts/render_idea_workflow.py --source references/budget-workflow.json --output references/budget-workflow.svg
python3 scripts/render_idea_workflow.py --source references/budget-workflow.json --output references/budget-workflow.svg --check
```

## 论文图表自动交付

开始写作时自动规划动机图、方法总览图、数据图、分析图、数据表、分析表和方法效果预览。概念图优先使用用户参考，未提供则自动寻找公开论文图；结果图表和效果对比只用真实证据。见[执行与验收](references/visual-assets.md)、[流程 SVG](references/visual-assets-workflow.svg)和[可编辑流程源](references/visual-assets-workflow.json)。

在模板目录或安装后的项目根目录运行：

```bash
python3 scripts/render_idea_workflow.py --source references/visual-assets-workflow.json --output references/visual-assets-workflow.svg
python3 scripts/render_idea_workflow.py --source references/visual-assets-workflow.json --output references/visual-assets-workflow.svg --check
```

会议 30 篇、期刊 50 篇的正文引用下限见[引用数量门禁](references/venue-requirements.md#引用数量门禁)和[流程图](references/citation-workflow.svg)。
