# 从上次工作处继续

项目根目录的 `VIBE.todo.json` 保存当前任务。切换会话、模型或机器后，先在**原项目目录**运行 `vibe todo resume`，看目标、最近交接、待核实的执行者和就绪任务。不要把“有执行者”当作进程仍在，也不要据此重新启动一个副本。只读查询不改变清单。迁移项目时要同时保留清单、设置、业务产物和 `.vibe/`，先检查记录中是否有不应共享的内容。

## 从空项目试跑

安装过新版模板的项目已带空清单。以下示例只用于没有历史的临时目录，已有项目请编辑原文件而非覆盖。在独立技能项目里若尚无清单和历史，可从这个格式开始。每项用稳定 ID；`parent` 是所属任务，`depends_on` 是真正的前置条件。

```json
{
  "goal": "用核实后的数字更新简报",
  "decisions": ["保留上一版原件"],
  "next": "核对汇总表",
  "tasks": [
    {"id":"T1","title":"复核 Excel 汇总","acceptance":"公式重算与来源相符","depends_on":[],"status":"pending"},
    {"id":"T2","title":"修订 Word 报告","acceptance":"表格与汇总一致","depends_on":["T1"],"status":"pending"},
    {"id":"T3","title":"更新 PPTX","acceptance":"数据标签可编辑且无溢出","depends_on":["T1"],"status":"pending"}
  ]
}
```

保存为 `VIBE.todo.json` 后运行：

```bash
vibe todo checkpoint --note "确认任务范围，先核对汇总"
vibe todo tree
vibe todo status --json
vibe todo show T1
vibe todo resume
```

预期：只有 T1 就绪。打开 `.vibe/graph/tasks.svg`，可见 T1 指向 T2 和 T3 的两条实线。主代理核实 T1 后，在原记录中填入 `status: "done"`、`evidence` 和 `artifacts`，保存并再次建立检查点。此时 T2、T3 就绪；是否派工另按权限、文件冲突、预算和深度判断。运行时图来自清单，不是[模板协作流程图](multi-llm-workflow.svg)。

## 每次变化留下什么

- 开工前写清输入版本、读写范围、验收条件；开工后写 `owner`、实际的 `agent_id`、带时区的 `updated_at`，如 `2026-12-18T10:00:00+08:00`。更新 `progress` 和 `next`，记录具体产物、已验证结论或阻塞原因。纯文本描述放在 `context`，不要把外部 URL 当作本地路径。
- `inputs`、`artifacts` 是**已存在**的项目相对文件路径数组，例如 `"artifacts":["reports/核对表.xlsx","checks/recalc.txt"]`。CLI 只对列出的文件做 SHA-256 校验，拒绝越界路径、软链接和自动生成的任务视图。用专门的审阅记录留存非文件型检查证据。
- 主代理以临时文件替换的方式保存清单，随后运行 `vibe todo checkpoint --note "变化与下一步"`。子代理返回交接内容，不并发改清单。检查点、事件日志和派生 Markdown、图源、SVG 都写在项目的 `.vibe/`。用 `vibe todo history` 查变更序号与执行者，`vibe todo show T1` 看任务原始字段。不要手改生成视图。
- 可选 `vibe todo watch --interval 2` 在当前终端按秒监视清单和深度变化，Ctrl+C 结束。它不追踪应用内未保存的编辑，不是宿主钩子，不查询或启动模型。想保留每个中间状态仍要显式建立检查点。
- `vibe todo graph` 同时重绘 SVG 和 Mermaid；可选 `--format svg` 或 `--format mmd`。仅重绘不等于建立快照。`vibe todo graph --check` 只读，缺图或图与清单不符时返回非零。查询其他目录可附加 `--root 路径`。

## 恢复和验收

1. `vibe todo resume --json` 对比最近快照、文件和 Git 基线。清单丢失、损坏或意外清空时，命令以非零状态只读展示最近一次有效记录，不自动覆盖项目。先备份现场，对照 `.vibe/history/events.jsonl` 序号找到 `.vibe/checkpoints/checkpoint-000001.json` 等对应文件；核对 SHA-256、磁盘产物和在途写入后，以快照的 **data 字段**为起点合并未保存的新进展。不要把整个快照当成清单。
2. `vibe todo stale --hours 24` 列出超过阈值或没有时间依据的运行项，有可疑项返回非零。没有显式时间时使用任务最后一次变化的检查点时间。不自动释放所有权；核实旧代理已经停止后才移交。仅因无关任务更新而保存检查点不会刷新其他任务的心跳。
3. `vibe todo verify` 检查快照摘要、已登记文件和视图。出现错误时先查明变化，恢复原文件或把受影响的任务与下游重开，先保存未通过状态，再复验。修复后重新建立检查点。若写入中断导致无索引快照、残缺日志或摘要不符，先保全历史，核对最后一致的记录再修复；不要删除历史来消除提示。
4. 交付前同时通过 `vibe todo verify`、`vibe todo graph --check`、`vibe todo --check` 和业务验收。最后一项 CLI 检查只看登记的完成状态，不能代替实际重算、渲染、审阅或批准。完整约定见[任务与交接规则](todo-contract.md)。
