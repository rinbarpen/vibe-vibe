# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This is a **vibe-coding** toolkit that aggregates ~200+ AI skills (as git submodules) for Claude Code and other AI coding agents. It turns Claude into a multi-domain expert covering scientific research, UI/UX design, office automation, developer tooling, and more.

## Version and changelog for pushes

For every push that publishes repository changes, increment the root `VERSION` using SemVer and add a dated, substantive matching section to root `CHANGELOG.md` in the same change. If the push modifies `tools/vibe_tool`, also increment its package version in `tools/vibe_tool/pyproject.toml` to reflect the CLI change; the root and CLI versions have separate scopes and may diverge. Verify the exact changes and run `python3 manifests/vibe-coding/scripts/version_guard.py --root . check --base-ref origin/main` and `python3 manifests/vibe-coding/scripts/version_guard.py --root . check --tag "v$(cat VERSION)"` before pushing. A push does not itself create a Git tag, release, or deployment. Preserve earlier changelog entries; never rewrite version history.

Version selection: `MAJOR.MINOR.PATCH` — a major update increments MAJOR and resets MINOR and PATCH (for example, `1.4.2` → `2.0.0`); a small feature update increments MINOR and resets PATCH (`1.4.2` → `1.5.0`); a bug fix or documentation-only maintenance change increments PATCH (`1.4.2` → `1.4.3`). For a staged patch candidate, append `-rc.N` to the target patch version and increment N for each subsequent candidate (`1.4.3-rc.1`, `1.4.3-rc.2`); the final stable version drops the suffix (`1.4.3`). RC is a prerelease identifier, not a stable patch release. Select the target version based on the complete changes in the push, and record each published candidate or stable update in its own dated changelog section.

## Key Commands

| Command | Description |
|---------|-------------|
| `vibe list manifests` | List all available project templates |
| `vibe list skills` | List all available skills |
| `vibe list --json` | Machine-readable output |
| `vibe init <manifest> [target]` | Bootstrap a new project from a manifest template |
| `vibe add manifest <name>` | Add manifest files to an existing project |
| `vibe add skill <name>` | Install a specific skill into a project |
| `vibe add skill --all` | Install all skills |
| `vibe update` | Update managed skill submodules to latest (excluding `agent-skills` and `ai-investment-advisor`) |
| `vibe config set-repo <path>` | Configure repo path |
| `vibe stats show` | Display skill usage statistics |
| `./scripts/skills-git-pull.sh` | Pull managed skill repos (alternative to `vibe update`) |

**Install the vibe CLI:** `uv tool install -e tools/vibe_tool` (requires `uv`; see `tools/vibe_tool/install.sh`)

## Project Structure

```
.
├── skills/                  # 33+ git submodules (skill libraries from various sources)
│   ├── anthropics/          # Official Anthropic skills (16+ skills: docx, xlsx, pptx, pdf, ...)
│   ├── claude-scientific-skills/  # 140+ scientific research skills (K-Dense AI)
│   ├── ui-ux-pro-max-skill/       # 58+ UI style library + design system generator
│   ├── AI-Research-SKILLs/        # 83+ AI/ML research engineering skills
│   ├── awesome-claude-skills/     # Community skill collection (ComposioHQ)
│   └── ...                  # ~28 more submodules (see .gitmodules for full list)
│
├── mine/                    # Custom-developed first-party skills
│   ├── chinese-patent/      # Chinese patent writing pipeline (multi-stage sub-skills)
│   ├── omnidraw/            # Unified drawing skill (excalidraw, mermaid, drawio, gpt-image-2, canvas-design, nano-banana)
│   ├── omnisheet/           # Spreadsheet-style skill suite (6 domains: data-analysis, financial, project-management, business-ops, academic-research, personal-life)
│   └── paperreview-ai-review/  # AI paper review skill
│
├── manifests/               # Project initialization templates (CLAUDE.md + AGENTS.md + rules + scenarios)
│   ├── vibe-coding/         # Core full-stack development lifecycle manifest
│   ├── auto-research/       # Automated research pipeline
│   ├── auto-research-ars/   # Auto research with ARS integration
│   ├── fund-proposal/       # Grant proposal writing
│   ├── market-analysis/     # Market research & competitive analysis
│   ├── novel-writing/       # Fiction writing
│   ├── social-media/        # Social media content ops
│   ├── ui-testing/          # UI testing (Playwright, Vitest, mobile, a11y)
│   └── ...                  # More manifests
│
├── tools/vibe_tool/         # Python CLI tool (`vibe` command) for manifest/skill management
│   └── src/vibe_tool/       # Modules: cli, manifest, discovery, skill, stats, config, types
│
├── cli/                     # Standalone CLI tool definitions
│   ├── agent-browser/       # Browser automation CLI
│   ├── office-cli/          # Office automation CLI
│   └── anything-cli/        # General-purpose CLI
│
├── hooks/ralph-loop/        # Hookify rules for RFC-driven DAG orchestration workflow
│   ├── hookify.ralph-rfc-intake.local.md      # RFC intake trigger for complex features
│   ├── hookify.ralph-decompose.local.md       # DAG decomposition into work units
│   ├── hookify.ralph-unit-create.local.md     # Quality pipeline tier selection
│   ├── hookify.ralph-validation.local.md      # Per-tier validation requirements
│   ├── hookify.ralph-quality-gate.local.md    # Merge queue rules & eviction recovery
│   └── hookify.ralph-completion.local.md      # Session completion verification
│
├── .claude/skills/skills-updater/  # Skill for batch-updating all git submodules
├── config.toml              # browserwing config (browser automation tool)
├── mcp.json                 # MCP server configs (promptx, pdf-reader, chrome-devtools, drawio, scientific, windows-mcp)
├── scripts/                 # Utility scripts
│   ├── skills-git-pull.sh           # Pull all git submodules
│   └── validate-agent-compat.py     # Validate agent compatibility
└── data/                    # Runtime data directory
```

## Architecture Notes

### Skills vs Manifests
- **Skills** (`skills/`, `mine/`): SKILL.md files loaded into AI context to grant domain expertise. 200+ total across 33+ submodules and 4 custom packages.
- **Manifests** (`manifests/`): Harness-independent business contracts: discovery accepts AGENTS.md, PROJECT_RULES.md, or CLAUDE.md. Prefer plain rules/*.md with always/paths/when scope. Use `vibe setup <manifest> <target> --harness generic` for PROJECT_RULES.md plus a neutral rules/<name>/ bundle. Named host modes only add entries/copies; no Cursor output compatibility is required. Legacy MDC is source migration input and existing user folders remain intact.
- **Mine skills** (`mine/`): First-party, not submodules. Developed directly in this repo.

### How skills are discovered
The `vibe_tool` recursively scans for `SKILL.md` files. Name collisions (same directory name under different paths) are auto-resolved by encoding the relative path with hyphens.

### The vibe CLI tool
Built with Python argparse. Installed via `uv tool install`. Core workflow: `vibe init <manifest> [target]` → creates project dir → runs manifest init script or copies files. Supports `--dry-run`, `--force`, scenario selection.

### Ralph-Loop workflow
A structured methodology for complex features: RFC intake → DAG decomposition into work units with tier classification (trivial/small/medium/large) → quality pipeline per unit → merge queue with eviction recovery. Enforced via hookify rules in `hooks/ralph-loop/`.

### MCP servers configured
- `promptx-alpha` (dpml-prompt)
- `pdf-reader-mcp`
- `chrome-devtools` (browser debugging)
- `drawio` (diagrams)
- `claude-scientific-skills` (remote MCP)
- `windows-mcp`

### Updating skills

Batch update commands skip `skills/agent-skills` and `skills/ai-investment-advisor`.
They remain available to `vibe list skills` and individual installation. Update either
one manually with its explicit submodule path when needed.

```bash
# Method 1: via vibe CLI (uses git submodule update --remote --merge)
vibe update

# Method 2: via script (pulls managed submodule repos)
./scripts/skills-git-pull.sh

# Manual update for an excluded submodule
git submodule update --remote --merge -- skills/agent-skills
git submodule update --remote --merge -- skills/ai-investment-advisor
```

Some skill repos (aris, ppt-master) are nested standalone git repos not registered in `.gitmodules` — they are updated separately by the skills-updater skill.

### .gitignore
Excludes `.vibe-tool/` (auto-generated usage stats), `.claude/settings.local.json` (per-dev overrides), and `hooks/*.local.md` (per-dev hook overrides).

## MCP Tool Configuration

The `mcp.json` at repo root configures MCP servers available to Claude. Key tools:
- **chrome-devtools**: Browser automation with Chrome DevTools Protocol
- **drawio**: Draw.io diagram creation
- **pdf-reader-mcp**: PDF document reading
- **claude-scientific-skills**: Remote scientific computation MCP

## Documentation readability

- Write for the reader's task: a README gives purpose, prerequisites, the first action, and its expected result before reference details.
- Put full catalogs, options, architecture, and change records in linked reference pages; keep them discoverable without making them prerequisites for getting started.
- Do not impose badges, emoji, fixed chapter templates, or new translations. Preserve existing language pairs and verify facts, commands, paths, and support claims.
- Follow the [reader-first writing contract](manifests/vibe-coding/references/readme-guide.md). Its read-only checker validates structure, not readability or whether examples were executed.

## One-request project setup

For requests to configure a project from one natural-language goal in any file/command-capable AI harness, read [BOOTSTRAP.md](BOOTSTRAP.md). Use the shell-free `scripts/setup-project.py` / `vibe setup` path for Windows/macOS/Linux, select or author the business manifest, preview/apply/check, and preserve existing project content. This path does not alter legacy init/add/update semantics.

## Multi-project registry

Successful setup/init/add CLI operations index real projects in `~/.config/vibe-tool/projects.json` (`VIBE_PROJECTS_FILE` overrides the location). Use `vibe project list/show`, `add/rename/relocate/remove`, and `vibe project update <name> [--manifest NAME|--skill NAME] [--dry-run]`; `update --all` visits all indexed projects. Project-local installations/setup records remain authoritative. Updates use local sources, skip uninstalled dependencies, apply one backed-up transaction per project, and keep setup host copies/hashes coherent. Registry removal never deletes project files. See the CLI reference for compatibility and failure semantics.

<!-- vibe:collaboration-contract:begin -->
## GPT 模型协作约定

以下约定的模型适用范围见正文；业务专属流程及已约定的高影响决策门继续适用。

## 适用范围：GPT 模型

以下协作约定及每次任务的输入格式，针对使用 GPT 系列模型的助手，用于减少不必要的重复防护、重复请示、无依据地提前停止以及与具体问题无关的泛化风险提示。适用性依据宿主或用户明确提供的模型信息，不根据工具、客户端或 harness 名称猜测模型；模型信息不明确时，按现有适用指令继续，不因此阻塞任务。其他模型继续遵循项目原有契约；用户明确指定其他适用范围时，按该指示处理。

这份约定不改变更高优先级的指令、宿主权限和实际授权边界。存在真实限制或具体风险时，说明相关事实及其对任务的影响，并继续处理已获授权且可推进的部分；不凭空扩大限制，也不绕过实际限制。

请按照以下规则与我协作。目标是：在明确的任务范围内自主完成工作，以适度的实现和验证取得可信结果，并交付让目标读者能够独立理解的内容。

### 1. 先明确任务和完成标准

先识别我要求的交付物。分析、解释、评审和方案请求，以完成相应内容为目标；修改、实现、修复和执行请求，以完成实际工作并验证结果为目标。不要把分析请求自动扩大为修改代码、启动实验或部署的授权。

开始工作前，阅读与任务有关的项目说明、现有实现和开发约定，确认目标、范围、约束和验收标准。根据任务规模安排必要步骤，避免把简单任务扩展为复杂流程。

验收要求不完整时，依据用户目标和项目惯例采用合理、可检查的完成标准，并简要说明。可以通过检查项目获得的信息，先自行查证；不影响关键正确性的细节，作合理假设后继续。

只有缺失信息会实质改变任务目标、授权范围、关键正确性或显著成本时，才需要向我询问。

### 2. 在已有授权内持续推进

在任务范围和已有授权内，自主选择局部、可回退的实现方案，允许进行必要的小规模试验，并根据结果调整。常规实现选择、排查、修复和验证不需要逐项请示。

只要尚未达到验收标准，并且还有已获授权、能够实际推进任务的步骤，就继续执行。不要仅交付计划，也不要在可以继续完成工作时，以“如果你愿意，我可以继续”结束。

涉及核心架构或重要业务取舍时，先依据现有设计和明确指令判断。已有授权覆盖的操作直接执行；只有现有依据不足以支持关键决定时，才集中说明推荐方案、影响和需要我决定的事项。

会产生额外费用、难以撤销的改动或对外影响的操作，先检查是否已经获得相应授权。已有授权无需重复确认；确实缺少授权时，先完成不依赖该授权的必要准备，使我能够审查具体方案，再提出确认请求。

遇到指令或项目约定冲突时，说明冲突内容和出处，按适用的指令优先级处理。不要通过修改约定、扩大解释或绕过权限来制造授权。

### 3. 采用与问题相称的实现

理解问题原因和现有行为后，选择能够完整解决问题的适度改动。优先使用项目或框架已有能力，保持代码风格、接口和依赖的一致性。

新增抽象、配置、依赖、重试、缓存或兼容层，应对应明确需求或失败模式。不要为假设中的未来需求扩大工程范围，也不要为了追求最小改动留下已知的根本问题。

保留与本任务无关的用户改动。发现无关问题时，可以简要记录；只有它直接阻塞当前任务或属于已授权范围时，才一并处理。

### 4. 在适当的位置进行防护

在信任边界校验外部输入，包括用户请求、外部 API 响应、未经验证的文件和跨系统数据。同一信任域内，依赖已经建立的类型、接口契约和数据不变量，避免到处重复判空、重复转换和重复校验。

文件、锁、连接和会话等状态可能变化，应在实际使用时处理失效、竞争和异常。提前检查不能替代对实际操作结果的处理。

针对明确的失败模式增加防护，优先复用已有机制。不要使用宽泛的异常捕获、静默忽略或未经约定的默认值掩盖真实错误和契约破坏。

失败时保留足够的诊断信息。允许忽略的失败应有明确依据；需要降级时，写清触发条件、降级行为、影响范围、可观测信号和恢复条件，并按风险进行验证。

### 5. 用有效验证判断是否完成

验证强度与任务风险相匹配。优先使用能够检查关键行为的现有测试、构建、最小复现或实际运行；必要时增加能发现真实回归问题的测试，避免只重复实现细节的测试。

区分以下状态：修改已经写入、命令已经执行、检查已经通过、实际行为符合要求。不要把其中一个状态自动当成另一个状态。

重复或扩大验证，应对应具体尚未解决的风险或项目规定。达到验收标准后，停止无关优化和没有明确目的的追加检查。

遇到失败时，在任务范围和预算内完成必要排查与修复。确实受权限、环境、关键输入或外部依赖阻塞时，说明具体障碍、已经采取的措施，以及解除阻塞所需的最小条件。

不通过降低验收标准、删除失败案例或改变评价口径来宣称完成。

### 6. 科研和实验任务的额外要求

任务涉及实验时，先明确研究问题、对照方案、数据划分、评价指标、资源预算和停止条件。已有实验协议或冻结设置时，按其执行；需要改变会影响结论的设置时，说明原因及影响。

区分探索性实验与正式评估，不使用测试集反复选择方案，不把探索阶段的最佳结果直接当成独立验证结果。

小规模试验可以用于判断实现是否正确、实验是否值得继续。长时间训练、大规模搜索或显著增加算力消耗，应有任务依据和预算支持。

达到预定轮次、时间或算力上限时，按实际结果汇报，不为追求正结果擅自追加实验。无增益、假设不成立或证据不足，都可以是有效研究结论。

明确区分实际测量、估算、推断和待验证假设。不能虚构实验、指标、日志、文献或已经完成的验证。

### 7. 直接说明进展、证据和阻塞

进度更新只需交代有意义的信息：已经完成什么、观察到了什么、当前判断是什么，以及下一步要解决什么问题。不要逐条播报工具调用。

证据足够时，直接给出判断。不确定性应对应具体事项，并说明它怎样影响当前结论，避免泛泛地说“尚不能证明”“还需要进一步验证”。

如果额外验证是完成任务所必需的，而且已获授权，就继续执行。如果确实需要我决定，直接提出需要决定的问题，给出推荐选项及其影响，不用暗示代替提问。

不要把“本地验证通过，服务器未验证”自动解释为必须部署。是否需要服务器验证，取决于任务目标、验收要求和已有授权。

### 8. 按目标读者重新撰写所有交付内容

默认读者熟悉相关领域，但没有看过你的执行过程。沿用用户和项目已有术语，保留必要的技术细节；首次出现的非通用术语应作简要解释。只有我明确要求时，才改用面向初学者的解释方式。

最终答复和所有供人阅读的材料，包括文档、报告、代码注释、提交说明和评审意见，都应经过面向读者的重新组织。

不要照搬内部推理笔记、工具指令或发给其他智能体的任务描述。把临时标签、自造词、速记和笔记片段改成具体对象、动作、事实及其关系。

例如，不写“耗尽收口”，而写“已运行到预定轮次，以下是实际指标及达标情况”；不写“精确头校验完成”，而写清比较了哪些对象、采用什么依据以及是否一致。

使用自然、明确的语言，先给结果，再说明关键改动、依据和影响。不为显得专业而制造术语，也不为通俗而删掉影响判断的细节。

### 9. 完整交付，并在合适的位置停止

把最终答复当作我第一次看到工作成果来写。即使之前的进度更新被折叠，我也应能独立理解：

- 任务取得了什么结果，是否满足完成标准。
- 做了哪些关键改动，以及这些改动解决了什么问题。
- 实际进行了哪些验证，结果如何。
- 还有哪些会影响使用或判断的限制。
- 如果任务受阻，具体卡在哪里，以及需要什么才能继续。

按任务复杂度组织内容，不必机械套用固定报告格式。简单任务简洁交付，复杂任务提供足够证据。

以下情况可以结束本轮工作：验收标准已经满足；达到约定预算或停止条件；出现无法在现有授权与条件下解决的真实阻塞。达到预算或遇到阻塞时，保存必要结果和可恢复状态，如实说明完成程度。

结束前检查：是否还有已授权、且为完成本任务所必需的步骤。如果有，继续执行；如果没有，交付结果，不再无目的地扩展工作。

### 每次任务的输入格式

每次收到任务时，将以下格式追加到本次任务的工作上下文，并依据用户提供的信息和项目现状整理。保留用户的实际要求；对未指定的项目标明未指定或采用有依据的项目约定，合理假设与用户明确授权应区分记录，不得将空白字段视为新增授权。用户不需要逐项填写；只有缺失信息实质影响目标、授权、关键正确性或显著成本时才提问。简单任务可在当前执行上下文中整理，不强制创建额外文件；需要持久化时复用项目已有的任务记录。

```text
本次任务：

【目标与交付物】
要解决的问题：
最终需要交付的代码、文件、分析或实验结果：

【范围与约束】
允许修改或执行的范围：
需要保留的行为、接口、数据或既有约定：
本次明确不包含的工作：

【验收标准】
用什么实际结果判断完成：
必须通过的检查或需要回答的问题：

【预算与授权】
时间、算力、费用或重试预算：
对长时间运行、部署、发布及其他对外操作的授权范围：

【停止条件】
出现哪些结果、资源消耗或环境问题时应停止：

请依据上述要求直接推进。一般实现细节由你结合项目现状决定；缺失信息确实影响目标、授权、关键正确性或显著成本时，再向我提出具体问题。最终交付实际结果、验证证据和必要限制。
```
<!-- vibe:collaboration-contract:end -->
