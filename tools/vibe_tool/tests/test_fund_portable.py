"""Portable first-party skill bundles, including Git's no-symlink checkout."""
import tempfile
import unittest
from pathlib import Path
from vibe_tool.skill import _copy_first_party_bundle

class PortableBundleTest(unittest.TestCase):
    def test_git_link_files_materialize_nested_bundles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in ('mine/z-writing', 'mine/z-humanizer', 'skills/ai-vibe-writing',
                         'skills/unslop', 'skills/academic-humanizer', 'skills/humanizer-zh-academic'):
                d = root / path
                d.mkdir(parents=True)
                (d / 'SKILL.md').write_text(path, encoding='utf-8')
            links = {'mine/z-writing/references/ai-vibe-writing': '../../../skills/ai-vibe-writing',
                     'mine/z-writing/references/z-humanizer': '../../z-humanizer',
                     'mine/z-humanizer/references/unslop': '../../../skills/unslop',
                     'mine/z-humanizer/skills/academic-humanizer': '../../../skills/academic-humanizer',
                     'mine/z-humanizer/skills/humanizer-zh-academic': '../../../skills/humanizer-zh-academic'}
            for path, value in links.items():
                p = root / path
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(value, encoding='utf-8')
            out = root / 'output'
            _copy_first_party_bundle(root / 'mine/z-writing', out, root)
            self.assertEqual((out / 'references/ai-vibe-writing/SKILL.md').read_text(), 'skills/ai-vibe-writing')
            self.assertEqual((out / 'references/z-humanizer/references/unslop/SKILL.md').read_text(), 'skills/unslop')
            self.assertEqual((out / 'references/z-humanizer/skills/academic-humanizer/SKILL.md').read_text(), 'skills/academic-humanizer')
            (root / 'mine/z-writing/references/z-humanizer').write_text('../../other', encoding='utf-8')
            with self.assertRaises(ValueError):
                _copy_first_party_bundle(root / 'mine/z-writing', root / 'bad', root)

if __name__ == '__main__':
    unittest.main()
