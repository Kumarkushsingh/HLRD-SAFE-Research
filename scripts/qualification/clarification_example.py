"""Bounded fresh M2 clarification canary; provider execution requires --live."""
import argparse
import json
from pathlib import Path
import sys
import urllib.parse
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT))
from reviewer96 import launcher as l

REQUEST = (
    'Formulate and solve the Maharashtra HLRD problem on the deterministically grounded '
    'ten-city dataset mh_10. Use single allocation and minimise total access-route and '
    'inter-hub vehicle operating costs. Use W=100 as the target total OD demand. '
    'For PIR/schema purposes W_unit=native_demand_units; physically, these demand units are tons. '
    'Scale the deterministically grounded OD matrix proportionally to W while preserving OD proportions. '
    'W is not vehicle capacity and not route workload. Use access time limit T_a=8 hours '
    'and inter-hub route time limit T_h=10 hours. Use normal operation with the strict '
    'access-route policy, exactly-p hub selection, compatible vehicle capacity and '
    'flow conservation. The required hub count p has intentionally not been supplied. '
    'Ask me for the hub count before generating a formulation. Do not infer p from '
    'dataset size, defaults, examples or profile labels. Do not invent network or demand data.'
)


def prepare(a):
    u = urllib.parse.urlparse(a.endpoint)
    if (u.scheme != 'https' or not u.hostname or u.username or u.password or u.query or u.fragment or not a.model):
        raise ValueError('An explicit model and HTTPS endpoint without embedded credentials are required')
    source, plan_hash = l.template('M2', 'MH1', 'standard')
    spec, old_id = l.fresh_spec('M2', source, a.model, a.endpoint)
    spec['prompt'] = REQUEST
    spec.setdefault('metadata', {}).update(plan_role='controlled_clarification_canary',
        clarification_canary=True, hub_count_intentionally_omitted_from_public_request=True,
        expected_human_supplied_hub_count=3, included_in_historical_results=False)
    folder = Path(a.study_dir).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=False)
    l.write_new(folder / 'canary.json', {'version': 'm2_clarification_canary_v1', 'source_template': source,
        'source_plan_sha256': plan_hash, 'source_run_id': old_id, 'spec': spec,
        'expected_pause': 'await_human_clarification', 'expected_human_answer': {'p': 3},
        'scope': 'Controlled incomplete-request workflow test; not a campaign case or a natural clarification frequency measurement.'})
    l.write_new(folder / 'canary_binding.json', {'sha256': l.sha(folder / 'canary.json')})
    return {'status': 'PREPARED', 'study_directory': str(folder), 'run_id': spec['run_id'],
        'model': a.model, 'endpoint': a.endpoint, 'intentionally_missing_control': 'p',
        'provider_calls': 0, 'solver_runs': 0,
        'next_command': 'python3.12 scripts/qualification/clarification_example.py run --study-dir ' + json.dumps(str(folder)) + ' --live'}


def load(folder):
    folder = Path(folder).expanduser().resolve()
    if l.read(folder / 'canary_binding.json').get('sha256') != l.sha(folder / 'canary.json'):
        raise ValueError('Canary specification changed')
    plan = l.read(folder / 'canary.json')
    if (plan.get('version') != 'm2_clarification_canary_v1' or plan['spec']['prompt'] != REQUEST
            or plan['spec']['instance']['p'] != 3 or plan['spec']['scenario'] != 'standard'):
        raise ValueError('Unexpected canary protocol')
    return folder, plan


def run(a):
    if not a.live:
        raise ValueError('Fresh provider execution requires --live')
    folder, plan = load(a.study_dir)
    if (folder / 'run_binding.json').exists():
        raise ValueError('Canary already allocated; use its existing clarify/review/resume/recover commands, not another run')
    qualification = Path(l.read(l.WORK / 'settings_M2.json')['qualification'])
    l.qualification_env('M2', qualification)
    spec = plan['spec']; target = l.WORK / 'runs' / spec['run_id']
    target.mkdir(parents=True, exist_ok=False)
    l.write_new(target / 'source_spec_template.json', plan['source_template'])
    l.write_new(target / 'run_spec.json', spec)
    identity = {'version': '5.42.96', 'system': 'M2', 'run_id': spec['run_id'],
        'source_run_id': plan['source_run_id'], 'source_plan_sha256': plan['source_plan_sha256'],
        'spec_sha256': l.sha(target / 'run_spec.json'), 'qualification': str(qualification),
        'qualification_sha256': l.sha(qualification), 'included_in_published_results': False,
        'clarification_canary': True, 'canary_plan_sha256': l.sha(folder / 'canary.json'),
        'engine_revision': l.read(l.engine('M2') / 'reviewer96_identity.json')['checker_revision']}
    l.write_new(target / 'reviewer96_run.json', identity)
    l.write_new(folder / 'run_binding.json', {'run_directory': str(target), 'spec_sha256': identity['spec_sha256']})
    result = l.execute(target, identity)
    result['canary_observation'] = ('CLARIFICATION_PAUSE_OBSERVED' if result.get('next_action') == 'await_human_clarification'
                                   else 'CLARIFICATION_PAUSE_NOT_OBSERVED')
    result['canary_scope'] = 'Controlled incomplete-request test, separate from published outcomes'
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    p = sub.add_parser('prepare'); p.add_argument('--study-dir', required=True, type=Path)
    p.add_argument('--model', required=True); p.add_argument('--endpoint', required=True)
    p = sub.add_parser('run'); p.add_argument('--study-dir', required=True, type=Path); p.add_argument('--live', action='store_true')
    a = parser.parse_args(argv)
    try:
        print(json.dumps(prepare(a) if a.action == 'prepare' else run(a), indent=2))
        return 0
    except (ValueError, OSError, KeyError) as exc:
        print(json.dumps({'status': 'BLOCKED', 'reason': str(exc)})); return 2


if __name__ == '__main__':
    raise SystemExit(main())
