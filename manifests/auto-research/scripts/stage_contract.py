"""Structural stage completion checks; scientific approval is an explicit attestation."""
from pathlib import Path
import argparse
import hashlib
import json
import re


def contract_hash(stage):
    return hashlib.sha256(json.dumps(stage,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def local_file(root, name):
    root=Path(root).resolve(); path=(root/name).resolve()
    if not path.is_relative_to(root):
        raise ValueError('Contract path leaves project: '+name)
    return path


CITATION_MINIMUMS = {'conference': 30, 'conference_review_service': 30, 'journal': 50}
TEX_CITE = re.compile(
    r"\\(cite(?:t|p|alt|alp|talias|palias)?|cites|(?:auto|paren|text|foot|smart|super)cite(?:s|text)?)"
    r"(?![A-Za-z])\*?((?:\s*(?:\[[^\]]*\]\s*)*\{[^{}]*\})+)",
    re.IGNORECASE,
)
CITE_GROUP = re.compile(r"\[[^\]]*\]|\{([^{}]*)\}")


def visible_tex_source(text, *, omit_examples=False):
    examples = r"\\begin\{(verbatim\*?|lstlisting|minted)\}.*?\\end\{\1\}"
    # A printed code block is part of the paper; keep it for disclosure checks.
    return re.sub(r"(?<!\\)%[^\n]*|" + examples,
                  lambda match: match[0] if match[1] and not omit_examples else "",
                  text, flags=re.S)


def main_text_source(text):
    return re.split(r"\\appendix(?![A-Za-z])", visible_tex_source(text, omit_examples=True), maxsplit=1)[0]


def citation_keys(text):
    text = main_text_source(text)
    keys = set()
    for match in TEX_CITE.finditer(text):
        for group in CITE_GROUP.finditer(match[2]):
            if group[1] is not None:
                keys.update(key.strip() for key in group[1].split(',') if key.strip())
                if match[1].lower() not in {'cites', 'autocites', 'parencites', 'textcites', 'footcites', 'smartcites', 'supercites'}:
                    break
    return keys


CI_TERM = r"(?:\b(?:CIs?|confidence[\s-]+intervals?)\b|置信区间)"
LEVEL_95 = r"(?<![\d.])95(?:\.0+)?\s*[%％]"
CI_95 = re.compile(
    rf"(?:{LEVEL_95}\s*[-–—:：,(（]*\s*{CI_TERM}|"
    rf"{CI_TERM}\s*[-–—:：,(（@]*\s*(?:at\s+)?{LEVEL_95})",
    re.IGNORECASE,
)


def has_main_text_95_ci(text):
    text = main_text_source(text)
    text = re.sub(r"\\(?:SI|qty)\s*\{(95(?:\.0+)?)\}\s*\{\\percent\}", r"\1%", text)
    text = re.sub(r"\\(?:%|percent\b)", "%", text)
    text = re.sub(r"\\(?:text|mathrm|textbf|emph)\s*\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\\[,;! :]|~|\$", " ", text)
    return bool(CI_95.search(text))


MANUSCRIPT_INTERNAL_MARKERS = {
    'checkpoint chronology': re.compile(
        r"\bcheckpoint(?:s)?\s*[-_:]?\s*(?:chronolog(?:y|ies)|time\s*line|history|log)s?\b"
        r"|(?:checkpoint|检查点)\s*(?:的)?\s*(?:时间线|时间顺序|时间表|演进历史|流水|日志)",
        re.IGNORECASE),
    'internal review': re.compile(
        r"\binternal[-_\s]+(?:paper[-_\s]+)?review(?:s|er|ers)?\b"
        r"|内部\s*(?:审稿|评审|审查)(?:人|记录|意见|报告)?"
        r"|\.auto-research[/\\]lifecycle[/\\]reviews|paper-reviewer-(?:paper-review|academic|gptweb)",
        re.IGNORECASE),
    'SHA-256': re.compile(
        r"\bsha[\s_‐‑‒–—-]*256\b|(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])",
        re.IGNORECASE),
    'revision or hash': re.compile(
        r"(?<![0-9a-z])[0-9a-f]{40}(?![0-9a-z])"
        r"|\b(?:(?:git\s+)?(?:commit|revision)|hash(?:\s+prefix)?|digest(?:\s+prefix)?|prefix(?:es)?)"
        r"\s*(?:(?:[:=]|\bis\b|\bare\b)\s*)?\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,39}\b"
        r"|\b(?:SHA[\s_‐‑‒–—-]*1|MD5|git\s+(?:commit|revision)\s+(?:hash|ID)"
        r"|hash\s+(?:prefix(?:es)?|digest(?:s)?|ranks?)|(?:full|complete)\s+hash)\b"
        r"|哈希(?:值|摘要|前缀|排序)|提交哈希",
        re.IGNORECASE),
    'internal label': re.compile(
        r"\b(?:internal|workflow|run|attempt|archive|artifact|replay|binding|manifest)"
        r"[\s_-]+(?:label|tag|id)(?:s)?\b"
        r"|\b(?:raw\s+tape|replay\s+binding)\b"
        r"|\b(?:parent\s+)?FINAL\s+(?:archive|raw\s+tape|bundle)\b"
        r"|\b(?:cp|run|attempt|cycle|replay|ve)\d{2,}(?:[-_:][A-Za-z][A-Za-z0-9_-]*)+\b"
        r"|\b(?:cp|run|attempt|cycle|replay)[_-](?:\d{2,}[A-Za-z0-9_-]*|[0-9a-f]{7,})\b"
        r"|(?:内部|运行|归档|回放|工件)(?:的)?\s*(?:标签|编号|绑定|标识符)",
        re.IGNORECASE),
    'precise execution timestamp': re.compile(
        r"\b\d{4}[-/]\d{2}[-/]\d{2}[T\s]+\d{2}:\d{2}(?::\d{2}(?:[.,]\d+)?)?"
        r"|\b(?:UTC|GMT)\s*(?:[+−-]\d{1,2}(?::?\d{2})?\s+)?\d{1,2}:\d{2}(?::\d{2})?\b"
        r"|\b\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?\s*(?:UTC|GMT)\b",
        re.IGNORECASE),
}


def manuscript_internal_markers(text):
    text = visible_tex_source(text)
    # Cross-reference keys are hidden in the compiled paper, unlike prose labels.
    text = re.sub(r"\\(?:label|ref|eqref|pageref|autoref|cref|Cref)\*?\s*\{[^{}]*\}", "", text)
    # Ignore presentational TeX wrappers; provenance labels can span lines.
    text = re.sub(r"\\(?:texttt|textbf|emph|mbox)\s*\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\\[,;! :]|~", " ", text)
    return [label for label, pattern in MANUSCRIPT_INTERNAL_MARKERS.items() if pattern.search(text)]


def audited_tex(root, record):
    path = local_file(root, record['path'])
    data = path.read_bytes()
    if path.suffix.lower() != '.tex' or not data or hashlib.sha256(data).hexdigest() != record.get('sha256'):
        raise ValueError(f'stale or invalid manuscript source: {record["path"]}')
    return data.decode('utf-8')


def check_citation_minimum(root, policy, *, forbid_main_text_95_ci=False, omit_internal_metadata=False):
    """Count unique works mapped to references actually cited in audited main-text TeX."""
    try:
        venue_plan = local_file(root, policy['resolved_plan'])
        venue = json.loads(venue_plan.read_text(encoding='utf-8'))['venue']
        kind = venue['requirements'].get('kind')
        if kind not in CITATION_MINIMUMS:
            raise ValueError('select a conference or journal profile in the resolved Writing Plan')
        audit_path = local_file(root, policy['audit'])
        audit = json.loads(audit_path.read_text(encoding='utf-8'))
        if audit.get('venue_kind') != kind or audit.get('venue_profile') != venue.get('profile'):
            raise ValueError('citation audit venue differs from the resolved Writing Plan')
        files = audit['main_text_files']
        if not isinstance(files, list) or not files:
            raise ValueError('main_text_files must list the active main-text TeX sources')
        keys = set()
        errors = []
        for record in files:
            text = audited_tex(root, record)
            keys.update(citation_keys(text))
            if forbid_main_text_95_ci and has_main_text_95_ci(text):
                errors.append(f'Main-text 95% CI is not allowed: {record["path"]}')

            if omit_internal_metadata:
                for marker in manuscript_internal_markers(text):
                    errors.append(f'Manuscript internal metadata ({marker}): {record["path"]}')
        if omit_internal_metadata:
            supplements = audit.get('supplement_text_files', [])
            if not isinstance(supplements, list):
                raise ValueError('supplement_text_files must be a list of supplement TeX sources')
            for record in supplements:
                for marker in manuscript_internal_markers(audited_tex(root, record)):
                    errors.append(f'Manuscript internal metadata ({marker}): {record["path"]}')

        work_by_key = {}
        if not isinstance(audit['references'], list):
            raise ValueError('references must list audited works and their BibTeX keys')
        for entry in audit['references']:
            work_id = entry['work_id']
            if not isinstance(work_id, str) or not work_id.strip():
                raise ValueError('each reference needs a canonical work_id')
            work_id = work_id.strip().lower().removeprefix('https://doi.org/').removeprefix('doi:')
            aliases = entry['bib_keys']
            if not isinstance(aliases, list) or not aliases:
                raise ValueError(f'missing BibTeX keys for work: {work_id}')
            for key in aliases:
                if not isinstance(key, str) or not key or (key in work_by_key and work_by_key[key] != work_id):
                    raise ValueError(f'invalid or ambiguous BibTeX key: {key}')
                work_by_key[key] = work_id
        missing = keys - work_by_key.keys()
        count = len({work_by_key[key] for key in keys & work_by_key.keys()})
        minimum = CITATION_MINIMUMS[kind]
        if missing:
            errors.append('Citations missing from audit: ' + ', '.join(sorted(missing)))
        if count < minimum:
            errors.append(f'Citation minimum for {kind}: {count}/{minimum} unique cited works (short by {minimum-count})')
        return errors
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
        return [f'Citation minimum: {exc}']

def check_stage(root, stage, registered=None):
    errors=[]; evidence=[]
    for name in stage.get('outputs',[]):
        try:
            p=local_file(root,name)
            if not p.is_file() or p.stat().st_size==0:
                errors.append('Missing or empty output: '+name); continue
            if registered is not None and name not in registered:errors.append('Output not registered in checkpoint: '+name)
            if p.suffix=='.json':json.loads(p.read_text())
            evidence.append({'path':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
        except (OSError,ValueError) as exc:errors.append(str(exc))
    if stage.get('visual_asset_inventory'):
        from visual_assets import check
        errors.extend(check(root, stage['visual_asset_inventory'], registered))
    if stage.get('citation_minimum'):
        errors.extend(check_citation_minimum(
            root, stage['citation_minimum'],
            forbid_main_text_95_ci=stage.get('main_text_95_ci') == 'forbid',
            omit_internal_metadata=stage.get('omit_manuscript_internal_metadata', False)))
    name=stage.get('review_path')
    try:
        if not name:raise ValueError('Stage has no review_path')
        report=json.loads(local_file(root,name).read_text())
        if registered is not None and name not in registered:errors.append('Review not registered in checkpoint: '+name)
        if report.get('stage_id')!=stage['id']:errors.append('Review stage ID mismatch')
        if report.get('contract_hash')!=contract_hash(stage):errors.append('Stale contract review')
        if not report.get('reviewer') or not report.get('reviewed_at'):errors.append('Review identity and date required')
        if report.get('artifacts')!=evidence:errors.append('Review output hashes mismatch')
        checks=report.get('checks',[])
        for rule in stage['acceptance']:
            if not any(c.get('criterion')==rule and c.get('status')=='pass' and c.get('evidence') for c in checks):errors.append('Unconfirmed criterion: '+rule)
        if stage.get('approval')=='human_confirmation':
            approval=report.get('approval',{})
            if approval.get('approved') is not True or not approval.get('approved_by') or not approval.get('approved_at'):errors.append('Human confirmation required')
    except (OSError,ValueError,TypeError,AttributeError) as exc:errors.append('Invalid review: '+str(exc))
    return {'stage_id':stage['id'],'status':'fail' if errors else 'pass','contract_hash':contract_hash(stage),'artifacts':evidence,'errors':errors,'scope':'File/hash and attestation checks only; scientific truth and identity are not independently verified.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project-root',type=Path,default=Path('.'));p.add_argument('--stage',required=True);a=p.parse_args()
    try:
        cfg=json.loads((a.project_root/'.auto-research/lifecycle/settings.json').read_text());s=next(s for s in cfg['stages'] if s['id']==a.stage)
        result=check_stage(a.project_root,s);print(json.dumps(result,ensure_ascii=False,indent=2));return int(result['status']!='pass')
    except (ValueError,StopIteration) as exc:print(json.dumps({'error':str(exc)}));return 1
    except OSError as exc:print(json.dumps({'error':str(exc)}));return 2


if __name__=='__main__':raise SystemExit(main())
