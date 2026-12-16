---
name: p-accept
description: 使用 P-Accept 将论文与目标会议历史录用论文匿名比较，评估竞争力、估计录用概率或比较论文版本。独立于 paperreview-ai-review。
---

# P-Accept 竞争力评估

确认候选 PDF、会议、年份、模型和报告目录。正式评估前确认模型的数据发送范围与费用预算。不要自动提交到 PaperReview。

## 准备引擎

优先复用已有环境。缺少引擎时，经同意在项目外的工具目录执行一次以下命令。使用可编辑安装以保留上游会议配置和参考目录。

```bash
git clone https://github.com/mikutyan4/P-Accept.git
cd P-Accept
git checkout --detach c273cfefd888996adacbb428d3c4e2c65a8598e0
uv venv --python 3.11
uv pip install -e .
```

在上游源码根目录激活环境（Bash：`source .venv/bin/activate`；PowerShell：`.venv\Scripts\Activate.ps1`），运行本地检查：

```bash
p-accept presets
p-accept evaluate --help
```

## 评估与解读

在源码根目录运行。以下为 Bash 示例，替换会议和年份，PDF 和 REPORT_PDF 使用绝对路径，每版独立保存。MODEL 使用用户选定并已配置的模型。保留标准评估协议，参考不足或检查失败时报告原因，勿自动降级。

```bash
p-accept evaluate --candidate "${PDF:?}" --venue ICLR --year 2027 --model "${MODEL:?}" --out "${REPORT_PDF:?}"
```

核对报告、协议检查结果和参考集。记录稿件版本、会议年份、模型、相对排名、概率估计、主要弱项和报告路径，缺失项标为未返回。跨版比较时注明模型或参考集变化。概率是模型估计，不是真实录用率。按证据提出修改建议；若另有 PaperReview 报告，分别列出共同问题和分歧。
