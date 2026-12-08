# /agent-eval

Run the project's agent evaluation and report measured outcomes. This guide does
not bundle a dataset or an evaluation runner.

## Usage

```
/agent-eval <mode> [options]
```

### Modes

| Mode | Description |
|------|-------------|
| `regression` | Run eval suite against golden dataset, compare to baseline |
| `benchmark` | Measure performance metrics (latency, tokens, cost) |
| `adversarial` | Test agent against edge cases and adversarial inputs |

### Options

| Option | Description |
|--------|-------------|
| `--dataset=<path>` | Path to eval dataset (default: `data/eval/`) |
| `--limit=<n>` | Run only N test cases |
| `--output=<path>` | Report output path |

## Execution

1. Load eval dataset from `data/eval/`
2. Run agent against each test case
3. Collect metrics: task success, tool call success, latency, token usage, and cost
4. Check the measured metrics against the defaults below or the project's approved targets. For regression, separately compare a matched baseline and candidate using the same cases and configuration.
5. Generate eval report to `docs/eval/report-<date>.md`

## Metrics

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| Task success rate | >= 85% | < 70% |
| Tool call success rate | >= 90% | < 80% |
| Avg latency | <= 5s | > 10s |
| Tokens per run | <= 10K | > 50K |
| Cost per run | <= $0.05 | > $0.20 |

## Standalone report

Run the bundled script directly after your eval harness has emitted measured JSON:

```bash
python3 path/to/agent-eval/eval_report.py data/eval/results.json docs/eval/report.md
```

Use the script alongside this guide in the installed command directory:
`rules/vibe-coding/commands/agent-eval/` for generic setup or
`.cursor/commands/agent-eval/` for legacy init/add. In the source template use
`commands/agent-eval/`. The runner should emit the five numeric fields
`task_success_rate`, `tool_call_success_rate` (percent, 0–100),
`avg_latency_sec`, `avg_tokens_per_run`, and `avg_cost_per_run` (USD).
Optional `cases` entries are an informational breakdown; the threshold verdict
uses the five measured aggregates. The report does not run tests or compare
revisions by itself.

- `0`: all five metrics meet their targets (equality passes).
- `1`: report written, but at least one metric is `WARN`, `ALERT`, or `NOT RUN`
  (missing or null). Values between the target and alert boundary are `WARN`.
- `2`: unreadable/invalid input or report write error. Do not treat an existing
  report from a previous run as evidence for this run.

## Exit Criteria

- [ ] Eval suite completed cleanly
- [ ] All metrics pass thresholds
- [ ] Report generated at `docs/eval/report-<date>.md`
- [ ] If regression: no metric regression vs baseline
