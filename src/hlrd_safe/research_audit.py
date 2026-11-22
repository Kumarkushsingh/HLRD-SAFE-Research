"""Read-only audits of preserved usage receipts and current M2 source linkage."""
import hashlib
import json
import zipfile
from collections import Counter
from pathlib import Path
from .ablation_source import canonical_hash
from .evidence import catalog, digest, safe_relative
from .registry import load_results


def reconcile_receipts(receipts):
    totals = dict(input_tokens=0, output_tokens=0, total_tokens=0)
    accounted = attempts = 0
    uncertain = []
    for name, receipt in receipts:
        usage = receipt.get('measured_terminal_usage')
        if not isinstance(usage, dict):
            raise ValueError('USAGE_TERMINAL_MEASUREMENT_MISSING:' + name)
        for key in totals:
            n = usage.get(key)
            if not isinstance(n, int) or isinstance(n, bool) or n < 0:
                raise ValueError('USAGE_INVALID_MEASUREMENT:' + name)
            totals[key] += n
        if usage['input_tokens'] + usage['output_tokens'] != usage['total_tokens']:
            raise ValueError('USAGE_TOTAL_MISMATCH:' + name)
        meta = receipt.get('request_metadata') or {}
        count = meta.get('provider_transport_attempt_count')
        if not isinstance(count, int) or isinstance(count, bool) or count < 1 or len(meta.get('provider_transport_attempts', [])) != count:
            raise ValueError('USAGE_ATTEMPT_METADATA_MISMATCH:' + name)
        attempts += count
        n = receipt.get('accounted_tokens', receipt.get('reserved_tokens'))
        if not isinstance(n, int) or isinstance(n, bool) or n < 0:
            raise ValueError('USAGE_INVALID_ACCOUNTING:' + name)
        accounted += n
        if receipt.get('transport_usage_complete') is not True or count > 1:
            uncertain.append(dict(path=name, receipt_canonical_sha256=canonical_hash(receipt), provider_attempts=count,
                                  measured_terminal_tokens=usage['total_tokens'],
                                  retained_accounted_tokens=n, complete_measured_usage=None))
    return dict(logical_call_envelopes=len(receipts), observed_provider_attempts=attempts,
                measured_terminal_usage_lower_bound=totals, usage_complete=not uncertain,
                total_measured_tokens=None if uncertain else totals['total_tokens'],
                conservative_accounted_tokens=accounted, uncertain_receipts=uncertain,
                accounting_interpretation='operational_reservations_not_measured_billing_or_proven_upper_bound')


def audit_usage_archive(path):
    path = Path(path)
    prefix = 'HLRD-SAFE-paired-ablation/study/'
    receipts = []
    with zipfile.ZipFile(path) as archive:
        if len(archive.namelist()) != len(set(archive.namelist())):
            raise ValueError('DUPLICATE_ARCHIVE_PATH')
        names = [n for n in archive.namelist() if n.startswith(prefix + 'candidates/') and
                 '/calls/' in n and (n.endswith('/delivery.json') or '/attempts/' in n and n.endswith('.json'))]
        for name in sorted(names):
            safe_relative(name)
            raw = archive.read(name)
            receipt = json.loads(raw)
            directory = name.rsplit('/', 1)[0]
            if '/attempts/' in name:
                raise ValueError('SEPARATE_RETRY_RECEIPTS_REQUIRE_LOGICAL_CALL_RECONCILIATION')
            def sealed(suffix):
                item = json.loads(archive.read(directory + '/' + suffix))
                if canonical_hash(item['payload']) != item['sha256']:
                    raise ValueError('USAGE_SEALED_RECORD_MISMATCH')
                return item['payload']
            request = sealed('request.json')
            response = sealed('response.json')
            if receipt['request_sha256'] != canonical_hash(request) or response.get('usage') != receipt['measured_terminal_usage']:
                raise ValueError('USAGE_REQUEST_RESPONSE_BINDING_MISMATCH')
            receipts.append((name.removeprefix(prefix), receipt))
        result = reconcile_receipts(receipts)
        recorded = json.loads(archive.read(prefix + 'exports/status.json'))['usage_ledger']
        for key in ('logical_call_envelopes', 'observed_provider_attempts', 'measured_terminal_usage_lower_bound',
                    'usage_complete', 'total_measured_tokens', 'conservative_accounted_tokens'):
            if result[key] != recorded[key]:
                raise ValueError('RECORDED_USAGE_LEDGER_MISMATCH:' + key)
    result.update(status='PASS_WITH_QUALIFICATIONS', scope='saved_ablation_receipts_not_complete_provider_billing',
                  archive_sha256=digest(path), request_response_bindings_verified=len(receipts),
                  provider_calls=0, solver_runs=0)
    return result


def audit_m2_controller(root):
    doc = catalog(root)
    pack = root / safe_relative(doc['pack'])
    if digest(pack) != doc['pack_sha256']:
        raise ValueError('EVIDENCE_ASSET_HASH_MISMATCH')
    source = {r['path']: r for r in doc['groups']['M2_source']['files']}
    with zipfile.ZipFile(pack) as archive:
        def read(group, path):
            row = next(r for r in doc['groups'][group]['files'] if r['path'] == path)
            raw = archive.read('objects/' + row['sha256'])
            if hashlib.sha256(raw).hexdigest() != row['sha256'] or len(raw) != row['size_bytes']:
                raise ValueError('CONTROLLER_EVIDENCE_HASH_MISMATCH')
            return json.loads(raw)
        freeze = read('M2_environment', 'source_manifest.json')
        prefix = read('M2_final', 'carried_prefix.json')
        if set(source) != set(freeze['files']) or freeze['file_count'] != len(source):
            raise ValueError('M2_SOURCE_FREEZE_COVERAGE_MISMATCH')
        differences = []
        for path, row in source.items():
            raw = archive.read('objects/' + row['sha256'])
            if hashlib.sha256(raw).hexdigest() != row['sha256'] or len(raw) != row['size_bytes']:
                raise ValueError('CONTROLLER_EVIDENCE_HASH_MISMATCH')
            expected = freeze['files'][path]
            if row['sha256'] != expected['sha256'] or len(raw) != expected['size']:
                differences.append(dict(path=path, expected_sha256=expected['sha256'], observed_sha256=row['sha256']))
        allowed = {'src/hlrd_safe.egg-info/PKG-INFO', 'src/hlrd_safe.egg-info/SOURCES.txt'}
        if {r['path'] for r in differences} != allowed:
            raise ValueError('UNEXPECTED_M2_SOURCE_DIFFERENCES')
        controllers = [p for p in source if p in {
            'src/hlrd_safe/experiments/three_configuration_runner.py',
            'src/hlrd_safe/experiments/carried_prefix.py',
            'release_tools_5_42_74/run_corrective_campaign.py',
            'release_tools_5_42_74/campaign_checkpoint.py'} or p.startswith('release_tools_5_42_95/')]
        if len(controllers) != 9:
            raise ValueError('M2_CONTROLLER_SELECTION_CHANGED')
        rows = load_results('M2')
        carried = {r['run_id'] for r in rows if r['recorded_execution_release'] != '5.42.95'}
        if carried != set(prefix['completed_run_ids']) or len(carried) != 30:
            raise ValueError('M2_CARRIED_PREFIX_MISMATCH')
    return dict(status='PASS_WITH_QUALIFICATIONS', evidence_asset_sha256=doc['pack_sha256'],
                source_manifest_sha256=next(r['sha256'] for r in doc['groups']['M2_environment']['files'] if r['path']=='source_manifest.json'), source_files=len(source), frozen_hash_matches=len(source)-len(differences),
                packaging_metadata_differences=differences,
                current_controller_files=[dict(path=p, sha256=source[p]['sha256']) for p in sorted(controllers)],
                recorded_execution_release_counts=dict(Counter(r['recorded_execution_release'] for r in rows)),
                carried_cases=30, subsequent_cases=24,
                earlier_controller_linkage='UNRESOLVED_FOR_CARRIED_EXECUTIONS',
                interpretation='current_freeze_byte_agreement_does_not_establish_earlier_controller_execution_identity',
                provider_calls=0, solver_runs=0)
