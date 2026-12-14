"""Check the distributable, video-free Tutor example and its installed links."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
TUTOR = ROOT / "manifests/tutor"
LAB = Path("references/examples/prism-lab.html")


class InteractiveTutorTests(unittest.TestCase):
    def test_template_has_no_external_assets_or_student_media(self):
        html = (TUTOR / LAB).read_text(encoding="utf-8")
        self.assertNotRegex(html, r'(?i)(?:src|href)\s*=|https?://|data:video|fetch\(')
        self.assertNotIn("/home/", html)
        times = json.loads(re.search(r"const ends=(\[.*?\]);", html).group(1))
        self.assertEqual(len(times), 8)
        self.assertEqual(sorted(set(times)), times)
        self.assertTrue(times[2] < 30000 < times[3])
        self.assertEqual(times[-1], 81000)

    def test_installed_lesson_and_links_match_source(self):
        with tempfile.TemporaryDirectory(prefix="交互讲解 ") as temp:
            base = Path(temp)
            env = dict(os.environ, PYTHONPATH=str(ROOT / "tools/vibe_tool/src"),
                       VIBE_HOME=str(ROOT), VIBE_PROJECTS_FILE=str(base / "projects.json"),
                       PYTHONDONTWRITEBYTECODE="1")
            def run(*args, cwd=ROOT):
                result = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=cwd,
                                        env=env, capture_output=True, text=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for kind in ("setup", "init", "add"):
                target = base / kind
                if kind == "setup":
                    run("scripts/setup-project.py", "tutor", target, "--harness", "generic")
                elif kind == "init":
                    run("-m", "vibe_tool", "init", "tutor", target)
                else:
                    target.mkdir()
                    run("-m", "vibe_tool", "add", "manifest", "tutor", target)
                self.assertEqual((target / LAB).read_bytes(), (TUTOR / LAB).read_bytes())
                for rel in ("README.md", "references/video-narration.md",
                            "references/high-school-problem-solving.md"):
                    doc = target / rel
                    links = re.findall(r'\]\(([^)]+prism-lab\.html)\)', doc.read_text(encoding="utf-8"))
                    self.assertEqual([doc.parent / link for link in links], [target / LAB])
                run("scripts/render_workflow.py", "--source", "references/workflow.json",
                    "--output", "references/workflow.svg", "--check", cwd=target)
            (target / LAB).unlink()
            run("-m", "vibe_tool", "update", "manifest", "tutor", target)
            self.assertEqual((target / LAB).read_bytes(), (TUTOR / LAB).read_bytes())
            restore, = (target / ".vibe-tool/backups").glob("*/restore.py")
            run(restore, cwd=base)
            self.assertFalse((target / LAB).exists())
