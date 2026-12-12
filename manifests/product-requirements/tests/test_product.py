import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT.parents[1] / 'mine/product-manager'


class ProductTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.tmp = Path(d.name)
        self.doc = self.tmp / '需求 甲.md'
        self.doc.write_bytes('# 测试\r\n初稿\r\n'.encode())

    def call(self, script, *args, fail=False):
        result = subprocess.run([sys.executable, str(ROOT/'scripts'/script), *args],
                                cwd=self.tmp, capture_output=True, encoding='utf8')
        self.assertEqual(result.returncode != 0, fail, result.stderr + result.stdout)
        return result.stdout

    def rev(self, action, *args, **kw):
        return self.call('revisions.py', '--root', self.tmp, action, self.doc.name, *args, **kw)

    def test_revisions(self):
        original = self.doc.read_bytes()
        self.rev('save', '--note', 'first')
        snap = self.tmp/'versions'/self.doc.name/'v1.0.json'
        first = snap.read_bytes()
        self.assertIn('未变化', self.rev('save', '--note', 'again'))
        self.doc.write_text('会议修订', encoding='utf8')
        self.rev('save', '--note', 'review')
        self.assertIn('+会议修订', self.rev('diff', 'v1.0', 'v1.1'))
        self.doc.write_text('人工修改', encoding='utf8')
        self.rev('restore', 'v1.0', '--note', 'stale', '--expected', hashlib.sha256(original).hexdigest(), fail=True)
        self.assertEqual(self.doc.read_text(encoding='utf8'), '人工修改')
        self.rev('restore', 'v1.0', '--note', 'restore')
        self.assertEqual(self.doc.read_bytes(), original)
        self.assertEqual(self.rev('show', 'v1.2'), '人工修改')
        self.assertIn('v1.3', self.rev('list'))
        self.assertEqual(snap.read_bytes(), first)
        self.doc.write_text('新方向', encoding='utf8')
        self.assertIn('v2.0', self.rev('save', '--major', '--note', 'reset'))
        snap.write_bytes(first.replace('初稿'.encode(), b'bad'))
        self.rev('restore', 'v1.0', '--note', 'broken', fail=True)
        self.assertEqual(self.doc.read_text(encoding='utf8'), '新方向')

    def test_scope(self):
        for name in ('../out.md', 'versions/secret.md', 'views/view.md', 'bad.txt'):
            self.call('revisions.py', '--root', self.tmp, 'save', name, '--note', 'bad', fail=True)
        self.assertFalse((self.tmp/'versions').exists())

    def test_review(self):
        examples = ROOT/'references/workflows'
        out = self.tmp/'review.html'
        self.call('render_document.py', examples/'revised.md', out, '--before', examples/'first.md')
        text = out.read_text(encoding='utf8')
        for item in ('REQ-02', '<table>', 'class="flow"', 'class="add"', 'class="del"', 'id="delta"'):
            self.assertIn(item, text)
        self.doc.write_text('# X\n<script>alert(1)</script>', encoding='utf8')
        self.call('render_document.py', self.doc, out)
        self.assertIn('&lt;script&gt;', out.read_text(encoding='utf8'))
        for invalid in ('# A\n### B\n正文', '# A\n```flow\nbad\n```', '# A\n[填写内容]'):
            self.doc.write_text(invalid, encoding='utf8')
            self.call('check_documents.py', self.doc, fail=True)

    def test_catalog(self):
        self.assertEqual((ROOT/'AGENTS.md').read_bytes(), (ROOT/'CLAUDE.md').read_bytes())
        items = json.loads((SKILL/'references/capability-map.json').read_text(encoding='utf8'))
        self.assertEqual(len({x['domain'] for x in items}), 8)
        self.assertEqual(len({x['id'] for x in items}), 36)
        self.assertEqual({SKILL/x['path'] for x in items}, set(SKILL.glob('*/*/SKILL.md')))
        for x in items:
            self.assertIn('name: '+x['id']+'\n', (SKILL/x['path']).read_text(encoding='utf8'))
        for f in (ROOT/'README.md', ROOT/'AGENTS.md', SKILL/'SKILL.md'):
            for link in re.findall(r'\]\(([^)]+)\)', f.read_text(encoding='utf8')):
                if '://' not in link:
                    self.assertTrue((f.parent/link).exists(), link)

    def test_workflow(self):
        source = self.tmp/'map.json'
        output = self.tmp/'map.svg'
        source.write_bytes((ROOT/'references/workflow.json').read_bytes())
        args = ['render_workflow.py', '--source', source, '--output', output]
        self.call(*args, '--check', fail=True)
        self.assertFalse(output.exists())
        self.call(*args)
        self.call(*args, '--check')
        ElementTree.parse(output)
        saved = output.read_bytes()
        self.assertEqual(saved, (ROOT/'references/workflow.svg').read_bytes())
        data = json.loads(source.read_text(encoding='utf8'))
        data['title'] += ' 变动'
        source.write_text(json.dumps(data), encoding='utf8')
        self.call(*args, '--check', fail=True)
        data['edges'][0]['to'] = 'missing'
        source.write_text(json.dumps(data), encoding='utf8')
        self.call(*args, '--check', fail=True)
        self.assertEqual(output.read_bytes(), saved)
