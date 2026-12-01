import json
import sys
from pathlib import Path
from types import SimpleNamespace
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import stage_contract as sc
import research_workflow as rw


def test_every_substage_has_specific_contract():
    cfg=json.loads((ROOT/'lifecycle/defaults.json').read_text());nodes=cfg['stages'];ids={s['id'] for s in nodes}
    assert cfg['enforce_stage_contracts'] is True
    assert len([s for s in nodes if s['level']==3])==71
    for s in nodes:
        if s['level']==1:continue
        for field in ['inputs','outputs','activities','acceptance','roles','return_to','approval','handoff']:assert s[field],(s['id'],field)
        assert all(target in ids for target in s['return_to'].values())
        if s['level']==3:assert s['review_path'] and s['failure_policy'] and s['checkpoint']


def setup(root,human=False):
    stage={'id':'startup/scope/question','level':3,'outputs':['answer.json'],'acceptance':['Question is falsifiable'],'review_path':'review.json','approval':'human_confirmation' if human else 'auto'}
    (root/'answer.json').write_text('{"question":"fixture"}')
    initial=sc.check_stage(root,stage)
    report={'stage_id':stage['id'],'contract_hash':sc.contract_hash(stage),'reviewer':'fixture-reviewer','reviewed_at':'2026-09-20','artifacts':initial['artifacts'],'checks':[{'criterion':stage['acceptance'][0],'status':'pass','evidence':'fixture comparison'}]}
    (root/'review.json').write_text(json.dumps(report));return stage,report


def test_missing_outputs_and_review_fail(tmp_path):
    s,_=setup(tmp_path);(tmp_path/'answer.json').unlink();(tmp_path/'review.json').unlink();assert sc.check_stage(tmp_path,s)['status']=='fail'


def test_current_review_passes_and_changed_content_invalidates(tmp_path):
    s,_=setup(tmp_path);assert sc.check_stage(tmp_path,s,{'answer.json','review.json'})['status']=='pass'
    (tmp_path/'answer.json').write_text('{"question":"changed"}');assert sc.check_stage(tmp_path,s)['status']=='fail'


def test_changed_contract_and_missing_registration_fail(tmp_path):
    s,_=setup(tmp_path);assert sc.check_stage(tmp_path,s,set())['status']=='fail'
    s['acceptance'].append('Extra criterion');assert sc.check_stage(tmp_path,s)['status']=='fail'


def test_human_approval_required(tmp_path):
    s,r=setup(tmp_path,True);assert sc.check_stage(tmp_path,s)['status']=='fail'
    r['approval']={'approved':True,'approved_by':'fixture-human','approved_at':'2026-09-20'};(tmp_path/'review.json').write_text(json.dumps(r));assert sc.check_stage(tmp_path,s)['status']=='pass'


def test_traversal_rejected(tmp_path):
    s,_=setup(tmp_path);s['outputs']=['../secret'];assert sc.check_stage(tmp_path,s)['status']=='fail'


def test_checkpoint_enforces_contract_before_git(tmp_path):
    rw.init(tmp_path);cfg=rw.config(tmp_path)
    target=next(s for s in cfg['stages'] if s['id']=='startup/scope/question')
    # Supply active ancestors directly to isolate the completion gate from Git transition tests.
    events=[{'stage_id':id,'state':'started','cycle':'cycle-001','execution_id':id} for id in ['startup','startup/scope',target['id']]]
    (tmp_path/rw.RUNTIME/'events.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in events))
    a=SimpleNamespace(stage=target['id'],state='completed',cycle='cycle-001',artifact=['absent.json'],summary='fixture',next='continue')
    with pytest.raises(rw.Invalid,match='Missing or empty output'):rw.checkpoint(tmp_path,a)


def test_strict_checkpoint_success_and_review_snapshot(tmp_path):
    rw.init(tmp_path);rw.git(tmp_path,'config','user.name','Fixture');rw.git(tmp_path,'config','user.email','fixture@example.test')
    cfg=rw.config(tmp_path);request=cfg['roles']['research'];cfg['bindings']['research']={'provider':'fixture','model_id':'fixture-research','service_profile':request['service_profile'],'reasoning_effort':request['reasoning_effort'],'available':True,'verified_at':'2026-09-20'}
    rw.save(tmp_path/rw.RUNTIME/'settings.json',cfg)
    def cp(id,state,artifacts=()):
        return rw.checkpoint(tmp_path,SimpleNamespace(stage=id,state=state,cycle='cycle-001',role='research',actual_model='fixture-research',summary='FIXTURE contract test',next='continue',artifact=list(artifacts),input=[],run_id=[],command=None,submission_id=None,revision_id=None))
    for id in ['startup','startup/scope','startup/scope/question']:cp(id,'started')
    stage=next(s for s in cfg['stages'] if s['id']=='startup/scope/question')
    for name in stage['outputs']:
        p=tmp_path/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('FIXTURE: scoped falsifiable question, not a research result.')
    report={'stage_id':stage['id'],'contract_hash':sc.contract_hash(stage),'reviewer':'fixture-reviewer','reviewed_at':'2026-09-20','artifacts':sc.check_stage(tmp_path,stage)['artifacts'],'checks':[{'criterion':c,'status':'pass','evidence':'fixture-only attestation'} for c in stage['acceptance']]}
    p=tmp_path/stage['review_path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(report))
    result=cp(stage['id'],'completed',stage['outputs']+[stage['review_path']])
    assert result['commit']
    assert list((tmp_path/'refine-logs/history').rglob('startup--scope--question.json'))


@pytest.mark.parametrize('kind, minimum', [('conference', 30), ('conference_review_service', 30), ('journal', 50)])
def test_citation_minimum_counts_unique_cited_works_at_both_checkpoints(tmp_path, kind, minimum):
    import hashlib
    config = json.loads((ROOT/'lifecycle/defaults.json').read_text())
    stages = [s for s in config['stages'] if s.get('citation_minimum')]
    assert {s['id'] for s in stages} == {'writing/draft/citations', 'submission/prepare/materials'}

    def write(name, value):
        path = tmp_path/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding='utf-8')

    policy = stages[0]['citation_minimum']
    profile = 'fixture-' + kind
    write(policy['resolved_plan'], {'venue': {'profile': profile, 'requirements': {'kind': kind}}})
    tex = tmp_path/'main.tex'
    works = [{'work_id': f'doi:10.0000/fixture-{i}', 'bib_keys': [f'work{i}']} for i in range(minimum+3)]
    works.append({'work_id': 'https://doi.org/10.0000/FIXTURE-0', 'bib_keys': ['alias']})

    def manuscript(n, extra="", appendix=""):
        body = r'\citep[see][p. 4]{' + ','.join(f'work{i}' for i in range(n)) + '}' + '\n'
        body += r'\parencite{alias} \cite{work0} \nocite{work' + str(minimum) + '}' + '\n'
        body += r'% \cite{work' + str(minimum+1) + '}' + '\n'
        body += r'\appendix \cite{work' + str(minimum+2) + '}' + '\n'
        tex.write_text(extra + '\n' + body + appendix, encoding='utf-8')
        write(policy['audit'], {'venue_kind': kind, 'venue_profile': profile, 'references': works,
                                'main_text_files': [{'path': 'main.tex',
                                                     'sha256': hashlib.sha256(tex.read_bytes()).hexdigest()}]})

    def stage_results(stage):
        for name in stage['outputs']:
            if name != policy['audit']:
                write(name, {'fixture': True})
        artifacts = sc.check_stage(tmp_path, stage)['artifacts']
        write(stage['review_path'], {'stage_id': stage['id'], 'contract_hash': sc.contract_hash(stage),
                                    'reviewer': 'fixture', 'reviewed_at': '2026-11-27', 'artifacts': artifacts,
                                    'checks': [{'criterion': c, 'status': 'pass', 'evidence': 'fixture'}
                                               for c in stage['acceptance']]})
        return sc.check_stage(tmp_path, stage)

    for stage in stages:
        manuscript(minimum-1)
        failure = stage_results(stage)
        assert failure['status'] == 'fail'
        assert failure['errors'] == [f'Citation minimum for {kind}: {minimum-1}/{minimum} unique cited works (short by 1)']
        manuscript(minimum)
        assert stage_results(stage)['status'] == 'pass'
        manuscript(minimum, appendix=r' 95\% CI')
        assert stage_results(stage)['status'] == 'pass'
        manuscript(minimum, extra=r'\caption{95\% confidence interval}')
        assert stage_results(stage)['errors'] == ['Main-text 95% CI is not allowed: main.tex']
        manuscript(minimum, extra='We use the best validation checkpoint (epoch 40).')
        assert stage_results(stage)['status'] == 'pass'
        manuscript(minimum, appendix=' Checkpoint chronology; internal reviewer notes; SHA-256.')
        assert stage_results(stage)['errors'] == [
            'Manuscript internal metadata (checkpoint chronology): main.tex',
            'Manuscript internal metadata (internal review): main.tex',
            'Manuscript internal metadata (SHA-256): main.tex',
        ]
        manuscript(minimum)
        supplement = tmp_path/'supplement.tex'
        supplement.write_text('Validation checkpoint. SHA-256 digest. Revision 1ca99ae748b40b1f609fa51eb23682ee5f00b85. Run label VE020-layout-v1; executed at 2026-11-27T07:02:10Z.', encoding='utf-8')
        audit = json.loads((tmp_path/policy['audit']).read_text(encoding='utf-8'))
        audit['supplement_text_files'] = [{
            'path': 'supplement.tex', 'sha256': hashlib.sha256(supplement.read_bytes()).hexdigest()}]
        write(policy['audit'], audit)
        assert stage_results(stage)['errors'] == [
            f'Manuscript internal metadata ({marker}): supplement.tex'
            for marker in ('SHA-256', 'revision or hash', 'internal label', 'precise execution timestamp')
        ]
        manuscript(minimum)
        tex.write_text(tex.read_text() + '\n')
        assert any('stale or invalid manuscript source' in e for e in stage_results(stage)['errors'])

    manuscript(minimum)
    write(policy['resolved_plan'], {'venue': {'profile': 'new-profile', 'requirements': {'kind': 'journal'}}})
    assert any('audit venue differs' in e for e in sc.check_citation_minimum(tmp_path, policy))


def test_citation_commands_and_examples():
    body = r'''
    \citet*{one} \textcite[see {A}]{two} \parencites[see]{three}[p. 1]{four}
    \begin{verbatim}\cite{example}\end{verbatim}
    \citeauthor{author-only} \nocite{not-cited} \cite{five}{plain-group}
    \cite[notes]{six,seven}
    '''
    assert sc.citation_keys(body) == {'one', 'two', 'three', 'four', 'five', 'six', 'seven'}


@pytest.mark.parametrize('text', [
    r'We report a 95\% confidence interval.',
    r'\caption{95\% CIs for each group}',
    r'\qty{95}{\percent}置信区间',
    r'Confidence interval (95\%)',
    r'$95.0\%\,\mathrm{CI}$',
])
def test_main_text_95_ci_detected(text):
    assert sc.has_main_text_95_ci(text)


@pytest.mark.parametrize('text', [
    r'Accuracy is 95\%; 90\% confidence intervals are reported.',
    r'The 95\% threshold is fixed.',
    r'\appendix 95\% CI',
    '% 95\\% confidence interval',
    r'\begin{verbatim}95\% confidence interval\end{verbatim}',
])
def test_main_text_95_ci_does_not_match_non_ci_or_appendix(text):
    assert not sc.has_main_text_95_ci(text)


@pytest.mark.parametrize('text, markers', [
    ('We evaluated the best checkpoint at epoch 40.', []),
    ('Standard peer review and external reviewer feedback.', []),
    ('% checkpoint chronology, SHA-256 and internal review', []),
    ('检查点的时间线、内部评审意见、SHA‑256', ['checkpoint chronology', 'internal review', 'SHA-256']),
    (r'\texttt{SHA256}', ['SHA-256']),
    (r'\begin{verbatim}% ' + ('a1' * 32) + r'\end{verbatim}', ['SHA-256']),
    (r'\appendix Notes from internal-paper-reviewers.', ['internal review']),
    ('Model artifact: ' + ('1234' * 8), []),
])
def test_manuscript_internal_markers(text, markers):
    assert sc.manuscript_internal_markers(text) == markers


@pytest.mark.parametrize('text, markers', [
    ('The llama.cpp revision is 2d8a32502909ca065c41c4cf5f2fb1c427c047fc.', ['revision or hash']),
    ('Git revision: d208665ab1cd.', ['revision or hash']),
    ('Their prefixes are d208665ab1cd and d53ac2b7e086.', ['revision or hash']),
    ('The sampler uses hash ranks of VE020-layout-v1.', ['revision or hash', 'internal label']),
    ('The parent FINAL archive has a replay binding.', ['internal label']),
    ('Run label: pass-final; executed at 15:03:04 UTC.', ['internal label', 'precise execution timestamp']),
    ('Executed 2026-11-27T07:02:10.124Z.', ['precise execution timestamp']),
    ('Gemma BF16, microbatch 512, image-token limit 512, checkpoint epoch 40.', []),
    ('We preserve class labels under data stratification.', []),
    (r'\label{run-00001} See Figure~\ref{run-00001}.', []),
    ('The public dataset was released on 2026-11-27.', []),
])
def test_manuscript_provenance_follows_supplement_example(text, markers):
    assert sc.manuscript_internal_markers(text) == markers
