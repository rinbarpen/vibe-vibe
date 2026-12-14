"""Subject checks must reject wrong observations, including visually plausible ones."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
TUTOR = ROOT / "manifests/tutor"
SCRIPT = Path("scripts/check_subject.py")
GUIDE = Path("references/subject-accuracy.md")
EXAMPLE = Path("references/examples/subject-observations.json")


class SubjectSamples(unittest.TestCase):
    def check_rows(self, rows, status):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "实测.json"
            data = json.dumps(rows).encode()
            path.write_bytes(data)
            modified = path.stat().st_mtime_ns
            result = subprocess.run([sys.executable, "-B", "-S", TUTOR / SCRIPT, path],
                                    cwd=folder, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, status, result.stdout + result.stderr)
            self.assertEqual([path], list(Path(folder).iterdir()))
            self.assertEqual((data, modified), (path.read_bytes(), path.stat().st_mtime_ns))
            if status == 2:
                self.assertIn("INVALID", result.stderr)
            else:
                self.assertEqual(len(result.stdout.splitlines()), len(rows))
            return result.stdout

    def test_motion_checks_relative_and_absolute_signed_displacements(self):
        base = dict(kind="motion", expected_m=4/17.6, px_per_m=990/8, tolerance=2)
        rows = [dict(base, case=str(i), observed_px=obs) for i, obs in enumerate(
            ([28, 28], [28, 14], [14, 14], [-28, -28], [27, 30], [28, 28, 13]))]
        output = self.check_rows(rows, 1)
        self.assertEqual([line.split()[0] for line in output.splitlines()], ["PASS"] + ["FAIL"]*5)
        self.check_rows([dict(rows[3], expected_m=-4/17.6)], 0)

    def test_quadratic_root_count_and_vertex(self):
        t = math.sqrt(3)
        examples = [(-2, [-2+t, -2-t]), (-1, [-1]), (0, []), (1, [1]), (2, [2-t, 2+t])]
        rows = [dict(case=str(a), kind="quadratic", abc=[1, -2*a, 1], vertex=[a, 1-a*a],
                     roots=roots, tolerance=1e-8) for a, roots in examples]
        self.check_rows(rows, 0)
        bad = [dict(rows[1], roots=[-1, -1]), dict(rows[2], vertex=[0, -1]),
               dict(rows[4], roots=[2-t]), dict(rows[0], roots=[-2, -2], tolerance=2)]
        self.assertEqual(self.check_rows(bad, 1).count("FAIL"), 4)

    def test_event_requires_all_routes_and_an_independent_prediction(self):
        expected = {"phase": "共速", "friction": "0 N"}
        sliding = {"phase": "滑动", "friction": "3 N"}
        paths = dict.fromkeys(("play", "drag", "keyboard", "button"), expected)
        row = dict(case="临界终点", kind="event", tolerance=0, expected=expected, paths=paths)
        self.check_rows([row], 0)
        bad = dict(paths, drag=sliding, keyboard=sliding)
        output = self.check_rows([dict(row, paths=bad)], 1)
        self.assertIn("drag.friction", output)
        self.assertIn("keyboard.phase", output)
        self.check_rows([dict(row, paths=dict.fromkeys(paths, sliding))], 1)
        self.check_rows([dict(row, paths=dict(paths, drag={"phase": "共速"}))], 2)
        self.check_rows([dict(row, tolerance=1)], 2)
        del paths["play"]
        self.check_rows([row], 2)

    def test_geometry_in_model_coordinates(self):
        rows = [dict(case="D", kind="midpoint", a=[2, 0, 0], b=[0, 2, 0], point=[1, 1, 0]),
                dict(case="DE", kind="parallel", u=[0, -1, 1], v=[0, 2, -2]),
                dict(case="AC", kind="perpendicular", u=[-2, 0], v=[0, -2])]
        rows = [dict(r, tolerance=1e-9) for r in rows]
        self.check_rows(rows, 0)
        bad = [dict(rows[0], point=[1, 1, 1]), dict(rows[1], v=[0, 2, 2]), dict(rows[2], v=[1, -2])]
        self.assertEqual(self.check_rows(bad, 1).count("FAIL"), 3)

    def test_invalid_input_is_not_a_success_or_a_measurement_failure(self):
        row = dict(case="A", kind="parallel", u=[1, 0], v=[1, 0], tolerance=0)
        for sample in ([], [{}], [row, row], [dict(row, v=[0, 0])], [dict(row, v=[1, 0, 0])],
                       [dict(row, tolerance=-1)], [dict(row, tolerance=True)],
                       [dict(row, tolerance=float("nan"))], [dict(row, kind="missing")]):
            self.check_rows(sample, 2)


class SubjectDelivery(unittest.TestCase):
    def test_new_content_goes_through_validation_before_delivery(self):
        graph = json.loads((TUTOR / "references/workflow.json").read_text(encoding="utf-8"))
        gate, = [n for n in graph["nodes"] if n["label"] == "学科正确性验收"]
        self.assertEqual(gate["kind"], "check")
        edges = {(e["from"], e["to"]): e for e in graph["edges"]}
        self.assertEqual(edges["learn", "compare"]["label"], "未新增或修改教学内容")
        self.assertIn(("learn", gate["id"]), edges)
        self.assertIn("核实", edges[gate["id"], "compare"]["label"])
        self.assertEqual(edges[gate["id"], "learn"]["kind"], "rework")
        for file in ("AGENTS.md", "CLAUDE.md", "rules/tutor-core.mdc",
                     "commands/exam/COMMAND.md", "scenarios/exam-prep/CLAUDE.md", "skills/SKILL.md"):
            self.assertIn(GUIDE.as_posix(), (TUTOR / file).read_text(encoding="utf-8"))

    def test_distribute_check_and_restore_without_touching_student_notes(self):
        with tempfile.TemporaryDirectory(prefix="学科核验 ") as tmp:
            base = Path(tmp)
            env = dict(os.environ, PYTHONPATH=str(ROOT / "tools/vibe_tool/src"),
                       VIBE_HOME=str(ROOT), VIBE_PROJECTS_FILE=str(base / "registry.json"),
                       PYTHONDONTWRITEBYTECODE="1")

            def run(*args, cwd=ROOT):
                result = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=cwd,
                                        env=env, capture_output=True, text=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                return result.stdout

            for method in ("setup", "init", "add"):
                target = base / method
                if method == "setup":
                    run("scripts/setup-project.py", "tutor", target, "--harness", "generic",
                        "--scenario", "exam-prep")
                    contract = target / "rules/tutor/CONTRACT.md"
                    self.assertIn(GUIDE.as_posix(), contract.read_text(encoding="utf-8"))
                elif method == "init":
                    run("-m", "vibe_tool", "init", "tutor", target)
                else:
                    target.mkdir()
                    run("-m", "vibe_tool", "add", "manifest", "tutor", target)
                for rel in (GUIDE, SCRIPT, EXAMPLE):
                    self.assertEqual((target / rel).read_bytes(), (TUTOR / rel).read_bytes())
                guide = (target / GUIDE).read_text(encoding="utf-8")
                for rule in ("操作路径一致性", "临界状态专项验收", "试用版·未核验"):
                    self.assertIn(rule, guide)
                self.assertEqual(run("-S", SCRIPT, EXAMPLE, cwd=target).count("PASS"), 5)
                run("scripts/render_workflow.py", "--source", "references/workflow.json",
                    "--output", "references/workflow.svg", "--check", cwd=target)

            note = target / "notes/summaries/personal.md"
            note.parent.mkdir(parents=True, exist_ok=True)
            note.write_bytes(b"student notes")
            (target / SCRIPT).unlink()
            run("-m", "vibe_tool", "update", "manifest", "tutor", target)
            self.assertEqual((target / SCRIPT).read_bytes(), (TUTOR / SCRIPT).read_bytes())
            self.assertEqual(note.read_bytes(), b"student notes")
            restore, = (target / ".vibe-tool/backups").glob("*/restore.py")
            run(restore, cwd=base)
            self.assertFalse((target / SCRIPT).exists())
            self.assertEqual(note.read_bytes(), b"student notes")
