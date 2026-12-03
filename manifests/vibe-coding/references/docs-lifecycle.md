# 文档修订、留档与过时检查

修订前先确定读者、任务、唯一有效版本和事实来源。小范围纠错可直接改并检查；影响产品承诺、引用证据或最终交付格式时，使用对应的专用工作流。维护中的文档登记负责人和复核日期；已被替代的文档保留原件和有效版本指向，避免旧说明继续被当作操作入口。

## 选择写作路线

| 路线 | 起点 | 修改后验收 |
| --- | --- | --- |
| **vibe-coding docs** | 读 [面向读者的写作规则](readme-guide.md)，从真实操作、代码和帮助命令核实文档承诺 | 沿读者路径运行关键步骤，检查相对链接和锚点；支持范围变化由负责人决定 |
| **auto-research writing** | 在研究项目使用 `writing/README.md` 的 Writing Plan；以 resolved node 和冻结实验、图表、引用为输入 | 按节点复查引用、claim 与实际实验范围，检查论文编译结果；研究 Wiki 属于内部上下文，不替代投稿引用 |
| **writing manifest** | 在写作项目按 `PROJECT_RULES.md` 进入 `bid` 或 `patent`；登记招标条款或专利交底材料 | 标书核对评分/条款与证据矩阵；专利核对保护范围、支持关系和附图；使用体裁自带的修订链 |
| **office writing** | 在办公项目从 `office/README.md` 进入，保留样文和当前版本；由 Office Skill 负责格式层 | 核对业务结论、来源、数据和格式；从实际导出的可编辑件和发布件复核页序、分页、可读性与版本一致性 |

表中的非本 manifest 路径指各自项目中的资源，独立安装，不假设同时存在。语义修订记录至少说明所修问题、依据、改动范围和验证结果；用原生 Git/版本系统追踪，不复制完整讨论串、不把私有写作材料移入公开仓库。

## 一次修订怎样交接

在已有 issue、checkpoint 或交付记录写一张短卡即可，不另建状态账本：

- **读者与任务**：读者要作什么决定或完成哪一步？这次修订交付给谁？
- **基线与依据**：记录当前版本、目标文件/章节（办公文档标页码、工作表或幻灯片），以及支撑改动的原始来源。提前圈出应保持原样的承诺、数字、引文和版式。
- **改动范围**：区分措辞、事实、结构、格式。多份输出保留一个可编辑主件，其余从它重新导出；并行作者认领各自章节，共享术语、来源和最终合版由一名集成人维护。
- **验收与留档**：按所选路线运行检查，写下实际结果和剩余待核项；确定谁维护现行版本、原件应指向何处。只在变更承诺、公开范围和保留期时升级决定。

## 库存与例行复核

可从 [示例](docs-lifecycle.example.json) 复制一份项目库存，例如 `docs-inventory.json`，仅登记项目希望维护的文档。先在模板或安装项目根目录试运行：

```bash
python3 scripts/docs_lifecycle.py --inventory references/docs-lifecycle.example.json --as-of 2026-12-02
# 预期：readme-guide [active]: OK
python3 scripts/docs_lifecycle.py --inventory docs-inventory.json --json
```

已有文档先登记最常访问的入口、重要的已退役说明和实际负责人，再逐步增加。字段规则：

- 每行有稳定 `id`、项目相对 `path`、`owner`、`route` 和 `status`；同一文档只登记一次。文件移动时保留 ID。声明的路径应是根目录下的普通文件，不使用符号链接。
- **active**：`last_reviewed` 是既已复核的日期，`review_by` 是负责人同意的下一次复核日期，到期次日起报过期。可选 `reviewed_sources` 是用于上次核对的本地路径到 SHA-256 映射，源文件变更会产生复审信号。人工查看变化再更新哈希和日期；不要只为让检查通过而刷新。
- **superseded**：在已有 Git 分支/修订流程中保存历史原件；登记 `retired_on`、`reason`、原件 `sha256` 和 `replaced_by`（文档 ID）。更新现行入口指向新版本，原件只从历史入口进入。已有外部固定链接时保留指向现行版本的提示页，禁止把提示页当作历史原件。
- **archived**：用于无对应现行入口或需要按原样留档的材料；同样登记退役日期、原因和 SHA-256，若有 `replaced_by`，最终须指向 active。原件只读，延期、更新和归档由负责人决定；涉及保留期、访问权限或公开承诺变化时须取得对应决定。

用以下命令计算本地文件字节的 SHA-256：

```bash
python3 -c "from pathlib import Path; import hashlib, sys; print(hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest())" README.md
```

检查退出码：0 为已登记项未发现问题；1 为日期、漂移、文件或替代链异常；2 为库存输入或日期参数错误。检查只读，不自行移动文件、续期、联网验证或判断事实准确性。自动检查与阅读路径验收同时保留；负责人与产品承诺若无变化，直接修订和复审。取消本次归档时根据独立 Git 修订恢复入口、原件和库存，并重新检查，保留别人的后续编辑。

## 规则图

[文档生命周期 SVG](docs-lifecycle-workflow.svg) · [可编辑图源](docs-lifecycle-workflow.json)。从模板或项目根目录再生成和检查：

```bash
python3 scripts/render_codegraph_workflow.py --source references/docs-lifecycle-workflow.json --output references/docs-lifecycle-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/docs-lifecycle-workflow.json --output references/docs-lifecycle-workflow.svg --check
```

图描述契约，不表示任何文档的实际状态。
