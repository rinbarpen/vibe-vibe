# 论文图表：从论点到可提交资产

**默认执行，不等单独的出图指令。** 写作规划时排齐下面七项，复用已有 Writing Plan 节点和 LaTeX label；插图和表格先备好，再写对应正文。到 `writing/draft/figures` 时实际运行渲染并验收，之前只做规划的项保持 pending。

```bash
python3 scripts/visual_assets.py init
python3 scripts/visual_assets.py check
```

`init` 保留已有清单；若已有旧格式，先保留旧版本，再在本轮显式整理成 v1（复用可核验资产，不更换 label）。不要重置活动项目的 lifecycle 配置。已安装项目可用上述命令独立验收；自动 checkpoint 门禁由项目 lifecycle 设置中该叶节点的 v2 契约启用。栅格验证需要 Pillow。

| 清单角色 | 内容 | 执行路线 |
|---|---|---|
| `motivation` | 任务场景 → 局限 → 切入点 | 参考驱动概念图；真实失败案例绑定运行证据，概念演绎标为示意 |
| `method-overview` | 输入 → 核心模块和数据流 → 输出 | 参考驱动概念图；同一事实规格另出可编辑 SVG 与原生 PPTX，检查标签和连线 |
| `data-figure` | 主结论对应的性能、曲线或趋势 | 用冻结统计和绘图脚本生成 PDF/PNG 等投稿格式 |
| `analysis-figure` | 消融、误差分布、分组或失败模式 | 根据实际分析问题和证据选图型；不重复主结果图 |
| `data-table` | 主要指标与基线 | Table Plan → 原生 LaTeX；统一指标单位、方向与精度 |
| `analysis-table` | 消融、分组或错误类型 | Table Plan → 原生 LaTeX；按单元格追踪 |
| `effect-preview` | 同一输入下的基线 vs 本方法 | 真实样本输出拼版；有真值则并列，文本任务用并排输出卡片 |

## 执行顺序

1. **排稿。** 读取 resolved Writing Plan、方法规格、claim-evidence、冻结统计和运行记录。给每项指定图表要回答的问题、稳定 node ID、caption/alt text、label、首次引用及讨论位置。默认绪论放动机、方法节放总览；其余在结果、分析或附录安排。按 venue 管理栏宽和页数。
2. **概念图：找图 → 看图 → 分镜 → 实际渲染 → 返工。** 按图先看用户提供的图；没有可用用户图时，按任务、图的叙事类型、venue 顺序查找公开论文，打开 PDF 或论文页面实际看图，每项留 1–3 张。`references` 每条写 `origin`（`user` / `literature`）、`source`（路径或链接）、`locator`（文件名、图号或页码）和 `composition`（借鉴的信息组织）。把可用参考图交给已绑定的图像后端；若后端不接收图片，先做结构解析，再把分镜和参考结构摘要随提示一起交给后端。不复刻原素材，不继承参考论文的方法或结论。保存分镜、事实清单、实际提示和运行记录；用 `figure-generation.md` 的 GPT 双版本路线生成视觉稿及可编辑版。检查文字、箭头、概念示意与真实结果的区别；与方法规格不符就局部修订再渲染。
3. **证据图表：真实数据 → 可复现代码 → QA。** 按 `figure-generation.md`、`figure-implementation-recipes.md` 选 `paper-figure` / `nature-figure`、`qualitative_grid` 或 Table Plan。效果图先按同一数据划分和 sample ID 对齐输入、基线、本方法和可用真值，再统一裁剪、尺度和标注。同一行不得跨样本。先声明选样规则；有代表性失败样例就纳入，不只挑最优样例。统计图表的误差或缺失值遵循现有统计/venue 规则；图像模型不生成证据。
4. **入稿并验收。** 使用 `\\includegraphics` / `\\includesvg` 或 `\\input` 在正文/附录真实插入，使用相同 label 做交叉引用。编译至引用收敛后检查目标栏宽、可读性和浮动位置。逐图逐表记录 review，先修问题再做 checkpoint。编译通过不代表科学事实或可编辑性通过。
5. **局部等待。** 缺参考、缺后端、缺样本或统计分别标记 `blocked_missing_reference`、`blocked_backend_unavailable`、`blocked_missing_evidence`，写 `reason` 及下一步；视情况回文献、工具配置或原始运行。其它项继续生成。审图不通过记 `failed_review` 并返工。证据类确实不适用于研究设计时才可记 `not_applicable` + `reason_code: study_not_applicable` + 理由；缺输入不算不适用。两张概念图必做。

## 清单与 checkpoint

- 顶层：`version: 1`、`assets`、`manuscript_files`（真实参与编译的 TeX 文件）、`compilation`（`command`、`exit_status: 0`、`pdf`、`aux_files`）。文件条目统一为 `{path, sha256}`，项目相对路径。用显式路径引用图表；若现有宏或 `graphicspath` 隐藏了路径，使用相对编译目录的显式路径让门禁可追踪。
- 每个 `ready` 资产：`role`、`node_id`、`label`、`claim`、`caption`、`discussed_in`、`sources`、`outputs` 和 `provenance`。来源是实际输入文件；概念图至少记录方法/论点来源，另记参考图；证据图表记录冻结统计或真实样本记录。
- `outputs` 每项额外写 `kind`：所有资产有 `paper` 和 `review`；概念图另外有 `spec`、`execution`，总览再有 `editable_svg` 和 `editable_pptx`；证据类有 JSON `evidence_map`（面板/单元格 ID → 可核验记录定位）。审查 JSON 含 `status: pass`、`reviewer`、`notes`，notes 写核对过的事实、证据与编译/版面结果，不只写“通过”。概念 provenance 记 `backend` 与 `execution_record` 路径；证据 provenance 记 `command`、`code_revision`。
- 提交 checkpoint 时登记清单、阶段审查和可直接登记的产物；对 PDF、PNG、PPTX 等二进制或大文件，用现有 `archive_index` v1 格式登记。将索引文件的 `{path, sha256}` 写入清单顶层 `archive_index`；索引必须覆盖未直接登记的产物，并通过正常 checkpoint 的可读性、哈希与大小检查。不要把二进制文件直接传给 checkpoint。
- `visual_assets.py check` 为只读预检；生命周期 v2 再在完成检查点校验登记关系。旧项目如需启用自动检查，仅在新一轮用安装版 `lifecycle/defaults.json` 中同 ID 的 v2 节点更新活动配置，保留其余设置和历史；按新契约重新审查。
