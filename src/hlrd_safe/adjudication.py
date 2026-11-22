"""Verify sealed author assessments and their original archive provenance."""
import hashlib
import json
from collections import Counter

CHECKLIST = {'objective', 'domains', 'hub_count', 'assignment', 'access_incidence',
             'origin_balance', 'destination_balance', 'hub_pair_allocation',
             'route_activation', 'arc_capacity', 'scenario'}
VERDICTS = {'VALID', 'INVALID', 'REPRESENTATION_UNRESOLVED'}


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def audit_adjudications(records, original_rows, completed_rows, formulation_hashes, summary):
    def require(ok, reason):
        if not ok:
            raise ValueError('ADJUDICATION_' + reason)

    verdicts = {}
    for item in records:
        require(set(item) == {'payload', 'sha256'}, 'INVALID_ENVELOPE')
        p = item['payload']
        require(canonical_hash(p) == item['sha256'], 'SEAL_MISMATCH')
        key = p['formulation_sha256']
        require(key not in verdicts and key in formulation_hashes, 'DUPLICATE_OR_UNKNOWN_FORMULATION')
        require(p['status'] in VERDICTS, 'INCOMPLETE_OR_UNKNOWN_VERDICT')
        require(p['independent_of_A3_reviewer'] is False, 'INDEPENDENCE_DISCLOSURE')
        require(isinstance(p['assessor'], str) and p['assessor'].strip() and
                isinstance(p['rationale'], str) and p['rationale'].strip(), 'MISSING_ASSESSMENT_TEXT')
        require(set(p['checklist']) == CHECKLIST and all(isinstance(v, str) and v.strip()
                for v in p['checklist'].values()), 'INCOMPLETE_CHECKLIST')
        verdicts[key] = p
    require(len(verdicts) == 58 and set(verdicts) == set(formulation_hashes), 'FORMULATION_COVERAGE')
    require(len({p['assessor'] for p in verdicts.values()}) == 1, 'ASSESSOR_IDENTITY_CHANGED')
    dispositions = Counter(p['status'] for p in verdicts.values())
    require(dict(dispositions) == {'VALID': 52, 'INVALID': 3, 'REPRESENTATION_UNRESOLVED': 3}, 'DISPOSITION_COUNTS')
    old = {(r['candidate_id'], r['branch']): r for r in original_rows}
    new = {(r['candidate_id'], r['branch']): r for r in completed_rows}
    require(len(old) == len(original_rows) == len(new) == len(completed_rows) == 135 and set(old) == set(new),
            'BRANCH_COVERAGE')
    for key, row in new.items():
        require(set(row) == set(old[key]) and all(row[k] == old[key][k] for k in row if k != 'mathematical_status'),
                'HISTORICAL_OPERATIONAL_FIELDS_CHANGED')
        require(row['mathematical_status'] == verdicts[row['formulation_sha256']]['status'], 'ROW_VERDICT_MISMATCH')
    require(summary['assessment_dispositions'] == {'valid': dispositions['VALID'], 'invalid': dispositions['INVALID'],
            'representation_unresolved': dispositions['REPRESENTATION_UNRESOLVED']}, 'SUMMARY_DISPOSITIONS')
    for aggregate in summary['branches']:
        rows = [r for r in completed_rows if r['branch'] == aggregate['branch']]
        counts = Counter(r['mathematical_status'] for r in rows)
        require(len(rows) == 27 and counts['VALID'] == aggregate['mathematically_valid'] and
                counts['INVALID'] == aggregate['invalid'] and
                counts['REPRESENTATION_UNRESOLVED'] == aggregate['representation_unresolved'] and
                sum(r['operational_acceptance'] == 'True' for r in rows) == aggregate['operationally_accepted'],
                'SUMMARY_BRANCH_MISMATCH')
    return dict(assessment_summary_scope='PER_ARTIFACT_SEALED_VERDICTS_AND_135_HASH_BOUND_BRANCH_ROWS',
                per_artifact_verdicts_verified=58, completed_branch_rows_verified=135,
                completed_representation_unresolved_verdicts=3, assessor_independent=False,
                assessment_record_scope='recorded_author_assessments_not_independent_reassessment',
                solver_feasibility_evaluated=False)


def audit_adjudication_provenance(records, provenance, raw_files):
    """Bind packaged raw JSON records to recorded ZIP metadata and sealed payloads."""
    def require(ok, reason):
        if not ok:
            raise ValueError('ADJUDICATION_PROVENANCE_' + reason)

    require(provenance.get('source_archive') == 'HLRD-SAFE-paired-ablation(1).zip', 'SOURCE_ARCHIVE')
    source_digest = provenance.get('source_archive_sha256', '')
    require(isinstance(source_digest, str) and len(source_digest) == 64 and
            all(c in '0123456789abcdef' for c in source_digest), 'SOURCE_ARCHIVE_DIGEST')
    require(isinstance(provenance.get('source_archive_size_bytes'), int) and
            provenance['source_archive_size_bytes'] > 0 and provenance.get('source_archive_crc') == 'PASS',
            'SOURCE_ARCHIVE_INTEGRITY')
    require(provenance.get('assessment_role') == 'author_and_A3_reviewer' and
            provenance.get('independent_assessment') is False and
            provenance.get('solver_feasibility_evaluated') is False, 'ASSESSMENT_SCOPE')
    by_hash = {item['payload']['formulation_sha256']: item for item in records}
    rows = provenance.get('records', [])
    require(len(rows) == 58 and len(by_hash) == 58, 'RECORD_COUNT')
    expected_names = {key + '.json' for key in by_hash}
    require(set(raw_files) == expected_names, 'RAW_FILE_COVERAGE')
    seen = set()
    for row in rows:
        path = row.get('path', '')
        name = path.rsplit('/', 1)[-1]
        key = name.removesuffix('.json')
        require(path == 'results/published/ablation/adjudications/' + key + '.json' and
                name.endswith('.json') and key in by_hash and key not in seen, 'PATH_OR_IDENTITY')
        require(row.get('archive_entry', '').endswith('study/adjudications/' + name), 'ARCHIVE_MEMBER')
        raw = raw_files[name]
        require(hashlib.sha256(raw).hexdigest() == row.get('sha256'), 'RAW_FILE_HASH:' + name)
        item = json.loads(raw.decode('utf-8'))
        require(item == by_hash[key], 'RAW_FILE_CONTENT:' + name)
        require(item.get('sha256') == row.get('sealed_payload_sha256'), 'SEALED_PAYLOAD_HASH:' + name)
        seen.add(key)
    require(seen == set(by_hash), 'FORMULATION_COVERAGE')
    return dict(original_assessment_archive=provenance['source_archive'],
                original_assessment_archive_sha256_recorded=source_digest,
                original_assessment_archive_crc_recorded='PASS',
                original_assessment_archive_bytes_rechecked=False,
                raw_assessment_records_verified=58)
