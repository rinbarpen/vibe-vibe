# TODO

本表追踪 **vibe-coding 工作流、模板和验证工具**。完成指可复用能力已交付，不表示某个业务项目已实现、上线或通过生产审查。

## 产品与交互

- [ ] 评估将官方 OpenUI Skill 按需接入 `vibe-coding` manifest，用于生成式 UI 项目；明确触发场景、依赖和安装验证。
- [x] [多模式交付](manifests/vibe-coding/references/delivery-modes.md)：原型与首轮系统设计、Demo 展示、功能实现与更新、重构；共用 Git 和文档留痕，可视化默认关闭。
- [x] Agent 人机交互：区分执行、等待、继续与返工，记录并恢复待决事项。[交互工作流](manifests/vibe-coding/references/ui-usability.md)
- [x] vibe-coding 的 UI 模板：[可交互工作台模板](manifests/vibe-coding/templates/product-ui/START-HERE.md)。
- [x] vibe-coding 的 UI 设计和交互 workflow：[按用户群体设计、操作验收与迭代](manifests/vibe-coding/references/ui-usability.md)。
- [x] vibe-coding 的项目需求理解和用户行为分析：[用户任务取证与逐群体漏斗](manifests/vibe-coding/references/product-discovery.md)。

## 写作与知识治理

- [x] Auto-Research Wiki：[研究知识库与结论证据校验](manifests/auto-research/references/research-wiki.md)。
- [x] 文档编写及修改的特化：[vibe-coding docs、auto-research writing、writing manifest、office writing 的路由与验收](manifests/vibe-coding/references/docs-lifecycle.md#选择写作路线)。
- [x] 文档留档与过时治理：[负责人、复核期限、事实来源漂移和归档替代链](manifests/vibe-coding/references/docs-lifecycle.md#库存与例行复核)。

## 系统工程与协作

- [x] vibe-coding 的高性能模块实现特化：[对照负载、性能预算与正确性门](manifests/vibe-coding/references/performance-modules.md)。
- [x] vibe-coding 的复杂系统设计：[按功能、数据归属和接口划分子系统，分波并行实现与集成](manifests/vibe-coding/references/complex-systems.md)。
- [x] 敏感模块专项设计与审查：[支付和登录认证的证据门、独立审查与放行边界](manifests/vibe-coding/references/sensitive-modules.md)。
- [x] 修改与交互记录的 Git 本地／远程协作：[本地分支与 worktree 批次、变更记录及按需 Issue、PR、审阅和合并](manifests/vibe-coding/references/git-collaboration.md)。

## 专业制作

- [x] 3D 建模构建操作：复用 [3D 精细建模工作室](mine/3d-modeling-studio/SKILL.md) 的构建、检查与交付流程。
- [x] game-design 游戏设计：复用 [游戏设计 manifest](manifests/game-design/README.md) 的多引擎工作流和工作包。

## 安装兼容

- [x] 修复 Auto-Research 通用一键安装的必需 Skill 名称歧义和缺失：ARIS 依赖采用精确来源；可选写作审计器按需单独获取，不再阻断默认安装。
