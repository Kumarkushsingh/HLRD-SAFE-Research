"""Verify shared M1/M2 executed inputs and frozen references, without solving."""
import argparse
from collections import Counter
import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path, PurePosixPath
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from hlrd_safe.evidence import catalog, digest, safe_relative
from reproduce_paper31 import load_inputs, check_objective_records

REGISTRY_SHA256 = 'cfecde225bd81ef8d8f1d92c4f37665e37159d3659d22967278654351c291e9b'
HELPER_SHA256 = 'd34b7d795ae8c0df49a75308344c9abdf44bece144baae85f254bef87b90cccf'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def close(a, b):
    return math.isclose(float(a), float(b), rel_tol=1e-12, abs_tol=1e-9)


def decode(value):
    """Decode JSON transport data only; never import an experimental program."""
    if isinstance(value, list):
        return [decode(item) for item in value]
    if not isinstance(value, dict):
        return value
    kind = value.get('__hlrd_transport_type__')
    if kind in ('tuple', 'set'):
        items = [decode(item) for item in value['items']]
        return tuple(items) if kind == 'tuple' else set(items)
    if kind == 'mapping':
        pairs = [(decode(k), decode(v)) for k, v in value['items']]
        result = dict(pairs)
        require(len(result) == len(pairs), 'Duplicate transported key')
        return result
    if kind == 'string':
        return str(value['value'])
    require(kind is None, 'Unknown transport tag')
    return {key: decode(item) for key, item in value.items()}


def run_relative(path, run_id):
    marker = 'runs/' + run_id + '/'
    require(isinstance(path, str) and path.count(marker) == 1, 'Wrong bound run path')
    relative = marker + path.split(marker, 1)[1]
    safe_relative(relative)
    return relative


class Evidence:
    def __init__(self, document, archive):
        self.document, self.archive = document, archive
        self.groups = {}
        for name, group in document['groups'].items():
            files = {f['path']: f for f in group['files']}
            require(len(files) == len(group['files']), 'Duplicate catalog path')
            self.groups[name] = files
        names = archive.namelist()
        require(len(names) == len(set(names)), 'Duplicate ZIP member')
        self.checked = set()

    def read(self, group, path):
        safe_relative(path)
        require(path in self.groups[group], 'Missing paired evidence: ' + path)
        row = self.groups[group][path]
        raw = self.archive.read('objects/' + row['sha256'])
        require(len(raw) == row['size_bytes'] and sha(raw) == row['sha256'], 'Evidence object mismatch')
        self.checked.add(row['sha256'])
        return raw

    def case_group(self, canonical):
        path = 'runs/' + canonical['run_id'] + '/run_result.json'
        matches = [name for name, files in self.groups.items() if path in files
                   and files[path]['sha256'] == canonical['recorded_result_sha256']
                   and files[path]['original_archive_entry'] == canonical['recorded_result_entry']]
        require(len(matches) == 1, 'Ambiguous or missing canonical run binding')
        return matches[0]


def load_reference_tools(root):
    base = root / 'reproducibility/paired_identity'
    registry_bytes = (base / 'reference_registry.json').read_bytes()
    helper = base / 'benchmark_equivalence.py'
    require(sha(registry_bytes) == REGISTRY_SHA256, 'Frozen reference registry mismatch')
    require(digest(helper) == HELPER_SHA256, 'Frozen benchmark helper mismatch')
    # This is the hash-pinned, pure-stdlib historical canonicalizer, not LLM code.
    spec = importlib.util.spec_from_file_location('paired_frozen_benchmark', helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    registry = json.loads(registry_bytes)
    contexts = {row['reference_context_id']: row for row in registry['contexts']}
    require(len(contexts) == len(registry['contexts']) == 54, 'Reference coverage differs')
    return contexts, module


def verify_run(evidence, canonical, pair, reference, helper):
    group = evidence.case_group(canonical)
    rid = canonical['run_id']
    base = 'runs/' + rid + '/'
    raw = json.loads(evidence.read(group, base + 'run_result.json'))
    spec = json.loads(evidence.read(group, base + 'run_spec.json'))
    require(raw['run_id'] == spec['run_id'] == rid, 'Run identity differs')
    require(raw['validated_feasible'] is True and canonical['validated_feasible'] is True,
            'Ineligible paired outcome')
    require(spec['instance']['instance_id'] == pair['profile'] and spec['scenario'] == pair['scenario'],
            'Run profile/scenario differs')
    meta = spec['metadata']
    require(meta['reference_context_id'] == pair['reference_context_id'] == reference['reference_context_id']
            and meta['reference_registry_sha256'] == REGISTRY_SHA256
            and meta['reference_binding_key'] == pair['profile'] + ':' + pair['scenario']
            and meta['reference_binding_verified'] is True, 'Reference binding differs')
    for key, refkey in [('W', 'W'), ('p', 'p'), ('T_a', 'T_a_hours'), ('T_h', 'T_h_hours')]:
        require(close(spec['instance'][key], reference['profile'][refkey]), 'Reference controls differ: ' + key)
    require(reference['profile']['profile_id'] == pair['profile']
            and reference['scenario'] == pair['scenario'], 'Reference case differs')
    require(close(canonical['reference_objective'], reference['objective'])
            and close(pair['reference_incumbent'], reference['objective']), 'Reference objective differs')
    binding = raw['terminal_stage_evidence']['solver_execution']['container_result_binding']
    result_path = run_relative(binding['path'], rid)
    require(result_path.endswith('/replay_out/container_result.json'), 'Unexpected container layout')
    container_raw = evidence.read(group, result_path)
    require(sha(container_raw) == binding['sha256'] == canonical['container_result_sha256'],
            'Accepted container identity differs')
    container = json.loads(container_raw)
    require(container['status'] == binding['status'] == 'PASS'
            and container['model_sha256'] == binding['model_sha256']
            and binding['model_identity_match'] is True
            and binding['executable_identity_match'] is True, 'Accepted execution binding differs')
    source_base = str(PurePosixPath(result_path).parent.parent / 'source_input') + '/'
    code_path = source_base + 'generated_solver.py'
    require(run_relative(binding['generated_solver_path'], rid) == code_path, 'Accepted code path differs')
    code_sha = sha(evidence.read(group, code_path))
    require(code_sha == binding['generated_solver_sha256'] == binding['promoted_executable_sha256']
            == canonical['generated_solver_sha256'], 'Accepted code identity differs')
    context_path = source_base + 'solver_context.json'
    context_raw = evidence.read(group, context_path)
    context = decode(json.loads(context_raw))
    # The registry's descriptive labels differ from the execution schema.
    expected_scenario = 'normal' if pair['scenario'] == 'standard' else pair['scenario']
    expected_policy = {'strict_one_vehicle': 'strict', 'relaxed_multi_vehicle': 'recovery',
                       'strict': 'strict', 'recovery': 'recovery'}[reference['access_policy']]
    require(context['scenario']['type'] == expected_scenario and context['p'] == spec['instance']['p']
            and context['access_policy'] == expected_policy,
            'Executed context controls differ')
    manifest = helper.build_benchmark_manifest(context)
    manifest_sha = helper.stable_manifest_sha256(manifest)
    require(manifest_sha == reference['benchmark_manifest_sha256'] == pair['benchmark_manifest_sha256'],
            'Recomputed benchmark/reference identity differs')
    stored_path = base + 'artifacts/benchmark_manifest.json'
    stored_present = stored_path in evidence.groups[group]
    if stored_present:
        stored = json.loads(evidence.read(group, stored_path))
        require(stored['status'] == 'PASS' and stored['manifest_sha256'] == manifest_sha
                and helper.stable_manifest_sha256(stored['manifest']) == manifest_sha
                and stored['manifest'] == manifest, 'Archived benchmark manifest differs')
    return {'run_id': rid, 'group': group, 'run_result_sha256': canonical['recorded_result_sha256'],
            'container_result_sha256': sha(container_raw), 'accepted_code_sha256': code_sha,
            'solver_context_path': context_path, 'solver_context_sha256': sha(context_raw),
            'benchmark_manifest_sha256': manifest_sha, 'archived_benchmark_present': stored_present}


def verify_pair_contexts(left, right):
    require(left['solver_context_sha256'] == right['solver_context_sha256'],
            'Paired executed contexts are not byte-identical')
    require(left['benchmark_manifest_sha256'] == right['benchmark_manifest_sha256'],
            'Paired benchmark identities differ')


def audit(root, output):
    root, output = Path(root).resolve(), Path(output)
    require(not output.exists() and not output.is_symlink(), 'Choose a new output directory')
    base, systems = load_inputs(root)
    pairs = check_objective_records(base, systems)
    expected = {(r['instance_id'], r['scenario']) for r in systems['M1'] if r['validated_feasible'] is True}
    require({(p['profile'], p['scenario']) for p in pairs} == expected, 'Shared eligible coverage differs')
    refs, helper = load_reference_tools(root)
    doc = catalog(root)
    pack = root / safe_relative(doc['pack'])
    require(digest(pack) == doc['pack_sha256'], 'Evidence asset hash mismatch')
    # Tie the packaged helper to its independently sealed historical source row.
    source = [f for f in doc['groups']['M2_source']['files']
              if f['path'] == 'src/hlrd_safe/experiments/benchmark_equivalence.py']
    require(len(source) == 1 and source[0]['sha256'] == HELPER_SHA256, 'Historical helper source binding differs')
    canonical = {s: {r['run_id']: r for r in systems[s]} for s in ('M1', 'M2')}
    rows = []
    with zipfile.ZipFile(pack) as archive:
        evidence = Evidence(doc, archive)
        require(sha(evidence.read('M2_source', source[0]['path'])) == HELPER_SHA256, 'Historical helper bytes differ')
        for pair in pairs:
            reference = refs[pair['reference_context_id']]
            result = {s: verify_run(evidence, canonical[s][pair[s.lower() + '_run_id']], pair, reference, helper)
                      for s in ('M1', 'M2')}
            verify_pair_contexts(result['M1'], result['M2'])
            rows.append(dict(profile=pair['profile'], scenario=pair['scenario'],
                             reference_context_id=pair['reference_context_id'],
                             reference_objective=reference['objective'],
                             reference_bound_gap_audit=pair['reference_bound_gap_audit'], **result))
        checked = len(evidence.checked)
    scenarios = dict(Counter(r['scenario'] for r in rows))
    flagged = sum(r['reference_bound_gap_audit'] != 'consistent' for r in rows)
    require(len(rows) == 51 and scenarios == {'standard': 17, 'hub_failure': 16, 'route_blockage': 18}
            and flagged == 7, 'Paired counts/reference sensitivity differ')
    report = dict(status='PASS', scope='retained_executed_input_and_frozen_reference_identity',
                  eligible_pairs=51, executed_contexts_verified=102, byte_identical_pairs=51,
                  benchmark_reference_matches=102, scenarios=scenarios, verified_objects=checked,
                  flagged_reference_pairs=flagged, unflagged_sensitivity_pairs=51-flagged,
                  reference_registry_sha256=REGISTRY_SHA256, helper_sha256=HELPER_SHA256,
                  evidence_asset_sha256=doc['pack_sha256'], provider_calls=0, solver_runs=0,
                  qualification='Identity verification only; no new reference optimality proof, '
                  'controller-source reconstruction, blockage-selection audit or historical rerun.', pairs=rows)
    output.mkdir(parents=True, exist_ok=False)
    (output / 'AUDIT.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    flat = [dict(profile=r['profile'], scenario=r['scenario'], reference_context_id=r['reference_context_id'],
                 reference_objective=r['reference_objective'], reference_bound_gap_audit=r['reference_bound_gap_audit'],
                 **{s.lower()+'_'+k: v for s in ('M1', 'M2') for k, v in r[s].items()}) for r in rows]
    with (output / 'pairs.csv').open('x', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)
    return {k: v for k, v in report.items() if k != 'pairs'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(ROOT, args.output), indent=2))
