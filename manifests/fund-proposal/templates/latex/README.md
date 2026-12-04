# LaTeX 工作稿

本例并非官方申请书。复制到某个申请的独立目录，核对当年官方格式后编辑 `main.tex`。请按正式要求提供参考文献、图片和数据；保留用户原始文件。

项目根目录运行（Python 为已探测到的 Python 3.10+）：

```text
PYTHON rules/fund-proposal/scripts/fund_documents.py doctor
PYTHON rules/fund-proposal/scripts/fund_documents.py build applications/example/main.tex --output-dir applications/example/output --target docx
```

工具不安装软件、不执行自动提交；首次构建要求输出路径不存在，避免覆盖。DOCX 候选使用 Pandoc 从 LaTeX 源转换；经 Word 宏、模板和版式检查后的 DOCX 是导出最终 PDF 的唯一基准；工具会检查结果但不代表正式排版验收。图像、公式、参考文献、模板字段、分页和目标应用兼容性需人工或实际应用复核，缺少证据保持待验。可仅请求 `--target pdf` 或 `--target docx`，以适应本地工具可用情况。

## Word 引文和图表编号：必须运行宏

DOCX 输出是待处理工作副本，不是已运行宏的成品。`fund_fields.lua` 将支持的单一 `\cite{Word源标签}`、图片/表格 `\label{figure_id}` 和 `\ref{figure_id}` 转成待处理标记；使用字母开头的标识、字母/数字/下划线，图标签还可含 `:.-`（转换为下划线，冲突时报错）。多个文献请分别写单项引用；带前后缀的引文、其他引用类型以及公式的交叉引用当前需要单独处理，不得冒充完成。XeLaTeX 从源编译的 PDF 仅供参考，最终 PDF 必须由处理后的 DOCX 导出。

在桌面 Word 中将相应文献信息及完全一致的标签加入**本文档当前源列表**；`.bib` 不会自动导入 Word 源列表。检查项目既有 Zotero 等管理器字段，不擅自转换或更新。审阅并将 `rules/fund-proposal/templates/word/FundFields.bas` 导入受信任的 Word 模板，在生成 DOCX 的副本中运行 `FundApplyFields`：宏先校验来源标签及图引用，创建 SEQ、书签、REF、CITATION 和 BIBLIOGRAPHY，按顺序更新。缺失来源或目标时先补齐再运行；途中失败保留现场并从原始工作稿重新开始，勿将部分结果当成最终版。宏不是自动运行的；检查插图、标签及参考文献，改动编号、移动图表后更新并复查字段，再用目标 Word 检查全部页面。

DOCX 可以保存运行宏生成的字段，但不能存放 VBA 宏本身；需随文件保留宏时由用户选择 DOCM/DOTM。自动生成的构建记录明确标注宏尚未运行，需另外记录真实 Word 版本、运行结果和最终文件哈希；未在 Word 执行的稿件保持待验。

写作中缺失信息使用 `\usepackage{xcolor}` 和 `\textcolor{red}{【待补充：具体内容】}`；随包 DOCX 转换器将此约定转换为红色 Word 字体。需检查最终 PDF 和目标 Word 中文字、颜色、图号和引用；清理或确认全部待补充标记后再交付。六类图见 `rules/fund-proposal/references/figure-plan.md`。

BibTeX 文献需在 LaTeX 源中声明，例如 `\bibliographystyle{plain}` 和 `\bibliography{refs}`；`.bib` 文件相对源目录解析。可追加 `--bibliography applications/example/refs.bib` 将该文件哈希记入构建记录；此参数不会自动写入 Word 文献源。

以最终 DOCX 为输入导出 PDF：优先使用实际安装的 Word/WPS；如明确选择 LibreOffice，可运行 `PYTHON rules/fund-proposal/scripts/fund_documents.py export-docx-pdf path/to/final.docx --output-dir path/to/new-output --engine libreoffice`。该工具不更新或验证 Word 域，存在 `[[FUND_...]]` 标记时停止；PDF 仍需按 `rules/fund-proposal/references/docx-layout.md` 逐页核对。

行内变量也使用数学模式（如 `\(p\)`、`\(t_e\)`），独立公式使用 `\[...\]`；交接 DOCX 后按 `rules/fund-proposal/references/format-review.md` 检查可编辑原生公式及目标应用中的显示。
