# Blender MCP 接入与建模

可选使用第三方 [MCP for Blender](https://github.com/ahujasid/mcp-for-blender)，它由 Blender 插件中的本地 TCP 桥接与独立的 stdio MCP 服务组成，并非 Blender 官方产品。Linux 上需运行带图形事件循环的 Blender；后台模式不会启动桥接。工具支持执行 Blender Python，桥接默认监听本机回环地址，应避免暴露给不受信任的进程或网络。

此前建议的 `okimesem1983/blender-ai-mcp-addon` v1.0.0 发布包包含从附带 `.blend` 提取并执行混淆 Python 的启动路径；不要依照原指南安装该包。

## 安装与连接

1. 按 [上游安装说明](https://github.com/ahujasid/mcp-for-blender#manual-setup-in-case-the-automatic-setup-doesnt-work) 安装客户端服务和 Blender 插件；启用插件。先检查版本、来源和对已有设置的影响。
2. 打开 Blender，在 3D Viewport 的 N 面板查看 MCP for Blender 是否已连接；必要时手动启动。默认桥接端口为 `127.0.0.1:9876`，与 MCP 客户端配置中的 stdio 服务是不同层。
3. 为 MCP 客户端配置 `mcp-for-blender` 命令并重新加载；按需设置 `BLENDER_MCP_DISABLE_TELEMETRY=1`。发现工具后调用 `get_scene_info` 验证实际连接和场景内容。测试后关闭不再需要的 Blender 实例。
4. 先备份原 `.blend`，确认场景、单位、目标对象及保存路径；分步修改并检查。工具返回成功不等于视觉质量或交付通过，继续执行本 Skill 的审计、多视角评审和重新导入流程。

测试记录：Linux x86_64、Blender 4.5.17 LTS、上游 2.5.0，在虚拟显示下发现 12 个 MCP 工具并通过 `get_scene_info` 读取默认场景。其他版本和环境按实际结果验证。

本仓库的 Miku 建模测试目前为低质量静态研究样稿，人物与官方形象仍有明显差距；等待后续模型能力更新后再继续优化，详见 `output/blender-mcp-test/README.md`。
