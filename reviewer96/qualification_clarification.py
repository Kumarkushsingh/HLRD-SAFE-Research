"""Read-only export of clarification transitions and final-report artifacts."""
import json
from pathlib import Path
from . import launcher as l
from .clarification import IMMUTABLE


def path_has_link(path):
    # macOS /var -> /private/var is an OS alias above the workspace, not an
    # evidence link. Reject links at/below WORK in either lexical spelling.
    roots={l.WORK.absolute(),l.WORK.resolve()}
    path=Path(path).absolute()
    return any(p.is_symlink() for p in (path,*path.parents)
               if any(p==root or root in p.parents for root in roots))


def child(folder, name):
    if (not isinstance(name, str) or not name or name in ('.', '..')
            or any(c in name for c in '/\\:')):
        raise ValueError('Unsafe clarification/report inventory path')
    path=folder/name
    if path_has_link(path):
        raise ValueError('Linked clarification/report evidence')
    return path


def collect_clarification(run, add):
    inventory={'bundles':0,'sealed_responses':0,'saved_receipts':0,'checkpoints':0,
               'missing_referenced_files':[], 'checkpoint_scope':'state, run specification and pause result; not a full invocation archive'}
    missing=inventory['missing_referenced_files']; manifests={}
    for path in sorted((l.WORK/'reviews').rglob('CLARIFICATION_MANIFEST.json')):
        m=l.read(path)
        if m.get('run_id')!=run.name:continue
        if m.get('status')!='CLARIFICATION_ONLY' or not IMMUTABLE.issubset(m.get('immutable_outputs') or {}):
            raise ValueError('Incomplete clarification manifest')
        prefix='reviews/'+path.parent.relative_to(l.WORK/'reviews').as_posix()+'/'
        add(path,prefix+path.name)
        for name,digest in m['immutable_outputs'].items():
            evidence=child(path.parent,name)
            if not evidence.is_file() or l.sha(evidence)!=digest:raise ValueError('Clarification evidence changed: '+name)
            add(evidence,prefix+name)
        original=l.read(path.parent/'CURRENT_PIR.json')
        template=l.read(path.parent/'ORIGINAL_CLARIFICATION_TEMPLATE.json')
        if (l.stable(original)!=m.get('pir_sha256') or template.get('run_id')!=run.name
                or template.get('pause_type')!='human_clarification' or template.get('clarified_pir')!=original
                or m.get('spec_sha256')!=l.sha(run/'run_spec.json')):
            raise ValueError('Clarification original PIR or run binding differs')
        manifests[m['state_sha256']]=m
        for response in sorted(path.parent.glob('SAVED_CLARIFICATION_*.json')):
            if response.name.endswith('.receipt.json'):continue
            child(path.parent,response.name);data=l.read(response)
            if data.get('run_id')!=run.name or data.get('pause_type')!='human_clarification':
                raise ValueError('Clarification saved response identity differs')
            add(response,prefix+response.name)
            receipt=response.with_suffix('.receipt.json')
            if not receipt.is_file():missing.append(prefix+receipt.name);continue
            child(path.parent,receipt.name);r=l.read(receipt)
            if (r.get('run_id')!=run.name or r.get('response_sha256')!=l.sha(response)
                    or r.get('manifest_sha256')!=l.sha(path) or r.get('approval_recorded') is not False):
                raise ValueError('Clarification receipt differs')
            add(receipt,prefix+receipt.name);inventory['saved_receipts']+=1
        inventory['bundles']+=1
    for response in sorted(run.glob('clarification_*.json')):
        if response.name.endswith('.binding.json'):continue
        child(run,response.name);data=l.read(response)
        if data.get('run_id')!=run.name or data.get('pause_type')!='human_clarification':
            raise ValueError('Clarification sealed response identity differs')
        prefix='runs/'+run.name+'/'
        add(response,prefix+response.name);binding=response.with_suffix('.binding.json')
        if not binding.is_file():missing.append(prefix+binding.name);continue
        child(run,binding.name);b=l.read(binding)
        if (b.get('run_id')!=run.name or b.get('clarification_sha256')!=l.sha(response)
                or b.get('spec_sha256')!=l.sha(run/'run_spec.json') or b.get('approval_recorded') is not False):
            raise ValueError('Clarification sealed binding differs')
        if b.get('state_sha256') not in manifests:
            missing.append('clarification_manifest_for_state:'+str(b.get('state_sha256')))
        add(binding,prefix+binding.name);inventory['sealed_responses']+=1
    # The original pause checkpoint lives in the pre-invocation snapshot, not
    # the completed state. Preserve it byte-for-byte, without resetting a run.
    for state_hash,m in manifests.items():
        found=False
        for snapshot in sorted((l.WORK/'invocation_evidence'/run.name).glob('*')):
            for state in sorted((snapshot/'state').glob('*.json')):
                if state.is_symlink():raise ValueError('Linked clarification checkpoint')
                if l.sha(state)!=state_hash:continue
                spec=snapshot/'run_spec.json';result=snapshot/'run_result.json'
                if not spec.is_file() or not result.is_file():continue
                if l.sha(spec)!=m['spec_sha256'] or l.sha(result)!=m['result_sha256']:continue
                saved=l.read(state);pause=l.read(result)
                if (saved.get('run_id')!=run.name or saved.get('next_action')!='await_human_clarification'
                        or pause.get('run_id')!=run.name or pause.get('next_action')!='await_human_clarification'
                        or l.stable(saved.get('pir') or {})!=m['pir_sha256']):
                    raise ValueError('Clarification checkpoint is not its recorded pause')
                prefix='clarification_checkpoints/'+run.name+'/'+state_hash+'/'
                for p,name in [(state,'state.json'),(spec,'run_spec.json'),(result,'run_result.json')]:add(p,prefix+name)
                found=True;break
            if found:break
        if found:inventory['checkpoints']+=1
        else:missing.append('clarification_checkpoint_for_state:'+state_hash)
    inventory['missing_referenced_files']=sorted(set(missing))
    return inventory


def collect_reports(run, add):
    inventory={'bundles':0,'exported_outputs':0,'reports':[]}
    for path in sorted((l.WORK/'reports').glob('*/REPORT_MANIFEST.json')):
        m=l.read(path)
        if m.get('run_id')!=run.name:continue
        if m.get('status')!='FINAL_REPORT_CREATED':raise ValueError('Unexpected final report manifest')
        # An earlier report may describe a preserved failed/recovered attempt.
        # Keep its original bytes and hashes; do not relabel it as the current result.
        input_matches={}
        inputs=m.get('input_files') or {}
        for name,expected in inputs.items():
            rel=Path(name)
            if rel.is_absolute() or '..' in rel.parts or any(c in name for c in '\\:'):
                raise ValueError('Unsafe final report input binding')
            evidence=run/rel
            input_matches[name]=(evidence.is_file() and not evidence.is_symlink()
                and run.resolve() in evidence.resolve().parents and l.sha(evidence)==expected)
        for name in ('reviewer96_run.json','run_spec.json','run_result.json'):
            input_matches.setdefault(name,False)
        prefix='reports/'+path.parent.relative_to(l.WORK/'reports').as_posix()+'/'
        add(path,prefix+path.name)
        outputs=m.get('outputs')
        if not isinstance(outputs,dict) or not outputs:raise ValueError('Final report output inventory is missing')
        for name,digest in outputs.items():
            evidence=child(path.parent,name)
            if not evidence.is_file() or l.sha(evidence)!=digest:raise ValueError('Final report output changed: '+name)
            if evidence.suffix.lower() in ('.json','.csv','.pdf','.tex'):
                add(evidence,prefix+name);inventory['exported_outputs']+=1
        compilation=m.get('compilation') or {}
        if compilation.get('status')=='COMPILED':
            pdf=child(path.parent,'FINAL_RUN_REPORT.pdf')
            if outputs.get(pdf.name)!=compilation.get('pdf_sha256') or not pdf.read_bytes().startswith(b'%PDF-'):
                raise ValueError('Final report PDF identity differs')
        inventory['bundles']+=1
        inventory['reports'].append({'path':prefix+'REPORT_MANIFEST.json',
            'recorded_run_status':m.get('run_status'), 'input_matches_current_run':input_matches,
            'input_binding_status':'MATCHES_CURRENT_RUN' if all(input_matches.values()) else 'HISTORICAL_OR_UNAVAILABLE'})
    return inventory
