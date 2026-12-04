# 申报书办公文件交付

按用户所需选择格式，不要求每个项目都做演示或预算表。先确认目标系统、所需格式/应用、现有模板、编辑范围、公式/图表/宏等保留要求、可用引擎与预览能力；记录版本与不确定项。不自动安装应用、运行未知宏、上传材料或以一种程序冒充另一程序的验收。原件记哈希、复制后编辑；保留可回退副本，修改后验证再交付。

| 交付 | 路由 | 生成与检查 |
|---|---|---|
| Word DOCX | `z-writing` 写正文；原生文件按环境选 Word/WPS、可用文档库或其他引擎；有 `office` 才按需读取 | 保留官方模板、标题样式、域、页眉页脚、公式、图表和修订等约定对象；重新打开最终文件检查内容与分页。DOCX 不等于完成模板或视觉验收。 |
| Excel XLSX/XLSM | `omnisheet` 的 financial、academic-research 或 project-management 按用途选；用实际可用工作簿引擎 | 预算记录项目、单位、数量、单价、来源和假设，核对合计与指南；保留公式、表、引用和格式，以实际计算引擎重算副本并检查缓存及错误。未知费用不填零。含宏保留原格式，不执行未知宏；原生应用、公式兼容与实际重算各自留证。 |
| PowerPoint PPTX/PPTM | `omnippt` 按需从受众/证据、提纲和分镜进入原生制作与审阅 | 复用指定模板、母版、主题、备注及未改页面；说明与申报书的主张和数据来源关系。按要求保留可编辑对象，核对每页内容、遮挡、溢出、字体和图表。宏文件维持格式且不擅自执行宏。 |
| PDF | 从已核验的最终 DOCX 版本使用实际可用的对应应用/引擎导出 | 检查文件打开、页数、内容、字体、公式、图表及分页；标明源版本与实际导出程序。 |

`omnisheet` 和 `omnippt` 提供规划/路由，不保证目标机器已有生成、公式重算、预览或应用自动化能力。Microsoft Office、WPS、LibreOffice 和文档库各有版本/平台限制；具体操作按本机能力核验，不能以可打开文件推断复杂对象保真。使用所选引擎执行并记录命令、输出、退出状态、版本、文件哈希和检查范围；所需重算、渲染或目标应用复核缺失时，保留 `pending` 和原件，不把源级检查或截图数量视作完整通过。用户确认新增数据图表或宏的范围；未决时继续不依赖它们的部分。

## 图文和演示的 UI/UX 文案约束

**Avoid unnecessary secondary labels and descriptions. Let the layout do the explaining.** 图示、演示和表格按媒介读取 `.agents/skills/omnidraw/references/ui-design.md`、`.agents/skills/omnippt/SKILL.md` 或 `.agents/skills/omnisheet/SKILL.md` 中适用约束；让位置、分组、对齐和层级表达关系，删除不提供新信息的副标题、重复说明与装饰性小字。必要的单位、图例、来源、风险和科学限定必须保留；视觉简化不改变数据或结论。按实际最终尺寸或视图渲染检查可读、遮挡、裁切和层级，未检查记录待验。

## Word 字段与宏

DOCX 的文献采用 Word 原生 CITATION/BIBLIOGRAPHY 或既有文献管理器；图表编号与正文引用采用 SEQ、书签和 REF，保留真实数据及目标应用的引用行为。不能把静态编号或 Pandoc citeproc 文字当成动态字段。LaTeX 的受支持引用和图注交接见 `rules/fund-proposal/templates/latex/README.md`；将文献录入 Word 当前源列表后，在独立副本执行 `FundFields.bas`，再核查字段及全页。该模块只处理其自有标记，保留已有文献管理器字段。Word 宏运行证据与静态源码存在分开记录；DOCX 保留字段而非 VBA，需自带宏时使用 DOCM/DOTM。无桌面 Word 或缺少来源时标记待验，不声称已完成宏处理。

## 先 DOCX 再 PDF

以申报 DOCX 工作副本作为编辑、字段和排版的基准，导出 PDF 后逐页对照该版本；字体、字号、行距、页边距、表格与文本框内外间距及检查见 `rules/fund-proposal/references/docx-layout.md`。LaTeX 编译 PDF 只供源稿参考，不能冒充经 Word 域和版式处理的最终 DOCX 导出版本。
