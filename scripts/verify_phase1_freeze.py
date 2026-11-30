"""Validate the approved Phase 1 freeze; never tag, publish or merge."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath


def relative(root, name):
    p = PurePosixPath(name)
    if not name or p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name:
        raise ValueError('UNSAFE_FREEZE_PATH')
    result = root.joinpath(*p.parts)
    if any(root.joinpath(*p.parts[:i]).is_symlink() for i in range(1, len(p.parts)+1)):
        raise ValueError('SYMLINK_FREEZE_PATH')
    return result


def git_text_attributes(root, paths):
    # Git -text evidence must never be normalized. Outside a Git checkout,
    # retain strict byte checking because no checkout attributes are available.
    try:
        p = subprocess.run(['git', '-C', str(root), 'check-attr', '-z', '--stdin', 'text'],
                           input=b''.join(x.encode('utf-8') + b'\0' for x in paths),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    except OSError:
        return {}
    if p.returncode:
        return {}
    values = p.stdout.split(b'\0')
    return {values[i].decode('utf-8'): values[i+2].decode('utf-8')
            for i in range(0, len(values)-2, 3)}


def source_matches(raw, row):
    blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return len(raw) == row['size_bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256'] and blob == row['git_blob_sha']


def verify_source(raw, row, text_attribute=None):
    if source_matches(raw, row):
        return False
    if text_attribute in ('set', 'auto', 'unspecified') and b'\0' not in raw:
        canonical = raw.replace(b'\r\n', b'\n')
        if canonical != raw and source_matches(canonical, row):
            return True
    raise ValueError('FREEZE_SOURCE_BYTES_CHANGED:' + row['path'])


def apply_author_metadata(rows, updates, decisions):
    expected = {r['path']: r for r in rows}
    seen = set()
    approval = next((d.get('software_licence_decision', {}) for d in decisions
                     if d['id'] == 'licence_and_rights'), {})
    reporting = next((d.get('primary_m1_reporting_decision', {}) for d in decisions if d['id'] == 'final_freeze'), {})
    citation = next((d for d in decisions if d['id'] == 'citation'), {})
    redaction = next((d.get('adjudication_redaction_decision', {}) for d in decisions
                      if d['id'] == 'final_freeze'), {})
    redaction_key = '0abd9e3e541361b586179a8fc338b669e04429ea0cc2c96b2d04fab815843165'
    redaction_paths = {'docs/ABLATION_AUDIT.md'}
    for directory in ('results/published/ablation', 'src/hlrd_safe/_data/ablation'):
        redaction_paths.update({f'{directory}/adjudications/{redaction_key}.json',
                                f'{directory}/adjudications.jsonl',
                                f'{directory}/adjudication_provenance.json'})
    report_paths = {'README.md', 'src/hlrd_safe/reproduction.py', 'tests/test_scientific_package.py', 'docs/REPRODUCIBILITY.md', 'results/published/README.md'}
    for update in updates:
        path = update['path']
        reason = update['reason']
        allowed = {'LICENSE', 'pyproject.toml'} if reason == 'AUTHOR_APPROVED_SOFTWARE_LICENCE' else report_paths if reason == 'AUTHOR_APPROVED_PRIMARY_M1_REPORTING' else {'CITATION.cff'} if reason == 'AUTHOR_APPROVED_SOFTWARE_AUTHORSHIP' else set()
        if reason == 'AUTHOR_APPROVED_ADJUDICATION_REDACTION':
            if redaction.get('status') != 'APPROVED' or redaction.get('formulation_sha256') != redaction_key:
                raise ValueError('ADJUDICATION_REDACTION_APPROVAL_MISSING')
            allowed = redaction_paths
        if path not in allowed or path in seen or path not in expected:
            raise ValueError('UNAUTHORIZED_BASELINE_UPDATE')
        if reason == 'AUTHOR_APPROVED_SOFTWARE_LICENCE' and (approval.get('status') != 'APPROVED' or approval.get('licence') != 'MIT' or not approval.get('rights_holder')):
            raise ValueError('SOFTWARE_LICENCE_APPROVAL_MISSING')
        if reason == 'AUTHOR_APPROVED_PRIMARY_M1_REPORTING' and (reporting.get('status') != 'APPROVED' or reporting.get('system') != 'M1' or reporting.get('view') != 'reconciled' or reporting.get('validated_feasible') != 51):
            raise ValueError('PRIMARY_M1_REPORTING_APPROVAL_MISSING')
        if reason == 'AUTHOR_APPROVED_SOFTWARE_AUTHORSHIP' and (
            citation.get('status') not in {'AUTHOR_LISTS_APPROVED_METADATA_PENDING', 'APPROVED'}
            or citation.get('approved_value', {}).get('paper_authors_in_order') != ['Kumar Kush Singh', 'Rony Mitra']
            or citation.get('approved_value', {}).get('software_authors_in_order') != ['Kumar Kush Singh']
        ):
            raise ValueError('SOFTWARE_AUTHORSHIP_APPROVAL_MISSING')
        if update['baseline_sha256'] != expected[path]['sha256'] or update['replacement']['path'] != path:
            raise ValueError('BASELINE_UPDATE_BINDING_MISMATCH')
        expected[path] = update['replacement']
        seen.add(path)
    return [expected[r['path']] for r in rows]


def apply_documentation_revisions(rows, revisions):
    """Apply allowlisted, hash-linked reader documentation revisions."""
    expected = {r['path']: r for r in rows}
    for revision in revisions:
        path = revision['path']
        if (path not in {'README.md', 'docs/PHASE_1_STATUS.md',
                         'docs/QUALIFICATIONS.md', 'docs/SUBMISSION_FREEZE_READINESS.md',
                         'docs/SYSTEMS_AND_PROVENANCE.md', 'docs/ARCHITECTURE.md',
                         'docs/PUBLICATION_STATUS.md', 'docs/REPRODUCIBILITY.md',
                         'docs/phase-0-audit-qualifications.md', 'docs/CASE_EXPORT.md',
                         'configs/protocols/published/README.md',
                         'results/published/README.md', 'reproducibility/README.md'} or path not in expected
                or revision.get('reason') != 'REVIEWER_ENTRY_POINTS_AND_QUALIFICATION_SCOPE'):
            raise ValueError('UNAUTHORIZED_DOCUMENTATION_REVISION')
        if (not re.fullmatch('[0-9a-f]{40}', revision.get('changed_in_commit', ''))
                or not revision.get('authorization_basis')):
            raise ValueError('DOCUMENTATION_REVISION_PROVENANCE_MISSING')
        if revision.get('previous') != expected[path]:
            raise ValueError('DOCUMENTATION_REVISION_BINDING_MISMATCH')
        replacement = revision['replacement']
        if (replacement.get('path') != path
                or not isinstance(replacement.get('size_bytes'), int)
                or replacement['size_bytes'] < 0
                or not re.fullmatch('[0-9a-f]{64}', replacement.get('sha256', ''))
                or not re.fullmatch('[0-9a-f]{40}', replacement.get('git_blob_sha', ''))):
            raise ValueError('INVALID_DOCUMENTATION_REVISION_IDENTITY')
        expected[path] = replacement
    return [expected[r['path']] for r in rows]


def apply_maintenance_metadata(rows, revisions, candidate):
    """Bind version-only release metadata without rewriting the original approval."""
    if not revisions:
        return rows
    if (candidate.get('preparation_authorized') is not True
            or candidate.get('status') != 'PREPARED'
            or not re.fullmatch(r'\d+\.\d+\.\d+', candidate.get('version', ''))
            or candidate.get('tag') != 'v' + candidate['version']):
        raise ValueError('MAINTENANCE_PREPARATION_NOT_AUTHORIZED')
    expected = {r['path']: r for r in rows}
    for revision in revisions:
        path = revision['path']
        if (path not in {'CITATION.cff', 'pyproject.toml'} or path not in expected
                or revision.get('reason') != 'AUTHOR_REQUESTED_MAINTENANCE_METADATA'
                or revision.get('version') != candidate['version']
                or not revision.get('authorization_basis')
                or not re.fullmatch('[0-9a-f]{40}', revision.get('changed_in_commit', ''))):
            raise ValueError('UNAUTHORIZED_MAINTENANCE_METADATA')
        if revision.get('previous') != expected[path]:
            raise ValueError('MAINTENANCE_METADATA_BINDING_MISMATCH')
        replacement = revision['replacement']
        if (replacement.get('path') != path or not isinstance(replacement.get('size_bytes'), int)
                or replacement['size_bytes'] < 0
                or not re.fullmatch('[0-9a-f]{64}', replacement.get('sha256', ''))
                or not re.fullmatch('[0-9a-f]{40}', replacement.get('git_blob_sha', ''))):
            raise ValueError('INVALID_MAINTENANCE_METADATA_IDENTITY')
        expected[path] = replacement
    return [expected[r['path']] for r in rows]


def apply_source_relocations(rows, relocations):
    """Relocate explicitly authorized M1 exports without changing their bytes."""
    expected = {r['path']: r for r in rows}
    allowed = {
        'results/published/M1/M1_original.jsonl': 'historical/M1/M1_original.jsonl',
        'results/published/M1/M1_reconciled.jsonl': 'results/published/M1/M1.jsonl',
        'docs/phase0/campaign_reconciliation/M1_original_54_results.csv':
            'historical/M1/campaign_reconciliation/M1_original_54_results.csv',
        'docs/phase0/campaign_reconciliation/M1_reconciled_54_results.csv':
            'docs/phase0/campaign_reconciliation/M1.csv',
    }
    seen = set()
    for move in relocations:
        source, destination = move['from'], move['to']
        if (source in seen or source not in expected
                or allowed.get(source) != destination
                or destination in expected
                or move.get('reason') != 'AUTHOR_REQUESTED_SINGLE_PRIMARY_M1_FILE'
                or not move.get('authorization_basis')):
            raise ValueError('UNAUTHORIZED_SOURCE_RELOCATION')
        if move.get('source_identity') != expected[source]:
            raise ValueError('SOURCE_RELOCATION_BINDING_MISMATCH')
        expected[source] = dict(expected[source], path=destination)
        seen.add(source)
    return [expected[r['path']] for r in rows]


def verify_final_target(root, manifest):
    if manifest['final_target_commit'] != 'refs/tags/' + manifest['final_tag']:
        raise ValueError('FINAL_TARGET_REFERENCE_MISMATCH')
    try:
        target = subprocess.run(['git', '-C', str(root), 'rev-parse', '--verify',
            manifest['final_target_commit'] + '^{commit}'], check=True,
            capture_output=True, text=True).stdout.strip()
        head = subprocess.run(['git', '-C', str(root), 'rev-parse', 'HEAD'],
            check=True, capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError('FINAL_TAG_NOT_AVAILABLE') from exc
    if target != head:
        raise ValueError('FINAL_TAG_DOES_NOT_MATCH_CHECKOUT')
    return target


def verify(root, require_final=False):
    root = Path(root).resolve()
    m = json.loads((root/'release/phase1-freeze/manifest.json').read_text())
    raw = relative(root, m['source_inventory_file']).read_bytes()
    if hashlib.sha256(raw).hexdigest() != m['source_inventory_sha256']:
        raise ValueError('FREEZE_INVENTORY_HASH_MISMATCH')
    inventory = json.loads(raw)
    if inventory['source_baseline_commit'] != m['source_baseline_commit'] or inventory['git_tree_sha'] != m['source_baseline_tree']:
        raise ValueError('FREEZE_BASELINE_MISMATCH')
    rows = inventory['files']
    if len(rows) != m['source_inventory_files'] or len({r['path'] for r in rows}) != len(rows):
        raise ValueError('FREEZE_INVENTORY_COVERAGE')
    updates = m.get('authorized_metadata_updates', [])
    if updates:
        author_decisions = json.loads(relative(root, m['decision_register']).read_text())['decisions']
        rows = apply_author_metadata(rows, updates, author_decisions)
    revisions = m.get('documentation_revisions', [])
    rows = apply_documentation_revisions(rows, revisions)
    metadata = m.get('maintenance_metadata_revisions', [])
    if metadata:
        candidate = json.loads(relative(root, m['maintenance_candidate']).read_text(encoding='utf-8'))
        rows = apply_maintenance_metadata(rows, metadata, candidate)
    relocations = m.get('source_relocations', [])
    rows = apply_source_relocations(rows, relocations)
    for move in relocations:
        old_path = relative(root, move['from'])
        if old_path.exists():
            raise ValueError('SOURCE_RELOCATION_OLD_PATH_REMAINS:' + move['from'])
    attrs = git_text_attributes(root, [r['path'] for r in rows])
    normalized = []
    for row in rows:
        b = relative(root, row['path']).read_bytes()
        if verify_source(b, row, attrs.get(row['path'])):
            normalized.append(row['path'])
    decisions = json.loads(relative(root, m['decision_register']).read_text())['decisions']
    expected = {'licence_and_rights', 'citation', 'usage_disclosure', 'controller_disclosure', 'final_freeze'}
    if len(decisions) != 5 or {d['id'] for d in decisions} != expected:
        raise ValueError('AUTHOR_DECISION_COVERAGE')
    pending = [d['id'] for d in decisions if d['status'] != 'APPROVED' or d['approved_value'] is None]
    for a in m['historical_release']['assets']:
        if not re.fullmatch('[0-9a-f]{64}', a['sha256']) or not isinstance(a['size_bytes'], int) or a['size_bytes'] < 0:
            raise ValueError('INVALID_RELEASE_ASSET_IDENTITY')
    if require_final and (pending or m['status'] != 'FROZEN' or not m['final_target_commit'] or not m['final_tag']):
        raise ValueError('FINAL_FREEZE_NOT_APPROVED:' + ','.join(pending))
    if require_final:
        verify_final_target(root, m)
    return dict(status='VERIFIED_DRAFT_NOT_FROZEN' if m['status'] != 'FROZEN' or pending else 'OFFLINE_METADATA_VERIFIED_REQUIRES_REMOTE_RELEASE_REVIEW',
                source_baseline_commit=m['source_baseline_commit'], source_files_verified=len(rows), authorized_metadata_updates=[u['path'] for u in updates], checkout_text_line_endings_normalized=normalized,
                documentation_revisions_verified=[dict(path=r['path'], changed_in_commit=r['changed_in_commit'], previous_sha256=r['previous']['sha256'], current_sha256=r['replacement']['sha256']) for r in revisions],
                source_relocations_verified=[dict(source=r['from'], destination=r['to'], sha256=r['source_identity']['sha256']) for r in relocations],
                asset_identities_recorded=len(m['historical_release']['assets']),
                release_asset_bytes_freshly_downloaded=False, pending_author_decisions=pending,
                final_target_commit=m['final_target_commit'], final_tag=m['final_tag'],
                provider_calls=0, solver_runs=0, merge_performed=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repository', default=Path(__file__).resolve().parents[1])
    p.add_argument('--require-final', action='store_true')
    args = p.parse_args()
    try:
        print(json.dumps(verify(args.repository, args.require_final), indent=2))
    except (ValueError, OSError, KeyError) as exc:
        p.exit(2, str(exc) + '\n')


if __name__ == '__main__':
    main()
