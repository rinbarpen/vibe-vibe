# 规划与维护项目路线图

路线图回答「现在要拿到什么结果，接下来做什么，凭什么算完成」。用它记录跨任务的里程碑，而不是复制 Issue、实施清单或发布日志。只有在用户要求规划方向、跟踪阶段进展，或现有里程碑确实受本次交付影响时才使用；日常小修不需要新增路线图或更新无关条目。

## 创建或接续

1. 先找项目已有路线图（也可能在其他目录或项目指定的看板）。如果已有，就沿用原位置和格式，避免建立第二份进度来源。
2. 若尚无路线图，在安装后的项目根目录运行：

   ```bash
   python3 scripts/init_roadmap.py
   ```

   这会从[空白模板](../templates/ROADMAP.md.example)创建根目录的 `ROADMAP.md`。工具也接受 `--root <已有项目目录>`。首次创建退出 0；同名条目已存在（包括符号链接）时保留原样并退出 1；其他文件错误退出 2。安装和更新都不创建或改写这份项目数据。
3. 只填入已确认的方向和里程碑。按「现在 / 接下来 / 以后」排序，每项有稳定 ID、可观察成果、验收条件和任务引用。没有确认日期时写「待定」；不把路线图窗口当作版本或发布承诺。

## 生成里程碑看板

从安装后的项目根目录运行，然后在浏览器打开生成的 HTML：

```bash
python3 scripts/render_roadmap.py ROADMAP.md --output roadmap.html
```

看板直接读取模板的六列表格，保留表内顺序和实际状态；窗口用「现在」「接下来」「以后」分栏，例如「接下来 / Q2」。只有日期、窗口待定或未按此格式填写的条目显示在「未分组」，不猜测排期。引用以文字呈现，原始链接仍可在 Markdown 中访问。已有不同格式的路线图继续用原工具，或显式整理为模板格式后再渲染。

HTML 可离线查看，小屏会把三栏排成纵向。生成不修改源文件，也不覆盖已有输出；刷新时为输出指定新文件名，或先移走旧 HTML。看板是某次导出的快照，只维护 Markdown。分享前检查里面的任务和验收信息。

[示例看板](roadmap-demo.html) · [演示数据](../templates/roadmap-demo.md)。从模板目录或安装后的项目根目录可运行 `python3 scripts/render_roadmap.py templates/roadmap-demo.md --output demo.html` 复现。

## 何时更新

| 实际发生了什么 | 更新方式 |
| --- | --- |
| 任务已接手或交付边界已明确 | 根据实际进展更新受影响的里程碑；实施细节留在任务或 PR 中。 |
| 遇到外部依赖或等待决定 | 标为「受阻」，写明等待对象和恢复条件。不影响该依赖的工作仍可推进。 |
| 验收通过 | 附验收记录、测试结果、对应提交或其他可追查的证据，再标为「已完成」。提交或合并本身不等于验收，完成也不等于发布。 |
| 验收失败或证据不足 | 回到对应任务返工或补验，保留真实状态，不提前关闭里程碑。 |
| 新的跨里程碑优先级、范围或对外承诺待定 | 提交选项和影响，由项目负责人决定；等待期间保留既有计划。收到决定后核对其适用范围，从受影响条目继续。取消里程碑时记录原因，不删掉历史。 |

任务记录是实施和验证证据的来源；`CHANGELOG.md` 记录版本变更；README 负责入门，只在路线图存在且适合其读者时链接它。若需撤销路线图编辑，按项目的 [Git 协作约定](git-collaboration.md)只撤回本轮改动，保留他人的更新；这不替代业务代码或发布的回退。

## 工作流图

[查看流程图](roadmap-workflow.svg) · [可编辑图源](roadmap-workflow.json)。图说明维护规则，项目实际进度以路线图及其证据为准。

从模板目录或安装后的项目根目录运行：

```bash
python3 scripts/render_codegraph_workflow.py --source references/roadmap-workflow.json --output references/roadmap-workflow.svg
python3 scripts/render_codegraph_workflow.py --source references/roadmap-workflow.json --output references/roadmap-workflow.svg --check
```
