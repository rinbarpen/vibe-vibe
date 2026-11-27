"""Initialize and verify the paper visual inventory; rendering is host-agent work."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from figure_integrity import figure_file_error

MANIFEST = 'refine-logs/contracts/VISUAL_ASSET_MANIFEST.json'
ROLES = {
    'motivation': ('fig', 'introduction', 'reference-driven illustration'),
    'method-overview': ('fig', 'methods', 'reference-driven illustration + native PPTX'),
    'data-figure': ('fig', 'results', 'paper-figure / nature-figure'),
    'analysis-figure': ('fig', 'analysis', 'paper-figure / nature-figure'),
    'data-table': ('tab', 'results', 'Table Plan'),
    'analysis-table': ('tab', 'analysis', 'Table Plan'),
    'effect-preview': ('fig', 'results', 'qualitative_grid from matched outputs'),
}
CONCEPTS = {'motivation', 'method-overview'}
BLOCKERS = {'blocked_missing_reference', 'blocked_backend_unavailable',
            'blocked_missing_evidence', 'failed_review', 'pending'}


def inventory():
    return {'version': 1, 'manuscript_files': [], 'assets': [
        {'role': role, 'node_id': f'{prefix}-{role}', 'label': f'{prefix}:{role}',
         'first_section': section, 'route': route, 'status': 'pending'}
        for role, (prefix, section, route) in ROLES.items()]}


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _file(root, name):
    if not _text(name) or Path(name).is_absolute():
        raise ValueError(f'Expected project-relative file: {name!r}')
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file() or not path.stat().st_size:
        raise ValueError(f'Missing, empty or outside project: {name}')
    return path


def _hashed(root, record):
    path = _file(root, record['path'])
    if hashlib.sha256(path.read_bytes()).hexdigest() != record.get('sha256'):
        raise ValueError(f'Hash mismatch: {record["path"]}')
    return path


def check(root, manifest=MANIFEST, registered=None):
    root = Path(root).resolve()
    errors, seen, labels, nodes = [], set(), set(), set()
    try:
        payload = json.loads(_file(root, manifest).read_text(encoding='utf-8'))
        if payload.get('version') != 1 or not isinstance(payload.get('assets'), list):
            raise ValueError('Expected visual inventory version 1 and an assets list')
        files = payload.get('manuscript_files', [])
        if not isinstance(files, list):
            raise ValueError('manuscript_files must be a list of hashed TeX files')
        tex_files = [_hashed(root, item) for item in files]
        bases = {root, *(p.parent for p in tex_files)}
        manuscript = '\n'.join(path.read_text(encoding='utf-8') for path in tex_files)
        manuscript = re.sub(r'(?<!\\)%[^\n]*', '', manuscript)
    except (ValueError, OSError, AttributeError, KeyError, TypeError) as exc:
        return [f'Visual inventory: {exc}']

    archive_coverage = {}
    try:
        if archive := payload.get('archive_index'):
            index_path = _hashed(root, archive)
            if registered is not None and archive['path'] not in registered:
                raise ValueError('archive index must be registered in checkpoint')
            index = json.loads(index_path.read_text(encoding='utf-8'))
            if index.get('version') != 1 or index.get('kind') != 'archive_index':
                raise ValueError('expected existing checkpoint archive_index v1 format')
            for item in index['artifacts']:
                archive_coverage[_hashed(root, item)] = item['sha256']
    except (ValueError, OSError, AttributeError, KeyError, TypeError) as exc:
        errors.append(f'Archive index: {exc}')

    aux = ''
    if any(isinstance(item, dict) and item.get('status') == 'ready' for item in payload['assets']):
        try:
            compilation = payload['compilation']
            if not _text(compilation.get('command')) or compilation.get('exit_status') != 0:
                raise ValueError('successful compile command and exit_status required')
            pdf = _hashed(root, compilation['pdf'])
            if pdf.suffix != '.pdf' or figure_file_error(pdf):
                raise ValueError('compiled manuscript PDF is invalid')
            aux_files = [_hashed(root, item) for item in compilation['aux_files']]
            if not aux_files or any(p.suffix != '.aux' for p in aux_files):
                raise ValueError('expected compiled LaTeX aux files')
            aux = '\n'.join(p.read_text(encoding='utf-8') for p in aux_files)
        except (ValueError, OSError, AttributeError, KeyError, TypeError) as exc:
            errors.append(f'Compilation: {exc}')

    for asset in payload['assets']:
        role = '<unknown>'
        try:
            role = asset['role']
            if role not in ROLES or role in seen:
                raise ValueError('unknown or duplicate role')
            seen.add(role)
            status = asset.get('status')
            if status in BLOCKERS:
                raise ValueError(f'{status}: {asset.get("reason") or "generation not complete"}')
            if status == 'not_applicable':
                if (role in CONCEPTS or asset.get('reason_code') != 'study_not_applicable'
                        or not _text(asset.get('reason'))):
                    raise ValueError('not_applicable requires a study-design reason and is unavailable for concept figures')
                continue
            if status != 'ready':
                raise ValueError('invalid status')
            for key in ('node_id', 'label', 'claim', 'caption', 'discussed_in'):
                if not _text(asset.get(key)):
                    raise ValueError(f'missing {key}')
            label = asset['label']
            if label in labels or asset['node_id'] in nodes:
                raise ValueError('duplicate label or node_id')
            labels.add(label)
            nodes.add(asset['node_id'])
            if not re.fullmatch(r'[a-z][a-z0-9-]{2,63}', asset['node_id']):
                raise ValueError('invalid Writing Plan node_id')
            prov = asset['provenance']
            required = ('backend', 'execution_record') if role in CONCEPTS else ('command', 'code_revision')
            if any(not _text(prov.get(key)) for key in required):
                raise ValueError('missing actual execution provenance')
            if role in CONCEPTS:
                refs = asset['references']
                if not isinstance(refs, list) or not 1 <= len(refs) <= 3:
                    raise ValueError('expected 1–3 inspected references')
                for ref in refs:
                    if ref.get('origin') not in {'user', 'literature'} or any(
                            not _text(ref.get(key)) for key in ('source', 'locator', 'composition')):
                        raise ValueError('reference requires origin, source, figure locator and composition notes')
            if not isinstance(asset['sources'], list) or not asset['sources']:
                raise ValueError('missing source files')
            for source in asset['sources']:
                _hashed(root, source)
            if not isinstance(asset['outputs'], list):
                raise ValueError('outputs must be a list')
            output = {}
            for record in asset['outputs']:
                kind = record['kind']
                if kind in output:
                    raise ValueError(f'duplicate output kind: {kind}')
                output[kind] = _hashed(root, record)
                if (registered is not None and record['path'] not in registered
                        and archive_coverage.get(output[kind]) != record['sha256']):
                    raise ValueError(f'Output not registered in checkpoint: {record["path"]}')
            required_kinds = {'paper', 'review'}
            if role in CONCEPTS:
                required_kinds |= {'spec', 'execution'}
            if role == 'method-overview':
                required_kinds |= {'editable_svg', 'editable_pptx'}
            if role not in CONCEPTS:
                required_kinds.add('evidence_map')
            if not required_kinds <= output.keys():
                raise ValueError('missing outputs: ' + ', '.join(sorted(required_kinds - output.keys())))
            if role in CONCEPTS and _file(root, prov['execution_record']) != output['execution']:
                raise ValueError('execution record must match hashed execution output')
            review = json.loads(output['review'].read_text(encoding='utf-8'))
            if (review.get('status') != 'pass' or not _text(review.get('reviewer'))
                    or not _text(review.get('notes'))):
                raise ValueError('missing passing visual/content review attestation')
            if role not in CONCEPTS:
                mapping = json.loads(output['evidence_map'].read_text(encoding='utf-8'))
                if not isinstance(mapping, dict) or not mapping or any(
                        not _text(k) or not _text(v) for k, v in mapping.items()):
                    raise ValueError('evidence_map must map panel/cell IDs to source locators')
            paper = output['paper']
            if ROLES[role][0] == 'tab':
                if paper.suffix != '.tex':
                    raise ValueError('expected native LaTeX table')
            else:
                for kind, suffix in [('paper', None), ('editable_svg', '.svg'), ('editable_pptx', '.pptx')]:
                    if kind in output:
                        path = output[kind]
                        if suffix and path.suffix.lower() != suffix:
                            raise ValueError(f'{kind} requires {suffix}')
                        if kind == 'paper' and path.suffix.lower() not in {'.pdf', '.png', '.jpg', '.jpeg', '.eps', '.svg', '.tif', '.tiff'}:
                            raise ValueError('paper output must be an image')
                        if error := figure_file_error(path):
                            raise ValueError(f'{kind}: {error}')
            tex_asset = paper.read_text(encoding='utf-8') if paper.suffix == '.tex' else ''
            escaped = re.escape(label)
            if len(re.findall(r'\\label\s*\{'+escaped+r'\}', manuscript+'\n'+tex_asset)) != 1:
                raise ValueError('expected exactly one LaTeX label')
            if not any(label in [key.strip() for key in keys.split(',')] for keys in re.findall(
                    r'\\(?:ref|autoref|cref|Cref|pageref)\*?\s*\{([^}]+)\}', manuscript)):
                raise ValueError('missing manuscript reference')
            cmd = r'input|include' if paper.suffix == '.tex' else r'includegraphics|includesvg'
            paths = re.findall(r'\\(?:'+cmd+r')(?:\s*\[[^]]*\])?\s*\{([^}]+)\}', manuscript)
            if not any((base / candidate).resolve() == paper for name in paths for base in bases
                       for candidate in (name, name + paper.suffix)):
                raise ValueError('paper asset not included in manuscript by path')
            if not re.search(r'\\newlabel\s*\{' + escaped + r'\}', aux):
                raise ValueError('label not resolved in compiled manuscript')
        except (ValueError, OSError, AttributeError, KeyError, TypeError, ImportError) as exc:
            errors.append(f'{role}: {exc}')
    errors.extend(f'{role}: missing inventory role' for role in ROLES.keys() - seen)
    return sorted(errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('init', 'check'))
    parser.add_argument('--project-root', type=Path, default=Path('.'))
    args = parser.parse_args()
    if args.action == 'init':
        path = args.project_root / MANIFEST
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('x', encoding='utf-8') as stream:
                json.dump(inventory(), stream, indent=2, ensure_ascii=False)
                stream.write('\n')
        except FileExistsError:
            print(f'Keeping existing inventory: {path}')
        else:
            print(path)
        return 0
    errors = check(args.project_root)
    print(json.dumps({'status': 'fail' if errors else 'pass', 'errors': errors}, ensure_ascii=False, indent=2))
    return int(bool(errors))


if __name__ == '__main__':
    raise SystemExit(main())
