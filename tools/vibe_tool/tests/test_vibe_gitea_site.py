"""Exercise the real receiver, its failure behavior and its rollback CLI."""
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import tarfile

import pytest

MANIFEST = Path(__file__).resolve().parents[3] / "manifests/vibe-coding"
SITE = MANIFEST / "platforms/gitea/scripts/gitea_static_site.py"
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="Linux site receiver")


def site(root, *args, payload=None):
    return subprocess.run([sys.executable, str(SITE), *args, "--root", str(root)],
                          input=payload, capture_output=True, timeout=10)


def wire(contents, *, filename="index.html", bad_hash=False):
    output = io.BytesIO()
    with tarfile.open(mode="w", fileobj=output, format=tarfile.USTAR_FORMAT) as tar:
        entry = tarfile.TarInfo(filename)
        entry.size = len(contents)
        tar.addfile(entry, io.BytesIO(contents))
    data = output.getvalue()
    digest = "0" * 64 if bad_hash else hashlib.sha256(data).hexdigest()
    return f"{'a' * 40} {len(data)} {digest}\n".encode() + data


def test_gitea_site_activates_only_complete_archives_and_rolls_back(tmp_path):
    first = site(tmp_path, "receive", payload=wire(b"Version 1"))
    assert first.returncode == 0, first.stderr
    current = tmp_path / "current"
    baseline = current.resolve()
    for payload in (wire(b"bad", filename="../index.html"), wire(b"bad", bad_hash=True),
                    wire(b"bad", filename="other.html"), wire(b"bad")[:-1]):
        failed = site(tmp_path, "receive", payload=payload)
        assert failed.returncode == 1
        assert current.resolve() == baseline
        assert (current / "index.html").read_bytes() == b"Version 1"
        assert set((tmp_path / "releases").iterdir()) == {baseline}
    second = site(tmp_path, "receive", payload=wire(b"Version 2"))
    assert second.returncode == 0, second.stderr
    assert (current / "index.html").read_bytes() == b"Version 2"
    restored = site(tmp_path, "activate", "--release", baseline.name)
    assert restored.returncode == 0, restored.stderr
    assert (current / "index.html").read_bytes() == b"Version 1"


def test_gitea_delivery_diagram_matches_source():
    stem = MANIFEST / "references/gitea-delivery-workflow"
    result = subprocess.run([sys.executable, str(MANIFEST / "scripts/render_codegraph_workflow.py"),
                             "--source", str(stem.with_suffix(".json")),
                             "--output", str(stem.with_suffix(".svg")), "--check"],
                            capture_output=True)
    assert result.returncode == 0, result.stderr
