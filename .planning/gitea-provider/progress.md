# 进展
- 基线：setup 的选项不含 gitea；旧式 init 返回退出码 2（Unsupported code provider）。
- 本轮开始前的文件内容及哈希已在工作区外保存，作为回退基线。
- 临时 Gitea 1.26.0 + act_runner 0.2.13：私有测试仓分支 push 通过；缺 CHANGELOG 的 PR 失败，补齐后 PR 通过；保护 Tag 的签名 RC 已创建一份预发布。
- 实测发现 checkout 默认会把签名 Tag 替换为其提交。显式传 Tag ref，再校验事件 SHA、Tag 对象和提交；修正后正式版能发布，重跑保留原 Release ID 和发布说明。
- 隔离源仓验证 setup 生成及只读检查、旧式 init 产物一致；原始工作区的外部 Skills 未全部检出，测试不安装这些外部依赖。
- 回归：194 项通过，另有 20 个子测试通过。
