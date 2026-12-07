"""Academic figure craft reference and grayscale QA helper ship with omnidraw."""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

from vibe_tool.skill import add_skill


ROOT = Path(__file__).resolve().parents[3]
OMNIDRAW_DIR = ROOT / "mine" / "omnidraw"


def test_academic_figure_craft_and_script_install_standalone(tmp_path: Path) -> None:
    repo, target = tmp_path / "source", tmp_path / "project"
    (repo / "manifests").mkdir(parents=True)
    (repo / "skills").mkdir()
    shutil.copytree(
        OMNIDRAW_DIR,
        repo / "mine" / "omnidraw",
        ignore=shutil.ignore_patterns("__pycache__", "node_modules", ".git"),
    )

    assert add_skill((repo / "skills", repo / "mine"), "omnidraw", target) == 0
    installed = target / ".agents" / "skills" / "omnidraw"
    shutil.rmtree(repo)

    skill_md = (installed / "SKILL.md").read_text(encoding="utf-8")
    craft_md = (installed / "references" / "academic-figure-craft.md").read_text(encoding="utf-8")
    gpt_skill = (installed / "gpt-image-2" / "SKILL.md").read_text(encoding="utf-8")
    gpt_prompts = (installed / "gpt-image-2" / "templates" / "gpt-image-prompts.md").read_text(encoding="utf-8")
    script_path = installed / "scripts" / "grayscale_check.py"

    assert "references/academic-figure-craft.md" in skill_md
    assert "scripts/grayscale_check.py" in skill_md
    assert "academic-figure-craft.md" in gpt_skill
    assert "Academic Paper Figure" in gpt_prompts
    assert "2022–2025" in craft_md
    for paper in ("MAE", "VGGT", "VAR", "UniAD", "Gated Attention", "AlphaEdit"):
        assert paper in craft_md
    assert script_path.is_file()
    assert (installed / "VERSION").read_text(encoding="utf-8").strip() == "0.2.0"
    assert "## [0.2.0]" in (installed / "CHANGELOG.md").read_text(encoding="utf-8")


def test_grayscale_check_script_generates_qa_outputs(tmp_path: Path) -> None:
    sample = tmp_path / "sample.png"
    out_dir = tmp_path / "qa"
    Image.new("RGB", (120, 60), (251, 191, 36)).save(sample)

    script_path = OMNIDRAW_DIR / "scripts" / "grayscale_check.py"
    proc = subprocess.run(
        [sys.executable, str(script_path), str(sample), "--out-dir", str(out_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert (out_dir / "sample-grayscale.png").is_file()
    assert (out_dir / "sample-color-vs-grayscale.png").is_file()
    assert (out_dir / "sample-grayscale-summary.json").is_file()
