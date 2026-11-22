"""Read-only provenance checks for the recovered historical ablation archives."""
import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path
from .ablation import audit_records
from .evidence import safe_relative


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def read_zip(path, prefix=''):
    result = {}
    with zipfile.ZipFile(path) as archive:
        for item in archive.infolist():
            if item.is_dir() or item.filename.startswith('__MACOSX/'):
                continue
            if prefix and not item.filename.startswith(prefix):
                raise ValueError('ARCHIVE_PREFIX_MISMATCH:' + item.filename)
            name = item.filename[len(prefix):]
            safe_relative(name)
            if name in result:
                raise ValueError('DUPLICATE_ARCHIVE_PATH')
            if (item.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError('ARCHIVE_SYMLINK')
            result[name] = archive.read(item)
    return result


def audit_study(files):
    def require(ok, message):
        if not ok:
            raise ValueError('ABLATION_SOURCE_' + message)

    sealed = {}
    for name, raw in files.items():
        if name.startswith('study/') and name.endswith('.json'):
            item = json.loads(raw)
            if isinstance(item, dict) and set(item) == {'payload', 'sha256'}:
                require(canonical_hash(item['payload']) == item['sha256'], 'SEALED_HASH_MISMATCH:' + name)
                sealed[name] = item['payload']
    manifest = sealed['study/manifest.json']
    require(manifest['design'] == json.loads(files['design.json']), 'DESIGN_BINDING_MISMATCH')
    require(manifest['codegen_enabled'] is False and manifest['solver_enabled'] is False, 'STUDY_SCOPE_CHANGED')
    for name, expected in manifest['launcher_source'].items():
        require(hashlib.sha256(files[name]).hexdigest() == expected, 'LAUNCHER_HASH_MISMATCH:' + name)
    q = json.loads(files['qualification.json'])
    require(q['engine_source'] == manifest['engine_source'] and q['launcher_source'] == manifest['launcher_source'],
            'QUALIFICATION_MANIFEST_MISMATCH')
    audit_records({n[len('study/'):]: b for n, b in files.items()
                   if n.startswith(('study/assessment_pack/', 'study/exports/'))})
    rows = list(csv.DictReader(io.StringIO(files['study/exports/branches.csv'].decode())))
    row_map = {(r['candidate_id'], r['branch']): r for r in rows}
    approvals = revisions = 0
    for candidate in manifest['design']['core_27_candidates']:
        cid = candidate['candidate_id']
        base = 'study/candidates/' + cid + '/'
        context = sealed['study/contexts/' + candidate['profile'] + '_' + candidate['scenario'] + '.json']
        initial = sealed[base + 'initial.json']
        branches = {b: sealed[base + 'branches/' + b + '.json'] for b in ('A0', 'A1', 'A2', 'A2plus', 'A3')}
        a2hash = canonical_hash(branches['A2'])
        for branch, ep in branches.items():
            require(ep['candidate_id'] == cid and ep['branch'] == branch, 'ENDPOINT_ID_MISMATCH')
            require(ep['context_sha256'] == canonical_hash(context) and
                    ep['source_initial_sha256'] == canonical_hash(initial['formulation']) and
                    ep['formulation_sha256'] == canonical_hash(ep['state']['formulation']), 'ENDPOINT_BINDING_MISMATCH')
            row = row_map[(cid, branch)]
            require(row['formulation_sha256'] == ep['formulation_sha256'] and
                    row['operational_acceptance'] == str(ep['operational_acceptance']) and
                    row['automatic_pass'] == str(ep['automatic_pass']), 'EXPORT_ENDPOINT_MISMATCH')
            if branch in ('A2plus', 'A3'):
                require(ep['parent_A2_sha256'] == a2hash == row['parent_A2_sha256'], 'PARENT_STATE_MISMATCH')
        require(branches['A0']['state'] == branches['A1']['state'] == initial, 'INITIAL_STATE_MISMATCH')
        initial_decision = sealed[base + 'review/initial_decision.json']
        phases = ('initial', 'final') if initial_decision['decision'] == 'NEEDS_REVISION' else ('initial',)
        for phase in phases:
            binding = sealed[base + 'review/' + phase + '_binding.json']
            decision = sealed[base + 'review/' + phase + '_decision.json']
            for key in ('candidate_id', 'phase', 'formulation_sha256', 'A2_history_sha256', 'reviewed_state_sha256'):
                require(decision[key] == binding[key], 'REVIEW_BINDING_MISMATCH:' + key)
            require(binding['candidate_id'] == cid and binding['phase'] == phase and
                    binding['A2_history_sha256'] == a2hash and
                    binding['reviewed_state_sha256'] == canonical_hash(binding['state']) and
                    binding['formulation_sha256'] == canonical_hash(binding['state']['formulation']) and
                    binding['grounding'] == context, 'REVIEW_STATE_MISMATCH')
            require(all(str(decision[k]).strip() for k in ('reviewer_name', 'reviewer_role', 'attestation')), 'MISSING_REVIEWER_RECORD')
            if decision['decision'] == 'APPROVED':
                require(binding['automatic_pass'] is True and binding['state'] == branches['A3']['state'], 'APPROVED_STATE_MISMATCH')
            if phase == 'initial':
                require(binding['state'] == branches['A2']['state'], 'REVIEW_NOT_OF_A2')
        if len(phases) == 2:
            revisions += 1
            require(initial_decision['intervention_type'] == 'representation_only_revision', 'REVISION_TYPE_CHANGED')
            final = sealed[base + 'review/final_decision.json']
            require(branches['A3']['human_decision'] == dict(final, initial_revision_request=initial_decision), 'FINAL_DECISION_MISMATCH')
            require(branches['A3']['state'] == sealed[base + 'operations/human_1/result.json'], 'HUMAN_REPAIR_RESULT_MISMATCH')
        else:
            approvals += 1
            require(initial_decision['decision'] == 'APPROVED' and
                    branches['A3']['human_decision'] == initial_decision and
                    branches['A3']['state'] == branches['A2']['state'], 'APPROVAL_ENDPOINT_MISMATCH')
        require(branches['A3']['human_decision']['decision'] == 'APPROVED', 'FINAL_APPROVAL_MISSING')
    return dict(status='PASS', sealed_records_verified=len(sealed), branch_endpoints_verified=len(rows),
                fork_parent_states_rederived=54, recorded_approval_only_cases=approvals,
                recorded_representation_revision_cases=revisions, launcher_source_files_verified=len(manifest['launcher_source']),
                mathematical_adjudication='PENDING_58_ARTIFACTS', scope='stored_bytes_and_recorded_bindings_not_human_authorship_authentication',
                provider_calls=0, solver_runs=0)


def _require(condition, message):
    if not condition:
        raise ValueError('ABLATION_SOURCE_' + message)


def _sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def _load_sharded_inventory(root, manifest_relative):
    root = Path(root)
    manifest_path = root / safe_relative(manifest_relative)
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    rows = []
    for shard in manifest['shards']:
        shard_path = root / safe_relative(shard['path'])
        raw = shard_path.read_bytes()
        _require(hashlib.sha256(raw).hexdigest() == shard['sha256'],
                 'INVENTORY_SHARD_HASH_MISMATCH:' + shard['path'])
        entries = json.loads(raw)['files']
        _require(len(entries) == shard['files'],
                 'INVENTORY_SHARD_COUNT_MISMATCH:' + shard['path'])
        rows.extend(entries)
    _require(len(rows) == manifest['file_count'], 'INVENTORY_TOTAL_COUNT_MISMATCH:' + manifest_relative)
    names = [row['path'] for row in rows]
    _require(len(names) == len(set(names)), 'DUPLICATE_INVENTORY_PATH:' + manifest_relative)
    return rows


def verify_file_inventory(files, rows, label):
    expected = {}
    for row in rows:
        name = row['path']
        safe_relative(name)
        _require(name not in expected, 'DUPLICATE_INVENTORY_PATH:' + label)
        expected[name] = row
    actual = set(files)
    wanted = set(expected)
    _require(actual == wanted,
             label + '_FILE_SET_MISMATCH:missing=' + repr(sorted(wanted - actual)[:10]) +
             ':extra=' + repr(sorted(actual - wanted)[:10]))
    for name, row in expected.items():
        raw = files[name]
        _require(len(raw) == row['size_bytes'], label + '_SIZE_MISMATCH:' + name)
        _require(hashlib.sha256(raw).hexdigest() == row['sha256'],
                 label + '_HASH_MISMATCH:' + name)
    return len(expected)


def _archive_file_entry_count(path):
    with zipfile.ZipFile(path) as archive:
        return sum(1 for item in archive.infolist() if not item.is_dir())


def _verify_archive_metadata(path, recovery_report):
    path = Path(path)
    matches = [row for row in recovery_report['archives'] if row['filename'] == path.name]
    _require(len(matches) == 1, 'ARCHIVE_NOT_IN_RECOVERY_REPORT:' + path.name)
    expected = matches[0]
    _require(path.stat().st_size == expected['size_bytes'], 'ARCHIVE_SIZE_MISMATCH:' + path.name)
    _require(_sha256_file(path) == expected['sha256'], 'ARCHIVE_SHA256_MISMATCH:' + path.name)
    return expected


def audit_archives(launcher_archive, engine_archive, repository):
    root = Path(repository).resolve(strict=True)
    recovery_report = json.loads(
        (root / 'evidence/ablation_recovery/report.json').read_text(encoding='utf-8')
    )
    launcher_meta = _verify_archive_metadata(launcher_archive, recovery_report)
    engine_meta = _verify_archive_metadata(engine_archive, recovery_report)

    files = read_zip(launcher_archive, 'HLRD-SAFE-paired-ablation/')
    engine = read_zip(engine_archive)
    launcher_entry_count = _archive_file_entry_count(launcher_archive)
    engine_entry_count = _archive_file_entry_count(engine_archive)
    _require(launcher_entry_count == launcher_meta['file_count'], 'LAUNCHER_ARCHIVE_FILE_COUNT_MISMATCH')
    _require(engine_entry_count == engine_meta['file_count'], 'ENGINE_ARCHIVE_FILE_COUNT_MISMATCH')

    study_files = {name[len('study/'):]: raw for name, raw in files.items()
                   if name.startswith('study/')}
    study_rows = _load_sharded_inventory(root, 'evidence/ablation_recovery/study_inventory.json')
    engine_rows = _load_sharded_inventory(root, 'evidence/ablation_recovery/engine_export_inventory.json')
    study_count = verify_file_inventory(study_files, study_rows, 'STUDY')
    engine_count = verify_file_inventory(engine, engine_rows, 'ENGINE')

    report = audit_study(files)
    _require(report['sealed_records_verified'] == recovery_report['sealed_records_verified'] == 535,
             'SEALED_RECORD_COUNT_MISMATCH')
    _require(report['branch_endpoints_verified'] == recovery_report['branch_endpoints_verified'] == 135,
             'BRANCH_ENDPOINT_COUNT_MISMATCH')
    _require(report['fork_parent_states_rederived'] == recovery_report['fork_parent_states_rederived'] == 54,
             'FORK_PARENT_COUNT_MISMATCH')
    _require(report['recorded_approval_only_cases'] == recovery_report['recorded_approval_only_cases'] == 24,
             'APPROVAL_CASE_COUNT_MISMATCH')
    _require(report['recorded_representation_revision_cases'] ==
             recovery_report['recorded_representation_revision_cases'] == 3,
             'REPRESENTATION_REVISION_COUNT_MISMATCH')

    qualification = json.loads(files['qualification.json'])
    locally_enrolled = qualification['source_inventory_check']['locally_enrolled_export_omissions']
    expected_engine_source = json.loads(files['expected_engine_source.json'])
    qualified_engine_source = qualification['engine_source']
    expected_from_qualification = {name: digest for name, digest in qualified_engine_source.items()
                                   if name not in locally_enrolled}
    _require(expected_engine_source == expected_from_qualification,
             'ENGINE_SOURCE_QUALIFICATION_BINDING_MISMATCH')
    for name, expected_hash in expected_engine_source.items():
        _require(name in engine, 'ENGINE_SOURCE_FILE_MISSING:' + name)
        _require(hashlib.sha256(engine[name]).hexdigest() == expected_hash,
                 'ENGINE_SOURCE_HASH_MISMATCH:' + name)

    report['launcher_archive_sha256'] = launcher_meta['sha256']
    report['engine_archive_sha256'] = engine_meta['sha256']
    report['launcher_archive_file_entries'] = launcher_entry_count
    report['launcher_non_macos_payload_files'] = len(files)
    report['launcher_macos_metadata_entries'] = launcher_entry_count - len(files)
    report['engine_archive_file_entries'] = engine_entry_count
    report['study_inventory_files_verified'] = study_count
    report['engine_inventory_files_verified'] = engine_count
    report['engine_export_files'] = len(engine)
    report['exported_frozen_engine_files_verified'] = len(expected_engine_source)
    report['locally_enrolled_files_missing_from_engine_zip'] = sorted(locally_enrolled)
    report['archive_and_full_file_inventories'] = 'PASS'
    return report
