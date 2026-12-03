"""The text constraint also applies to standalone Omnidraw sub-skills."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3] / 'mine' / 'omnidraw'
CONSTRAINT = 'Avoid unnecessary secondary labels and descriptions. Let the layout do the explaining.'

class OmnidrawConstraintTest(unittest.TestCase):
    def test_root_and_each_child_have_self_contained_constraint(self):
        children = sorted(ROOT.glob('*/SKILL.md'))
        self.assertGreaterEqual(len(children), 10)
        for path in [ROOT / 'SKILL.md', *children]:
            with self.subTest(skill=path.parent.name):
                text = path.read_text(encoding='utf-8')
                self.assertIn(CONSTRAINT, text)
                self.assertIn('单位', text)
                self.assertIn('来源', text)

if __name__ == '__main__':
    unittest.main()
