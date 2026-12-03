# Auto-Research Wiki：跨迭代保存证据

使用 ARIS 的 `research-wiki` 维护论文、想法、实验、主张与关系；用本 manifest 的小型证据索引固定可复查的本地材料。两者分工：**ARIS Wiki 用于积累与发现，证据索引用于核对当前研究结论的范围、原始依据和失败案例。** 不从摘要自动推导支持关系，不把检索结果作为论文引用。

## 启用与试用

- 加载已安装 ARIS 的 `research-wiki` skill，按它的解析约定定位上游脚本，然后显式启用。已有 wiki 直接延续，不重新初始化。找不到上游脚本时标明缺失；证据索引可独立运行。

```bash
# WIKI_SCRIPT 指向 ARIS 的 tools/research_wiki.py（不是本模板的 scripts/ 同名工具）。
python3 "$WIKI_SCRIPT" init research-wiki/
python3 "$WIKI_SCRIPT" stats research-wiki/
```

- 不想立即写入项目时，用随包样例试跑。样例数值是合成数据，不用于科研结论。

```bash
python3 scripts/research_wiki.py --ledger templates/RESEARCH_WIKI_LEDGER.json.example check
python3 scripts/research_wiki.py --ledger templates/RESEARCH_WIKI_LEDGER.json.example query --relation contradicts retry
```

预期校验一条主张，查询命中，并返回支持与反例两条定位；`--relation` 选择包含对应关系的主张，不丢弃主张下的其他结果。多个关键词按 AND 匹配主张 ID、主张、范围和证据备注；命中数为零是正常结果。

## 在现有研究节点回写

| 核对点 | 读取 | 更新 |
| --- | --- | --- |
| literature / idea | 已有论文、想法、负结果及说明 | 通过 ARIS ingest / upsert 补 Wiki 主索引；先查原始论文，候选仍在现有 idea 工件确认 |
| execution / analysis | 正式的 run 记录、原始证据和独立实验审计 | 在现有 checkpoint 之前更新已有 `refine-logs/contracts/CLAIM_EVIDENCE.json` 的 `wiki_index`；区分 supports、contradicts、inconclusive、not-tested；负结果也保留 |
| writing / revision | 已核对的证据条目和正式 Writing Plan | 修订时先核对主张范围与原件；将可复核证据位置交给 writer/reviewer，再沿既有投稿路径审计公开引用 |
| 启动下一轮 | 当前 ARIS query pack、gap map 和本工具 query 输出 | 回读源文件、负结果适用条件和未解决问题，不重跑已排除范围；源变更先回到相应阶段复核 |

正式使用时，以 `templates/RESEARCH_WIKI_LEDGER.json.example` 为字段参考，在既有 `refine-logs/contracts/CLAIM_EVIDENCE.json` 中增补一个可选的 `wiki_index` 对象，保留原有字段和 checkpoint。对象包含 `schema_version: 1`、`claims` 列表，每条沿用科学审查的 claim ID，提供稳定 ID、主张、适用范围、`proof_status` 和 `evidence` 数组；无证据时数组留空；没有实验条目的主张可用 `--relation not-tested` 找到。采用项目内文本文件、闭区间行号及原字节 SHA-256。大型/二进制输出保留原始 run，在索引中引用现有的可追溯文本报告或清单。证明状态（`not-applicable`、`open`、`proof-checked`、`counterexample`）与实验关系独立；只有具备相应证明或反例记录才能声明最后两种状态；证明及反例冲突时标记为 `open` 等待复核。校验仅核对完整性，不认证证明正确。

```bash
python3 scripts/research_wiki.py check
python3 scripts/research_wiki.py query --relation inconclusive benchmark
```

退出码：0 表示路径/行号/校验和检查通过，1 表示条目有误，2 表示输入文件或结构无法加载。非零时修复原始引用、调查证据漂移或恢复正确工件，不直接跟着变动改哈希。命令只读、不触网、也不执行 ARIS；自动同步仍沿已安装 ARIS 工作流和人工维护的项目 checkpoint。研究工作记录保持在适当的私有范围，公开论文仍遵循本项目对内部运行信息的披露限制。

[证据回写工作流 SVG](research-wiki-workflow.svg) · [可编辑源](research-wiki-workflow.json)。从模板或项目根目录：

```bash
python3 scripts/render_idea_workflow.py --source references/research-wiki-workflow.json --output references/research-wiki-workflow.svg
python3 scripts/render_idea_workflow.py --source references/research-wiki-workflow.json --output references/research-wiki-workflow.svg --check
```

图描述可选证据回写规则，研究阶段是否完成仍以现有生命周期记录为准。
