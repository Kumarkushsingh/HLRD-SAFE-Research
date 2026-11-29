"""Read saved M2 formulation, human-review and code stages without executing them."""
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from hlrd_safe.evidence import catalog, digest
from hlrd_safe.replay import primal_check
from m1_history import formulation_counts, code_counts, require


def stable(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def gate_counts(report):
    reports = report.get('subreports') or {}
    layers = [('static', report.get('static') or reports.get('executable_code_validation')),
              ('fidelity', report.get('fidelity') or reports.get('formulation_fidelity')),
              ('semantic_ir', report.get('semantic_ir') or reports.get('semantic_ir_validation'))]
    failures = []
    for prefix, layer in layers:
        require(isinstance(layer, dict), 'Code validation layer unavailable')
        counted = code_counts(layer)
        failures.extend(prefix + ':' + key for key in counted['failed_check_ids'])
    require(set(failures) == set(report['failed_checks']) and len(failures) == len(report['failed_checks']),
            'Combined code failures differ')
    require(report['status'] == ('FAIL' if failures else 'PASS'), 'Combined code status differs')
    return {'status': report['status'], 'failed_checks': len(failures), 'failed_check_ids': sorted(failures)}


def final_path_repairs(recorded_count, provenance, events):
    """Count the accepted path only when a saved corrective continuation proves it."""
    ordinal = provenance['repair_ordinal']
    require(1 <= ordinal <= recorded_count, 'Accepted repair ordinal exceeds recorded count')
    if ordinal == recorded_count:
        return ordinal
    for event in events:
        correction = event.get('details', {}).get('capacity_revalidation') or {}
        proof = correction.get('source_proof') or {}
        if (event.get('event') == 'action_completed' and
                event.get('action') == 'reconcile_pir_stage_boundary' and
                correction.get('corrective_revalidation') is True and
                correction.get('counters_reset') is False and
                correction.get('provider_calls_started') is False and
                correction.get('active_code_sha256') == provenance['generated_solver_sha256'] and
                proof.get('active_candidate_source') == provenance['candidate_source'] and
                proof.get('code_repairs_preserved') == recorded_count):
            return ordinal
    raise ValueError('Final-path selection lacks a matching corrective continuation')


def collect_history(root, records):
    root = Path(root)
    catalog_doc = catalog(root)
    require(digest(root / catalog_doc['pack']) == catalog_doc['pack_sha256'], 'Evidence archive identity changed')
    index = {r['path']: r for r in catalog_doc['groups']['M2_final']['files']}
    used, stages, runs, s8, s9, s10, reverifications = {}, [], [], [], [], [], []
    with zipfile.ZipFile(root / catalog_doc['pack']) as archive:
        def read_raw(path):
            entry = index[path]
            raw = archive.read('objects/' + entry['sha256'])
            require(len(raw) == entry['size_bytes'] and hashlib.sha256(raw).hexdigest() == entry['sha256'],
                    'Artifact identity differs: ' + path)
            used[path] = entry['sha256']
            return raw

        def read(path):
            return json.loads(read_raw(path))

        for record in records:
            rid = record['run_id']
            prefix = 'runs/' + rid + '/'
            result_path = prefix + 'run_result.json'
            result = read(result_path)
            require(used[result_path] == record['recorded_result_sha256'], 'Published result binding differs')
            for key in ('run_id', 'instance_id', 'scenario', 'status', 'validated_feasible',
                        'initial_atomic_cvr_percent', 'final_atomic_cvr_percent', 'formulation_repairs',
                        'human_guided_formulation_repairs', 'code_repairs', 'accepted_codegen_source',
                        'generated_solver_sha256', 'container_result_sha256', 'objective_value',
                        'reference_objective', 'runtime_seconds', 'total_tokens'):
                require(result.get(key) == record.get(key), 'Published field differs: ' + key)
            state_path = prefix + 'state/' + rid + '.json'
            state = read(state_path)
            require(state['run_id'] == rid, 'State identity differs')
            repairs = state['repair_attempts']
            human = sum(bool(r.get('human_feedback')) for r in repairs)
            auto = len(repairs) - human
            require(len(repairs) == record['formulation_repairs'] and human == record['human_guided_formulation_repairs'] and
                    0 <= auto <= 2 and 0 <= human <= 1, 'Formulation repair counts differ')
            snapshots = sorted(p for p in index if p.startswith(prefix + 'artifacts/stage_snapshots/') and p.endswith('_verify_structure.json'))
            by_ordinal = {}
            for path in snapshots:
                snapshot = read(path)
                ordinal = len(snapshot['repair_attempts'])
                counts = formulation_counts(snapshot['verification_metrics'], record['scenario'])
                form_hash = snapshot['active_formulation_sha256']
                info = {'system': 'M2', 'case_id': record['case_id'], 'run_id': rid, 'kind': 'formulation',
                        'ordinal': ordinal, 'artifact': path, 'sha256': used[path],
                        'formulation_sha256': form_hash, **counts}
                previous = by_ordinal.get(ordinal)
                if previous is not None:
                    require(previous['formulation_sha256'] == form_hash, 'Unrecorded formulation change during re-verification')
                    reverifications.append({'run_id': rid, 'ordinal': ordinal, 'formulation_sha256': form_hash,
                                            'before_fcvr_percent': previous['fcvr_percent'], 'after_fcvr_percent': counts['fcvr_percent'],
                                            'before_artifact': previous['artifact'], 'after_artifact': path})
                by_ordinal[ordinal] = info
                stages.append(info)
            require(set(by_ordinal) == set(range(len(repairs) + 1)), 'Missing formulation verification stage')
            final = formulation_counts(state['verification_metrics'], record['scenario'])
            approved_path = prefix + 'artifacts/approved_formulation/' + rid + '_verification_metrics.json'
            require(formulation_counts(read(approved_path), record['scenario']) == final, 'Approved verification differs')
            require(round(by_ordinal[0]['fcvr_percent'], 2) == record['initial_atomic_cvr_percent'] and
                    round(final['fcvr_percent'], 2) == record['final_atomic_cvr_percent'], 'Canonical FCVR differs')
            approval = state['hitl_decision']
            require(approval['expert_decision'] == 'APPROVED' and approval['approved_for_codegen'] is True and
                    approval['formulation_id'] == rid and record['hitl_decision'] == 'APPROVED', 'Human approval differs')
            decisions = [p for p in index if p.startswith(prefix + 'artifacts/') and
                         re.fullmatch(r'hitl_decision_\d+\.json', p.rsplit('/', 1)[-1])]
            require(any(read(path) == approval for path in decisions), 'Saved approval record unavailable')
            if human:
                feedback = next(r['human_feedback'] for r in repairs if r.get('human_feedback'))
                require(feedback['required_revisions'] and feedback['metadata']['source'] == 'genuine_human_review',
                        'Human repair guidance unavailable')
            base = {'Case': record['instance_id'], 'Scenario': record['scenario_label']}
            s8.append({**base, 'Initial FCVR (%)': by_ordinal[0]['fcvr_percent'],
                       'After automatic repair 1 (%)': by_ordinal[1]['fcvr_percent'] if auto >= 1 else None,
                       'After automatic repair 2 (%)': by_ordinal[2]['fcvr_percent'] if auto >= 2 else None,
                       'HITL decision': 'Repair requested' if human else 'Approval',
                       'After HITL repair (%)': by_ordinal[len(repairs)]['fcvr_percent'] if human else None,
                       'Automatic repairs used': auto, 'HITL repairs used': human,
                       'Final FCVR (%)': final['fcvr_percent'], 'Run ID': rid})
            initial_paths = [p for p in index if p.startswith(prefix + 'artifacts/stage_snapshots/') and p.endswith('_validate_code.json')]
            initial_reports = [(path, read(path)['code_validation_report']) for path in sorted(initial_paths)]
            initial_reports = [(path, report) for path, report in initial_reports
                               if report['candidate_identity']['candidate_source'] == 'llm_initial']
            require(len(initial_reports) == 1, 'Initial code candidate not unique')
            initial_path, first = initial_reports[0]
            code = {0: gate_counts(first)}
            stages.append({'system': 'M2', 'case_id': record['case_id'], 'run_id': rid, 'kind': 'code', 'ordinal': 0,
                           'artifact': initial_path, 'sha256': used[initial_path], **code[0]})
            attempts = state['code_repair_attempts']
            require([a['attempt_number'] for a in attempts] == list(range(1, len(attempts) + 1)) and
                    record['code_repairs'] <= len(attempts) <= 3, 'Code repair sequence differs')
            for attempt in attempts:
                ordinal = attempt['attempt_number']
                require(attempt['candidate_source'] == f'llm_repair_{ordinal}', 'Repair candidate ordinal differs')
                if attempt.get('post_validation_path'):
                    path = prefix + 'artifacts/' + attempt['post_validation_path'].split('/artifacts/', 1)[1]
                    counts = gate_counts(read(path))
                    code[ordinal] = counts
                    stages.append({'system': 'M2', 'case_id': record['case_id'], 'run_id': rid, 'kind': 'code', 'ordinal': ordinal,
                                   'artifact': path, 'sha256': used[path], **counts})
                else:
                    error = attempt.get('error', '')
                    require(attempt['status'] == 'REJECTED', 'Unavailable validation report')
                    label = 'Invalid JSON' if 'invalid JSON' in error else 'Hash mismatch' if 'frozen formulation hash' in error else None
                    require(label is not None, 'Unclassified pre-validation rejection')
                    code[ordinal] = {'status': label, 'failed_checks': None}
                    stages.append({'system': 'M2', 'case_id': record['case_id'], 'run_id': rid, 'kind': 'code', 'ordinal': ordinal,
                                   'artifact': state_path, 'sha256': used[state_path], 'status': label, 'error': error})
            last = record['code_repairs']
            provenance = state['accepted_candidate_provenance']
            accepted_source = re.fullmatch(r'llm_repair_(\d+)', record['accepted_codegen_source'])
            require(accepted_source is not None, 'Accepted repair ordinal unavailable')
            accepted_ordinal = int(accepted_source[1])
            require(1 <= accepted_ordinal <= last, 'Accepted repair ordinal exceeds repairs used')
            accepted_report = state['code_validation_report']
            require(accepted_report['candidate_identity'] == provenance and
                    provenance == result['accepted_candidate_provenance'] and
                    provenance['candidate_source'] == record['accepted_codegen_source'],
                    'Accepted candidate differs')
            final_counts = gate_counts(accepted_report)
            require(final_counts['status'] == 'PASS', 'Final accepted validation is not PASS')
            if code[accepted_ordinal] != final_counts:
                old_report_path = prefix + 'artifacts/' + attempts[accepted_ordinal - 1]['post_validation_path'].split('/artifacts/', 1)[1]
                old_identity = read(old_report_path)['candidate_identity']
                require(old_identity['candidate_file_sha256'] == provenance['candidate_file_sha256'],
                        'Re-verified candidate bytes differ')
                reverifications.append({'run_id': rid, 'kind': 'code', 'ordinal': accepted_ordinal,
                                        'candidate_file_sha256': provenance['candidate_file_sha256'],
                                        'before': code[accepted_ordinal], 'after': final_counts})
            code[accepted_ordinal] = final_counts
            artifact = state['generated_solver_path']
            code_path = prefix + 'artifacts/' + artifact.split('/artifacts/', 1)[1]
            raw = archive.read('objects/' + index[code_path]['sha256'])
            code_hash = hashlib.sha256(raw).hexdigest()
            require(code_hash == index[code_path]['sha256'] == provenance['generated_solver_sha256'] == record['generated_solver_sha256'],
                    'Accepted code binding differs')
            used[code_path] = code_hash
            binding = result['terminal_stage_evidence']['solver_execution']['container_result_binding']
            container_path = prefix + 'artifacts/' + binding['path'].split('/artifacts/', 1)[1]
            require(index[container_path]['sha256'] == binding['sha256'] == record['container_result_sha256'] and
                    binding['generated_solver_sha256'] == code_hash, 'Executed candidate differs')
            container = read(container_path)
            execution = container_path.rsplit('/', 2)[0]
            model = read(execution + '/validated_model.json')
            native = read(execution + '/native_result.json')
            require(stable(model) == binding['model_sha256'] == container['model_sha256'] == native['model_sha256'],
                    'Native model binding differs')
            replay = primal_check(model, native)
            require(math_close(native['attributes']['ObjVal'], record['objective_value']), 'Native objective differs')
            events = []
            if accepted_ordinal != last:
                events = [json.loads(line) for line in read_raw(prefix + 'artifacts/event_log.jsonl').splitlines() if line.strip()]
            reported_repairs = final_path_repairs(last, provenance, events)
            row = dict(base)
            for ordinal, label in enumerate(('Initial', 'Repair 1', 'Repair 2', 'Repair 3')):
                item = code.get(ordinal) if ordinal <= reported_repairs else None
                row[label] = (f"{item['status']} ({item['failed_checks']})" if item['failed_checks'] is not None else item['status']) if item else None
            row.update({'Code repairs (final path)': reported_repairs, 'Accepted candidate': record['accepted_codegen_source'], 'Run ID': rid})
            s9.append(row)
            require(record['validated_feasible'] and record['solution_validation_status'] == 'PASS', 'M2 final solution not validated')
            deviation = 100 * abs(record['objective_value'] - record['reference_objective']) / abs(record['reference_objective'])
            require(abs(deviation - abs(record['objective_gap_percent'])) <= 1e-6, 'Reference deviation differs')
            s10.append({**base, 'Solver status': record['solver_status'], 'Solution validation': record['solution_validation_status'],
                        'Validated feasible': 'Yes', 'Objective value': record['objective_value'],
                        'Reference objective': record['reference_objective'], 'Deviation (%)': deviation,
                        'Runtime (s)': record['runtime_seconds'], 'Total tokens': record['total_tokens'], 'Run ID': rid})
            runs.append({'run_id': rid, 'recorded_result_sha256': record['recorded_result_sha256'],
                         'formulation_verifications': len([x for x in stages if x['run_id'] == rid and x['kind'] == 'formulation']),
                         'automatic_repairs': auto, 'human_repairs': human, 'code_repairs': last,
                         'reported_final_path_code_repairs': reported_repairs,
                         'code_reporting_scope': 'final accepted corrective path' if reported_repairs != last else 'recorded path',
                         'container_result_sha256': binding['sha256'], 'accepted_code_sha256': code_hash,
                         'recorded_objective_gap_percent': record['objective_gap_percent'],
                         'absolute_reference_deviation_percent': deviation, 'saved_primal_validation': replay})
    return {'tableS8': s8, 'tableS9': s9, 'tableS10': s10}, {
        'status': 'PASS', 'evidence_archive_sha256': catalog_doc['pack_sha256'],
        'canonical_m2_sha256': digest(root / 'results/published/M2/M2.jsonl'),
        'artifacts_verified': len(used), 'artifact_bindings': used, 'stages': stages,
        'runs': runs, 'reverifications': reverifications, 'provider_calls': 0, 'solver_runs': 0,
        'generated_code_executed': False,
        'scope': 'Saved check-count reconstruction, candidate/approval bindings and native-primal replay; no fresh optimization or mathematical-validity adjudication.'}


def math_close(a, b):
    return abs(a - b) <= 1e-5
