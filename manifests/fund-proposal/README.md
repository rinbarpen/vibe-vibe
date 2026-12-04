# 基金申请书 manifest

用于研究选题、申报书撰写和评审。需要本地 vibe 仓库及其已初始化的 skill 来源；不隐式联网下载。

跨平台入口需要 Python 3.10 或更新版本，并从本仓库根目录执行。将目标路径换成实际项目路径，路径含空格时保留引号：

```text
# macOS / Linux（python3）
python3 scripts/setup-project.py fund-proposal "/path/to/project" --harness generic --dry-run
python3 scripts/setup-project.py fund-proposal "/path/to/project" --harness generic
python3 scripts/setup-project.py fund-proposal "/path/to/project" --check

# Windows PowerShell（py -3，或使用已安装的 python）
py -3 scripts/setup-project.py fund-proposal "C:\path\to\project" --harness generic --dry-run
py -3 scripts/setup-project.py fund-proposal "C:\path\to\project" --harness generic
py -3 scripts/setup-project.py fund-proposal "C:\path\to\project" --check
```

setup 不需要 Bash。安装后用 `vibe project list` 查看登记名，再通过 `vibe project update <项目名> --dry-run` 预览及 `vibe project update <项目名>` 更新。旧的 `vibe init` 使用 shell 初始化脚本，不作为 Windows 安装入口。
初始化安装 `skills.txt` 中的四个基金流程 skill、三个调研与审阅基础 skill，`mine/` 的 `z-writing`、`z-humanizer`、`omnidraw`，探索规划技能 `intuit-to-idea`、`grill-me`，以及 `mine/` 的 `omnisheet`、`omnippt` 到 `.agents/skills/`。更新从本地源同步资源；所需来源必须事先准备好。来源缺失时先初始化对应本地子模块。更新前预览，更新事务提供备份及恢复命令。

工作流：确认申报指南与研究基础 → 查证文献、提出科学问题 → 申请人确认方向 → 大纲与研究方案 → 分节撰写与绘图 → AI 评审及形式检查，不通过则返工 → 申请人确认事实、预算与提交版本 → 交付并记录。指南有歧义、材料缺失或目标改变时暂停相应决策，补齐后从对应阶段继续。`/init` 等名称是对话阶段提示，不保证宿主注册了斜杠命令。

`mine/` 子技能分工：`z-writing` 负责大纲与章节写作，`z-humanizer` 按需做学术语域润色，`omnidraw` 负责图示路由（生成类示意图优先 GPT Image；Mermaid 或 scientific-schematics 按实际条件作为备选）。它们的子资源随对应 skill 复制；所选外部工具或 MCP 仍需按任务检查。

借鉴 auto-research：按需直觉成题、核对原始文献与新颖性、按章节维护轻量写作计划、按证据审查并局部返工；不继承论文投稿或实验执行的专用门槛。章节计划写入 `outline/skeleton.md`，产物仍只登记在 `MANIFEST.md`。

[工作流图](references/workflow.svg) · [可编辑源](references/workflow.json)

仓库根目录重新生成和只读检查：

```bash
python3 manifests/fund-proposal/scripts/render_workflow.py --source manifests/fund-proposal/references/workflow.json --output manifests/fund-proposal/references/workflow.svg
python3 manifests/fund-proposal/scripts/render_workflow.py --source manifests/fund-proposal/references/workflow.json --output manifests/fund-proposal/references/workflow.svg --check
```

安装后可使用系统的 Python 运行 `rules/fund-proposal/scripts/render_workflow.py`，将源和输出参数指向 `rules/fund-proposal/references/` 中的 `workflow.json` 和 `workflow.svg`。

申报书规则为普通 Markdown：源码 [`rules/fund-proposal.md`](rules/fund-proposal.md)，安装后为 `rules/fund-proposal/rules/fund-proposal.md`。

### Office 文件与平台

正文探索和写作不要求 LibreOffice。本模板安装 `z-writing`，其文档提到的 `office` 是按需能力，**没有包含在本模板必需 skill 清单中**。生成或审查 Word/PDF 时，应先确认当前机器可用的 Word、WPS、LibreOffice 或其他格式工具及具体任务能力，保留用户原模板，并在目标应用核对最终版式；未实测的自动化或格式保真保持待验证。

LibreOffice 有 Windows 和 macOS 版本，但不是这两个系统的预装前提，也不是本模板的强制依赖。跨平台 setup 的验证只说明项目配置可以安装，不代表 Office 自动化、Word 排版或 PDF 预览已经在各平台通过验证。

细则：[选题探索与方案形成](references/exploration.md) · [Word、Excel、PowerPoint 与 PDF 交付](references/office-delivery.md)。办公 skills 提供按需路由，不表示目标应用的自动化、重算或渲染已通过平台验证。

图示和演示遵循 vibe-coding 的 UI/UX 文案约束：**Avoid unnecessary secondary labels and descriptions. Let the layout do the explaining.** 通过层级和布局解释关系，同时保留必要科学标签、单位与来源；具体适配随 `omnidraw` 的 `references/ui-design.md` 安装。

## 多模板和 LaTeX 输出

[六类基金框架目录](templates/families/catalog.md) 涵盖国自然、国社科、教育部人文社科、国家重点研发、省市科技和省市社科；均为规划框架，不是官方申请书。每项申请需核对当年官方指南、系统和原件；不同申请保存在各自目录，重要记录追加到 `MANIFEST.md`。

以官方 DOCX 模板或现有文档的工作副本为基准，完成正文、图表、字段及版式，再由该 DOCX 导出 PDF 并逐页对照。可选 [LaTeX 工作稿](templates/latex/README.md) 先转换为 DOCX 候选；处理模板、引用宏和排版后再从 DOCX 导出最终 PDF，LaTeX 直接生成的 PDF 仅供参考。[DOCX 字体与排版验收](references/docx-layout.md) 说明纸张、字体、段落、表格和文本框间距的检查。没有指定 LibreOffice 作为必需软件。

[六类配图和红色待补充约定](references/figure-plan.md)：应用场景照片、研究目标、研究内容、关键问题、方法及设备示意，缺失材料用红色且带文字的待补充标记，不伪造现场照片或设备。

基金示意图默认优先使用当前宿主实际可用的 GPT Image 图像工具；真实场景照片和精确数据图仍以实际素材、数据及可复现方法为准，不以生成内容冒充证据。工具不可用或用户指定其他工具时记录实际路线。

格式审查与修改按 [分级清单与公式规范](references/format-review.md) 执行：包括正文中单个行内数学变量、可编辑 Word 公式及最终 DOCX/PDF 的复审。
