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


def test_figure_route_prioritizes_gpt_image_without_fabricating_evidence():
    skill = (BASE / 'skills/fund-visuals/SKILL.md').read_text(encoding='utf-8')
    plan = (BASE / 'references/figure-plan.md').read_text(encoding='utf-8')
    assert 'GPT Image 优先' in skill
    assert '.agents/skills/omnidraw/gpt-image-2/SKILL.md' in skill
    assert '真实照片' in skill and '真实数据' in skill
    assert 'GPT Image' in plan and '不能让图像模型猜测数值' in plan
    assert 'Avoid unnecessary secondary labels and descriptions. Let the layout do the explaining.' in skill
