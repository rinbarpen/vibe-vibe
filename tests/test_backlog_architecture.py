"""Subprocess coverage for the distributable architecture helpers."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

MANIFEST = Path(__file__).resolve().parents[1] / "manifests" / "vibe-coding"
RUNNER = MANIFEST / "scripts" / "architecture_delivery.py"
EXAMPLES = {
    "plan": "complex-systems",
    "performance": "performance-modules",
    "sensitive": "sensitive-modules",
}


class ArchitectureBacklogTest(unittest.TestCase):
    def load(self, command):
        return json.loads((MANIFEST / "references" / f"{EXAMPLES[command]}.example.json").read_text(
            encoding="utf-8"
        ))

    def invoke(self, command, data, *args):
        payload = json.dumps(data, ensure_ascii=False) if isinstance(data, dict) else data
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence.json"
            path.write_text(payload, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(RUNNER), command, str(path), *args],
                cwd=directory, capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertEqual(path.read_text(encoding="utf-8"), payload)
            self.assertEqual(list(Path(directory).iterdir()), [path])
            return result

    def assert_report(self, result, code, status):
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], status)
        return report

    def test_waves_are_deterministic_and_dependencies_stay_ordered(self):
        data = self.load("plan")
        plan = self.assert_report(self.invoke("plan", data), 0, "planned")
        self.assertEqual(plan["waves"], [
            ["notification-contract", "reservation-contract"],
            ["inventory-implementation", "notification-implementation", "order-implementation"],
            ["integration"],
        ])
        data["packages"].reverse()
        self.assertEqual(plan, self.assert_report(self.invoke("plan", data), 0, "planned"))

    def test_parent_child_case_conflicts_and_locks_are_serialized(self):
        data = self.load("plan")
        packages = {item["id"]: item for item in data["packages"]}
        packages["inventory-implementation"]["writes"] = ["Services/shared"]
        packages["notification-implementation"]["writes"] = ["services/shared/consumer.py"]
        packages["inventory-implementation"]["locks"] = ["schema"]
        packages["order-implementation"]["locks"] = ["schema"]
        self.assertEqual(self.assert_report(self.invoke("plan", data), 0, "planned")["waves"][1:], [
            ["inventory-implementation"], ["notification-implementation", "order-implementation"], ["integration"],
        ])
        data["parallelism"] = 1
        self.assertTrue(all(len(wave) == 1 for wave in
                            self.assert_report(self.invoke("plan", data), 0, "planned")["waves"]))

    def test_plan_rejects_cycle_and_duplicate_data_ownership(self):
        data = self.load("plan")
        data["packages"][0]["after"] = ["integration"]
        result = self.invoke("plan", data)
        self.assertEqual(result.returncode, 2)
        self.assertIn("cycle", result.stderr)
        data = self.load("plan")
        data["subsystems"][0]["owned_data"] = data["subsystems"][1]["owned_data"]
        result = self.invoke("plan", data)
        self.assertEqual(result.returncode, 2)
        self.assertIn("two writers", result.stderr)

    def test_path_conflicts_are_not_globs_or_traversal(self):
        for path in ("/absolute", "../escape", "C:/absolute", "services/*", "directory/COM1.txt", "case/"):
            with self.subTest(path=path):
                data = self.load("plan")
                data["packages"][0]["writes"] = [path]
                result = self.invoke("plan", data)
                self.assertEqual(result.returncode, 2)
                self.assertIn("portable literal relative path", result.stderr)

    def test_performance_illustrates_units_directions_and_guardrails(self):
        data = self.load("performance")
        report = self.assert_report(self.invoke("performance", data), 0, "example_only")
        self.assertEqual(report["comparisons"]["p95-latency"]["baseline_median"], 50)
        self.assertEqual(report["comparisons"]["p95-latency"]["candidate_median"], 34)
        self.assertAlmostEqual(report["comparisons"]["peak-memory"]["regression_pct"], 4.95, places=2)
        strict = self.assert_report(self.invoke("performance", data, "--require-real"), 1, "example_only")
        self.assertTrue(strict["example_blocked"])
        data["candidate"]["measurements"]["peak-memory"] = [113, 114, 115]
        data["candidate"]["correctness"]["passed"] = False
        report = self.assert_report(self.invoke("performance", data), 1, "failed")
        self.assertTrue(report["comparisons"]["peak-memory"]["budget_met"])
        self.assertEqual(report["failed"], ["candidate correctness", "peak-memory"])

    def test_measured_demo_yields_valid_fixture(self):
        result = subprocess.run(
            [sys.executable, str(MANIFEST / "scripts" / "performance_module_demo.py"),
             "--rows", "32", "--queries", "12", "--runs", "3"],
            capture_output=True, text=True, check=True,
        )
        data = json.loads(result.stdout)
        self.assertTrue(data["example"])
        self.assertIn("function calls", data["profile"])
        for variant in ("baseline", "candidate"):
            self.assertTrue(data[variant]["correctness"]["passed"])
            self.assertEqual(len(data[variant]["measurements"]["batch-duration"]), 3)
        result = self.invoke("performance", data)
        # Tiny timings are noisy; this checks the evidence pipeline, not that it wins.
        self.assertIn(result.returncode, (0, 1), result.stderr)
        self.assertTrue(json.loads(result.stdout)["example"])

    def test_performance_zero_baseline_and_bad_samples(self):
        data = self.load("performance")
        data["baseline"]["measurements"]["p95-latency"] = [0, 0, 0]
        report = self.assert_report(self.invoke("performance", data), 1, "failed")
        self.assertIsNone(report["comparisons"]["p95-latency"]["regression_pct"])
        for samples in ([7, 8], [True, 10, 11], [1, 2, float("inf")], [1, 2, 3, 4]):
            with self.subTest(samples=samples):
                case = copy.deepcopy(data)
                case["candidate"]["measurements"]["p95-latency"] = samples
                self.assertEqual(self.invoke("performance", case).returncode, 2)

    def test_sensitive_gate_blocks_example_missing_and_failed_checks(self):
        data = self.load("sensitive")
        args = "--revision", data["revision"]
        report = self.assert_report(self.invoke("sensitive", data, *args), 1, "incomplete")
        self.assertEqual(len(report["blockers"]), 11)
        data["checks"] = [dict(row, result="pass", evidence="synthetic fixture only") for row in data["checks"]]
        self.assert_report(self.invoke("sensitive", data, *args), 0, "example_only")
        self.assert_report(self.invoke("sensitive", data, *args, "--require-real"), 1, "example_only")
        for check in data["checks"]:
            if check["id"] == "session-and-revocation":
                check["result"] = "fail"
        data["checks"] = [row for row in data["checks"] if row["id"] != "idempotency"]
        report = self.assert_report(self.invoke("sensitive", data, *args), 1, "incomplete")
        self.assertEqual(report["blockers"], {"idempotency": "missing", "session-and-revocation": "fail"})

    def test_sensitive_gate_rejects_stale_revision_or_same_reviewer(self):
        data = self.load("sensitive")
        result = self.invoke("sensitive", data, "--revision", "different-revision")
        self.assertEqual(result.returncode, 2)
        self.assertIn("revision mismatch", result.stderr)
        data["reviewer"] = data["author"].upper()
        result = self.invoke("sensitive", data, "--revision", data["revision"])
        self.assertEqual(result.returncode, 2)
        self.assertIn("reviewer must differ", result.stderr)

    def test_input_rejects_duplicate_json_keys(self):
        result = self.invoke("plan", '{"schema_version":1,"schema_version":1}')
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate JSON key", result.stderr)

    def test_workflow_svg_is_generated_and_check_is_read_only(self):
        source = MANIFEST / "references" / "complex-systems-workflow.json"
        svg = MANIFEST / "references" / "complex-systems-workflow.svg"
        renderer = MANIFEST / "scripts" / "render_codegraph_workflow.py"
        self.assertEqual(ElementTree.parse(svg).getroot().attrib["role"], "img")
        cmd = [sys.executable, str(renderer), "--source", str(source), "--output"]
        result = subprocess.run([*cmd, str(svg), "--check"], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        with tempfile.TemporaryDirectory() as directory:
            copy_svg = Path(directory) / "copy.svg"
            self.assertNotEqual(subprocess.run([*cmd, str(copy_svg), "--check"], capture_output=True).returncode, 0)
            self.assertFalse(copy_svg.exists())
            subprocess.run([*cmd, str(copy_svg)], check=True, capture_output=True)
            self.assertEqual(copy_svg.read_bytes(), svg.read_bytes())
            copy_svg.write_bytes(b"<svg/>")
            self.assertNotEqual(subprocess.run([*cmd, str(copy_svg), "--check"], capture_output=True).returncode, 0)
            self.assertEqual(copy_svg.read_bytes(), b"<svg/>")


if __name__ == "__main__":
    unittest.main()
