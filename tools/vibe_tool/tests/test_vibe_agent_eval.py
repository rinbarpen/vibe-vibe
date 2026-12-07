"""Behavioral checks for the bundled threshold report, not an agent benchmark."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = (Path(__file__).resolve().parents[3] /
          "manifests/vibe-coding/commands/agent-eval/eval_report.py")
AT_TARGET = {
    "task_success_rate": 85,
    "tool_call_success_rate": 90,
    "avg_latency_sec": 5,
    "avg_tokens_per_run": 10000,
    "avg_cost_per_run": 0.05,
}


def invoke(tmp_path, values):
    source, output = tmp_path / "results.json", tmp_path / "out" / "report.md"
    source.write_text(json.dumps(values), encoding="utf-8")
    result = subprocess.run([sys.executable, str(SCRIPT), str(source), str(output)],
                            capture_output=True, text=True, encoding="utf-8")
    return result, output


def test_equality_and_lower_costs_pass(tmp_path):
    for payload in (AT_TARGET, AT_TARGET | {
        "avg_latency_sec": 1, "avg_tokens_per_run": 1000, "avg_cost_per_run": 0.01,
    }):
        result, output = invoke(tmp_path, payload)
        assert result.returncode == 0, result.stderr
        assert "**Result: ALL METRICS PASS**" in output.read_text(encoding="utf-8")


@pytest.mark.parametrize(("field", "value", "status"), [
    ("task_success_rate", 84, "WARN"), ("task_success_rate", 70, "WARN"),
    ("task_success_rate", 69, "ALERT"), ("tool_call_success_rate", 79, "ALERT"),
    ("avg_latency_sec", 5.01, "WARN"), ("avg_latency_sec", 10, "WARN"),
    ("avg_latency_sec", 25, "ALERT"), ("avg_tokens_per_run", 60000, "ALERT"),
    ("avg_cost_per_run", 0.20, "WARN"), ("avg_cost_per_run", 1, "ALERT"),
    ("avg_latency_sec", None, "NOT RUN"),
])
def test_missed_threshold_is_nonzero(tmp_path, field, value, status):
    result, output = invoke(tmp_path, AT_TARGET | {field: value})
    assert result.returncode == 1, result.stderr
    report = output.read_text(encoding="utf-8")
    assert f"{field} ({status})" in report
    assert "ALL METRICS PASS" not in report


def test_empty_record_fails_and_still_writes_a_report(tmp_path):
    result, output = invoke(tmp_path, {})
    assert result.returncode == 1
    assert all(f"{field} (NOT RUN)" in output.read_text(encoding="utf-8")
               for field in AT_TARGET)


@pytest.mark.parametrize(("field", "value"), [
    ("avg_latency_sec", True), ("avg_latency_sec", "1"),
    ("avg_tokens_per_run", -1), ("task_success_rate", 101),
    ("avg_cost_per_run", float("nan")), ("avg_cost_per_run", float("inf")),
])
def test_invalid_values_create_no_report(tmp_path, field, value):
    result, output = invoke(tmp_path, AT_TARGET | {field: value})
    assert result.returncode == 2
    assert field in result.stderr
    assert not output.exists()
