---
name: omnidraw
description: "Route visualization and drawing tasks by purpose, input data, and delivery format: HTML explanations, static or interactive charts, dashboards, scientific figures, flows, knowledge networks, maps, and illustrations. Preserve requested formats and use only the capabilities needed for the selected scene."
---

# Omnidraw

Routes drawing requests to the right sub-skill based on **what you need** and **what scenario you're in**.

![Omnidraw 工作流：按图意路由、保留图源、审阅并迭代](assets/workflow.svg)

[可编辑 Mermaid 图源](assets/workflow.mmd)。流程图展示本技能的路由与审阅闭环。

## 先判断图意，再找参考和制作工具

1. 先从用户输入提炼**要传达的事实／任务、受众和媒介**，区分真实数据、概念关系、地理或网络数据、插画、交互应用；复杂图按 panel 分开，不把混合数据图和架构图当成一个图型。读取用户已有材料与参考，保留指定工具、数据来源、语言、格式与可编辑要求。影响正确性且无法推断的信息才询问。
2. 先区分**结构、关系与过程**：结构回答有什么、怎样组成或布局；过程回答先后步骤。基金申请书中的研究内容结构、设备实物结构与技术路线是不同图意，不因“基金”默认流程或生成模型；结构图只为材料支持的依赖、流向或作用画方向箭头。再确定每部分的约束和输出：实测数值用可复现代码；结构按内容选择可编辑矢量或合适示意工具；交互图与仪表盘区分。纸张、版面或领域本身不足以决定工具。缺失真实内容或数据时保留缺口；示例只在明确允许时使用且标注模拟。
3. **先看用户提供的参考**；没有时按用途、领域、图型、版面与输出介质选择可访问的同类参考，而不是固定套某个图库。阅读参考后记录来源和选取理由，只借鉴视觉编码、布局和层级；科学结论、标签、坐标、箭头与数值来自用户材料，不从风格参考推断数据。未查阅就标注未查阅；用户禁止联网或素材外发时遵循限制。
4. 按当前环境检查候选工具、访问与所需可编辑输出；用户明确要求的工具优先，不因偏好静默替换。先用草图或结构校验匹配事实，再制作、按输出媒介实际审阅并修复；缺工具或格式能力时报告具体缺口，不把静态图称为可交互、截图称为原生可编辑。需组合路线时给每一部分独立指定工具和数据来源。

[场景决策与参考选择](references/visualization-scenarios.md#先判定再制图)提供具体对照。基金结构图、技术路线和实际尺寸的美观验收，按需读取[基金图示判别与审美](references/grant-figures.md)。可选的 `scripts/route_scene.py` 接受 AI 已判断好的结构化图型和交付约束，输出候选路线；它不理解自然语言、不搜索参考、不检测工具或生成图片，不能把候选当作已完成的选型与验证。

## 设计前置约束

**Avoid unnecessary secondary labels and descriptions. Let the layout do the explaining.** 本约束适用于所有子技能，直接调用子技能也生效；保留必要标签、单位、来源与科学限定。

生成或重绘前先读随包的 [UI 设计约束](references/ui-design.md)，按 vibe-coding 的 UI 设计规则组织信息、文案、视觉 token 与验收。先明确读者、主要任务和结果；用布局解释关系，不默认等权卡片，不堆无必要副标签与重复说明。将本次设计约束带入所选子技能及最终审阅，覆盖模板的装饰性默认值；保留科学语义、数据、必要标签与用户指定格式。静态图和交互页面分别按实际尺寸或任务验收，不为绘图强制安装整套前端依赖。

## 安装后的路由与办公配图

- 先读本技能内所选子目录的 `SKILL.md`；例如 `mermaid/` 的语法与模板可独立使用。仅检查本次路线需要的工具，不要求初始化全部上游子模块。
- 文中 `../../skills/...` 链接是**源码仓库内的可选上游参考**。安装到项目后，先按技能名发现当前可用的已安装 skill（如 `ccf-visual-composer`），再读取其真实路径；不沿用失效的仓库相对路径，不把缺少可选上游当成全部绘图路线不可用。
- 办公配图统一从 Omnidraw 分流：确定为步骤流程的说明可选本地 Mermaid；结构与需要精确布局的图优先检查合适的可编辑矢量路线；插画/照片选可用图像工具；真实数据图选 matplotlib。文字、单位、来源、图意和视觉一致性均需审阅，问题回到制作路线修复。
- 保留可编辑图源、预览、题注/替代文本和来源；文档角色负责嵌入原生办公文件。表格内容、合计与单位交给当前可用的 `omnisheet` 技能，避免把可编辑表格当成配图截图。

## 按场景选择可视化

先读 [场景选择与安装说明](references/visualization-scenarios.md)，再按需读取具体技能；不要把所有请求都交给同一种输出形式。

- 架构、变更或方案讲解：先确认交付介质。需要网页讲解时可选 Visual Explainer；Markdown 流程、时序、状态与小关系图可选本地 Mermaid；指定可编辑办公文件时选实际可用的原生路线。
- 数据与统计 → Matplotlib/Seaborn；交互图 → scientific-visualization 的 Plotly 路线；多视图、KPI 和联动筛选应用 → creating-dashboards。
- 论文图 → scientific-visualization 与 CCFA 各司数据/方法图；带实际边表和图算法的知识网络 → NetworkX；空间数据 → GeoPandas。
- 保留用户指定的工具、数据来源、格式与现有项目栈。按目标项目真实安装记录解析可选技能；缺某一能力不强制安装全部来源。场景表、准确 id_path、组合方式与交付验收统一维护在上述说明中。

## Sub-Skills

| Sub-Skill | Best For | Deps |
|-----------|----------|------|
| [mermaid](mermaid/SKILL.md) | Sequence, ERD, Gantt, git, mindmap, state, quick markdown | 本地语法可直接使用；渲染器按环境选择，上游 Pretty-mermaid-skills 可选 |
| [gpt-image-2](gpt-image-2/SKILL.md) | Illustrations, concept art, logos, photos | 当前宿主提供的图像工具，或经核验的 API 凭据 |
| [nano-banana](nano-banana/SKILL.md) | Photos, concept art, fast iteration (fal-ai v1/v2) | fal-ai MCP |
| [plantuml](plantuml/SKILL.md) | UML (class, use case, activity, component, deployment) | None |
| [matplotlib](matplotlib/SKILL.md) | Data charts, publication figures, statistical plots | Python |
| [canvas-design](canvas-design/SKILL.md) | Posters, design artifacts | canvas-design skill |
| [scientific-schematics](scientific-schematics/SKILL.md) | Publication schematics, mechanism diagrams | scientific MCP |
| [ccf-visual-composer](../../skills/CCFA-Skills/ccf-visual-composer/SKILL.md) | CCF-A paper figures, visual tables, method/architecture diagrams, and editable reconstruction | CCFA-Skills; GPT Image 2 by default, pure SVG on request |

**Bundled routes:** Draw.io and Excalidraw are not bundled Omnidraw generators. When the user explicitly requests either, inspect whether that tool is actually available and preserve the request; do not claim the bundled skill can generate it. For scientific figures, classify the figure first and route via the ccf-visual-composer visual contract; use Mermaid/PlantUML for text-native diagrams, Matplotlib for data, and image-generation plus figure2pptx reconstruction for explanatory illustrations where appropriate.

## 科研主图参考图

当任务是 CS/ML 论文的 Figure 1、teaser、方法总览或图形摘要时，先按信息与受众判定图型，再按需读取随包的 [科研主图构图参考](references/academic-figure-craft.md)；其中范式只是候选，不是图型或风格的强制分类。可在用户允许联网且缺合适参考时，按图型（`framework`、`pipeline`、`architecture`、`conceptual`、`teaser`、`taxonomy`）检索 [Top-Conf Figure Gallery 在线画廊](https://qwdwqfwq.github.io/topconf-paper-figure-gallery/)；[仓库与数据说明](https://github.com/qwdwqfwq/topconf-paper-figure-gallery)。它是**版式参考库**，不是科学内容来源或默认绘图引擎。

从参考图仅提炼布局、元素组织、配色和视觉层级，形成可核对的视觉契约；科学对象、箭头关系、标签和数值必须来自当前论文材料。然后根据语义精度、可编辑性和可用工具选择矢量、代码或图像生成路线；需要图像生成时才按领域 × 图型 × 目标模型编译绘图 prompt，需要可编辑 PPTX 时再交给 figure2pptx 重建。避免跨图型混用参考图，也不要照搬单张参考图的内容或构图。

**科研主图文字与灰度验收规则：**对适合图像生成的图先列出图内实际需要的短标签白名单，生成提示词时明确要求只呈现这些标签。避免无语义的均质马卡龙卡片和装饰性平铺；确有同等关系时可等权布局。不要用小号灰字、灰色横线、模糊段落或伪文字来填充文档卡片、输入框、输出框；无文字内容的区域保留留白或使用有语义的图形符号。需要灰度验收且已有 PNG 时运行 `python3 scripts/grayscale_check.py <figure.png>` 生成彩色/黑白灰度并排图；其他格式使用合适的等效预览，逐区检查去色后的明度层级、拓扑连线与白名单文字，若出现灰度一片死灰、断线或占位文字，必须局部修图或重建后再交付。

## 数据统计图参考与复现

数据驱动的统计图、复合多面板图，优先使用可执行绘图代码，而不是图像生成模型。参考 [NaturePanelForge 仓库](https://github.com/littlepeachs/NaturePanelForge)、[Gallery 画廊](https://uu543493-83c1-74a94416.nma1.seetacloud.com:8448/) 和 [项目主页](https://littlepeachs.github.io/NaturePanelForge/)；其 `codex-panel-reproduce` 路线适合将**已有目标 panel 图像**重建为可编辑的 Python/Matplotlib 代码，并通过渲染、对照审查和迭代改进结果。

先区分两种任务：**复现已有 panel** → 参考 NaturePanelForge 的 panel-to-code 流程；**用用户数据制作新图** → 参考同类图的布局、编码与排版，用 [matplotlib](matplotlib/SKILL.md) 从实际数据绘制。多面板图先分解图型、坐标、图例、单位和面板关系，再分别生成并组合；不得从参考图推测或填造原始数据、误差线或显著性结果。

## Scenario Dispatch

### 专利附图
→ 先核对技术交底和目标专利格式；可用时读取 chinese-patent-drawer。按图意选可编辑线图或流程图，数据部分用 [matplotlib](matplotlib/SKILL.md)，不默认套学术论文风格。

### 学术论文图 — English (IEEE/ACM/Elsevier/Springer)
→ [mermaid](mermaid/SKILL.md) (序列图)
→ [matplotlib](matplotlib/SKILL.md) (数据图, 300 DPI, serif)
→ [scientific-schematics](scientific-schematics/SKILL.md) (机制图)
→ [ccf-visual-composer](../../skills/CCFA-Skills/ccf-visual-composer/SKILL.md) (方法架构、流程、图形摘要、视觉表格；可编辑 SVG/PDF/PPTX)

### 学术论文图 — 中文 (中国科学/计算机学报/软件学报)
→ [matplotlib](matplotlib/SKILL.md) (数据图, 中文标签)
→ [ccf-visual-composer](../../skills/CCFA-Skills/ccf-visual-composer/SKILL.md) (中文/中英方法图、科研示意图与图形摘要)

### 基金申请书：研究结构 / 技术路线 / 设备结构
→ 先读 [基金图示判别与审美](references/grant-figures.md)。根据研究内容、设备组成或阶段顺序选择图型；基金正文图应呈现有依据的研究对象、问题及关系，不用演示文稿式标题和空泛卡片代替内容。混合需求按面板分别构图。

### 技术架构图
→ [mermaid](mermaid/SKILL.md) (C4, 文档内结构图)；完整网页讲解/对比则用 Visual Explainer，见 [场景选择](references/visualization-scenarios.md)

### 流程/逻辑图
→ [mermaid](mermaid/SKILL.md) (快速内联)

### 交互式图表与仪表盘
→ Plotly 图表使用 scientific-visualization；多视图筛选和 KPI 页面使用 creating-dashboards。两者不等同于 HTML 图解，见 [准确来源与交付要求](references/visualization-scenarios.md)。

### 知识图谱与地图
→ 概念关系可用本地 Mermaid；真实边表与图分析选择 NetworkX，空间数据选择 GeoPandas，见 [场景选择](references/visualization-scenarios.md)。

### 数据图表
→ NaturePanelForge（已有 panel 的代码复现与审查）；[matplotlib](matplotlib/SKILL.md)（以实际数据绘制新图，发表级）
→ Seaborn 用于探索性统计；交互需求走 Plotly 路线，不以 Mermaid 或静态图片代替真实数据交互。

### 演示文稿 / Pitch Deck
→ [nano-banana](nano-banana/SKILL.md) (v2, 16:9 hero images)
→ [gpt-image-2](gpt-image-2/SKILL.md) (概念插图)
→ ccf-visual-composer（按需进行可编辑重建） (科研架构图；先判图型，再生成并重建)
→ [matplotlib](matplotlib/SKILL.md) (数据 chart slides)

### 照片 / 真实感图像
→ [nano-banana](nano-banana/SKILL.md) (v2, best quality)
→ [gpt-image-2](gpt-image-2/SKILL.md) (detailed prompt following)

### 概念艺术 / 插画
→ [gpt-image-2](gpt-image-2/SKILL.md) (详细提示词跟随)
→ [nano-banana](nano-banana/SKILL.md) (v2, 快速视觉探索)

### UML 建模
→ [plantuml](plantuml/SKILL.md) (类图/用例/组件/部署)
→ [mermaid](mermaid/SKILL.md) (序列/状态)

### 可编辑交付
→ figure2pptx（将科研图重建为可编辑 PPTX）

### 手绘 / 白板风格
→ [canvas-design](canvas-design/SKILL.md) (设计稿) 或 image-generation 草图路线

### 海报 / 设计产物
→ [canvas-design](canvas-design/SKILL.md) (design-focused)
→ [gpt-image-2](gpt-image-2/SKILL.md) (视觉概念生成)

### 科研示意图
→ [scientific-schematics](scientific-schematics/SKILL.md) (发表级)
→ [ccf-visual-composer](../../skills/CCFA-Skills/ccf-visual-composer/SKILL.md) (视觉契约、审美稿、渲染质检与可编辑重建)

### 快速内联 (Markdown)
→ [mermaid](mermaid/SKILL.md) (零设置, GitHub/Notion/Obsidian 原生渲染)

## Routing Matrix

### Diagrams

| Intent | Primary | Fallback |
|--------|---------|----------|
| Structure / composition | 按关系与媒介选择可编辑矢量路线 | 根据工具能力选择，核对结构 |
| Flowchart / process | [mermaid](mermaid/SKILL.md) | [plantuml](plantuml/SKILL.md) |
| System architecture | ccf-visual-composer（按需进行可编辑重建） (scientific) | [mermaid](mermaid/SKILL.md) (C4) |
| Network topology | Mermaid / PlantUML | — |
| Cloud (AWS/GCP/Azure) | Mermaid / PlantUML | — |
| Sequence diagram | [mermaid](mermaid/SKILL.md) | [plantuml](plantuml/SKILL.md) |
| UML class / use case | [plantuml](plantuml/SKILL.md) | [mermaid](mermaid/SKILL.md) |
| UML activity / component / deployment | [plantuml](plantuml/SKILL.md) | [mermaid](mermaid/SKILL.md) |
| State machine | [mermaid](mermaid/SKILL.md) | [plantuml](plantuml/SKILL.md) |
| ER diagram | [mermaid](mermaid/SKILL.md) (ERD) | [mermaid](mermaid/SKILL.md) |
| Gantt / timeline | [mermaid](mermaid/SKILL.md) | [mermaid](mermaid/SKILL.md) |
| Pie / simple chart | [mermaid](mermaid/SKILL.md) | [matplotlib](matplotlib/SKILL.md) |
| Bar / line / scatter / heatmap | [matplotlib](matplotlib/SKILL.md) | [mermaid](mermaid/SKILL.md) |
| Git branch graph | [mermaid](mermaid/SKILL.md) (git) | — |
| Mind map | [mermaid](mermaid/SKILL.md) (mindmap) | — |
| BPMN | 按实际可用的 BPMN 工具和目标格式选择 | Mermaid 只用于明确标注的近似说明，不代表完整 BPMN |
| Org chart | [mermaid](mermaid/SKILL.md) | 按实际可用的可编辑矢量路线 |
| Wireframe / sketch | [canvas-design](canvas-design/SKILL.md) | — |
| Infographic | [mermaid](mermaid/SKILL.md) | [canvas-design](canvas-design/SKILL.md) |

### Images

| Intent | Primary | Fallback |
|--------|---------|----------|
| Photo-realistic | [nano-banana](nano-banana/SKILL.md) (v2) | [gpt-image-2](gpt-image-2/SKILL.md) |
| Quick concept iteration | [nano-banana](nano-banana/SKILL.md) (v1) | [nano-banana](nano-banana/SKILL.md) (v2) |
| Illustration / concept art | [gpt-image-2](gpt-image-2/SKILL.md) | [nano-banana](nano-banana/SKILL.md) (v2) |
| Logo / icon | [gpt-image-2](gpt-image-2/SKILL.md) | [nano-banana](nano-banana/SKILL.md) (v2) |
| Poster / design | [canvas-design](canvas-design/SKILL.md) | [gpt-image-2](gpt-image-2/SKILL.md) |
| Scientific schematic | ccf-visual-composer（按需进行可编辑重建） | [scientific-schematics](scientific-schematics/SKILL.md) |
| Research illustration / graphical abstract | [ccf-visual-composer](../../skills/CCFA-Skills/ccf-visual-composer/SKILL.md) | [scientific-schematics](scientific-schematics/SKILL.md) |

> Full matrix with capability comparisons: [references/routing-matrix.md](references/routing-matrix.md)

## Multi-Tool Workflows

### Architecture → Visio Deliverable
VSDX conversion via Draw.io is no longer part of Omnidraw. Choose an available text-native or vector workflow.

### Paper Figure Pipeline
1. ccf-visual-composer → classify and compile architecture/pipeline figure prompt
2. figure2pptx → reconstruct editable figure when required
3. [matplotlib](matplotlib/SKILL.md) → results/data chart (300 DPI, serif)
4. Combine and render-check final deliverables

### CCFA Publication Visual Pipeline
1. [ccf-visual-composer](../../skills/CCFA-Skills/ccf-visual-composer/SKILL.md) → define the visual contract and content-fit topology
2. Choose an available raster or vector route based on the semantic precision and editable output required; inspect any raster draft
3. Verify labels, representations, operators, branches, merges, outputs, evidence boundaries, and paper-versus-presentation grammar
4. After the composition is accepted, reconstruct semantic SVG/vector PDF/editable PPTX and run render QA

### Presentation Deck
1. Preserve the user’s native deck and editability requirements; inspect actual presentation tools.
2. Use a science diagram or image tool only for panels that need one.
3. Use reproducible plotting for data charts, and preserve the source data and chart files.
4. Compose and review the actual requested slide output; do not substitute a screenshot for editable objects.

### Image Iteration
1. Inspect the user-provided reference and select an available image tool.
2. Generate the requested draft and compare composition, labels and meaning with the brief.
3. Edit the existing draft when revisions are needed; do not silently switch providers or model versions.

## Best Practices

1. **Scenario first** — patent? paper? presentation? The scenario drives tool choice.
2. **Prefer zero-dependency** when quality equivalent (Mermaid > Draw.io for quick flows)
3. **Check the actual environment** — verify image tools, model availability and cost before choosing; do not assume a provider or version is configured
4. **Editable layout** — use the selected text-native or vector workflow, preserve the source, and review the rendered geometry
5. **Match constraints** — UML → PlantUML where supported, data → reproducible plotting, images → a capable available image tool
6. **Be specific** — name output format, resolution, color/B&W, target venue
7. **Iterate** — generate draft, review, refine (especially for images)

## Template Reference

- [references/academic-figure-craft.md](references/academic-figure-craft.md) — 去 AI 味核心公理、2022–2025 顶会 Best Paper 五大视觉范式、GPT-Image 白名单编译与黑白灰度验收协议
- [scripts/grayscale_check.py](scripts/grayscale_check.py) — 一键生成论文图彩色/黑白灰度并排验收图与明度分布摘要
- [references/visualization-scenarios.md](references/visualization-scenarios.md) — Scene selection, exact install identifiers, optional dependency boundaries, and combined delivery
- [references/routing-matrix.md](references/routing-matrix.md) — Full 50+ row decision table with tool capability comparison
- [templates/scenario-prompts.md](templates/scenario-prompts.md) — Copy-paste dispatch prompts for 15+ scenarios
- Each sub-skill's `SKILL.md` for per-tool quick starts and templates
