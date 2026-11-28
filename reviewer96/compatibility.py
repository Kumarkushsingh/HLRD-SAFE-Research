"""Offline comparison of one changed gate on all retained accepted programs."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
from . import launcher as l
from .engine_overlay import apply


def summarize(rows):
    groups = {}
    for system in ('M1', 'M2'):
        selected = [r for r in rows if r['system'] == system]
        counts = {'cases': len(selected), 'both_pass': 0, 'newly_recognized': 0,
                  'baseline_disagreement': 0, 'regressions': 0, 'errors': 0}
        for row in selected:
            pair = row.get('baseline_status'), row.get('corrected_status')
            label = {('PASS', 'PASS'): 'both_pass', ('FAIL', 'PASS'): 'newly_recognized',
                     ('FAIL', 'FAIL'): 'baseline_disagreement', ('PASS', 'FAIL'): 'regressions'}.get(pair, 'errors')
            counts[label] += 1
        groups[system] = counts
    return groups


WORKER = '''import json,sys
from hlrd_safe.coding.codegen_validator import check_scenario_grounding_overrides
out=[]
for row in json.load(sys.stdin):
    try:
        r=check_scenario_grounding_overrides(row['code'])
        out.append({'run_id':row['run_id'],'status':r['status'],
                    'validator_version':r.get('validator_version'),'violations':r.get('violations',[])})
    except Exception as e:
        out.append({'run_id':row['run_id'],'status':'ERROR','error':type(e).__name__+': '+str(e)})
print(json.dumps(out))
'''


def replay(output):
    from hlrd_safe.evidence import catalog, safe_relative
    root = l.ROOT
    pack, _ = l.asset()
    cat = catalog(root)
    items = []
    references = {}
    for group, entry in cat['groups'].items():
        for row in entry['files']:
            references.setdefault(row['sha256'], []).append((group, row))
    with zipfile.ZipFile(pack) as archive:
        for name, system in [('M1_reconciled', 'M1'), ('M2', 'M2')]:
            data = root / 'src/hlrd_safe/_data/results' / (name + '.jsonl')
            for line in data.read_text().splitlines():
                record = json.loads(line)
                if not record.get('validated_feasible'):
                    continue
                digest = record.get('generated_solver_sha256')
                candidates = references.get(digest, [])
                if not any(r['path'].endswith('generated_solver.py') for _, r in candidates):
                    raise ValueError('Accepted program is not bound to retained source: ' + record['run_id'])
                raw = archive.read('objects/' + digest)
                if hashlib.sha256(raw).hexdigest() != digest:
                    raise ValueError('Accepted code hash mismatch')
                result_groups = {g for g, _ in references.get(record['recorded_result_sha256'], [])}
                baseline = ('M1_S4_source' if 'M1_S4_corrective' in result_groups else 'M1_original_source') if system == 'M1' else 'M2_source'
                items.append({'system': system, 'run_id': record['run_id'], 'sha256': digest,
                              'baseline_source_group': baseline, 'code': raw.decode()})
        if len({r['run_id'] for r in items}) != len(items):
            raise ValueError('Duplicate accepted run identity')
        rows = []
        python = l.python_path() if l.python_path().is_file() else Path(sys.executable)
        with tempfile.TemporaryDirectory(prefix='hlrd-compatibility-') as temp:
            for group in sorted({r['baseline_source_group'] for r in items}):
                selected = [r for r in items if r['baseline_source_group'] == group]
                engine = Path(temp) / group
                for entry in cat['groups'][group]['files']:
                    if not entry['path'].startswith('src/') or not entry['path'].endswith('.py'):
                        continue
                    raw = archive.read('objects/' + entry['sha256'])
                    if hashlib.sha256(raw).hexdigest() != entry['sha256']:
                        raise ValueError('Retained source hash mismatch')
                    path = engine / safe_relative(entry['path'])
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(raw)
                env = {k: v for k, v in os.environ.items() if k in
                       ('PATH', 'SystemRoot', 'WINDIR', 'TEMP', 'TMP', 'LANG', 'LC_ALL', 'SSL_CERT_FILE')}
                env.update(PYTHONPATH=str(engine / 'src'), PYTHONDONTWRITEBYTECODE='1')

                def check():
                    process = subprocess.run([str(python), '-c', WORKER], input=json.dumps(selected),
                                             env=env, capture_output=True, text=True, timeout=600)
                    if process.returncode:
                        raise ValueError('Checker replay import/execution failed: ' + process.stderr[-3000:])
                    return {r['run_id']: r for r in json.loads(process.stdout)}

                before_digest = l.sha(engine / 'src/hlrd_safe/coding/codegen_validator.py')
                before = check()
                # This record reproduces the frozen grounding-gate comparison.
                # Later rendering-only overlays belong to prospective M2 setup,
                # and must not change the historical source-identity inventory.
                overlays, _ = apply(engine, selected[0]['system'], include_arc_scope_alias=False)
                after = check()
                for item in selected:
                    old, new = before[item['run_id']], after[item['run_id']]
                    rows.append({k: v for k, v in item.items() if k != 'code'} | {
                        'baseline_checker_sha256': before_digest,
                        'corrected_checker_sha256': l.sha(engine / 'src/hlrd_safe/coding/codegen_validator.py'),
                        'baseline_status': old['status'], 'corrected_status': new['status'],
                        'baseline_report': old, 'corrected_report': new,
                        'overlay_hashes': [{'path': r['path'], 'sha256': r['working_sha256']} for r in overlays]})
    rows.sort(key=lambda r: (r['system'], r['run_id']))
    summary = summarize(rows)
    report = {'scope': 'scenario_grounding_override_check only; no generated code execution or solver replay',
              'baseline': 'bundled pre-r5 engines; not necessarily each original execution-time checker',
              'status': 'PASS' if all(not s['regressions'] and not s['errors'] for s in summary.values()) else 'FAIL',
              'all_retained_candidates_pass_corrected_gate': all(r['corrected_status'] == 'PASS' for r in rows),
              'summary': summary, 'records': rows, 'provider_calls': 0, 'solver_runs': 0,
              'historical_results_modified': False}
    l.write_new(output, report)
    return report
