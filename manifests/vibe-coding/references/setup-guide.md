# Vibe Coding 安装与配置参考

初次使用从[模板首页](../README.md)开始。本页只在选择场景、托管平台和运行依赖时查阅。

## 安装方式与依赖

使用 `vibe init` 创建新项目，使用 `vibe add manifest` 为已有项目增加配置。CLI 会安装模板声明的必需 Skills；直接运行 `scripts/vibe-init.sh` 只安装骨架，不安装这些依赖。

安装不会自动完成业务应用、部署服务或运行测试。[项目路线图](roadmap.md)按需启用；安装和更新只分发工具与示例，保留已有路线图。项目已有的业务约定优先，不把模板规则当成用户对外部动作的批准。

## 首次设置协作方式

仅此模板的 `vibe setup`、`vibe init`、`vibe add manifest` 和直接运行的 `scripts/vibe-init.sh` 接受 `--collaboration=solo|team|cross-team`。预览与正式安装使用同一选项。省略时新项目写入 `solo`，已有模式则保留。项目根目录 `VIBE_COLLABORATION` 是可跟踪的普通文本文件，放一行模式名。不要放在忽略的本地工具目录中。

重复安装不能用不同值或 `--force` 改模式；更新不会把模板默认值写回项目。旧项目缺少此文件时按单人处理；如需团队协作，首次补配时显式选择。若文件丢失或损坏，先从项目可信版本恢复，不从任务记录猜测。现有项目的模式变更属于单独的项目决策，本版本不提供运行时切换命令。详见[协作责任](collaboration-modes.md)与[工作检查点](task-context.md)。

## 托管平台与内网实例

首次安装默认 `--provider=github`。选择的是模板和托管工作流，不是协作模式、远程地址或联网许可。团队也能只用本地 Git；单人选择 Gitea 仍是 Solo。以下是不同新项目的示例，任选一条：

```bash
vibe setup vibe-coding ./solo-app --harness generic
vibe setup vibe-coding ./team-app --harness generic --collaboration=team --provider=gitea
vibe setup vibe-coding ./shared-app --harness generic --collaboration=cross-team --provider=gitee
vibe setup vibe-coding ./offline-app --harness generic --collaboration=team --provider=git
```

- `github`、`gitlab`、`gitee`、`gitea` 分别生成对应的 `.github/`、`.gitlab-ci.yml`、`.workflow/`、`.gitea/` 资源。`git` 不加托管流水线。所有平台使用同一套[本地并行检查](parallel-check.md)。
- 内网域名、端口和仓库路径沿用项目已有 Git remote，不把账号或令牌写进计划。已有 `origin` 时可按下例只读核对；Gitee 换成 `--provider gitee`。命令不验证实例、Issue 或 CI 的实时状态。
- 流水线另按实际实例配置。隔离网络中的 [Gitea](gitea-guide.md) Runner 需可访问所用 action 或配置内部镜像。Gitee 发布模板默认面向公共 API；自建实例先核对兼容性并为发布命令显式设置内部 `--api-base`。只需内网 Git 和本地检查时选 `git`。

```bash
python3 scripts/git_collaboration.py inspect --root . --mode hosted --remote origin --provider gitea
```

**修改平台**：CLI 重复安装省略 `--provider` 时沿用已有记录。setup 项目重跑原命令，加新 `--provider`，先用 `--dry-run` 预览；init/add 项目用 `vibe update manifest vibe-coding <项目目录> --provider=gitea --dry-run`，确认后去掉预览参数。不会切换 `VIBE_COLLABORATION`，也不迁移远程仓库、工单或自动删除旧流水线。setup 切换后不再校验旧平台专用文件；它们仍可能触发任务，启用新流水线前需核对和处理。直接运行 Bash 脚本不登记 CLI 安装记录，每次应显式传入非默认平台。

**要连接内部工单系统？** 安装时只选平台，不登记账号或令牌。[工单同步](task-sync.md)按请求用 `--api-base` 指明 API 的实际 HTTPS 地址（含路径前缀和版本），`--token-env` 指定环境变量名。仅用本地 Git 的团队也可在独立工作区[联调与合并](integration.md)，无需工单服务。

## 更新与回退

用 `setup` 安装的项目沿用原命令刷新；也可用 `vibe project update <登记名> --manifest vibe-coding`。项目自行修改过的 README 在刷新时保留，不再按初始模板哈希校验。未改动的受管 `VIBE.md` 会更新协作指令；本地另有修改时先解决冲突。原本就有独立项目账本的项目继续用单独的指令文件。

`vibe update manifest vibe-coding <项目目录> --dry-run` 预览，去掉 `--dry-run` 后更新。默认复用安装记录；旧项目按提示补齐适用的 provider/scenario/owner/org/repo/email 参数。更新保留项目 README、版本和数据，有变更时打印本次独立恢复命令。

新依赖不会通过 update 自动补装；需要时显式安装。图和文档工具只分发列明的资源，不复制任意 references/scripts。

## Skills 首次配置

Matt Pocock 工程技能在使用前需按 `/setup-matt-pocock-skills` 完成项目设置。安装副本不等于设置已执行；发布的工程/效率/杂项来源之外的翻译维护、beta 与退休内容不属于默认依赖。设计技能列表是可选资源，不保证每一项都已安装。

下面的标志是初始化脚本的接口；`vibe init --help` 与具体脚本的帮助是各自接口的依据，脚本标志不一定全部经 CLI 透传。

### Available Init Flags

```
--scenario=<name>[,<name>...]   15 scenarios (agent-dev, api-service, cli-tool, cross-platform,
                                  data-pipeline, distributed, frontend, fullstack-web,
                                  llm-dev, research, saas,
                                  desktop-electron, desktop-tauri, desktop-flutter,
                                  wechat-miniprogram)
--cloud=<provider>              vercel / cloudflare / tencent / alibaba / huawei
-o, --owner <owner>             CODEOWNERS default owner
--org <org>                     GitHub organization
--repo <repo>                   GitHub repository
--email <email>                 Security contact email
--provider=<name>             git / github / gitlab / gitee / gitea (default: github)
--git / --no-git                Git initialization (default: auto)
-f, --force                     Overwrite existing files
-n, --dry-run                   Preview without writing
```

自建 Gitea 的 Runner、分支和 Tag 保护、发布与文档托管见 [Gitea 指南](gitea-guide.md)。

### Scenarios Summary

安装后从项目根目录的 `references/scenarios/INDEX.md` 打开本次所选场景的指南。多场景各有一份指南，原有项目指令保持独立。未选择场景时索引标明无场景。切换场景后，以更新后的索引为准；以前的指南可能仍保留，不代表仍在使用。已安装项目按原路径更新：通用 setup 项目重新运行 `vibe setup`，init/add 项目按需使用 `vibe update manifest`。

| Scenario | Focus | Languages |
|----------|-------|-----------|
| `agent-dev` | AI agent systems | Python, TypeScript |
| `api-service` | REST/gRPC backend | Go, TypeScript, Java |
| `cli-tool` | CLI utilities | Go, Rust, TypeScript |
| `cross-platform` | Multi-platform apps | TypeScript, Rust |
| `data-pipeline` | ETL and data processing | Python, Go |
| `distributed` | Distributed systems | Go, Rust |
| `fullstack-web` | Full-stack web apps | TypeScript + Go |
| `llm-dev` | LLM applications | Python, TypeScript |
| `research` | Research/experimentation | Python |
| `saas` | SaaS products | TypeScript + Go/Python |
| `frontend` | Pure frontend apps | TypeScript |
| `desktop-electron` | Electron desktop | TypeScript + Node.js |
| `desktop-tauri` | Tauri desktop | TypeScript + Rust |
| `desktop-flutter` | Flutter desktop | Dart |
| `wechat-miniprogram` | WeChat Mini Program and AI mode skills | TypeScript/JavaScript, WXML, WXSS |

## Language Support

| Language | Reviewer | Build Resolver | Patterns | Testing |
|----------|----------|----------------|----------|---------|
| Go | go-reviewer | go-build-resolver | golang-patterns | golang-testing |
| Rust | rust-reviewer | rust-build-resolver | rust-patterns | rust-testing |
| Python | python-reviewer | — | python-patterns | python-testing |
| TypeScript | typescript-reviewer | build-error-resolver | frontend-patterns | e2e-testing |
| Java | java-reviewer | java-build-resolver | java-coding-standards | springboot-tdd |
| Kotlin | kotlin-reviewer | kotlin-build-resolver | kotlin-patterns | kotlin-testing |
| C++ | cpp-reviewer | cpp-build-resolver | cpp-coding-standards | cpp-testing |
| C# | csharp-reviewer | — | dotnet-patterns | csharp-testing |
| Dart/Flutter | flutter-reviewer | dart-build-resolver | dart-flutter-patterns | flutter-test |

## Cloud Platforms

| Platform | Deploy Command | Reference |
|----------|---------------|-----------|
| Vercel | `vercel deploy --prod` | `references/cloud-platforms/vercel.md` |
| Cloudflare | `wrangler deploy` | `references/cloud-platforms/cloudflare.md` |
| Tencent Cloud | `serverless deploy` | `references/cloud-platforms/tencent-cloud.md` |
| Alibaba Cloud | `fun deploy` | `references/cloud-platforms/alibaba-cloud.md` |
| Huawei Cloud | `fgs deploy` | `references/cloud-platforms/huawei-cloud.md` |

## Desktop Frameworks

| Framework | Best For | Reference |
|-----------|----------|-----------|
| Electron | Full Node.js + Chromium access, mature ecosystem | `scenarios/desktop-electron/` |
| Tauri | Minimal binary, Rust backend, best security | `scenarios/desktop-tauri/` |
| Flutter Desktop | Shared mobile+desktop codebase | `scenarios/desktop-flutter/` |

See `references/desktop-frameworks.md` for full comparison and decision guide.

## Version records and CI/CD

Initialization creates root `VERSION` and `CHANGELOG.md` unless already present. Every version bump must add a meaningful Changelog section in the same change. Before merging, run `python3 scripts/version_guard.py check --base-ref origin/main`; tag releases use `check --tag vX.Y.Z` and publish that section only.

Optional POSIX hooks are `scripts/ci.sh` and `scripts/build.sh`; existing `dist/` files are attached to the release.

Select `--provider=git` for a local-only workflow, or choose GitHub, GitLab, Gitee, or Gitea. GitLab needs runners; Gitee needs Gitee Go plus `GITEE_OWNER`, `GITEE_REPO`, and secret `GITEE_TOKEN`. Release details are maintained in the project's `.cursor/references/release-process.md`.

## Dependencies

- **Bash**: Init and maintenance scripts.
- **Git**: Version control.
- **GitHub CLI** (`gh`): Optional for GitHub repository operations and CI monitoring.
- **Language toolchains**: Go, Rust, Python (uv), Node (pnpm), Java (maven/gradle) as needed.
- **Cloud CLIs**: Platform-specific CLIs for cloud deployments.

