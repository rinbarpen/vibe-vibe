# Research Writing Rules / 科研写作规则

这份规则是 `auto-research` 的机器可读 `writing_policy` 的操作说明。当前优先
接入 `research` 场景，正文默认使用 LaTeX；中文和英文写作使用同一组门禁，语言
相关内容由对应 skill 路由。

## 1. 默认写作策略 / Defaults

| Rule | 中文 | English |
|---|---|---|
| Uncertainty | 正文（含摘要、图、表和图注）不展示 95% CI。确需展示时仅放附录或补充材料，并在 Writing Plan 记录理由。 | Keep 95% CIs out of the main manuscript, including the abstract, figures, tables and captions. If needed, report them in the appendix or supplement and record why in the Writing Plan. |
| Defensive writing | 默认关闭防御性写作。不要为了“显得严谨”主动堆叠自我削弱、无关限制或失败维度；主张必须与证据边界一致。 | Defensive writing is disabled by default. Do not add self-undermining caveats, irrelevant limitations, or losing dimensions merely to sound cautious; keep every claim within its evidence boundary. |
| Humanization | 草稿形成后接入 `z-humanizer`，中文/英文按段落路由到 academic、journal 或 conference 域。 | Run `z-humanizer` after a draft exists, routing Chinese/English paragraphs to the academic, journal, or conference domain. |
| Source of truth | 期刊/会议官方投稿要求和官方模板优先于通用 profile。 | Official venue requirements and the official template take precedence over generic profiles. |

此规则只约束展示位置，不改统计方案、原始结果、区间估计或结论边界。若官方要求必须在正文展示，先记录冲突并请作者决策，不自动加入正文。

### 论文与内部记录的边界

论文及附录、补充材料只交代实际使用的 checkpoint（名称、公开版本或用于定位的 epoch/step，以及必要的选用标准）。不展示 checkpoint 时间线、内部评审信息、任何哈希或前缀、Git revision、内部运行/归档/回放标签和精确运行时间（含 UTC 时间戳）；内部证据原样保留。
例如，论文可写“采用验证集准确率最高的 checkpoint（第 40 个 epoch）”，
无需列出保存、重试、切换或审批的经过。把审稿意见和内部讨论转化为论文事实、
证据和清楚的表述，不提内部 reviewer、评分、意见、审查报告或过程决策。
文件完整性校验仍在内部 manifest 执行；论文及公开补充材料只说明读者所需的
模型版本、使用条件和复现步骤。检查流程见[论文交付边界](venue-requirements.md#论文与内部记录的边界)。

可保留公开模型或软件名称、公开发行版本、精度、评估参数、样本选择规则和读者可执行的复现步骤；
把随机种子、样本数等属于实验设计的参数与内部追踪标识区分开。若选样按预先确定的
确定性排序执行，论文应说明分层、保留比例和排序规则可在公开复现代码中找到；
无需在文中展示内部排序标签、哈希实现名称、原始字符串或摘要。类别标签、图表编号、
不可见的 LaTeX 交叉引用键和科学上相关的普通日期不属于内部元数据。

## 2. Skill 接入 / Skill integration

### Anti-defensive writing

上游仓库提供中英文两个可选审计 Skill；下列路径相对于单独获取的上游 checkout，并非本项目安装路径：

- 中文：`skills/anti-defensive-writing/SKILL.md`
- English: `skills/anti-defensive-writing-en/SKILL.md`
- Upstream: <https://github.com/Adkid-Zephyr/anti-defensive-writing-Skill>

需要时先克隆到项目外的独立目录（目标目录不存在时）：

```bash
git clone https://github.com/Adkid-Zephyr/anti-defensive-writing-Skill.git /path/to/anti-defensive-writing
```

将路径替换为实际 checkout；具体宿主的 Skill 安装与启用方式按宿主约定处理。

在研究场景中，该 skill 是**可选审计器**而不是自动改写器。只有 Writing Plan
明确打开 `defensive_writing.audit: true` 时才运行；审计报告记录命中的句子、主张
范围和对应证据，不自动扩张结论，也不把“限制”删掉来制造过度自信的表述。

### z-humanizer

仓库内置 `mine/z-humanizer/SKILL.md`，已接入 research 写作节点。它负责检测和
修正模板化、机械化或领域不匹配的表达，同时保留事实、数字、引用 key、代码、URL
和术语。默认路由：

```text
研究材料/结果 → LaTeX 草稿 → anti-defensive audit（可选）
→ z-humanizer（zh/en，academic/journal/conference）
→ paper-review → venue/template compliance
```

`z-humanizer` 不负责决定研究主张是否成立；证据边界、统计方案和官方投稿要求分别
由研究审查、统计审计和 venue gate 负责。

## 3. LaTeX 与模板锁定 / LaTeX and template lock

1. 先解析官方投稿要求，登记 `source_url`、`checked_at`、venue、年份/版本、匿名
   规则、页数、文件清单、编译命令、图表格式与尺寸。
2. 获取官方 LaTeX 模板，将模板文件写入只读基线清单
   `.auto-research/writing/latex/template-manifest.json`，至少包含路径、sha256、
   来源和版本。
3. `*.cls`、`*.sty`、模板自带字体/布局/参考文献样式和模板 table/figure style
   文件视为 immutable。论文只能在模板允许的接口内设置内容、数据、caption、label
   和必要的 metadata；不通过改 style 文件解决排版问题。
4. 缺少文件时记录 `missing_required_file`；不要用自制 style 替代官方 style。需要
   自定义宏时放在项目自己的 `macros.tex`，并在模板兼容性检查中登记。
5. 编译至少执行官方推荐命令，并保存完整 stdout/stderr、退出状态、引擎版本和
   生成 PDF 的 sha256 到 `.auto-research/writing/latex/compile.log` 与 manifest。
6. 投稿打包只从通过校验的 LaTeX 工作区生成，保留 `main.tex`、`.bib`、图、表、宏、
   模板清单、编译记录以及 venue 要求的补充文件。

### Minimum file contract / 最小文件契约

`writing_policy.latex_template.required_files` 是起点，不是对所有 venue 的固定清单。
实际清单由官方要求覆盖：

```text
main.tex
references.bib
figures/              # 若正文含图
tables/               # 若正文含表
macros.tex            # 仅在项目确实使用自定义宏时
supplement/           # 仅在 venue 要求或 Writing Plan 声明时
```

提交前必须同时通过：

- `venue_requirements`: 官方要求已锁定并可追溯；
- `template_integrity`: 模板 style 文件 sha256 未变化；
- `latex_compile`: 官方编译命令退出状态为 0；
- `artifact_completeness`: 实际必需文件齐全；
- `content_review`: `paper-review`、统计/引用审计和 `z-humanizer` 记录已归档。

## 4. Writing Plan 示例 / Example node policy

将以下内容合并到项目的 `.auto-research/writing-plan.yaml`，不要直接修改
`writing/venue-profiles.yaml` 来伪造某个 venue 的要求：

```yaml
scene: research
language: [zh, en]
writing_policy:
  engine: latex
  defensive_writing: false
  confidence_interval: supplement_only
  template:
    source_url: https://VENUE_OFFICIAL_TEMPLATE
    checked_at: YYYY-MM-DD
    style_files_immutable: true
    manifest: .auto-research/writing/latex/template-manifest.json
  skills:
    anti_defensive_writing:
      enabled: false
      zh: skills/anti-defensive-writing/SKILL.md
      en: skills/anti-defensive-writing-en/SKILL.md
    humanizer: mine/z-humanizer/SKILL.md
```

附录或补充材料确需展示区间时，在对应节点记录 estimator、level、seed/replicate 聚合方式和引用来源。正文图表不可用未标注的误差棒或阴影带变相展示 95% CI；如选用其他误差信息，明确其统计含义。
