"""Seven-role fixture; no paid model or scientific results are claimed."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import stage_contract
import visual_assets as va


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding='utf-8')


def record(path, kind=None):
    result = {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    return dict(result, kind=kind) if kind else result


def compiled_fixture(root):
    def write(name, data):
        path = root / name
        path.write_text(data, encoding='utf-8')
        return relative_record(path)

    def relative_record(path, kind=None):
        return dict(record(path, kind), path=path.relative_to(root).as_posix())

    def compile_tex(name):
        subprocess.run(
            ['pdflatex', '-interaction=nonstopmode', '-halt-on-error', name],
            cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)

    source = write('frozen-results.csv', 'sample,baseline,candidate\nA,2,3\nB,1,1\n')
    model = write('method.md', 'Fixture method: input -> score -> output.')
    payload = va.inventory()
    latex = [r'\documentclass{article}', r'\usepackage{graphicx}', r'\begin{document}']
    archive = []
    for asset in payload['assets']:
        role, label = asset['role'], asset['label']
        is_table = label.startswith('tab:')
        asset.update(status='ready', claim='Fixture-only claim', caption=role,
                     discussed_in='fixture-section', sources=[model if role in va.CONCEPTS else source])
        latex.append(rf'See \ref{{{label}}}.')
        if is_table:
            paper = write(role+'.tex', rf'\begin{{table}}\caption{{{role}}}\label{{{label}}}'
                          r'\begin{tabular}{lr}Fixture&3\end{tabular}\end{table}')
            latex.append(rf'\input{{{role}.tex}}')
        else:
            write(role+'.tex', r'\documentclass{article}\pagestyle{empty}\begin{document}'
                  r'\begin{picture}(120,45)\put(20,10){\rule{20pt}{15pt}}'
                  r'\put(65,10){\rule{20pt}{25pt}}\end{picture}\end{document}')
            compile_tex(role+'.tex')
            paper = relative_record(root / (role+'.pdf'))
            latex.append(rf'\begin{{figure}}\includegraphics[width=.17\linewidth]{{{role}.pdf}}'
                         rf'\caption{{{role}}}\label{{{label}}}\end{{figure}}')
            archive.append(paper)
        asset['outputs'] = [dict(paper, kind='paper')]
        review = root / (role+'-review.json')
        dump(review, {'status': 'pass', 'reviewer': 'fixture', 'notes': 'Checked fixture caption and inclusion.'})
        asset['outputs'].append(relative_record(review, 'review'))
        if role in va.CONCEPTS:
            asset['references'] = [{'origin': 'user' if role == 'motivation' else 'literature',
                                    'source': 'fixture-reference', 'locator': 'Fig. 1',
                                    'composition': 'Input at left, output at right.'}]
            asset['provenance'] = {'backend': 'fixture only', 'execution_record': role+'-run.txt'}
            asset['outputs'] += [
                dict(write(role+'-spec.txt', 'Use source method facts.'), kind='spec'),
                dict(write(role+'-run.txt', 'Test fixture produced with pdflatex; no image model.'), kind='execution')]
        else:
            asset['provenance'] = {'command': 'fixture renderer', 'code_revision': 'fixture'}
            evidence = root / (role+'-evidence.json')
            dump(evidence, {'A': 'frozen-results.csv:2'})
            asset['outputs'].append(relative_record(evidence, 'evidence_map'))
        if role == 'method-overview':
            asset['outputs'].append(dict(write('overview.svg',
                '<svg xmlns="http://www.w3.org/2000/svg"><text>Input</text></svg>'), kind='editable_svg'))
            with zipfile.ZipFile(root / 'overview.pptx', 'w') as pptx:
                pptx.writestr('ppt/slides/slide1.xml', '<p:sld xmlns:p="http://schemas.openxmlformats.org/'
                              'presentationml/2006/main"><p:sp><p:txBody/></p:sp></p:sld>')
            ppt = relative_record(root / 'overview.pptx', 'editable_pptx')
            asset['outputs'].append(ppt)
            archive.append({key: ppt[key] for key in ('path', 'sha256')})
    latex.append(r'\end{document}')
    payload['manuscript_files'] = [write('main.tex', '\n'.join(latex)+'\n')]
    for _ in range(2):
        compile_tex('main.tex')
    payload['compilation'] = {'command': 'pdflatex -interaction=nonstopmode -halt-on-error main.tex (twice)',
                              'exit_status': 0, 'pdf': relative_record(root/'main.pdf'),
                              'aux_files': [relative_record(root/'main.aux')]}
    dump(root / 'archives.json', {'version': 1, 'kind': 'archive_index', 'artifacts': [
        dict(item, bytes=(root/item['path']).stat().st_size, availability='local_only',
             checked_at='2026-01-01', created_at='2026-01-01') for item in archive]})
    payload['archive_index'] = relative_record(root/'archives.json')
    dump(root / va.MANIFEST, payload)
    return payload, {item['path'] for asset in payload['assets'] for item in asset['outputs']
                     if item['path'] not in {entry['path'] for entry in archive}} | {'archives.json'}


class VisualAssetsTests(unittest.TestCase):
    def test_inventory_preserves_existing_manifest_and_requires_all_roles(self):
        with tempfile.TemporaryDirectory() as tmp:
            invocation = [sys.executable, str(ROOT/'scripts/visual_assets.py'), 'init', '--project-root', tmp]
            for _ in range(2):
                subprocess.run(invocation, check=True, capture_output=True)
            root = Path(tmp)
            payload = json.loads((root/va.MANIFEST).read_text())
            self.assertEqual(payload, va.inventory())
            self.assertEqual(len(va.check(root)), 7)
            payload['assets'].pop()
            dump(root/va.MANIFEST, payload)
            self.assertIn('effect-preview: missing inventory role', va.check(root))

    @unittest.skipUnless(shutil.which('pdflatex'), 'pdflatex required for integration fixture')
    def test_compile_seven_roles_checkpoint_and_regressions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload, registered = compiled_fixture(root)
            self.assertEqual(va.check(root, registered=registered), [])
            references = payload['assets'][0].pop('references')
            dump(root/va.MANIFEST, payload)
            self.assertTrue(any(error.startswith('motivation:') for error in va.check(root)))
            payload['assets'][0]['references'] = references
            dump(root/va.MANIFEST, payload)
            config = json.loads((ROOT/'lifecycle/defaults.json').read_text())
            stage = next(s for s in config['stages'] if s['id'] == 'writing/draft/figures')
            manifest_record = dict(record(root/va.MANIFEST), path=va.MANIFEST)
            dump(root/stage['review_path'], {
                'stage_id': stage['id'], 'contract_hash': stage_contract.contract_hash(stage),
                'reviewer': 'fixture', 'reviewed_at': '2026-01-01', 'artifacts': [manifest_record],
                'checks': [{'criterion': req, 'status': 'pass', 'evidence': 'fixture'}
                           for req in stage['acceptance']]})
            registered |= {va.MANIFEST, stage['review_path']}
            self.assertEqual(stage_contract.check_stage(root, stage, registered)['status'], 'pass')
            self.assertIn('Archive index: archive index must be registered in checkpoint',
                          va.check(root, registered=registered - {'archives.json'}))
            (root/'overview.svg').write_text('replaced', encoding='utf-8')
            self.assertIn('method-overview: Hash mismatch: overview.svg',
                          stage_contract.check_stage(root, stage, registered)['errors'])
            payload['assets'][0].update(status='blocked_backend_unavailable', reason='fixture binding absent')
            payload['assets'][-1].update(status='blocked_missing_evidence', reason='baseline output missing')
            dump(root/va.MANIFEST, payload)
            errors = va.check(root)
            self.assertIn('motivation: blocked_backend_unavailable: fixture binding absent', errors)
            self.assertIn('effect-preview: blocked_missing_evidence: baseline output missing', errors)
            self.assertFalse(any(e.startswith('data-table:') for e in errors), errors)


if __name__ == '__main__':
    unittest.main()
