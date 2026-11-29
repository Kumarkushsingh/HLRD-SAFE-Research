"""Read hash-bound historical checks; never import archived scientific code."""
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from hlrd_safe.evidence import catalog, digest

PROFILES = {'standard': ('normal_standard', 60), 'hub_failure': ('hub_failure', 62),
            'route_blockage': ('route_blockage', 61)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def formulation_counts(report, scenario):
    fixed = report['fixed_profile_metrics']
    profile, denominator = PROFILES[scenario]
    checks = fixed['checks']
    require(fixed['verification_profile_id'] == profile and
            fixed['denominator'] == fixed['verification_profile_denominator'] == denominator,
            'Frozen check profile differs')
    require(len(checks) == len({c['check_id'] for c in checks}) == denominator,
            'Required check coverage differs')
    require(all(c.get('mandatory') is True and c['status'] in
                ('PASS', 'FAIL', 'NOT_EVALUABLE', 'UNEVALUABLE') for c in checks),
            'Required check status or policy differs')
    require(fixed['mandatory_unevaluable_policy'] == 'count_as_failure', 'Unevaluable policy differs')
    failed = sum(c['status'] == 'FAIL' for c in checks)
    unavailable = sum(c['status'] in ('NOT_EVALUABLE', 'UNEVALUABLE') for c in checks)
    count = failed + unavailable
    rate = 100 * count / denominator
    require(count == fixed['failed_count'] and round(rate, 4) == fixed['cvr_percent'],
            'Atomic counts disagree with recorded FCVR')
    require(fixed['status'] == ('FAIL' if count else 'PASS'), 'Formulation status differs')
    return {'profile': profile, 'required_checks': denominator, 'failed_checks': failed,
            'non_evaluable_checks': unavailable, 'fcvr_percent': rate,
            'registry_sha256': fixed['metric_registry_sha256']}


def code_counts(report):
    failures = report['failed_checks']
    require(len(failures) == len(set(failures)), 'Duplicate failed code check')
    require(set(failures) == {k for k, v in report['checks'].items() if v['status'] == 'FAIL'},
            'Code check counts disagree')
    require(report['status'] == ('FAIL' if failures else 'PASS'), 'Code status differs')
    return {'status': report['status'], 'failed_checks': len(failures), 'failed_check_ids': failures}


def collect_history(root, systems):
    root = Path(root)
    document = catalog(root)
    archive_path = root / document['pack']
    require(digest(archive_path) == document['pack_sha256'], 'Evidence archive identity changed')
    # Original archive entries distinguish the corrective runs from earlier attempts.
    index = {}
    for group, data in document['groups'].items():
        if group not in ('M0_campaign', 'M1_original_first', 'M1_original_continuation', 'M1_S4_corrective'):
            continue
        for entry in data['files']:
            original = entry['original_archive_entry']
            require(original not in index, 'Ambiguous original artifact path')
            index[original] = entry
    used, stages, runs, s5, s6 = {}, [], [], [], []
    annotations = {'case_id', 'scientific_system', 'reporting_view', 'recorded_result_sha256',
                   'recorded_result_entry', 'recorded_execution_release'}
    with zipfile.ZipFile(archive_path) as archive:
        def read(original):
            entry = index[original]
            raw = archive.read('objects/' + entry['sha256'])
            require(len(raw) == entry['size_bytes'] and hashlib.sha256(raw).hexdigest() == entry['sha256'],
                    'Artifact identity changed: ' + original)
            used[original] = entry['sha256']
            return json.loads(raw)

        for system, records in systems.items():
            for record in records:
                original = record['recorded_result_entry']
                result = read(original)
                require(used[original] == record['recorded_result_sha256'], 'Published result binding differs')
                require(all(result.get(k) == v for k, v in record.items() if k not in annotations),
                        'Published fields differ from recorded result')
                prefix = original.rsplit('/', 1)[0] + '/artifacts/'
                direct = {p[len(prefix):]: p for p in index if p.startswith(prefix) and '/' not in p[len(prefix):]}
                require('07_initial_verification_metrics.json' in direct, 'Initial checks unavailable')
                repairs = record['formulation_repairs']
                require(0 <= repairs <= 2, 'Formulation repair budget differs')
                repair_files = {}
                for name, path in direct.items():
                    match = re.fullmatch(r'\d+_metrics_after_repair_(\d+)\.json', name)
                    if match:
                        ordinal = int(match[1])
                        require(ordinal not in repair_files, 'Duplicate formulation stage')
                        repair_files[ordinal] = path
                require(set(repair_files) == set(range(1, repairs + 1)), 'Formulation stage unavailable or unexpected')
                form = []
                for ordinal, path in [(0, direct['07_initial_verification_metrics.json']), *sorted(repair_files.items())]:
                    counts = formulation_counts(read(path), record['scenario'])
                    form.append(counts)
                    stages.append({'system': system, 'case_id': record['case_id'], 'run_id': record['run_id'],
                                   'kind': 'formulation', 'ordinal': ordinal, 'artifact': path,
                                   'sha256': used[path], **counts})
                require(round(form[0]['fcvr_percent'], 2) == record['initial_atomic_cvr_percent'] and
                        round(form[-1]['fcvr_percent'], 2) == record['final_atomic_cvr_percent'],
                        'Canonical FCVR differs from stage counts')
                if '12_final_verification_metrics.json' in direct:
                    final = formulation_counts(read(direct['12_final_verification_metrics.json']), record['scenario'])
                    require(final == form[-1], 'Final check report differs from final attempted stage')
                run = {'system': system, 'case_id': record['case_id'], 'run_id': record['run_id'],
                       'recorded_result_sha256': record['recorded_result_sha256'],
                       'formulation_stages_verified': len(form), 'code_stages_verified': 0}
                if system == 'M0':
                    require(repairs == record['code_repairs'] == 0, 'Unexpected M0 repair')
                    runs.append(run)
                    continue
                s5.append({'Case': record['instance_id'], 'Scenario': record['scenario_label'],
                           'Initial FCVR (%)': form[0]['fcvr_percent'],
                           'After repair 1 (%)': form[1]['fcvr_percent'] if repairs >= 1 else None,
                           'After repair 2 (%)': form[2]['fcvr_percent'] if repairs >= 2 else None,
                           'Formulation repairs used': repairs, 'Final FCVR (%)': form[-1]['fcvr_percent'],
                           'Run ID': record['run_id']})
                code_files = {}
                for name, path in direct.items():
                    match = re.fullmatch(r'\d+_code_validation_(initial|repair_(\d+))\.json', name)
                    if match:
                        ordinal = int(match[2]) if match[2] else 0
                        require(ordinal not in code_files, 'Duplicate code stage')
                        code_files[ordinal] = path
                code_repairs = record['code_repairs']
                reached = record['code_validation_status'] != 'NOT_RUN'
                expected = set(range(code_repairs + 1)) if reached else set()
                require(0 <= code_repairs <= 3 and set(code_files) == expected, 'Code stage unavailable or unexpected')
                code = {}
                for ordinal, path in sorted(code_files.items()):
                    counts = code_counts(read(path))
                    code[ordinal] = counts
                    stages.append({'system': system, 'case_id': record['case_id'], 'run_id': record['run_id'],
                                   'kind': 'code', 'ordinal': ordinal, 'artifact': path, 'sha256': used[path], **counts})
                accepted = result.get('accepted_codegen_source')
                if reached:
                    provenance = result['accepted_candidate_provenance']
                    require(record['code_validation_status'] == code[code_repairs]['status'] == 'PASS' and
                            accepted == provenance['candidate_source'] == ('initial' if code_repairs == 0 else f'llm_repair_{code_repairs}'),
                            'Accepted candidate differs')
                    stage_path = code_files[code_repairs]
                    validation_report = read(stage_path)
                    require(validation_report.pop('candidate_identity') == provenance, 'Accepted report identity differs')
                    # Historical report_payload_sha256 excludes the attached identity
                    # to avoid hashing its own validation_report_sha256 field.
                    report_hash = hashlib.sha256(json.dumps(validation_report, sort_keys=True,
                                                separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
                    require(report_hash == provenance['validation_report_sha256'], 'Accepted validation-report binding differs')
                    candidate_dir = 'initial' if code_repairs == 0 else f'repair_{code_repairs}'
                    candidate = prefix + 'codegen/' + candidate_dir + '/generated_solver.py'
                    candidate_entry = index[candidate]
                    raw = archive.read('objects/' + candidate_entry['sha256'])
                    require(hashlib.sha256(raw).hexdigest() == candidate_entry['sha256'] and len(raw) == candidate_entry['size_bytes'],
                            'Accepted code identity changed')
                    used[candidate] = candidate_entry['sha256']
                    binding = result['terminal_stage_evidence']['solver_execution']['container_result_binding']
                    require(candidate_entry['sha256'] == provenance['candidate_file_sha256'] ==
                            provenance['generated_solver_sha256'] == record['generated_solver_sha256'] ==
                            binding['generated_solver_sha256'], 'Accepted/executed code binding differs')
                else:
                    require(code_repairs == 0 and accepted is None, 'Unreached code stage differs')
                row = {'Case': record['instance_id'], 'Scenario': record['scenario_label']}
                for ordinal, label in enumerate(('Initial', 'Repair 1', 'Repair 2', 'Repair 3')):
                    value = code.get(ordinal)
                    row[label] = f"{value['status']} ({value['failed_checks']})" if value else None
                row.update({'Code repairs used': code_repairs, 'Accepted candidate': accepted, 'Run ID': record['run_id']})
                s6.append(row)
                run['code_stages_verified'] = len(code)
                runs.append(run)
    audit = {'status': 'PASS', 'evidence_archive_sha256': document['pack_sha256'],
             'canonical_sha256': {system: digest(root / f'results/published/{system}/{system}.jsonl') for system in systems},
             'artifacts_verified': len(used), 'artifact_bindings': used, 'runs': runs, 'stages': stages,
             'provider_calls': 0, 'solver_runs': 0, 'generated_code_executed': False,
             'scope': 'Saved atomic/count arithmetic, result identities and accepted-code bindings. '
                      'No fresh semantic/code checker execution, native-primal replay or mathematical-validity adjudication.'}
    return s5, s6, audit
