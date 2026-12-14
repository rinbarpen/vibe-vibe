# Tutor — 你的对话式学习导师

直接说想学什么、哪里没懂或希望怎样讲。有教材结合真实章节，无教材也能辅导；自动保存图文 Markdown 和学习记录，PDF 按需导出。

## 开始学习

准备一个能读取和写入项目文件的 AI 助手，以及已配置本仓库来源的 `vibe` CLI。为新项目安装 Tutor：

```bash
vibe setup tutor "my learning project" --harness generic
```

用 AI 助手打开生成的项目目录，让它先读 `PROJECT_RULES.md`，然后直接问：“为什么平均数不适合概括颜色？完整讲一下，先别提问。” 不用上传教材。对具体讲解，Tutor 默认把本轮知识增量保存到 `notes/summaries/`；没有测验就不记掌握度。助手需要实际具备写文件的能力，才能保存笔记。

如果还没有安装 CLI，可在本仓库根目录运行 `python3 scripts/setup-project.py tutor "my learning project" --harness generic`。课程学习项目可加 `--scenario course-learning`。setup 项目用同一条 setup 命令刷新（先加 `--dry-run` 查看预览）；旧版安装走下面的维护入口。旧项目若没有 `PROJECT_RULES.md`，让助手按宿主读取根目录的 `AGENTS.md` 或 `CLAUDE.md`。

## 维护旧版 init / add 项目

```bash
vibe init tutor "my learning project"
vibe init tutor "my course" --scenario course-learning
vibe add manifest tutor "/path/to/existing project" --force
vibe add manifest tutor "/path/to/existing project" --force --dry-run
vibe update manifest tutor "/path/to/installed tutor project" --dry-run
vibe update manifest tutor "/path/to/installed tutor project"
```

通过 `init` 或 `add` 安装的 Tutor 项目可用 `update` 同步本地模板配置、框架文档、图源、SVG 和渲染器；保留项目 README、教材、笔记和学习记录，变更备份及独立恢复命令由 CLI 输出。旧 `knowledge-learning` 项目仍按下述显式升级流程处理。

旧名称 `knowledge-learning` 已停用，只提示新入口，不作为别名执行。已识别的旧项目不带 `--force` 时保持原样；显式升级先备份将覆盖的模板及将停用的旧规则，再安装 Tutor。教材、笔记、图源、PDF、`LEARNING_RECORD.md` 和自定义文件留在原位。备份在 `.vibe-tool/backups/tutor/<唯一ID>/`，安装输出可直接运行的 `python -B <备份目录>/restore.py`；恢复前核验备份和变更，升级后自行修改过的模板默认保留并提示，不静默覆盖。

重复安装默认保留文件；`--force` 仅替换对应模板并停用已知旧规则，不扫描删除自定义资料。未指定场景时沿用可识别旧场景；多场景遗留冲突在写入前提示使用 `--scenario`。可选场景为 `self-study`、`course-learning`、`exam-prep`、`research-reading`，只提供默认偏好，实际对话需求优先。

## 怎么交互

| 你说 | Tutor 做什么 |
|------|-------------|
| 我想学线性代数，刚接触 | 简短确认起点，给方向后开始一个单元 |
| 为什么这里不能求平均？ | 直接回答，不要求先上传教材 |
| 上传教材：帮我理解第二章 | 定位第二章并辅导，不强制全书规划 |
| 根据这本书规划学习 | 索引真实章节并保存路线，交付后停止 |
| 不会，提示一下 / 直接讲答案 | 按要求提示或完整解释，不强制固定教学法 |
| 考我一下 / 复习一下 | 逐题测验或按学习记录复习，没有卡片也可用 |
| 从上次继续 | 先恢复待答任务，再处理已确认位置，不猜上一章已完成 |
| 记一下，这是我的原话…… | 原文与助手整理分开保存 |
| 导出 PDF | 转换选定笔记，保留原件，不附带个人日志 |

九个可选指令见项目内的 `.cursor/commands/COMMANDS.md`；这是指令参考，不代表宿主已注册斜杠命令。普通对话无需记命令。`/learn --plan`、`/exam --paper`、`--export pdf` 是助手参数，不是 vibe CLI 参数。

## 高中难题：先找入口，再补卡点

数学或物理题可以直接发文字、题图和已有尝试，也可以说“我一点思路都没有”。Tutor 会从题目条件找第一步；需要时用一个小问题定位可能缺的前置知识，解释后回到原题。想直接看完整过程就说“完整讲解”；想练手就说“先给提示”。时间有限时先抓当前题目的关键关系，再按需看条件变化后的变式，不默认安排刷题或课表。

可以直接说：“把投影是怎么来的做成动画，用普通话讲，再给我一页考卷式解答。”Tutor 会把视频和答卷分开交付。看不懂时说“00:30 那一步，只给提示”，下次说“继续”就从待答处接着学，不必重看整题。

[打开三棱柱交互示例](references/examples/prism-lab.html)（离线、无声、含完整解答）。点第 4 步再播放，看动点怎样从 B 走到投影点 C。拖动图形会暂停，点“为什么？”可看依据，也可以先试答。勾选“关键处停一下”后，播放器会在三个关键步骤等你。

[视频讲题与续学](references/video-narration.md)介绍制作和检查方法。安装带分镜示例和定位工具，定位不需模型；视频渲染、PDF 和可选离线中文配音需要本机另备相应工具与模型。

[高中难题辅导规则](references/high-school-problem-solving.md) · [可拖动的二次函数示例](references/examples/quadratic-explorer.html)（自拟练习，打开本地 HTML；不是高考真题）。实际备考以所用试卷或已核验的地区、年份要求为准。

## 讲解和画面如何验收

Tutor 交付前先独立验算，再核对成品。例如传送带上的物块与带面同速时，两者在同一段时间内应移动相同距离，还要各自符合画面标尺。算式正确、视频能播放，都不足以说明动画正确。发现错误先修复复测，未核验的部分默认不发链接或附件。

交互页要在真实浏览器里分别播放、拖动、用键盘和快捷按钮到达同一事件。比如滑块恰好在板端共速，时间条拖到底与点“结束”都应显示共速、摩擦力为零。还要核对临界前、当刻、后的变化，不能只比屏幕上舍入后的秒数。

[学科正确性验收](references/subject-accuracy.md)列出数学、物理检查方法和测量工具。安装后可运行 `python3 scripts/check_subject.py references/examples/subject-observations.json` 试验五组样例；这是助手的核验工具，学生不必运行。

## 底层学习框架

采用用户给定的“记忆—监测—控制”闭环，而不是固定的“讲解→考试”流水线：

1. 拆分当前问题、判断子任务重要性；将当前任务/断点与历史笔记/证据关联（STM / LTM 的外部辅助）。
2. 按需观察提取情况：成功后可作 JOL 学习判断，受阻时可作 FOK 知晓感判断；自评始终与真实作答分开。
3. 对照同范围预期和实际证据；结合 EOL 难易度判断、完成信心选择策略、相对投入或外部指导。
4. 实施后回溯；有效则继续检查，受阻则调整策略或重排任务。暂停保留断点，改变目标/范围/预算时等待用户决定再恢复。

“关于自我、关于任务、关于策略的知识”是三类依据，不是三份新档案。框架不强制每轮提问或收集自评；证据不足保持未评估，不用低信心代替低掌握，不默认排每日课表。

- [完整契约与记录规则](references/metacognitive-framework.md)
- [工作流 SVG](references/workflow.svg) · [可编辑 JSON](references/workflow.json) · [会话验收用例（待执行）](references/metacognition-cases.md)
- [独立渲染器](scripts/render_workflow.py)：仅 Python 标准库，图表示规则，不表示实际运行状态。

从模板仓库根目录生成、只读检查：

```bash
python3 manifests/tutor/scripts/render_workflow.py --source manifests/tutor/references/workflow.json --output manifests/tutor/references/workflow.svg
python3 manifests/tutor/scripts/render_workflow.py --source manifests/tutor/references/workflow.json --output manifests/tutor/references/workflow.svg --check
```

安装后的项目根目录：

```bash
python3 scripts/render_workflow.py --source references/workflow.json --output references/workflow.svg
python3 scripts/render_workflow.py --source references/workflow.json --output references/workflow.svg --check
```

缺图或漂移时检查退出 1，图源或节点引用无效时退出 2；检查模式保持文件不变。源、图和渲染脚本由 Tutor 安装器一并分发。

## 自动记录与图文笔记

- `projects/<教材或主题>/LEARNING_RECORD.md`：个人条件、原文、真实进度、实际作答及当前辅导状态，规则见 `references/learning-records.md`。
- `MATERIAL_INDEX.md`：仅有教材时建立，分开保存 PDF 页序/印刷页码及解析缺口；`LEARNING_PATH.md`：需要规划时保存，主题学习不造教材章节。
- `notes/summaries/<主题>/` 自动保存本轮学习增量为 MD；短内容文字表达，复杂关系用真实 SVG/PNG，图像与可编辑源放 `notes/assets/<主题>/`。见 `references/illustrated-notes.md`。
- 先读再更新，保留用户原文和手改；未作答不填成绩，讲过或生成笔记不等于掌握。普通教学不重复列保存路径，首次建档/阶段总结/明确记录/导出时提示，保存失败立即说明。
- PDF 按需调用 `scripts/export-notes.py`，需要本地 Pandoc 和 Chrome/Chromium；Mermaid 代码需本地渲染器或先绘制 SVG，不下载运行依赖。MD、图源和既有 PDF 默认保留。

内置技能在项目根 `skills/`，从 `skills/SKILL.md` 按需读取；角色说明在 `agents/tutor-agents.md`，不代表注册了原生子 Agent。通用辅导与教材引用边界见 `references/source-grounding.md`。自动指当前回合落盘，不是后台监听或定时任务；默认不排每日课表。

## 验证

在模板源码仓库中，安装与资源契约测试位于 `tools/vibe_tool/tests/`，会话验收案例位于 `manifests/tutor/evaluations/README.md` 和 `manifests/tutor/evaluations/high-school-cases.md`（仅随源码仓库提供）。静态检查不等于教学效果通过，PDF 成品需检查文字、图片与实际页面。
