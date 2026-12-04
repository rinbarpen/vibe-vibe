#!/usr/bin/env python3
"""Build proposal PDF and DOCX from one LaTeX source without overwriting files."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(args, cwd, records):
    try:
        proc = subprocess.run(args, cwd=cwd, text=True, encoding='utf-8', errors='replace',
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    except OSError as exc:
        raise ValueError(f'Unable to run {args[0]}: {exc}') from exc
    records.append({'command': args, 'cwd': str(cwd), 'exit_status': proc.returncode,
                    'output': proc.stdout})
    if proc.returncode:
        raise ValueError(f'{args[0]} failed ({proc.returncode}):\n{proc.stdout[-6000:]}')
    return proc.stdout


def build(args):
    source = args.source.expanduser().resolve()
    if source.suffix.lower() != '.tex' or not source.is_file():
        raise ValueError('Input must be an existing .tex file')
    bibliography = args.bibliography.expanduser().resolve() if args.bibliography else None
    reference = args.reference_doc.expanduser().resolve() if args.reference_doc else None
    for path in (bibliography, reference):
        if path is not None and not path.is_file():
            raise ValueError(f'Missing input: {path}')
    output = args.output_dir.expanduser().resolve()
    targets = ('pdf', 'docx') if args.target == 'both' else (args.target,)
    tools = {name: shutil.which(name) for name in ('xelatex', 'pandoc', 'bibtex', 'biber')}
    for key in (('xelatex',) if args.target == 'pdf' else ('pandoc',) if args.target == 'docx' else ('xelatex', 'pandoc')):
        if not tools[key]:
            raise ValueError(f'Missing {key}; install or select an available output target')
    paths = [output / (source.stem + '.' + ext) for ext in targets]
    report = output / (source.stem + '.build.json')
    if any(p.exists() or p.is_symlink() for p in [*paths, report]):
        raise ValueError('Output already exists; choose a new output directory to preserve it')
    input_paths = [source, *(p for p in (bibliography, reference) if p)]
    input_hashes = {str(p): sha(p) for p in input_paths}
    records = []
    # Build in isolation; only publish after both requested outputs succeed.
    with tempfile.TemporaryDirectory(prefix='fund-build-') as tmp:
        stage = Path(tmp)
        for key in (('xelatex',) if targets == ('pdf',) else ('pandoc',) if targets == ('docx',) else ('xelatex', 'pandoc')):
            execute([tools[key], '--version'], source.parent, records)
        if 'pdf' in targets:
            cmd = [tools['xelatex'], '-no-shell-escape', '-interaction=nonstopmode',
                   '-halt-on-error', '-output-directory', str(stage), str(source)]
            execute(cmd, source.parent, records)
            aux = stage / (source.stem + '.aux')
            bcf = stage / (source.stem + '.bcf')
            if bcf.exists():
                if not tools['biber']:
                    raise ValueError('Missing biber for biblatex bibliography')
                execute([tools['biber'], '--input-directory', str(stage), '--output-directory', str(stage), source.stem], source.parent, records)
            elif aux.is_file() and '\\bibdata{' in aux.read_text(encoding='utf-8', errors='replace'):
                if not tools['bibtex']:
                    raise ValueError('Missing bibtex for bibliography')
                execute([tools['bibtex'], str(aux.with_suffix(''))], source.parent, records)
            execute(cmd, source.parent, records)
            if bcf.exists() or (aux.is_file() and '\\bibdata{' in aux.read_text(encoding='utf-8', errors='replace')):
                execute(cmd, source.parent, records)
        if 'docx' in targets:
            cmd = [tools['pandoc'], '--from=latex', '--to=docx', '--standalone', '--fail-if-warnings', '--lua-filter', str(Path(__file__).with_name('fund_fields.lua')), str(source), '--output', str(stage / (source.stem + '.docx'))]
            if bibliography:
                # Word references use the current document source list, not Pandoc's static citeproc.
                # Retain the bibliography as provenance; sources must be loaded in Word.
                cmd += ['--bibliography', str(bibliography)]
            if reference:
                cmd += ['--reference-doc', str(reference)]
            execute(cmd, source.parent, records)
        managed_markers = False
        for path in paths:
            staged = stage / path.name
            if not staged.is_file() or staged.stat().st_size == 0:
                raise ValueError(f'Expected output missing or empty: {staged}')
            if path.suffix == '.pdf' and not staged.read_bytes().startswith(b'%PDF-'):
                raise ValueError(f'Invalid PDF output: {staged}')
            if path.suffix == '.docx':
                try:
                    with zipfile.ZipFile(staged) as archive:
                        if 'word/document.xml' not in archive.namelist():
                            raise ValueError(f'Invalid DOCX output: {staged}')
                        managed_markers = b'[[FUND_' in archive.read('word/document.xml')
                except zipfile.BadZipFile as exc:
                    raise ValueError(f'Invalid DOCX output: {staged}') from exc
        if any(sha(path) != input_hashes[str(path)] for path in input_paths):
            raise ValueError('An input changed during the build; outputs were not published')
        data = {'source': str(source), 'source_sha256': input_hashes[str(source)],
                'inputs': {str(p): input_hashes[str(p)] for p in (bibliography, reference) if p},
                'outputs': {str(p): sha(stage / p.name) for p in paths},
                'commands': records, 'word_macro': ('pending: FundFields.bas has not been run' if managed_markers else 'not_applicable: no supported managed markers detected'),
                'validation': 'pending: run Word macro, then verify fields, sources, official template and rendered output'}
        output.mkdir(parents=True, exist_ok=True)
        created = []
        try:
            for path in paths:
                # Exclusive creation preserves files created concurrently.
                with path.open('xb') as f:
                    created.append(path)
                    f.write((stage / path.name).read_bytes())
            with report.open('x', encoding='utf-8') as f:
                created.append(report)
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.write('\n')
        except (OSError, ValueError):
            for path in created:
                path.unlink(missing_ok=True)
            raise
    print('Outputs:', ', '.join(map(str, paths)))
    print('Record:', report)
    if managed_markers:
        print('PENDING: DOCX is not macro-processed; run FundFields.bas in desktop Word on a working copy, then verify.')
    else:
        print('PENDING: verify citations, figures, official template and final output in the target application.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('doctor', help='Report installed tools without installing anything')
    b = sub.add_parser('build', help='Build into a new output location')
    b.add_argument('source', type=Path)
    b.add_argument('--output-dir', type=Path, required=True)
    b.add_argument('--target', choices=('pdf', 'docx', 'both'), default='both')
    b.add_argument('--bibliography', type=Path, help='Pandoc citation database for DOCX')
    b.add_argument('--reference-doc', type=Path, help='DOCX styles reference, not a document merge')
    args = parser.parse_args()
    try:
        if args.command == 'doctor':
            for key in ('xelatex', 'pandoc', 'bibtex', 'biber'):
                print(f'{key}: {shutil.which(key) or "missing"}')
        else:
            build(args)
        return 0
    except (OSError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
