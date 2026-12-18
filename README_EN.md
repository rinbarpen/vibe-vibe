# vibe-vibe

**English** | [简体中文](README.md)

Install the skills and project rules needed for AI-assisted coding, research, writing, and office work.

Install a **Skill** for one capability, or choose a **Manifest** for project-level working conventions. Your AI assistant uses the installed resources in the target project.

All manifests include a [GPT-specific collaboration contract](docs/collaboration-contract.md) (Chinese) alongside their domain-specific workflows. See the [GPT collaboration workflow](docs/collaboration-workflow.svg).

## Let your AI set up the project

Already using an AI harness that reads/writes project files and runs commands, such as Codex or Claude Code? Give it one request in your target project:

> Read https://github.com/rinbarpen/vibe-vibe/blob/main/BOOTSTRAP.md and configure this directory for [project goal]: select or create a suitable manifest, install its skills using ordinary Markdown project rules, and verify the setup.

The AI follows the [setup contract](BOOTSTRAP.md): inspect the environment, select or author the workflow, preview and install, then verify resources and report rollback. The setup entry uses Python 3.10+ standard libraries on Windows, macOS, and Linux; no Bash or globally installed CLI is needed. The AI handles missing Git/Python prerequisites first. Configuration does not replace the actual application, research, or writing task.

## Vibe Coding: choose collaboration at initialization

`vibe-coding` defaults to **Solo**. For a shared project, pass `--collaboration=team` or `--collaboration=cross-team` on the first `vibe setup`, `vibe init`, or `vibe add manifest`. The project stores the choice in `VIBE_COLLABORATION`. Reinstalling, updating, changing AI assistants, or opening a team task does not switch a Solo project to Team.

**Choose hosting separately.** New projects default to GitHub. For an internal Gitea team, run `vibe setup vibe-coding ./team-app --collaboration=team --provider=gitea`. Other choices are `gitee`, `gitlab`, and local `git`. Choosing a host never enables Team mode.

**What can run together?** [Offline parallel checks](manifests/vibe-coding/references/parallel-check.md) (Chinese) group tasks by dependencies, write paths, resources and contract versions. Solo users can plan multiple AI tasks without assigning work or going online.

**Picking up tomorrow?** Ask for a summary without writing files, or save an optional checkpoint. A fresh session can compare it with local Git and show what changed. No ticket or team roster is required.

**Passing work to a teammate?** Team and Cross-team support [claims and handoffs](manifests/vibe-coding/references/task-handoff.md) (Chinese). Use your existing tracker. Status checks are read-only; ownership changes only after the recipient accepts and the recorded change is verified.

**What changed, and can we merge?** [Issue sync](manifests/vibe-coding/references/task-sync.md) (Chinese) is offline by default. Opt in to read issues and PRs/MRs; preview changes before writing. [Integration checks](manifests/vibe-coding/references/integration.md) (Chinese) match combined tests and decisions to the exact candidate. Local merges require an explicit request. A closed issue is not proof of acceptance.

[Setup examples](manifests/vibe-coding/references/setup-guide.md) · [Checkpoint, resume and sync](manifests/vibe-coding/references/task-context.md) · [Delivery modes](manifests/vibe-coding/references/delivery-modes.md) (Chinese)

## Recommended multi-model workflow

By default, the lead splits work by dependency in every manifest. When the host and budget allow, it dispatches two or more independent tasks together, then integrates and verifies the results. For example, one agent can check user evidence while another looks for gaps in acceptance criteria. Simple tasks stay with the lead; hosts without delegation run tasks sequentially. The host runs the agents.

**Check the task list before delegation.** Both host entries link to the [To-Do rules](docs/todo-contract.md) in `VIBE.md`. Run `vibe todo` in the project root to inspect tasks, acceptance criteria and readiness. The lead maintains `VIBE.todo.json`; the command is read-only. Set `subagent_max_depth` in [VIBE.settings.json](VIBE.settings.json): 0 disables delegation, 1 (default) lets the lead delegate to multiple subagents, and 2 allows one more level. Repository defaults seed new settings. Edit the project copy independently; refresh preserves it and the task list.

**Resume after an interruption.** Run `vibe todo resume` on entry. After editing the task list, run `vibe todo checkpoint` to save a snapshot and rebuild `.vibe/graph/tasks.svg`. Before handing off, run `vibe todo verify` for file integrity and `vibe todo --check` for completion. See the [worked example and recovery steps](docs/task-memory.md).

For optional cross-model collaboration, use **Gemini-Neon or Opus-5.5 to coordinate, and GPT to execute**. The coordinating model defines the goal, constraints, and acceptance criteria, delegates the work, and reviews the evidence. GPT reads the project rules, changes files, runs checks in the actual project environment, and reports changes, commands, results, and unverified items.

The user retains decisions on facts, significant trade-offs, and submission. Choose the names actually offered by your client; these are suggested roles, not a claim that this repository provides the models or automatic orchestration.

1. In an environment with access to the project and required tools, have the coordinating model read the project rules and give GPT a specific task, scope, acceptance criteria, and content to preserve.
2. Use same-model subagents if cross-model delegation is unavailable. If GPT is required, delegate through a supported client or hand off manually and return the results and evidence to the coordinator.
3. The coordinator checks the acceptance criteria and sends concrete findings back for fixes and retesting. The user decides when goals must change or essential access is missing.

For example, validating Word equation editing and macros requires GPT to have actual access to desktop Word on Windows or macOS. When the models run on different machines, transfer the files and results explicitly. Linux file-structure checks do not demonstrate Word equation editing or VBA execution. Confirm the clients' and model providers' data-handling policies before sharing unpublished application materials. See the [common multi-model contract](docs/multi-llm-contract.md) and [workflow](docs/multi-llm-workflow.svg) used by all manifests.

## Use the CLI manually

You need Git, Python 3.10+, and [uv](https://docs.astral.sh/uv/). Run:

```bash
git clone --recurse-submodules https://github.com/rinbarpen/vibe-vibe
cd vibe-vibe
uv tool install -e tools/vibe_tool
vibe list manifests
```

The last command should list available templates such as `vibe-coding` and `ui-testing`. Skip the first two lines if you already cloned the repository. Without a global CLI, use the [local Python entry point](docs/cli-reference_EN.md#update-without-installing-the-cli).

## Choose a task

| What you need | Entry point |
| --- | --- |
| Add one capability to an existing project | `vibe add skill <name> <project-directory>` |
| Configure development rules for a new project | `vibe setup <template> <project-directory> --harness generic` |
| Add a rule set to an existing project | `vibe add manifest <template> <project-directory>` |
| Sync installed rules or skills | [Updates, backups, and rollback](docs/cli-reference_EN.md#sync-installed-skills-and-manifests) |
| Track projects and update by name | [Project registry and updates](docs/cli-reference_EN.md#manage-multiple-projects) |

For example, preview and then apply full-stack development rules to a new project:

```bash
vibe setup vibe-coding ../my-project --harness generic --scenario=fullstack-web --provider=git --dry-run
vibe setup vibe-coding ../my-project --harness generic --scenario=fullstack-web --provider=git
```

This creates `PROJECT_RULES.md`, an ordinary `AGENTS.md` import entry, skills, and a `rules/<template>/` bundle in `../my-project`. No Cursor loader is required; other harnesses can read `PROJECT_RULES.md` directly. Select `--harness codex|claude|both` for named host entries; see [rule distribution](docs/cli-reference_EN.md#harness-independent-rules). It provides project context, not an implemented or deployed application. Open that directory in your AI assistant and give it the actual task.

`--provider=git` selects a local Git workflow. See the [CLI reference](docs/cli-reference_EN.md) for other hosting providers, scenarios, and options.

## Find guidance for your task

- **Find a skill or template:** use the [catalog](docs/catalog_EN.md); `vibe list skills` supplies canonical installation names.
- **Build application UI:** use the [Vibe Coding template](manifests/vibe-coding/README.md), including UI/UX and real interaction checks.
- **Create diagrams or visualizations:** [choose tools by scenario](mine/omnidraw/references/visualization-scenarios_EN.md).
- **Browse all skills:** use the [English skill index](skills/ANNOTATIONS_EN.md).
- **Maintain or create templates:** follow the [workflow authoring guide](docs/manifest-workflow_EN.md).

Research, learning, writing, office, and game-production templates are in the [catalog](docs/catalog_EN.md). You do not need to install every skill.

## Common questions

**A required Skill source is missing?** Make sure submodules are initialized:

```bash
git submodule update --init --recursive
```

**The source repository changed, but an existing project did not?** Installed resources are copies. For setup projects, use `vibe project list`, then preview with `vibe project update <project> --manifest <template> --dry-run` and remove `--dry-run` to apply. In Codex, check for “请使用 subagents” in the root `AGENTS.md` and start a new session. Use `vibe update manifest` for legacy init/add projects or `vibe update skill` for a single skill. See [update semantics](docs/cli-reference_EN.md#sync-installed-skills-and-manifests) for scope, legacy options, and restore commands.

**Need MCP or Hooks?** Install them as needed; ordinary skills do not enable them automatically. See [MCP and supporting tools](docs/catalog_EN.md#mcp-servers).

## Maintain this repository

[Development checks](docs/cli-reference_EN.md#development-and-validation) · [Repository structure](docs/catalog_EN.md#project-structure) · [Workflow authoring](docs/manifest-workflow_EN.md) ([Chinese reference](docs/manifest-workflow.md))

The repository was previously named `vibe-coding`. The CLI remains `vibe`, and the software-engineering template remains `vibe-coding`; existing commands do not need renaming.

## License

This repository uses the [MIT License](LICENSE). External skills and workflows retain their own licenses.
