"""Bound guidance and conservative M2 continuation through the original engine."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import uuid
from . import launcher as l

def internal(run, value):
    p = Path(value).resolve()
    if run.resolve() not in p.parents or not p.is_file() or p.is_symlink():
        raise ValueError('Expected a retained file inside this run')
    return p

def counts(state):
    return {'formulation_repairs':len(state.get('repair_attempts') or []),
            'human_guided_repairs':sum(bool(x.get('human_feedback')) for x in state.get('repair_attempts') or []),
            'code_repairs':len(state.get('code_repair_attempts') or [])}

def preserve_attempt(run, purpose):
    """Copy before invoking the engine: old outcomes and partial evidence survive."""
    for p in run.rglob('*'):
        if p.is_symlink(): raise ValueError('Linked run evidence cannot be snapshotted')
    target = l.WORK / 'invocation_evidence' / run.name / uuid.uuid4().hex
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(run,target)
    rows=[]
    for p in sorted(run.rglob('*')):
        if p.is_file():
            rel=p.relative_to(run)
            if l.sha(p)!=l.sha(target/rel): raise ValueError('Run changed during evidence snapshot')
            rows.append({'path':rel.as_posix(),'sha256':l.sha(p)})
    l.write_new(target/'INVOCATION_SNAPSHOT.json',{'purpose':purpose,'run_id':run.name,'files':rows})
    return target

def feedback_view(a):
    run,ident=l.checked_run(a.run_dir)
    state=l.current_state(run)
    if ident['system']!='M2' or state.get('next_action')!='await_human_repair_feedback':
        raise ValueError('Run is not at the repair-guidance pause')
    result=l.read(run/'run_result.json')
    template=internal(run,(result.get('details') or {}).get('human_decision_template_path') or '')
    dossier=internal(run,result.get('hitl_dossier_path') or state.get('hitl_dossier_path') or '')
    original=l.read(template)
    if original.get('pause_type')!='human_repair_feedback' or original.get('run_id')!=run.name:
        raise ValueError('Feedback template identity differs')
    state_path=next((run/'state').glob('*.json'));state_hash=l.sha(state_path)
    target=l.WORK/'reviews'/(run.name+'_feedback_'+state_hash[:16]+'_'+uuid.uuid4().hex[:8])
    target.mkdir(parents=True)
    shutil.copyfile(template,target/'ORIGINAL_FEEDBACK_TEMPLATE.json')
    shutil.copyfile(dossier,target/'ORIGINAL_FEEDBACK_DOSSIER.md')
    l.write_new(target/'FAILING_FORMULATION.json',state.get('formulation') or {})
    l.write_new(target/'CHECKER_REPORTS.json',{'semantic':state.get('semantic_report'),'structural':state.get('structural_report'),'rendering':state.get('human_readable_render_report')})
    draft=copy.deepcopy(original)
    draft.update(expert_name='',reviewer_role='',reviewed_at='',comments='',required_revisions=[],issues=[])
    draft.pop('expert_decision',None)
    l.write_new(target/'SUBMITTED_FEEDBACK.json',draft)
    (target/'REPAIR_GUIDANCE.md').write_text(
        '# Repair guidance only — approval is unavailable\n\n'
        'Read ORIGINAL_FEEDBACK_DOSSIER.md, FAILING_FORMULATION.json and CHECKER_REPORTS.json.\n'
        'Fill SUBMITTED_FEEDBACK.json with your identity, review time and specific guidance.\n'
        'Do not add expert_decision. This feedback cannot approve a failing formulation.\n',
        encoding='utf-8')
    immutable={p.name:l.sha(p) for p in target.iterdir() if p.name!='SUBMITTED_FEEDBACK.json'}
    l.write_new(target/'FEEDBACK_MANIFEST.json',{'status':'GUIDANCE_ONLY','run_id':run.name,
        'state_sha256':state_hash,'formulation_sha256':l.stable(state.get('formulation') or {}),
        'repair_counts':counts(state),'immutable_outputs':immutable})
    if l.sha(state_path)!=state_hash: raise ValueError('Run changed while preparing guidance')
    return {'status':'GUIDANCE_ONLY','approval_permitted':False,'output_dir':str(target),
            'feedback_working_copy':str(target/'SUBMITTED_FEEDBACK.json')}

def verify_feedback_bundle(view,run,state):
    view=Path(view).resolve()
    manifest=l.read(view/'FEEDBACK_MANIFEST.json')
    state_path=next((run/'state').glob('*.json'))
    if manifest.get('status')!='GUIDANCE_ONLY' or manifest.get('run_id')!=run.name:
        raise ValueError('Wrong feedback presentation')
    if manifest.get('state_sha256')!=l.sha(state_path) or manifest.get('formulation_sha256')!=l.stable(state.get('formulation') or {}):
        raise ValueError('Feedback view is stale')
    if manifest.get('repair_counts')!=counts(state): raise ValueError('Repair history changed')
    required={'ORIGINAL_FEEDBACK_TEMPLATE.json','ORIGINAL_FEEDBACK_DOSSIER.md','FAILING_FORMULATION.json','CHECKER_REPORTS.json','REPAIR_GUIDANCE.md'}
    files=manifest.get('immutable_outputs')
    if not isinstance(files,dict) or not required.issubset(files): raise ValueError('Incomplete feedback inventory')
    for name,expected in files.items():
        if not isinstance(name,str) or '/' in name or '\\' in name or ':' in name or name in ('.','..'): raise ValueError('Unsafe feedback path')
        p=view/name
        if p.is_symlink() or not p.is_file() or l.sha(p)!=expected: raise ValueError('Feedback evidence changed')
    return manifest

def feedback(a):
    if not a.live: raise ValueError('feedback requires --live')
    run,ident=l.checked_run(a.run_dir);state=l.current_state(run)
    if ident['system']!='M2' or state.get('next_action')!='await_human_repair_feedback':
        raise ValueError('Not at the separate repair-guidance pause')
    if a.feedback_file is None:
        from .questionnaire import saved_input
        a.feedback_file=saved_input(run,'feedback')
    d=l.read(a.feedback_file);view=a.feedback_file.parent.resolve()
    manifest=verify_feedback_bundle(view,run,state)
    state_path=next((run/'state').glob('*.json'))
    if d.get('pause_type')!='human_repair_feedback' or d.get('run_id')!=run.name or 'expert_decision' in d:
        raise ValueError('Repair guidance forbids approval and requires its own run identity')
    for key in ('expert_name','reviewer_role','reviewed_at'):
        if not str(d.get(key) or '').strip(): raise ValueError('Missing feedback reviewer field: '+key)
    if not (str(d.get('comments') or '').strip() or d.get('issues') or d.get('required_revisions')):
        raise ValueError('Specific repair guidance required')
    sealed=run/('feedback_'+uuid.uuid4().hex+'.json');l.write_new(sealed,d)
    l.write_new(sealed.with_suffix('.binding.json'),{'feedback_sha256':l.sha(sealed),
        'state_sha256':l.sha(state_path),'formulation_sha256':manifest['formulation_sha256'],'repair_counts':counts(state)})
    if manifest['state_sha256']!=l.sha(state_path): raise ValueError('Run changed during feedback submission')
    return l.execute(run,ident,sealed)

def expiry_evidence(run):
    for p in sorted(run.glob('artifacts/container_execution/**/export.log'),key=lambda p:p.stat().st_mtime,reverse=True)[:1]:
        for line in p.read_text(errors='replace').splitlines():
            try:r=json.loads(line)
            except ValueError:continue
            if (r.get('version')=='hlrd_safe_worker_exception_v1' and r.get('phase')=='export'
                and r.get('origin')=='worker_or_environment' and r.get('error_type')=='GurobiError'
                and 'license expired' in str(r.get('message','')).lower()):
                return p
    return None

def recovery_classification(run,ident,state,result):
    if ident['system']!='M2': raise ValueError('Checkpoint recovery currently supports M2 only; baseline runs are not silently restarted')
    action=state.get('next_action')
    if action in (None,'failed','complete','await_hitl_review','await_human_repair_feedback','await_human_clarification'):
        raise ValueError('Terminal or human-boundary state cannot use infrastructure recovery')
    if result and result.get('status') in ('PASS','COMPLETED'): raise ValueError('Completed result cannot be retried')
    if state.get('status')=='provider_transport_retry_required':
        if result and (result.get('failure_classification')!='provider_transport_retry_required'
                       or (result.get('details') or {}).get('repair_budget_consumed') is not False):
            raise ValueError('Provider retry evidence is inconsistent')
        return 'typed_provider_transport_retry'
    if (action=='execute_code' and state.get('status')=='execute_code_error'
        and not state.get('solver_executed')
        and (state.get('code_validation_report') or {}).get('status')=='PASS' and expiry_evidence(run)):
        return 'container_export_licence_expiry'
    if result is None:
        events=run/'artifacts/event_log.jsonl'
        if not events.is_file() or not events.read_text().strip(): raise ValueError('Interrupted run has no lifecycle checkpoint evidence')
        if state.get('status') in ('failed','rejected','formulation_repair_budget_exhausted','code_repair_budget_exhausted'):
            raise ValueError('Scientific failure is not an interruption')
        if str(state.get('status','')).endswith('_error'): raise ValueError('Untyped error cannot be treated as an interruption')
        return 'interrupted_m2_invocation'
    raise ValueError('No supported infrastructure-recovery classification; retain the scientific failure')

def recover(a):
    if not a.live: raise ValueError('recover requires --live')
    _, ident = l.checked_run(a.run_dir)
    with l.bound_engine(ident):
        return _recover(a)


def _recover(a):
    if not a.live: raise ValueError('recover requires --live')
    run,ident=l.checked_run(a.run_dir)
    state=l.current_state(run);state_path=next((run/'state').glob('*.json'))
    if state.get('run_id')!=run.name: raise ValueError('Checkpoint run identity differs')
    result=l.read(run/'run_result.json') if (run/'run_result.json').exists() else None
    classification=recovery_classification(run,ident,state,result)
    if state.get('active_formulation_sha256') and state['active_formulation_sha256']!=l.stable(state.get('formulation') or {}):
        raise ValueError('Checkpoint formulation identity differs')
    if state.get('generated_solver_path'):
        solver=internal(run,state['generated_solver_path'])
        if not state.get('generated_solver_sha256') or l.sha(solver)!=state['generated_solver_sha256']:
            raise ValueError('Checkpoint generated code changed')
    # Deserialize with the preserved engine's own schema, without running generated code.
    code='from hlrd_safe.pipeline.state import HLRDSafeState; import sys; s=HLRDSafeState.load_json(sys.argv[1]); assert s.run_id==sys.argv[2]'
    l.call([l.python_path(),'-c',code,state_path,run.name],cwd=l.engine(ident['system']),env=l.child_env(ident['system']))
    before=l.sha(state_path);snapshot=preserve_attempt(run,'recover:'+classification)
    from .qualification_binding import promote, effective_identity
    promotion=None
    if a.use_current_qualification:
        q=Path(l.read(l.WORK/('settings_'+ident['system']+'.json'))['qualification'])
        promotion=promote(run,ident,q,reason='explicit recovery requalification: '+classification)
    invocation=effective_identity(run,ident)
    receipt=run/('recovery_'+uuid.uuid4().hex+'.json')
    l.write_new(receipt,{'classification':classification,'snapshot':str(snapshot),'state_sha256':before,
        'repair_counts_before':counts(state),'original_qualification_sha256':ident['qualification_sha256'],
        'invocation_qualification_sha256':invocation['qualification_sha256'],
        'active_qualification_binding_sha256':invocation.get('active_qualification_binding_sha256'),
        'qualification_promotion':promotion,'state_edited':False})
    if l.sha(state_path)!=before: raise ValueError('Checkpoint changed while preparing recovery')
    output=l.execute(run,ident)
    after=counts(l.current_state(run))
    if any(after[k]<counts(state)[k] for k in after): raise ValueError('Engine repair history regressed; preserve evidence and inspect')
    output.update(recovery_classification=classification,preserved_attempt=str(snapshot))
    return output
