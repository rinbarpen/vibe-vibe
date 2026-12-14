"""Offline tests for scene lookup, timed PCM and Tutor resource installation."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
import wave


ROOT = Path(__file__).resolve().parents[3]
TUTOR = ROOT / "manifests/tutor"
SCRIPT = "scripts/tutor_voice.py"
EXAMPLE = "references/examples/voice-scenes.json"
GUIDE = "references/video-narration.md"
VOICE = runpy.run_path(str(TUTOR / SCRIPT))


class TutorVoiceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="tutor 配音 ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = dict(os.environ, PYTHONPATH=str(ROOT / "tools/vibe_tool/src"),
                        VIBE_HOME=str(ROOT), VIBE_PROJECTS_FILE=str(self.root / "registry.json"),
                        PYTHONDONTWRITEBYTECODE="1")

    def command(self, *args, cwd=ROOT, expected=0):
        p = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=cwd, env=self.env,
                           capture_output=True, text=True, encoding="utf-8", timeout=45)
        self.assertEqual(p.returncode, expected, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def test_lookup_needs_no_model_and_does_not_reveal_narration(self):
        for moment, scene in (("00:00", 1), ("00:07.999", 1), ("00:08", 2), ("00:15.99", 2)):
            msg = self.command("-S", SCRIPT, EXAMPLE, "--at", moment, cwd=TUTOR)
            self.assertIn(f"第 {scene} 段", msg)
            self.assertEqual(len(msg.splitlines()), 1)
            self.assertNotIn("三棱柱", msg)
            self.assertNotIn("共同的顶点", msg)
        for moment in ("00:16", "00:60", "-1:00", "00:00.0001"):
            self.command("-S", SCRIPT, EXAMPLE, "--at", moment, expected=2, cwd=TUTOR)

    def test_bad_timeline_or_missing_model_does_not_publish(self):
        src = self.root / "scene.json"
        out = self.root / "new.wav"
        rows = json.loads((TUTOR / EXAMPLE).read_text(encoding="utf-8"))
        for value in (True, 0, 8000, 7999, 9000.5):
            src.write_text(json.dumps([rows[0], dict(rows[1], end_ms=value)]), encoding="utf-8")
            self.command("-S", SCRIPT, src, "--check", cwd=TUTOR, expected=2)
        msg = self.command("-S", SCRIPT, EXAMPLE, "--output", out, "--model-dir", self.root,
                           cwd=TUTOR, expected=2)
        self.assertIn("model.onnx", msg)
        self.assertFalse(out.exists())

    def test_pcm_alignment_overflow_and_preservation(self):
        out = self.root / "timed.wav"
        # Uneven boundaries exercise absolute sample offsets instead of rounded slot sums.
        scenes = [(0, 501, "前", "a"), (501, 1000, "后", "b")]
        pcm = {"a": b"\x01\x00" * 1500, "b": b"\x02\x00" * 6000}
        with self.assertRaisesRegex(ValueError, "第 2 段超时"):
            VOICE["render"](scenes, out, 11025, pcm.get)
        self.assertEqual(list(self.root.iterdir()), [])
        pcm["b"] = b"\x02\x00" * 1500
        VOICE["render"](scenes, out, 11025, pcm.get)
        with wave.open(str(out), "rb") as wav:
            self.assertEqual(wav.getnframes(), 11025)
            data = wav.readframes(11025)
        cut = (501 * 11025 // 1000) * 2
        self.assertIn(pcm["a"], data[:cut])
        self.assertIn(pcm["b"], data[cut:])
        before = out.read_bytes()
        self.command("-S", SCRIPT, EXAMPLE, "--output", out, cwd=TUTOR, expected=2)
        self.assertEqual(out.read_bytes(), before)

    def test_install_fresh_session_and_upgrade(self):
        for mode in ("setup", "init", "add"):
            project = self.root / mode
            if mode == "setup":
                self.command(ROOT / "scripts/setup-project.py", "tutor", project,
                             "--harness", "generic", "--scenario", "exam-prep")
            elif mode == "init":
                self.command("-m", "vibe_tool", "init", "tutor", project)
            else:
                project.mkdir()
                self.command("-m", "vibe_tool", "add", "manifest", "tutor", project)
            for path in (SCRIPT, EXAMPLE, GUIDE):
                self.assertEqual((project / path).read_bytes(), (TUTOR / path).read_bytes())
            if mode == "setup":
                self.assertIn("rules/tutor/CONTRACT.md", (project / "PROJECT_RULES.md").read_text(encoding="utf-8"))
                entries = ("rules/tutor/CONTRACT.md", "AGENTS.vibe-tutor.md")
            else:
                entries = ("AGENTS.md", "CLAUDE.md")
            for entry in (*entries, "references/tutor-interaction.md",
                          "references/learning-records.md", "references/high-school-problem-solving.md"):
                self.assertIn("video-narration.md", (project / entry).read_text(encoding="utf-8"))
            # A second process gets only the saved project and the user-reported position.
            record = project / "projects/数学/LEARNING_RECORD.md"
            record.parent.mkdir(parents=True)
            note = "只提示；视频 v1；00:09；待答：两条边相交在哪里？"
            record.write_text(note, encoding="utf-8")
            self.command("-S", SCRIPT, EXAMPLE, "--check", cwd=project)
            result = self.command("-S", SCRIPT, EXAMPLE, "--at",
                                  record.read_text(encoding="utf-8").split("；")[2], cwd=project)
            self.assertIn("第 2 段", result)
            self.assertEqual(record.read_text(encoding="utf-8"), note)
            self.assertFalse((project / ".cache/tutor-tts").exists())
        (project / SCRIPT).unlink()
        self.command("-m", "vibe_tool", "update", "manifest", "tutor", project)
        self.assertEqual((project / SCRIPT).read_bytes(), (TUTOR / SCRIPT).read_bytes())
        self.assertEqual(record.read_text(encoding="utf-8"), note)
        restore, = (project / ".vibe-tool/backups").glob("*/restore.py")
        self.command(restore, cwd=self.root)
        self.assertFalse((project / SCRIPT).exists())
        self.assertEqual(record.read_text(encoding="utf-8"), note)

    def test_workflow_routes_validation_and_rework(self):
        graph = json.loads((TUTOR / "references/workflow.json").read_text(encoding="utf-8"))
        nodes = {n["id"]: n for n in graph["nodes"]}
        self.assertEqual(nodes["media"]["kind"], "check")
        routes = {(e["from"], e["to"], e["kind"]) for e in graph["edges"]}
        for route in (("learn", "compare", "normal"), ("learn", "media", "normal"),
                      ("media", "compare", "normal"), ("media", "learn", "rework"),
                      ("media", "decision", "normal")):
            self.assertIn(route, routes)
