# Gitea：从项目初始化到首次发布

先按 模板的安装指南准备所需 Skills，再为新项目选定 Gitea：

```bash
vibe setup vibe-coding ./my-project --provider gitea --harness generic --dry-run
vibe setup vibe-coding ./my-project --provider gitea --harness generic
```

生成的 `.gitea/` 含 CI、Release 与手动静态站三个 Actions 工作流、一份缺陷 Issue 模板和一份 PR 模板，不生成 GitHub Actions 或 Pages 配置。也可用 `vibe init vibe-coding ./my-project --provider gitea` 或在已有项目用 `vibe add manifest vibe-coding . --provider gitea`。仅需骨架、不装 Skills 时，在模板源码目录运行 `bash scripts/vibe-init.sh <项目目录> --provider=gitea`。

## 启用 Actions，保护默认分支

1. 以 **Gitea 1.26** 为配置基线。管理员开启实例和仓库的 Actions，并注册一个映射到可用 Linux 环境的 `ubuntu-latest` Runner（Git、Python 3.10+、POSIX shell 和供 `actions/checkout@v4` 使用的 Node.js 20+）。Runner 需访问实例和工作流中显式指定的 GitHub checkout action；内网环境若无外网，先将 action 镜像到内网并更新两个 `uses:`。将执行 PR 代码的 Runner 与生产环境、生产凭据隔离。参见 [Actions Quick Start](https://docs.gitea.com/usage/actions/quickstart/)。
2. 在测试分支创建一次 PR，确认 **Vibe CI** 通过。它用 PR 的目标提交（不是源分支前一个提交）检查版本与变更记录；普通分支 push 比较推送前的提交。仓库可选的 `scripts/ci.sh` 失败会使检查失败。
3. 在仓库 **Settings → Branches** 为默认分支设置保护，按实际流程要求评审和状态检查。先从 PR 读取该实例报告的检查名称，再加入必需检查列表，不照抄 GitHub 的名字。参见 [Protected branches](https://docs.gitea.com/usage/access-control/protected-branches/)。

## Issue、PR 与私有实例

建 Issue 或 PR 时使用仓库模板。先查是否已有同类 Issue/PR；没关联事项也可直接开 PR。评审意见在原 PR 回复，修复后把测试结果和目标提交一起记录。不把未结束的检查当作通过。

自建域名可显式指定平台；下面是本地只读预检，不联网，也不验证 Issue 状态：

```bash
python3 scripts/git_collaboration.py inspect --root . --mode hosted --remote origin --provider gitea
```

## Tag 与 Release

- 在 **Settings → Tags** 为 `v*` 建立[受保护 Tag](https://docs.gitea.com/1.26/usage/access-control/protected-tags/)，仅允许发布维护者管理匹配的 Tag，不把 Actions 作业身份加入允许列表。先在测试仓确认普通贡献者改不了 Tag、有权限的维护者可以推送。
- 发布维护者在已审查的提交对齐 `VERSION` 与 `CHANGELOG.md`，运行 `python3 scripts/version_guard.py check --tag "v$(cat VERSION)"`，再创建、验证签名的 Tag：`git tag -s "v$(cat VERSION)" -m "Release v$(cat VERSION)"` 和 `git tag -v "v$(cat VERSION)"`。确认发布后只推送这个 Tag，不批量推送其他 Tag。
- **Vibe Release** 使用作业自带的 `GITEA_TOKEN`，需要实例和仓库允许 `code: read`、`releases: write`；无需额外配置个人令牌。生产实例应使用 HTTPS。参见 [Actions 作业令牌权限](https://docs.gitea.com/1.26/usage/actions/token-permissions/)。
- 作业验证 Tag、提交、版本与发布说明，只为已存在、对象 ID 与本地一致且指向同一提交的远程 Tag 生成 Release，保留已存在的 Release。SemVer 的 `-rc.1` 等后缀标记为预发布。发布前运行可选的 `scripts/build.sh`，将 `dist/` 顶层普通文件上传为 Release 附件（不递归，不接受软链接）。目录为空时只发说明。发布流程不部署应用或静态站。需要自动验证签名时，另在项目中配置可信签名密钥和验证规则；版本检查本身不是签名校验。
- 上传后从同一个 Gitea 实例读取附件比对 SHA-256。实例需允许附件类型和大小，并在同源提供下载（不跟随重定向）。Release 已创建但少了一部分文件时，从原 Tag 重跑只补传缺失附件；同名但内容不同会报错，原附件保持不变。产物应可重复构建，避免同时重跑同一个 Tag。错误版本通过新修复版本发布，不移动已发布 Tag。

## 静态站：手动部署到自己的 Linux 主机

README 与 Markdown 仍可直接在 Gitea 阅读。这里部署的是静态 HTML，不依赖 GitHub Pages，不由 PR、普通推送或 Tag 触发。查看[工作流图](gitea-delivery-workflow.svg)和[可编辑源](gitea-delivery-workflow.json)。

1. **准备主机**：建立只用于此站的普通 SSH 用户，让它可写站点根目录（例如 `/srv/vibe-site`）。把生成项目里的 `scripts/gitea_static_site.py` 安装为主机上的 `/opt/vibe/gitea_static_site.py`，脚本应由管理员管理，不让部署账号改写。使用 Python 3.10+；静态服务器只提供 `/srv/vibe-site/current` 下的文件，关闭脚本执行和目录索引。由静态服务器负责 HTTPS 和访问控制，公开前核对输出目录。
2. **限制部署密钥**：为该项目单独生成密钥，给普通 SSH 用户的 `authorized_keys` 增加一行（替换公钥）：

   ```text
   restrict,command="python3 /opt/vibe/gitea_static_site.py receive --root /srv/vibe-site" ssh-ed25519 AAAA… project-site
   ```

   该[强制命令](https://man.openbsd.org/sshd.8#AUTHORIZED_KEYS_FILE_FORMAT)只接收站点包，不为流水线开放远程 shell。SSH 主机公钥从管理员可信渠道确认；非 22 端口使用 `[主机]:端口` 格式的 `known_hosts` 条目。
3. **配置项目**：在 Gitea Actions 仓库变量填入 `VIBE_SITE_HOST`、`VIBE_SITE_USER`，按需填 `VIBE_SITE_PORT`（默认 22）。仓库 Secrets 填入 `VIBE_SITE_SSH_KEY`（专用的无交互部署私钥）和 `VIBE_SITE_KNOWN_HOSTS`（已核对的主机公钥条目）。Runner 需有 OpenSSH 客户端并能访问目标主机。仅在仓库工作流和 Runner 被信任时启用；不要给来自 fork 的代码访问该部署 Runner 或密钥。
4. **构建并部署**：已生成 HTML 可放 `docs/`，或用 `VIBE_SITE_DIR` 指定另一个项目内子目录。需要构建时添加 POSIX `scripts/build-site.sh`，将 HTML 写到环境变量 `VIBE_SITE_OUTPUT`（未配置目录时默认 `dist-site`）。目录根必须有非空的 `index.html`，只打包普通文件（最多 10,000 个、512 MiB，不接受软链接）。配置确认后设置仓库变量 `VIBE_SITE_ENABLED=true`，从默认分支手动运行 **Vibe Static Site**，检查 HTTPS 首页和关键资源。
5. **保留和回退**：主机验证整个站点包并解包成功后，原子切换 `current`。失败时保留原站；首次部署失败时不会创建可服务版本。流水线会记录当前及上一版本 ID。站点内容有问题时，管理员登录主机，使用站点账号激活保留的版本：

   ```bash
   python3 /opt/vibe/gitea_static_site.py activate --root /srv/vibe-site --release <旧版本ID>
   ```

   回退后访问站点确认。版本默认保留，由管理员按磁盘容量定期清理不再需要的旧版本，保留正在服务和计划回退的版本。

### 复现流程图

在项目根目录运行：

```bash
python3 scripts/render_codegraph_workflow.py --source references/gitea-delivery-workflow.json --output references/gitea-delivery-workflow.svg
# 对同一命令追加 --check，执行只读漂移检查。
```

## 已有项目更新

已安装项目使用 `vibe update manifest vibe-coding . --provider gitea --dry-run` 预览，确认后去掉 `--dry-run`。由 setup 管理的项目还应以原 harness、场景及新 provider 重跑 setup 并以 `--check` 验证。切换不删除原有平台文件或修改 remote；启用 Actions 前单独核对旧工作流是否仍会被实例识别。更新生成的恢复命令可回退本次本地变更。
