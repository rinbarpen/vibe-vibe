"""Fund template and document build contracts; no TeX installation required."""
from __future__ import annotations
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
import pytest

REPO = Path(__file__).resolve().parents[3]
BASE = REPO / 'manifests/fund-proposal'
SCRIPT = BASE / 'scripts/fund_documents.py'
spec = importlib.util.spec_from_file_location('fund_documents', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_catalog_complete():
    catalog = (BASE / 'templates/families/catalog.md').read_text()
    for name in ('nsfc', 'nssf', 'moe-humanities', 'national-rd', 'regional-science', 'regional-social'):
        assert f'({name}.md)' in catalog
        assert '非官方' in (BASE / f'templates/families/{name}.md').read_text()


def test_missing_engine_and_existing_outputs_are_preserved(tmp_path):
    source = tmp_path / 'source.tex'; source.write_text('content')
    args = type('Args', (), dict(source=source, output_dir=tmp_path / 'out', target='both', bibliography=None, reference_doc=None))()
    with patch.object(mod.shutil, 'which', return_value=None):
        with pytest.raises(ValueError, match='xelatex'):
            mod.build(args)
    assert not args.output_dir.exists()
    args.output_dir.mkdir(); existing = args.output_dir / 'source.pdf'; existing.write_bytes(b'keep')
    with patch.object(mod.shutil, 'which', return_value='/tool'):
        with pytest.raises(ValueError, match='already exists'):
            mod.build(args)
    assert existing.read_bytes() == b'keep'


def test_both_outputs_staged_and_same_source(tmp_path):
    source = tmp_path / 'source.tex'; source.write_text('original')
    args = type('Args', (), dict(source=source, output_dir=tmp_path / 'out', target='both', bibliography=None, reference_doc=None))()
    calls = []
    def fake_execute(cmd, cwd, records):
        calls.append(cmd)
        if '-output-directory' in cmd:
            (Path(cmd[cmd.index('-output-directory') + 1]) / 'source.pdf').write_bytes(b'%PDF-1.4 fixture')
        if '--output' in cmd:
            import zipfile
            with zipfile.ZipFile(Path(cmd[cmd.index('--output') + 1]), 'w') as z:
                z.writestr('word/document.xml', '<document/>')
        records.append({'command':cmd, 'cwd':str(cwd), 'exit_status':0, 'output':'fixture'})
        return ''
    with patch.object(mod.shutil, 'which', side_effect=lambda x: x), patch.object(mod, 'execute', side_effect=fake_execute):
        mod.build(args)
    report = json.loads((args.output_dir / 'source.build.json').read_text())
    assert report['source_sha256'] == mod.sha(source)
    assert (args.output_dir / 'source.pdf').read_bytes() == b'%PDF-1.4 fixture'
    assert (args.output_dir / 'source.docx').is_file()
    assert 'pending' in report['validation']
    assert any(str(source) in c and c[0] == 'pandoc' for c in calls)


def test_real_pandoc_docx(tmp_path):
    if not mod.shutil.which('pandoc'):
        pytest.skip('pandoc absent')
    r = subprocess.run([sys.executable, str(SCRIPT), 'build', str(BASE / 'templates/latex/main.tex'), '--output-dir', str(tmp_path / 'out'), '--target', 'docx'], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    import zipfile
    with zipfile.ZipFile(tmp_path / 'out/main.docx') as z:
        xml = z.read('word/document.xml').decode()
        assert '研究问题' in xml and '<m:oMath' in xml


def test_failed_second_target_publishes_nothing(tmp_path):
    source = tmp_path / 'source.tex'; source.write_text('test')
    args = type('Args', (), dict(source=source, output_dir=tmp_path / 'out', target='both', bibliography=None, reference_doc=None))()
    def fail_docx(cmd, cwd, records):
        if '-output-directory' in cmd:
            (Path(cmd[cmd.index('-output-directory') + 1]) / 'source.pdf').write_bytes(b'%PDF-1.4 fixture')
        if '--output' in cmd:
            raise ValueError('conversion failed')
        return ''
    with patch.object(mod.shutil, 'which', side_effect=lambda x: x), patch.object(mod, 'execute', side_effect=fail_docx):
        with pytest.raises(ValueError, match='conversion failed'):
            mod.build(args)
    assert not args.output_dir.exists()


def test_word_field_handoff_and_missing_target_rejected(tmp_path):
    if not mod.shutil.which('pandoc'):
        pytest.skip('pandoc absent')
    (tmp_path / 'a.ppm').write_text('P3\n1 1\n255\n0 0 0\n')
    source = tmp_path / 'source.tex'
    source.write_text(r'''\documentclass{article}
\begin{document}
见图 \ref{fig:a}、表 \ref{tab:one} 和文献 \cite{Smith2020}。
\begin{figure}\includegraphics{a.ppm}\caption{测试图}\label{fig:a}\end{figure}
\begin{table}\caption{测试表}\label{tab:one}\begin{tabular}{cc}A&B\\ C&D\end{tabular}\end{table}
\end{document}
''', encoding='utf-8')
    r = subprocess.run([sys.executable, str(SCRIPT), 'build', str(source), '--output-dir', str(tmp_path / 'out'), '--target', 'docx'], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    import zipfile
    with zipfile.ZipFile(tmp_path / 'out/source.docx') as z:
        xml = z.read('word/document.xml').decode()
        for marker in ('[[FUND_REF:fig_a]]', '[[FUND_FIG:fig_a]]', '[[FUND_CITE:Smith2020]]', '[[FUND_BIB]]', '[[FUND_TABLE:tab_one]]', '[[FUND_REF:tab_one]]'):
            assert marker in xml
    data = json.loads((tmp_path / 'out/source.build.json').read_text())
    assert 'pending' in data['word_macro']
    source.write_text(source.read_text(encoding='utf-8').replace('\\ref{fig:a}', '\\ref{missing}'), encoding='utf-8')
    r = subprocess.run([sys.executable, str(SCRIPT), 'build', str(source), '--output-dir', str(tmp_path / 'bad'), '--target', 'docx'], capture_output=True, text=True)
    assert r.returncode != 0
    assert not (tmp_path / 'bad').exists()


def test_macro_and_filter_are_packaged():
    assert (BASE / 'templates/word/FundFields.bas').is_file()
    assert (BASE / 'scripts/fund_fields.lua').is_file()
    s = (BASE / 'templates/word/FundFields.bas').read_text(encoding='utf-8')
    assert all(field in s for field in ('SEQ Figure', 'SEQ Table', 'REF ', 'CITATION ', 'BIBLIOGRAPHY'))


def test_red_missing_placeholder_is_real_word_font_color(tmp_path):
    if not mod.shutil.which('pandoc'):
        pytest.skip('pandoc absent')
    r = subprocess.run([sys.executable, str(SCRIPT), 'build', str(BASE / 'templates/latex/main.tex'), '--output-dir', str(tmp_path / 'out'), '--target', 'docx'], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    from zipfile import ZipFile
    import xml.etree.ElementTree as ET
    with ZipFile(tmp_path / 'out/main.docx') as z:
        root = ET.fromstring(z.read('word/document.xml'))
    ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    runs = root.findall('.//w:r', ns)
    assert any('【待补充：核实研究对象及依据】' in ''.join(run.itertext()) and
               run.find('w:rPr/w:color', ns) is not None and
               run.find('w:rPr/w:color', ns).get('{%s}val' % ns['w']) == 'FF0000'
               for run in runs)
    red = ["".join(run.itertext()) for run in runs if run.find('w:rPr/w:color', ns) is not None and
           run.find('w:rPr/w:color', ns).get('{%s}val' % ns['w']) == 'FF0000']
    for phrase in ('真实应用场景照片', '研究目标图', '研究内容图', '关键科学问题图', '研究方法图', '实验设备示意图'):
        assert any(phrase in text and '【待补充：' in text for text in red)



def test_figure_plan_has_all_six_required_figures():
    text = (BASE / 'references/figure-plan.md').read_text(encoding='utf-8')
    for name in ('应用场景照片', '研究目标图', '研究内容图', '拟解决的关键问题图', '研究方法图', '实验设备示意图'):
        assert name in text
    assert '【待补充：' in text and r'\textcolor{red}' in text


def test_figure_route_classifies_semantics_before_tool_without_fabricating_evidence():
    skill = (BASE / 'skills/fund-visuals/SKILL.md').read_text(encoding='utf-8')
    plan = (BASE / 'references/figure-plan.md').read_text(encoding='utf-8')
    assert '先判图意再选工具' in skill
    assert '研究内容结构' in skill and '装置结构' in skill and '技术路线' in skill
    assert '.agents/skills/omnidraw/references/grant-figures.md' in skill
    assert '默认优先 GPT Image' not in skill + plan
    assert '.agents/skills/omnidraw/gpt-image-2/SKILL.md' in skill
    assert '真实照片' in skill and '真实数据' in skill
    assert '图像生成' in plan and '不能让图像模型猜测数值' in plan
    assert 'Avoid unnecessary secondary labels and descriptions. Let the layout do the explaining.' in skill


def test_bibtex_runs_in_stage_and_pandoc_does_not_flatten_citations(tmp_path):
    import os
    import zipfile
    source = tmp_path / 'source.tex'
    source.write_text('synthetic source', encoding='utf-8')
    bibliography = tmp_path / 'refs.bib'
    bibliography.write_text('@article{A,title={x}}', encoding='utf-8')
    args = type('Args', (), dict(source=source, output_dir=tmp_path / 'out', target='both', bibliography=bibliography, reference_doc=None))()
    seen = []
    def fake(cmd, cwd, records, *, env=None):
        seen.append((cmd, Path(cwd), env))
        if '-output-directory' in cmd:
            stage = Path(cmd[cmd.index('-output-directory') + 1])
            (stage / 'source.pdf').write_bytes(b'%PDF-1.4 fixture')
            (stage / 'source.aux').write_text(r'\bibdata{refs}', encoding='utf-8')
        if '--output' in cmd:
            with zipfile.ZipFile(Path(cmd[cmd.index('--output') + 1]), 'w') as z:
                z.writestr('word/document.xml', '<document/>')
        return ''
    with patch.object(mod.shutil, 'which', side_effect=lambda x: x), patch.object(mod, 'execute', side_effect=fake):
        mod.build(args)
    bib, cwd, env = next(item for item in seen if item[0][0] == 'bibtex')
    assert bib == ['bibtex', 'source'] and cwd != source.parent
    assert env['BIBINPUTS'].split(os.pathsep)[0] == str(source.parent)
    pandoc = next(cmd for cmd, _, _ in seen if cmd[0] == 'pandoc' and '--output' in cmd)
    assert '--citeproc' not in pandoc and '--bibliography' not in pandoc


def test_real_xelatex_bibtex_and_pandoc_end_to_end(tmp_path):
    import base64
    import shutil
    import zipfile
    if any(shutil.which(tool) is None for tool in ('xelatex', 'bibtex', 'pandoc', 'pdftotext')):
        pytest.skip('XeLaTeX, BibTeX, Pandoc and pdftotext required')
    (tmp_path / 'figure.png').write_bytes(base64.b64decode(
        'iVBORw0KGgoAAAANSUhEUgAAAJYAAABQCAIAAAB00hscAAAA9klEQVR4nO3dMQrDMBAAwVzI/78sdyllQ8DOwkyrRrCcDWpu1lovyt5PX4BfSZgnYZ6EeRLmSZgnYZ6EeRLmffbHM3PPPdjbPKKZwjwJ804+pF9ewx9x5UdmCvMkzJMwT8I8CfMkzJMwT8I8CfMkzJMwT8I8CfMkzJMwT8I8CfMkzJMwT8I8CfMkzJMwT8I8CfMkzJMwT8I8CfMkzJMwT8I8CfMkzJMwT8I8CfMkzJMwT8I8CfMkzJMwT8I8CfMkzJMwT8I8CfMkzJMwT8I8CfMkzLu65MDamL9lCvMkzBtrYOpMYZ6EeRLmSZgnYZ6EeRLmSZh3ADYzDKLauHGSAAAAAElFTkSuQmCC'))
    (tmp_path / 'refs.bib').write_text('@article{Smith2020,author={John Smith},title={Sample Research},journal={Example Journal},year={2020}}\n', encoding='utf-8')
    source = tmp_path / 'proposal.tex'
    source.write_text(r'''\documentclass[UTF8]{ctexart}
\usepackage{amsmath,graphicx,xcolor}
\begin{document}
图\ref{fig:one}，表\ref{tab:one}，文献\cite{Smith2020}。
\textcolor{red}{【待补充：设备型号】} 公式 \(E=mc^2\)。
\begin{figure}[ht]\includegraphics[width=10mm]{figure.png}\caption{示意图}\label{fig:one}\end{figure}
\begin{table}[ht]\caption{示意表}\label{tab:one}\begin{tabular}{cc}A&B\\ C&D\end{tabular}\end{table}
\bibliographystyle{plain}
\bibliography{refs}
\end{document}
''', encoding='utf-8')
    result = subprocess.run([sys.executable, str(SCRIPT), 'build', str(source), '--output-dir', str(tmp_path / 'out'), '--target', 'both', '--bibliography', str(tmp_path / 'refs.bib')], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    pdf = subprocess.run(['pdftotext', '-layout', str(tmp_path / 'out/proposal.pdf'), '-'], capture_output=True, text=True)
    assert pdf.returncode == 0
    assert all(token in pdf.stdout for token in ('[1]', 'Sample research', '示意图', '示意表', '待补充'))
    with zipfile.ZipFile(tmp_path / 'out/proposal.docx') as z:
        content = z.read('word/document.xml').decode()
    for marker in ('[[FUND_REF:fig_one]]', '[[FUND_FIG:fig_one]]', '[[FUND_REF:tab_one]]', '[[FUND_TABLE:tab_one]]', '[[FUND_CITE:Smith2020]]', '[[FUND_BIB]]', 'FF0000', 'oMath'):
        assert marker in content
    report = json.loads((tmp_path / 'out/proposal.build.json').read_text(encoding='utf-8'))
    assert report['word_macro'].startswith('pending:')
    assert any(Path(command['command'][0]).name == 'bibtex' and command['exit_status'] == 0 for command in report['commands'])


def _docx_fixture(path, text='ready', macro=False):
    import zipfile
    import html
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('word/document.xml', '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>' + html.escape(text) + '</w:t></w:r></w:p></w:body></w:document>')
        if macro:
            z.writestr('word/vbaProject.bin', b'macro')


def test_docx_pdf_rejects_pending_markers_and_existing_output(tmp_path):
    source = tmp_path / 'working.docx'
    _docx_fixture(source, '[[FUND_REF:example]]')
    args = type('Args', (), dict(source=source, output_dir=tmp_path / 'out', engine='libreoffice'))()
    with patch.object(mod.shutil, 'which', return_value='/engine'):
        with pytest.raises(ValueError, match='pending FUND'):
            mod.export_docx_pdf(args)
    assert not args.output_dir.exists()
    _docx_fixture(source, 'ready', macro=True)
    with patch.object(mod.shutil, 'which', return_value='/engine'):
        with pytest.raises(ValueError, match='VBA'):
            mod.export_docx_pdf(args)
    _docx_fixture(source, 'ready')
    args.output_dir.mkdir()
    old = args.output_dir / 'working.pdf'; old.write_bytes(b'keep')
    with patch.object(mod.shutil, 'which', return_value='/engine'):
        with pytest.raises(ValueError, match='already exists'):
            mod.export_docx_pdf(args)
    assert old.read_bytes() == b'keep'


def test_docx_pdf_uses_isolated_copy_and_records_hashes(tmp_path):
    source = tmp_path / 'working.docx'; _docx_fixture(source)
    original = source.read_bytes()
    args = type('Args', (), dict(source=source, output_dir=tmp_path / 'out', engine='libreoffice'))()
    calls = []
    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        if '--convert-to' in cmd:
            staged_input = Path(cmd[-1])
            assert staged_input != source and staged_input.read_bytes() == original
            assert any(x.startswith('-env:UserInstallation=file:') for x in cmd)
            (Path(cmd[cmd.index('--outdir') + 1]) / 'working.pdf').write_bytes(b'%PDF-1.4 fixture')
        return subprocess.CompletedProcess(cmd, 0, stdout='ok')
    with patch.object(mod.shutil, 'which', return_value='/soffice'), patch.object(mod.subprocess, 'run', side_effect=fake_run):
        mod.export_docx_pdf(args)
    assert source.read_bytes() == original
    report = json.loads((args.output_dir / 'working.pdf-export.json').read_text())
    assert report['source_sha256'] == mod.sha(source)
    assert report['output_sha256'] == mod.sha(args.output_dir / 'working.pdf')
    assert report['validation'].startswith('pending') and len(calls) == 2


def test_real_docx_pdf_export(tmp_path):
    import shutil
    if not shutil.which('pandoc') or not (shutil.which('soffice') or shutil.which('libreoffice')):
        pytest.skip('pandoc and explicit LibreOffice test engine required')
    doc = tmp_path / 'draft.docx'
    r = subprocess.run(['pandoc', str(BASE / 'templates/latex/main.tex'), '-f', 'latex', '-t', 'docx', '-o', str(doc)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    before = mod.sha(doc)
    r = subprocess.run([sys.executable, str(SCRIPT), 'export-docx-pdf', str(doc), '--output-dir', str(tmp_path / 'out'), '--engine', 'libreoffice'], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert mod.sha(doc) == before
    assert (tmp_path / 'out/draft.pdf').read_bytes().startswith(b'%PDF-')
    assert json.loads((tmp_path / 'out/draft.pdf-export.json').read_text())['source_sha256'] == before


def test_latex_default_build_is_docx_only(tmp_path):
    if not mod.shutil.which('pandoc'):
        pytest.skip('pandoc absent')
    r = subprocess.run([sys.executable, str(SCRIPT), 'build', str(BASE / 'templates/latex/main.tex'), '--output-dir', str(tmp_path / 'out')], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / 'out/main.docx').is_file()
    assert not (tmp_path / 'out/main.pdf').exists()


def test_inline_math_variables_become_editable_word_math(tmp_path):
    if not mod.shutil.which("pandoc"):
        pytest.skip("pandoc absent")
    source = tmp_path / "inline.tex"
    source.write_text(r"""\documentclass{article}
\begin{document}
对谓词 \(p\) 维护状态 \(B_t(p)=(v,c,t_e,m,q)\)，其中 \(v\)、\(c\) 和 \(t_e\) 是变量，PVC 是缩写。
\end{document}
""", encoding="utf-8")
    run = subprocess.run([sys.executable, str(SCRIPT), "build", str(source), "--output-dir", str(tmp_path / "out"), "--target", "docx"], capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
    from zipfile import ZipFile
    import xml.etree.ElementTree as ET
    with ZipFile(tmp_path / "out/inline.docx") as z:
        root = ET.fromstring(z.read("word/document.xml"))
    ns = {"m": "http://schemas.openxmlformats.org/officeDocument/2006/math", "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    formulas = root.findall(".//m:oMath", ns)
    assert ["".join(node.itertext()) for node in formulas] == ["p", "Bt(p)=(v,c,te,m,q)", "v", "c", "te"]
    assert len(formulas[1].findall(".//m:sSub", ns)) == 2
    assert formulas[-1].find(".//m:sSub", ns) is not None
    assert any("PVC" in (node.text or "") for node in root.findall(".//w:t", ns))
