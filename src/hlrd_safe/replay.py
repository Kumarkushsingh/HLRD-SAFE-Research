"""Data-only published replay. Never imports or executes generated programs."""
import hashlib
import json
import math
import zipfile
from .evidence import catalog,safe_relative,verify_evidence
from .registry import load_results

def primal_check(model,native,tolerance=1e-5):
    values=native['values'];variables=model['variables']
    if len(values)!=len(variables) or not all(math.isfinite(v) for v in values):
        raise ValueError('NATIVE_VALUES_INVALID')
    for i,v in enumerate(variables):
        if v['type'] not in ('C','I','B'):raise ValueError('UNKNOWN_VARIABLE_TYPE')
        if values[i]<v['lb']-tolerance or values[i]>v['ub']+tolerance:raise ValueError('NATIVE_BOUND_VIOLATION')
        if v['type'] in ('I','B') and abs(values[i]-round(values[i]))>tolerance:raise ValueError('NATIVE_INTEGRALITY_VIOLATION')
    maximum=0.0
    for row in model['rows']:
        if row['sense'] not in ('=','<','>'):raise ValueError('UNKNOWN_ROW_SENSE')
        lhs=math.fsum(values[i]*a for i,a in row['terms']);rhs=row['rhs']
        if not math.isfinite(lhs) or not math.isfinite(rhs):raise ValueError('NONFINITE_ROW')
        delta=lhs-rhs
        error=abs(delta) if row['sense']=='=' else max(0,delta) if row['sense']=='<' else max(0,-delta)
        maximum=max(maximum,error)
        if error>tolerance:raise ValueError('NATIVE_ROW_VIOLATION')
    objective=model['constant']+math.fsum(v['obj']*values[i] for i,v in enumerate(variables))
    if not math.isfinite(objective) or abs(objective-native['attributes']['ObjVal'])>tolerance:raise ValueError('NATIVE_OBJECTIVE_VIOLATION')
    return dict(variables=len(values),rows=len(model['rows']),maximum_row_violation=maximum)

def replay_published(root):
    result=verify_evidence(root)
    doc=catalog(root)
    by_original={row['original_archive_entry']:row for group in doc['groups'].values() for row in group['files'] if 'original_archive_entry' in row}
    views=[load_results('M0'),load_results('M1','original'),load_results('M1','reconciled'),load_results('M2')]
    native_checked={};count=0
    annotations={'case_id','scientific_system','reporting_view','recorded_result_sha256','recorded_result_entry','recorded_execution_release'}
    with zipfile.ZipFile(root/safe_relative(doc['pack'])) as z:
        def read(entry):return json.loads(z.read('objects/'+by_original[entry]['sha256']))
        for rows in views:
            for row in rows:
                entry=row['recorded_result_entry'];ref=by_original[entry]
                if ref['sha256']!=row['recorded_result_sha256']:raise ValueError('RESULT_ARCHIVE_BINDING_MISMATCH')
                raw=read(entry)
                if any(k not in annotations and raw.get(k)!=v for k,v in row.items()):raise ValueError('NORMALIZED_RESULT_DIFFERS_FROM_ARCHIVE')
                count+=1
                if not raw.get('validated_feasible') or row['recorded_result_sha256'] in native_checked:continue
                base=entry.rsplit('/',1)[0]
                binding=raw['terminal_stage_evidence']['solver_execution']['container_result_binding']
                container=base+'/artifacts/'+binding['path'].split('/artifacts/',1)[1]
                code=base+'/artifacts/'+binding['generated_solver_path'].split('/artifacts/',1)[1]
                if by_original[container]['sha256']!=binding['sha256'] or by_original[code]['sha256']!=binding['generated_solver_sha256']:raise ValueError('EXECUTED_ARTIFACT_BINDING_MISMATCH')
                export=container.split('/replay_out/')[0]
                model=read(export+'/validated_model.json');native=read(export+'/native_result.json')
                model_hash=hashlib.sha256(json.dumps(model,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
                if model_hash!=binding['model_sha256'] or model_hash!=native['model_sha256']:raise ValueError('NATIVE_MODEL_BINDING_MISMATCH')
                native_checked[row['recorded_result_sha256']]=dict(system=row['scientific_system'],**primal_check(model,native))
    result.update(scope='stored_byte_integrity_result_bindings_and_native_primal_replay',reporting_view_rows_checked=count,distinct_native_solutions_replayed=len(native_checked),native_replays_by_system={s:sum(r['system']==s for r in native_checked.values()) for s in ('M0','M1','M2')},qualifications='Data-only feasibility against stored models; not fresh optimization, formulation-fidelity proof, optimality proof, or rerun of historical static validators.')
    return result
