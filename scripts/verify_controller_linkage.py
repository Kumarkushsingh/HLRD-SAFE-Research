"""Verify retained M2 controller bindings without executing archived source."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'evidence/phase1_completion/controller_linkage/controller_linkage_evidence.zip'
EXPECTED_SHA256 = '9a722fee111baba7351b855aab9a39d68a17fcbd14c0bfa32a6eff0f0eaa5c3c'
CONTROLLERS = (
    'src/hlrd_safe/experiments/three_configuration_runner.py',
    'release_tools_5_42_74/run_corrective_campaign.py',
    'release_tools_5_42_74/campaign_checkpoint.py',
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def matching_specs(value, run_id):
    if isinstance(value, dict):
        if value.get('run_id') == run_id and 'configuration' in value:
            yield value
        for child in value.values():
            yield from matching_specs(child, run_id)
    elif isinstance(value, list):
        for child in value:
            yield from matching_specs(child, run_id)


def audit_archive(path):
    """Audit the record chain; the public entry point additionally pins the ZIP."""
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        names = [i.filename for i in infos]
        require(len(names) == len(set(names)), 'DUPLICATE_ARCHIVE_PATH')
        require(sum(i.file_size for i in infos) < 100_000_000, 'ARCHIVE_SIZE_LIMIT')
        require(all(i.file_size < 10_000_000 for i in infos), 'MEMBER_SIZE_LIMIT')
        index = json.loads(archive.read('bindings.json'))
        require(index['schema_version'] == 1, 'UNSUPPORTED_SCHEMA')
        objects = index['objects']
        require(set(names) == {'bindings.json'} | {r['path'] for r in objects.values()}, 'ARCHIVE_INVENTORY_MISMATCH')
        payloads = {}
        for sha, row in objects.items():
            require(re.fullmatch(r'[0-9a-f]{64}', sha) is not None, 'INVALID_OBJECT_HASH')
            require(row['path'] == 'objects/' + sha, 'UNSAFE_OBJECT_PATH')
            raw = archive.read(row['path'])
            require(len(raw) == row['size_bytes'] and digest(raw) == sha, 'OBJECT_BYTES_MISMATCH')
            payloads[sha] = raw
        def read(sha):
            return json.loads(payloads[sha])
        cases = index['cases']
        require(len(cases) == 30 and {r['case_number'] for r in cases} == set(range(1, 31)), 'CASE_COVERAGE_MISMATCH')
        require(len({r['run_id'] for r in cases}) == 30, 'DUPLICATE_RUN_ID')
        canonical = {r['run_id']: r for r in map(json.loads, (ROOT / 'results/published/M2/M2.jsonl').read_text().splitlines())}
        verified = []
        direct = 0
        for row in cases:
            rid = row['run_id']
            require(rid in canonical and int(rid.split('_')[2]) == row['case_number'], 'CANONICAL_CASE_MISMATCH')
            spec = read(row['original_spec_sha256'])
            require(spec['run_id'] == rid and spec['configuration'] == 'hlrd_safe_agentic', 'SPEC_RUN_MISMATCH')
            require(spec['instance']['instance_id'] == canonical[rid]['instance_id'] and spec['scenario'] == canonical[rid]['scenario'], 'SPEC_CASE_CONTROLS_MISMATCH')
            meta = spec['metadata']
            mh = row['source_manifest_sha256']
            require(meta['source_manifest_file_sha256'] == mh, 'SPEC_MANIFEST_BINDING_MISMATCH')
            manifest = read(mh)
            require(manifest['file_count'] == len(manifest['files']), 'SOURCE_MANIFEST_COUNT_MISMATCH')
            identity = [{'path': k, **manifest['files'][k]} for k in sorted(manifest['files'])]
            tree = digest(json.dumps(identity, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode())
            require(tree == manifest['tree_sha256'] == meta['source_tree_sha256'] == row['source_tree_sha256'], 'SOURCE_TREE_MISMATCH')
            auth = read(row['authorization_sha256'])
            require(auth['status'] == 'PASS' and auth.get('confirmatory_execution_authorized') is True and auth.get('scientific_system') == 'M2' and auth['source_manifest_file_sha256'] == mh, 'AUTHORIZATION_MANIFEST_MISMATCH')
            require(auth['bound_plan_file_sha256'] == row['authorized_plan_sha256'], 'AUTHORIZED_PLAN_BINDING_MISMATCH')
            plan = read(row['authorized_plan_sha256'])
            keys = ('configuration', 'scenario', 'instance', 'prompt', 'repair_budget', 'solver_config', 'model_name')
            require(any(all(candidate.get(k) == spec.get(k) for k in keys) for candidate in matching_specs(plan, rid)), 'AUTHORIZED_SPEC_MISMATCH')
            require(auth['qualification_file_sha256'] == row['qualification_sha256'], 'QUALIFICATION_BINDING_MISMATCH')
            qualification = read(row['qualification_sha256'])
            require(qualification['status'] == 'PASS', 'QUALIFICATION_NOT_PASS')
            require(set(row['all_controller_bindings']) == set(CONTROLLERS), 'CONTROLLER_COVERAGE_MISMATCH')
            for source in CONTROLLERS:
                record = row['all_controller_bindings'][source]
                sha = record['sha256']
                require(qualification['qualified_file_sha256'][source] == sha, 'QUALIFIED_CONTROLLER_MISMATCH')
                require(digest(payloads[sha]) == sha and len(payloads[sha]) == record['size'], 'CONTROLLER_BYTES_MISMATCH')
                if source in manifest['files']:
                    require(manifest['files'][source]['sha256'] == sha and manifest['files'][source]['size'] == record['size'], 'FROZEN_CONTROLLER_MISMATCH')
            require(CONTROLLERS[0] in manifest['files'], 'MAIN_RUNNER_NOT_FROZEN')
            direct += int(all(p in manifest['files'] for p in CONTROLLERS))
            verified.append({'run_id': rid, 'case_number': row['case_number'], 'status': 'VERIFIED', 'source_manifest_sha256': mh, 'authorization_sha256': row['authorization_sha256'], 'qualification_sha256': row['qualification_sha256'], 'controller_sha256': {p: row['all_controller_bindings'][p]['sha256'] for p in CONTROLLERS}})
    return {'status': 'HISTORICAL_CONTROLLER_RECORD_BINDINGS_VERIFIED', 'cases_verified': len(verified), 'objects_verified': len(payloads), 'main_runner_manifest_bindings': len(verified), 'all_three_controllers_in_manifest': direct, 'additional_campaign_controller_bindings_via_authorized_qualification': len(verified) - direct, 'archive_sha256': digest(Path(path).read_bytes()), 'cases': verified, 'scope': 'Retained-record source bindings; not independent runtime attestation or a new experiment.', 'provider_calls': 0, 'solver_runs': 0}


def verify(path=ARCHIVE):
    require(digest(Path(path).read_bytes()) == EXPECTED_SHA256, 'PINNED_ARCHIVE_HASH_MISMATCH')
    return audit_archive(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=ARCHIVE)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = verify(args.archive)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('x', encoding='utf-8') as stream:
            json.dump(result, stream, indent=2)
            stream.write('\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'cases'}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
