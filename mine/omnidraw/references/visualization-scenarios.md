# 按场景选择可视化

**简体中文** | [English](visualization-scenarios_EN.md)

本页是 Omnidraw 的场景入口。先看用户要表达什么、真实输入是什么、交付到哪里，再选择能力；不是把每个任务转成 HTML，也不是把所有数据都画成流程图。用户指定的工具、格式与现有项目栈优先。

## 先判定再制图

先确定：读者要理解或完成什么；输入是实际数值、系统／科学关系、地理或网络数据，还是视觉概念；需表达比较、趋势、流程、结构还是氛围；交互、精确标签、输出与编辑性要求是什么。按每个面板分别判断，明确事实来源与缺失项，再选下方路线。用户的参考和工具优先；参考图不提供真实数据。

| 请求线索 | 首先判断 | 参考优先级与选择 | 制作与核验 |
| --- | --- | --- | --- |
| 用数据比较效果，要论文 PDF | 样本、指标、聚合与误差来自哪里 | 用户指定 → 同图型/统计编码的论文图；不借值 | matplotlib 等可执行绘图；核对坐标、单位、误差和投稿尺寸 |
| 基金研究内容结构图 | 组成、归属与并列关系是什么；不可把结构当顺序 | 用户正文/草图 → 同学科、同结构类型和版面的图 | 可编辑矢量或合适示意工具；核对关系并按正文嵌入尺寸审图 |
| 基金技术路线图 | 确认阶段、顺序、条件与输入输出 | 用户方案 → 同流程类型和读者用途的图 | Mermaid 或可编辑矢量；核对顺序、分支并按实际尺寸审图 |
| 论文一张方法图加结果图 | 方法关系和结果数据是两个独立 panel | 同领域同图型的用户参考或可靠论文图；只取版式 | 方法用可编辑矢量或科学示意工具；数据由代码生成，最后组合检查 |
| 工厂设备状态与报警看板 | 实际操作者、状态来源、刷新与错误恢复 | 用户现有产品/设计规范 → 同任务仪表盘；不套论文图库 | 根据现有栈制作可运行界面；检查真实/模拟数据、刷新、断网与状态 |
| 系统数据流放 Markdown | 节点、边界、方向是否可由输入确认 | 用户现有架构文档 → 同类型系统示意 | Mermaid 文本源；检查节点与箭头，实际渲染后再报告效果 |
| 已有论文 panel 要复现 | 是复现外观还是重建可编辑图；是否提供原始数据 | 用户提供的目标图优先；不以图像推断数值 | 按可编辑要求重建，缺数据则保留缺口，渲染后对照原图 |
| 客户指定工具和格式 | 是否有真实工具、许可与可编辑输出 | 用户指定参考与项目设计系统优先 | 使用可用的指定工具；缺能力明确报告，不擅自更换或交付截图充当原件 |

可选决策辅助器（由 AI 先判断 `--part`，不是自然语言分类器）：

```bash
# 基金研究内容结构：研究材料已具备；非流程图。
python3 scripts/route_scene.py --part structure --structure-kind research --content ready --data not-needed --format 'SVG + editable source'
# 技术路线是独立图意；结构和流程可用多个 --part 分别表达。
python3 scripts/route_scene.py --part process --content ready --data not-needed --format svg
python3 scripts/route_scene.py --part scientific --part data --data ready --format 'PDF + editable source' --scientific --user-reference
python3 scripts/route_scene.py --part data --data missing --format png
```

从 Omnidraw 技能目录运行；安装后脚本随技能分发。它只输出候选与参考筛选标准：`availability: not-checked`、`reference_status: not-searched-or-inspected` 是明确的未验证状态；数据或明确标记缺失的结构／流程内容退出 1，无效组合退出 2；`--content` 缺省为 `unknown`，须先核对材料，不能视为已具备。不要把此输出说成已实际调用工具或查看参考。需要用户数据、实际联网参考、第三方工具、原生 PPTX 或外部服务时，按用户授权和目标环境分别处理。

基金图的结构子类型、箭头、参考与美观验收，见 [基金图示判别与审美](grant-figures.md)。

## 选择制作路线

| 场景与判据 | 采用的能力 / 规范 Skill id_path | 交付与检查 |
| --- | --- | --- |
| 架构讲解、代码差异、方案对比、项目回顾，读者需要浏览完整说明 | `visual-explainer/plugins/visual-explainer` | HTML 源稿与页面；核对图中箭头、标签和源码事实，按需用其 kit 渲染器检查 |
| 趋势、柱状、散点、误差线等确定性数据图 | `omnidraw/matplotlib`；更深入定制可用 `claude-scientific-skills/skills/matplotlib` | 绘图代码、来源数据、SVG/PDF/PNG；核对单位、坐标、样本与不确定性 |
| 分布、分组比较、相关性、探索性统计 | `claude-scientific-skills/skills/seaborn` | 保留聚合方法、缺失值和原始观测；探索结果与已验证结论分开 |
| 悬停、缩放、图例切换等交互式数据图，不需要完整应用 | `claude-scientific-skills/skills/scientific-visualization` 的 Plotly 路线 | HTML、生成代码、可访问数据表；静态备份单独导出，检查离线资产与导出依赖 |
| KPI、多视图联动、筛选与刷新等完整仪表盘 | `ai-design-components/skills/creating-dashboards`；图表另选合适后端 | 可运行页面/项目与数据接入说明；测试筛选、加载、空值、错误和刷新状态，不把原型说成已部署系统 |
| Markdown 中的流程、时序、ER、状态机、思维导图、少量概念关系 | `omnidraw/mermaid`；复杂 UML 按现有 PlantUML 路线 | Mermaid/PlantUML 图源及需要的预览；核对分支、关系和阅读顺序，不强制包进 HTML |
| 知识图谱、引用/社交/生物网络，需要属性、规模或图算法 | `claude-scientific-skills/skills/networkx` | 节点/边数据、图模型、布局与分析代码；区分方向、多重边、权重和来源。纯概念关系仍用 Mermaid 即可 |
| 论文统计图、多面板、误差和期刊输出 | `claude-scientific-skills/skills/scientific-visualization` | 保留数据和变换，检查物理尺寸、字体、图例与不确定性；按实际投稿阶段核验期刊要求，不套固定 DPI 当验收结论 |
| 科研方法架构、机制、实验装置、图形摘要 | `CCFA-Skills/ccf-visual-composer`；已安装科学示意图路线可补充 | 先核对科学对象、箭头语义和证据边界，再选矢量或图像路线；与数据统计图分工，不生成虚构实验数值 |
| 地理分布、行政区、轨迹或空间关系 | `claude-scientific-skills/skills/geopandas` | 核对坐标参考、空间连接、边界和数据许可；输出地图及可复现代码，不从图片猜地理数据 |

表中是能力来源，而不是要求安装全部依赖。当前仓库没有独立 `plotly` Skill；Plotly 是 `scientific-visualization` 覆盖的绘图后端。`creating-dashboards` 负责应用层，`visual-explainer` 负责说明层，两者都不能代替指标定义或真实数据分析。

## 安装与已安装项目的解析

仅安装本次任务需要的路线。统一入口与 Mermaid/Matplotlib 子技能可一起安装：

```bash
vibe add skill omnidraw ../my-project
```

额外能力按需选择；以下完整 id_path 在同名技能并存时也指向明确来源：

```bash
vibe add skill visual-explainer/plugins/visual-explainer ../my-project
vibe add skill claude-scientific-skills/skills/matplotlib ../my-project
vibe add skill claude-scientific-skills/skills/seaborn ../my-project
vibe add skill claude-scientific-skills/skills/scientific-visualization ../my-project
vibe add skill ai-design-components/skills/creating-dashboards ../my-project
vibe add skill claude-scientific-skills/skills/networkx ../my-project
vibe add skill CCFA-Skills/ccf-visual-composer ../my-project
vibe add skill claude-scientific-skills/skills/geopandas ../my-project
```

完整 id_path 安装时目录名由路径连字符化；例如 scientific-visualization 会安装为 `.agents/skills/claude-scientific-skills-skills-scientific-visualization/`。已经用短名安装的目录不需要改名。路由时先读取目标项目已有的 `SKILL.md` 与 `.vibe-tool/installations.json`，用记录的 `source` 确认来源，再读取实际安装路径；不要照搬仓库根的相对链接到目标项目。`omnidraw/matplotlib` 和 `omnidraw/mermaid` 是随主入口一起分发的本地子技能，无需再次单独安装。

缺少所选能力时，说明缺口与准确安装方式，或在不丢失需求的前提下使用已有能力；避免把静态截图当作交互图、把示意图当作真实数据图，或因为一条路线缺依赖就阻塞其他路线。新增依赖、数据外发、后台刷新、部署、付费图像生成等都仍按本次约定执行，不因安装 Skill 自动启动。

## 组合与验收

- **科研报告**：Matplotlib/Seaborn/Plotly 产出真实数据图，scientific-visualization 检查出版与可访问性，Visual Explainer 可把核验过的图组织成网页说明；HTML 页面不替代投稿用的 PDF/SVG。
- **业务仪表盘**：先明确指标口径、粒度、时间范围、来源和缺失值，再用 creating-dashboards 组织筛选与多视图；不默认增加实时服务、额外部署或全新框架。
- **系统/知识说明**：流程和小关系图用 Mermaid；有边表与图计算时用 NetworkX；需要交互讲解或对比评审时再组合 Visual Explainer。不存在的边、因果与权重保持未知，不补造。
- **办公交付**：保留代码、图源、数据及静态/交互预览。需要 PPTX 或原生可编辑图时走相应制作路线，不把 HTML 或截图声称为可编辑办公对象。
- **依赖与验证**：只检查所选路线实际用到的运行时。HTML kit 使用 Node.js；统计绘图使用项目的 Python 环境；Plotly 静态导出与浏览器检查、地图和图算法各有额外依赖。安装成功不等于这些运行时已装好。

交付时说明实际生成和实际执行过的检查；仅做语法/结构检查时不要写成浏览器视觉验收。保留用户语言和指定格式；缺数据时区分待补数据与明确标注的演示数据。

## 维护工作流示意图

`assets/workflow.mmd` 是随包分发的可编辑图源，SVG 描述路由规则而非运行状态。从本聚合仓库根目录可复用已有 Pretty Mermaid 渲染器；仅编辑此图时才准备该渲染器的锁定依赖：

```bash
node skills/Pretty-mermaid-skills/scripts/render.mjs \
  --input mine/omnidraw/assets/workflow.mmd \
  --output mine/omnidraw/assets/workflow.svg --format svg \
  --theme github-light --font 'Noto Sans CJK SC' --bg '#ffffff' --fg '#173B47'
```

只读漂移检查可将相同命令的 `--output` 指向临时目录，再用 `cmp` 与仓库 SVG 比较；这不改图源或已安装项目。图源使用纯 Mermaid，无渲染器不支持的 YAML 头。
