"""Scientific identity registry; importing it cannot start an experiment."""
import json
from importlib.resources import files

def data_root():
    return files('hlrd_safe').joinpath('_data')

def datasets():
    return json.loads(data_root().joinpath('datasets.json').read_text())

def load_results(system, view=None):
    key = 'M1_' + (view or 'reconciled') if system == 'M1' else system
    meta = datasets()[key]
    raw = data_root().joinpath(meta['file']).read_bytes()
    import hashlib
    if hashlib.sha256(raw).hexdigest() != meta['sha256']:
        raise ValueError('PUBLISHED_DATASET_HASH_MISMATCH:' + key)
    rows = [json.loads(line) for line in raw.decode().splitlines() if line.strip()]
    if len(rows) != meta['cases'] or len({r['case_id'] for r in rows}) != len(rows):
        raise ValueError('PUBLISHED_CASE_COVERAGE_INVALID:' + key)
    if any(r['scientific_system'] != system for r in rows):
        raise ValueError('SCIENTIFIC_SYSTEM_MISMATCH:' + key)
    if sum(r.get('validated_feasible') is True for r in rows) != meta['validated_feasible']:
        raise ValueError('PUBLISHED_OUTCOME_MISMATCH:' + key)
    return rows

def policies():
    return json.loads(data_root().joinpath('policies.json').read_text())
