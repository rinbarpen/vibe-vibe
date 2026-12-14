"""Tutor resource, route and installation contracts; not a teaching-effect study."""

import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET


REPO = Path(__file__).resolve().parents[3]
MANIFEST = REPO / "manifests/tutor"
GUIDE = "references/high-school-problem-solving.md"
EXAMPLE = "references/examples/quadratic-explorer.html"


class TutorHighSchoolTests(unittest.TestCase):
    def test_guide_covers_the_visible_problem_solving_loop(self):
        guide = (MANIFEST / GUIDE).read_text(encoding="utf-8")
        for phrase in ("高考", "时间", "前置", "证据", "恢复原题", "提示",
                       "完整解答", "变式", "来源", "图", "不强制", "一个判断或一个空"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, guide)

    def test_entrypoints_and_exam_scenario_route_to_shared_guide(self):
        for rel in ("AGENTS.md", "CLAUDE.md", "README.md", "references/tutor-interaction.md",
                    "skills/SKILL.md", "skills/active-learning/SKILL.md",
                    "scenarios/exam-prep/CLAUDE.md", "scenarios/exam-prep/rules/tutor-exam-prep.mdc"):
            with self.subTest(document=rel):
                self.assertIn("high-school-problem-solving.md", (MANIFEST / rel).read_text(encoding="utf-8"))

    def test_workflow_includes_diagnosis_return_and_no_forced_test(self):
        graph = json.loads((MANIFEST / "references/workflow.json").read_text(encoding="utf-8"))
        nodes = {n["id"]: n for n in graph["nodes"]}
        self.assertIn("前置", nodes["learn"]["detail"])
        self.assertIn("原题", nodes["control"]["detail"])
        self.assertIn("直接讲解", nodes["retrieval"]["detail"])
        ET.parse(MANIFEST / "references/workflow.svg")

    def test_interactive_example_is_packaged_and_offline(self):
        page = (MANIFEST / EXAMPLE).read_text(encoding="utf-8")
        for text in ('type="range"', 'id="graph"', 'id="summary"', 'id="help"', 'aria-live'):
            self.assertIn(text, page)
        self.assertNotRegex(page, r'(?:src|href)=["\']https?://')

    def test_installed_layouts_include_guide_example_and_workflow(self):
        with tempfile.TemporaryDirectory(prefix="tutor 高中 ") as directory:
            root = Path(directory)
            env = dict(os.environ, VIBE_HOME=str(REPO),
                       VIBE_PROJECTS_FILE=str(root / "projects.json"),
                       PYTHONPATH=str(REPO / "tools/vibe_tool/src"),
                       PYTHONDONTWRITEBYTECODE="1")
            for kind in ("init", "setup"):
                target = root / kind
                if kind == "init":
                    args = ["-m", "vibe_tool", "init", "tutor", str(target), "--scenario", "exam-prep"]
                else:
                    args = [str(REPO / "scripts/setup-project.py"), "tutor", str(target),
                            "--harness", "generic", "--scenario", "exam-prep"]
                result = subprocess.run([sys.executable, "-B", *args], cwd=REPO, env=env,
                                        capture_output=True, text=True, timeout=45)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                for rel in (GUIDE, EXAMPLE, "references/workflow.svg"):
                    self.assertEqual((target / rel).read_bytes(), (MANIFEST / rel).read_bytes(), rel)
                guide = target / GUIDE
                for href in re.findall(r"\]\(([^)]+)\)", guide.read_text(encoding="utf-8")):
                    self.assertTrue((guide.parent / href.split("#", 1)[0]).is_file(), href)
                scenario = target / ("rules/tutor/scenario.md" if kind == "setup" else ".cursor/scenario.md")
                self.assertIn("high-school-problem-solving.md", scenario.read_text(encoding="utf-8"))
                result = subprocess.run([sys.executable, "-B", "scripts/render_workflow.py",
                                         "--source", "references/workflow.json",
                                         "--output", "references/workflow.svg", "--check"],
                                        cwd=target, capture_output=True, text=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


    def test_legacy_update_preserves_learner_files_and_can_restore(self):
        with tempfile.TemporaryDirectory(prefix="tutor update 高中 ") as directory:
            root = Path(directory)
            target = root / "project"
            env = dict(os.environ, VIBE_HOME=str(REPO),
                       VIBE_PROJECTS_FILE=str(root / "projects.json"),
                       PYTHONPATH=str(REPO / "tools/vibe_tool/src"),
                       PYTHONDONTWRITEBYTECODE="1")
            def run(*args):
                result = subprocess.run([sys.executable, "-B", "-m", "vibe_tool", *map(str, args)],
                                        cwd=REPO, env=env, capture_output=True, text=True, timeout=45)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                return result
            run("init", "tutor", target)
            (target / GUIDE).unlink()
            (target / EXAMPLE).unlink()
            record = target / "projects/数学/LEARNING_RECORD.md"
            record.parent.mkdir(parents=True, exist_ok=True)
            record.write_text("原题待答，学生原文\n", encoding="utf-8")
            readme = target / "README.md"
            readme.write_text("学生自己的首页\n", encoding="utf-8")
            snapshot = lambda: {p.relative_to(target).as_posix(): p.read_bytes()
                                for p in target.rglob("*") if p.is_file()}
            before = snapshot()
            run("update", "manifest", "tutor", target, "--dry-run")
            self.assertEqual(snapshot(), before)
            run("update", "manifest", "tutor", target)
            for rel in (GUIDE, EXAMPLE):
                self.assertEqual((target / rel).read_bytes(), (MANIFEST / rel).read_bytes())
            self.assertEqual(record.read_bytes(), before[record.relative_to(target).as_posix()])
            self.assertEqual(readme.read_bytes(), before["README.md"])
            restores = list((target / ".vibe-tool/backups").glob("*/restore.py"))
            self.assertEqual(len(restores), 1)
            result = subprocess.run([sys.executable, "-B", str(restores[0])], cwd=root,
                                    env=env, capture_output=True, text=True, timeout=45)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            after = {k: v for k, v in snapshot().items() if "/backups/" not in k}
            before = {k: v for k, v in before.items() if "/backups/" not in k}
            self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
