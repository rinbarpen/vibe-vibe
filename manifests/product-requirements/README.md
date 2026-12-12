# 从一句想法到可评审的产品需求

适合产品负责人、设计、研发和测试共同澄清一个真实问题。可以只说“客户要加提醒，先看看为什么”，也可以带着上次讨论继续改。无需先选阶段或记技能名。

## 配置项目

在本仓库根目录使用 Python 3.10+。先预览，再安装到目标项目：

```sh
python3 scripts/setup-project.py product-requirements "../产品项目" --harness generic --dry-run
python3 scripts/setup-project.py product-requirements "../产品项目" --harness generic
python3 scripts/setup-project.py product-requirements "../产品项目" --check
```

让助手读取项目根 PROJECT_RULES.md，再提供原话或资料。预期先得到当前理解、证据缺口和最有用的下一问，而不是虚构的完整 PRD。历史 init/add 不分发完整规则与阅读工具，请使用 setup；安装回滚使用 setup 输出的恢复入口，文档版本另行管理。

## 看一轮真实用法

在配置后的项目根运行，使用模拟材料，不会改动实际工作稿：

```sh
R=rules/product-requirements
python3 "$R/scripts/check_documents.py" "$R/references/workflows/revised.md"
python3 "$R/scripts/render_document.py" "$R/references/workflows/revised.md" product/views/example.html --before "$R/references/workflows/first.md"
```

打开 product/views/example.html，点“版本差异”对照[初稿](references/workflows/first.md)和[会议后修订稿](references/workflows/revised.md)。换成自己的 Markdown 与新输出名即可生成阅读版；输出为可再生文件，同名会替换。普通浏览器离线可读。

[选用能力](references/workflows/guide.md) · [文档规范](references/document-standard.md) · [继续上次讨论](references/memory-contract.md) · [保存、比较和恢复](references/revision-policy.md)

## 维护工作流

[流程图](references/workflow.svg) · [图源](references/workflow.json) · [渲染器](scripts/render_workflow.py)。图说明协作规则，不代表实际进度。在模板目录或安装后的 rules/product-requirements 目录执行：

```sh
python3 scripts/render_workflow.py --source references/workflow.json --output references/workflow.svg
python3 scripts/render_workflow.py --source references/workflow.json --output references/workflow.svg --check
```

源码目录执行 `python3 -m unittest discover -s tests` 验证专项能力目录、流程图、修订和阅读工具。脚本只检查可机械核实的部分，不代替业务评审。
