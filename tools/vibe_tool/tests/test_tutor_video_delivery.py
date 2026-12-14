"""Tutor visual-answer resource contracts, not a model teaching-effect test."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[3]
MANIFEST=ROOT/"manifests/tutor"

class TutorVideoDeliveryTests(unittest.TestCase):
    def test_visual_answer_request_has_two_distinct_verified_deliverables(self):
        text=(MANIFEST/"references/high-school-problem-solving.md").read_text(encoding="utf-8")
        for phrase in ("真实可播放视频","考卷式解答","验证","无需逐题","提示"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase,text)

    def test_shared_entrypoints_route_to_visual_answer_contract(self):
        for rel in ("AGENTS.md","CLAUDE.md","README.md"):
            with self.subTest(document=rel):
                self.assertIn("考卷式解答",(MANIFEST/rel).read_text(encoding="utf-8"))

    def test_workflow_has_video_and_written_answer(self):
        g=json.loads((MANIFEST/"references/workflow.json").read_text(encoding="utf-8"))
        nodes={n["id"]:n for n in g["nodes"]}
        self.assertIn("视频",nodes["learn"]["detail"])
        self.assertIn("考卷式",nodes["learn"]["detail"])

    def test_init_and_generic_setup_ship_updated_guide(self):
        with tempfile.TemporaryDirectory(prefix="tutor 视频 ") as temp:
            root=Path(temp)
            env=dict(os.environ,VIBE_HOME=str(ROOT),VIBE_PROJECTS_FILE=str(root/"projects.json"),
                     PYTHONPATH=str(ROOT/"tools/vibe_tool/src"),PYTHONDONTWRITEBYTECODE="1")
            for kind in ("init","setup"):
                target=root/kind
                cmd=([sys.executable,"-B","-m","vibe_tool","init","tutor",str(target)] if kind=="init"
                     else [sys.executable,"-B",str(ROOT/"scripts/setup-project.py"),"tutor",str(target),
                           "--harness","generic"])
                result=subprocess.run(cmd,cwd=ROOT,env=env,capture_output=True,text=True,timeout=45)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                guide=(target/"references/high-school-problem-solving.md").read_text(encoding="utf-8")
                self.assertIn("真实可播放视频",guide)
                self.assertIn("考卷式解答",guide)
                check=subprocess.run([sys.executable,"-B","scripts/render_workflow.py","--source",
                                      "references/workflow.json","--output","references/workflow.svg","--check"],
                                     cwd=target,capture_output=True,text=True,timeout=30)
                self.assertEqual(check.returncode,0,check.stdout+check.stderr)

if __name__=="__main__":
    unittest.main()
