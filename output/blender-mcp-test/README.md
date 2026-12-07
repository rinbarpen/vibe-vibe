# Blender MCP 建模测试

本目录保存 Blender 4.5.17 与 MCP for Blender 2.5.0 的建模测试产物。`industrial_*` 为工业模型；`miku_classic_v3/MIKU_classic_v3.blend` 为参考 [初音未来官方经典服装三视图](https://piapro.net/intl/images/official_cos_miku.jpg) 制作的静态研究样稿。相邻 PNG 为实机渲染预览。

**质量状态：待改进。** 人物面部、眼型、服装细节、身体连接和头发仍与官方形象有明显差距；模型未完成绑定、表情、UV、贴图及变形验证，不作为生产级资产。等待后续模型能力更新后继续优化。较早的 Miku 工程是过程版本，保留供对比。

`miku_classic_v3/build.py` 是当时的 Blender Python 构建记录，路径和输出目录依赖运行环境；它不是独立安装器。官方参考图未包含在本目录；对外使用角色形象前请查阅[角色使用指南](https://piapro.jp/license/character_guideline)。
