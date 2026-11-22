"""Data-only checks of the published paired-ablation assessment export."""
import csv
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path
from collections import defaultdict

from .evidence import catalog, digest, safe_relative
from .adjudication import audit_adjudications, audit_adjudication_provenance

BRANCHES = ('A0', 'A1', 'A2', 'A2plus', 'A3')


def audit_records(files):
    """Check the frozen, unadjudicated export; never infer mathematical validity."""
    def require(condition, message):
        if not condition:
            raise ValueError('ABLATION_' + message)

    def sha(value):
        return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                         ensure_ascii=False).encode()).hexdigest()

    def hex_digest(value):
        return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value)

    def count(row, field):
        value = row[field]
        require(isinstance(value, str) and value.isdigit(), 'INVALID_COUNT:' + field)
        return int(value)

    forms = {}
    templates = {}
    for path, raw in files.items():
        if not path.startswith('assessment_pack/') or not path.endswith('.json'):
            continue
        data = json.loads(raw)
        key = data['formulation_sha256']
        require(hex_digest(key), 'INVALID_FORMULATION_DIGEST')
        if path.endswith('_assessment_template.json'):
            require(path == 'assessment_pack/' + key + '_assessment_template.json', 'TEMPLATE_NAME_MISMATCH')
            require(not data.get('status') and not data.get('assessor'), 'ADJUDICATION_PRESENT_REQUIRES_REVIEW')
            templates[key] = data
        else:
            require(path == 'assessment_pack/' + key + '.json' and sha(data['formulation']) == key,
                    'FORMULATION_HASH_MISMATCH:' + path)
            forms[key] = data
    require(len(forms) == 58 and set(templates) == set(forms), 'FORMULATION_TEMPLATE_COVERAGE')
    rows = list(csv.DictReader(io.StringIO(files['exports/branches.csv'].decode('utf-8'))))
    require(len(rows) == 135, 'BRANCH_COUNT')
    pairs = defaultdict(dict)
    for row in rows:
        branch = row['branch']
        require(branch in BRANCHES, 'UNKNOWN_BRANCH')
        key = row['candidate_id']
        require(key and branch not in pairs[key], 'DUPLICATE_OR_EMPTY_PAIRED_UNIT')
        require(row['formulation_sha256'] in forms and row['source_initial_sha256'] in forms,
                'MISSING_FORMULATION_ARTIFACT')
        require(row['operational_acceptance'] in ('True', 'False') and
                row['automatic_pass'] in ('True', 'False'), 'INVALID_BOOLEAN')
        require(row['mathematical_status'] == 'NOT_ADJUDICATED', 'ADJUDICATION_STATUS_CHANGED')
        pairs[key][branch] = row
    require(len(pairs) == 27 and all(set(p) == set(BRANCHES) for p in pairs.values()), 'PAIR_COVERAGE')
    for pair in pairs.values():
        base = pair['A0']
        require(all(all(row[k] == base[k] for k in ('profile', 'scenario', 'draw', 'source_initial_sha256'))
                    for row in pair.values()), 'INITIAL_BINDING_MISMATCH')
        require(base['formulation_sha256'] == pair['A1']['formulation_sha256'] == base['source_initial_sha256'],
                'A0_A1_INITIAL_MISMATCH')
        a2, extra, human = (pair[b] for b in ('A2', 'A2plus', 'A3'))
        parent = extra['parent_A2_sha256']
        require(hex_digest(parent) and parent == human['parent_A2_sha256'], 'FORK_PARENT_MISMATCH')
        repairs = count(a2, 'automatic_repairs')
        require(repairs <= 2 and repairs <= count(extra, 'automatic_repairs') <= repairs + 1 and
                count(human, 'automatic_repairs') == repairs, 'REPAIR_BUDGET_MISMATCH')
        require(count(human, 'human_revision_requests') <= 1 and human['human_decision'] == 'APPROVED',
                'HUMAN_REVIEW_MISMATCH')
        require(all(count(pair[b], 'human_revision_requests') == 0 for b in BRANCHES if b != 'A3'),
                'HUMAN_REPAIR_OUTSIDE_A3')
        require(all(count(pair[b], 'automatic_repairs') == 0 for b in ('A0', 'A1')), 'UNGATED_REPAIR')
        if a2['automatic_pass'] == 'True':
            require(extra['formulation_sha256'] == a2['formulation_sha256'] and
                    count(extra, 'automatic_repairs') == repairs, 'UNNECESSARY_EXTRA_REPAIR')
    status = json.loads(files['exports/status.json'])
    comparison = json.loads(files['exports/paired_comparisons.json'])
    accepted = {b: sum(p[b]['operational_acceptance'] == 'True' for p in pairs.values()) for b in BRANCHES}
    require(status['initials'] == status['evaluable_initials'] == 27 and
            status['completed_branches'] == dict.fromkeys(BRANCHES, 27), 'STATUS_COVERAGE_MISMATCH')
    require(status['adjudication_pending_artifacts'] == 58 and status['mathematical_adjudications'] == 0 and
            status['code_generation_runs'] == status['solver_runs'] == 0, 'STATUS_SCOPE_MISMATCH')
    require(comparison['paired_unit'] == 'initial_candidate' and comparison['independent_branch_observations'] is False,
            'INDEPENDENCE_CLAIM_CHANGED')
    summaries = {r['branch']: r for r in comparison['branches']}
    require(len(comparison['branches']) == 5 and set(summaries) == set(BRANCHES), 'SUMMARY_BRANCH_COVERAGE')
    for b in BRANCHES:
        r = summaries[b]
        require(r['completed_n'] == r['planned_n'] == r['pending_or_unresolved'] == 27 and
                r['operationally_accepted'] == accepted[b] and
                r['mathematically_valid'] == r['mathematically_invalid'] == 0, 'SUMMARY_MISMATCH:' + b)
    usage = status['usage_ledger']
    require(usage['usage_complete'] is False and usage['total_measured_tokens'] is None, 'USAGE_SCOPE_CHANGED')
    return dict(status='PASS', scope='historical_pre_adjudication_export_integrity_and_recorded_pairing',
                paired_units=27, branch_evaluations=135, formulation_artifacts=58,
                operationally_accepted=accepted,
                historical_assessment_handoff_status='PRE_ADJUDICATION_HANDOFF_SNAPSHOT',
                parent_state_binding='RECORDED_DIGEST_AGREEMENT_ONLY_PARENT_BYTES_UNAVAILABLE',
                execution_source='NOT_PRESENT_IN_ASSESSMENT_EXPORT', usage_complete=False,
                measured_terminal_usage_lower_bound=usage['measured_terminal_usage_lower_bound'],
                total_measured_tokens=None, provider_calls=0, solver_runs=0)



def audit_assessment_summary(summary):
    """Validate the published aggregate mathematical-assessment summary."""
    expected = {
        'A0': (21, 3, 3, 27),
        'A1': (21, 3, 3, 0),
        'A2': (27, 0, 0, 24),
        'A2plus': (27, 0, 0, 25),
        'A3': (27, 0, 0, 27),
    }
    def require(condition, message):
        if not condition:
            raise ValueError('ABLATION_ASSESSMENT_SUMMARY_' + message)

    require(summary.get('assessment_status') == 'COMPLETE', 'NOT_COMPLETE')
    require(summary.get('distinct_formulation_artifacts') == 58, 'ARTIFACT_COUNT')
    require(summary.get('initial_candidates') == 27 and summary.get('branch_evaluations') == 135,
            'PAIRED_DESIGN_COUNTS')
    dispositions = summary.get('assessment_dispositions', {})
    require(dispositions == {'valid': 52, 'invalid': 3, 'representation_unresolved': 3},
            'DISPOSITION_COUNTS')
    require(sum(dispositions.values()) == 58, 'DISPOSITION_TOTAL')
    rows = {row.get('branch'): row for row in summary.get('branches', [])}
    require(set(rows) == set(expected) and len(summary.get('branches', [])) == 5,
            'BRANCH_COVERAGE')
    for branch, (valid, invalid, unresolved, accepted) in expected.items():
        row = rows[branch]
        require(row.get('evaluations') == 27 and
                row.get('mathematically_valid') == valid and
                row.get('invalid') == invalid and
                row.get('representation_unresolved') == unresolved and
                row.get('operationally_accepted') == accepted,
                'BRANCH_COUNTS:' + branch)
    assessor = summary.get('assessor', {})
    require(assessor.get('role') == 'author' and
            assessor.get('same_person_as_A3_reviewer') is True and
            assessor.get('independent_assessment') is False,
            'ASSESSOR_INDEPENDENCE')
    require(summary.get('solver_feasibility_evaluated') is False, 'SOLVER_SCOPE')
    a3 = summary.get('A3_review', {})
    require(a3.get('approval_only') == 24 and
            a3.get('representation_only_revisions') == 3 and
            a3.get('mathematical_content_changed_in_revisions') == 0 and
            a3.get('unresolved_A2plus_cases_resolved') == 2,
            'A3_REVIEW_COUNTS')
    usage = summary.get('token_usage', {})
    require(usage.get('usage_complete') is False and
            usage.get('total_measured_tokens') is None,
            'USAGE_SCOPE')
    return {
        'mathematical_adjudication': 'COMPLETE_58_AUTHOR_ASSESSMENTS',
        'assessment_summary_status': 'PASS',
        'assessment_summary_scope': 'AGGREGATE_COUNTS_ONLY',
        'distinct_formulation_artifacts_assessed': 58,
        'assessor_independent': False,
        'solver_feasibility_evaluated': False,
        'branch_mathematical_counts': {
            branch: {'valid': rows[branch]['mathematically_valid'],
                     'invalid': rows[branch]['invalid'],
                     'representation_unresolved': rows[branch]['representation_unresolved']}
            for branch in expected
        },
    }

def audit_packaged_adjudications(folder):
    """Audit completed assessments using only installed package data."""
    folder = Path(folder)
    records = [json.loads(line) for line in
               (folder / 'adjudications.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    with (folder / 'branches.csv').open(encoding='utf-8', newline='') as stream:
        original_rows = list(csv.DictReader(stream))
    with (folder / 'adjudicated_branches.csv').open(encoding='utf-8', newline='') as stream:
        completed_rows = list(csv.DictReader(stream))
    summary = json.loads((folder / 'mathematical_assessment_summary.json').read_text(encoding='utf-8'))
    hashes = {row['formulation_sha256'] for row in original_rows}
    summary_result = audit_assessment_summary(summary)
    link_result = audit_adjudications(records, original_rows, completed_rows, hashes, summary)
    provenance = json.loads((folder / 'adjudication_provenance.json').read_text(encoding='utf-8'))
    if hashlib.sha256((folder / 'adjudicated_branches.csv').read_bytes()).hexdigest() != provenance['completed_csv_sha256']:
        raise ValueError('ADJUDICATION_CSV_HASH_MISMATCH')
    raw_folder = folder / 'adjudications'
    raw_files = {path.name: path.read_bytes() for path in raw_folder.glob('*.json')}
    provenance_result = audit_adjudication_provenance(records, provenance, raw_files)
    result = {'status': 'PASS',
              'scope': 'INSTALLED_58_SEALED_ASSESSMENTS_135_HASH_BOUND_BRANCH_ROWS_AND_ARCHIVE_PROVENANCE'}
    result.update(summary_result)
    result.update(link_result)
    result.update(provenance_result)
    result['mathematical_adjudication'] = 'COMPLETE_58_AUTHOR_ASSESSMENTS'
    return result


def audit_ablation(root):
    doc = catalog(root)
    pack = root / safe_relative(doc['pack'])
    if digest(pack) != doc['pack_sha256']:
        raise ValueError('EVIDENCE_ASSET_HASH_MISMATCH')
    files = {}
    with zipfile.ZipFile(pack) as archive:
        if len(archive.namelist()) != len(set(archive.namelist())):
            raise ValueError('DUPLICATE_ASSET_ENTRIES')
        for row in doc['groups']['ablation_assessment']['files']:
            path = row['path']
            safe_relative(path)
            if path in files:
                raise ValueError('DUPLICATE_LOGICAL_PATH')
            raw = archive.read('objects/' + row['sha256'])
            if len(raw) != row['size_bytes'] or hashlib.sha256(raw).hexdigest() != row['sha256']:
                raise ValueError('OBJECT_HASH_MISMATCH')
            files[path] = raw
    result = audit_records(files)
    result['verified_assessment_files'] = len(files)
    # The archived assessment pack is the original blank-template handoff;
    # current completed author assessments are verified separately.
    historical_status = result.pop('historical_assessment_handoff_status')
    folder = root / 'results/published/ablation'
    result.update(audit_packaged_adjudications(folder))
    result['historical_assessment_handoff_status'] = historical_status
    provenance = json.loads((folder / 'adjudication_provenance.json').read_text(encoding='utf-8'))
    if digest(folder / 'adjudicated_branches.csv') != provenance['completed_csv_sha256']:
        raise ValueError('ADJUDICATION_CSV_HASH_MISMATCH')
    return result
