# 关键决策
- 复用现有版本和发布门。Gitea PR 以实际目标提交比较，Tag 发布在对应签名 Tag 经人工推送后执行。
- Gitea Actions 使用独立配置、实例 Runner 和作业令牌；以 Gitea 1.26 的权限语义为基线。
- Pages 不沿用 GitHub 专属部署；仓库 Markdown 与外部静态站分别说明。
