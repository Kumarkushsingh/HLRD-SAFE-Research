"""Additive five-point M2 sensitivity study. No live action without --live."""
import argparse
import csv
import datetime as dt
import json
from pathlib import Path
import urllib.parse
import uuid
from . import launcher as l

WEIGHTS = (50, 75, 100, 125, 150)
CONTROLS = {'p': 3, 'T_a': 7.0, 'T_h': 11.0}


def make_spec(source, weight, model, endpoint, study_id):
    if weight not in WEIGHTS:
        raise ValueError('Unsupported demand point')
    url = urllib.parse.urlparse(endpoint)
    if url.scheme != 'https' or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError('Use an HTTPS endpoint without credentials, query or fragment')
    if not model or any(t in (model + endpoint).upper() for t in ('YOUR_', 'PLACEHOLDER')):
        raise ValueError('A real model and endpoint are required')
    spec, old_id = l.fresh_spec('M2', source, model, endpoint)
    controls = dict(CONTROLS, W=float(weight))
    # MH3 is an experimental profile label, not the grounded dataset ID.
    spec['instance'] = {'instance_id': 'MH3', **controls, 'controls': controls,
                        'metadata': {'sensitivity_study': study_id, 'baseline_profile': 'MH3', 'demand_override': weight}}
    retained_policy = {
        'formulation_information_regime', 'shared_contract_identity', 'scenario_route_pool_independent',
        'paired_controls_only', 'self_review_enabled', 'reasoning_effort', 'temperature_policy',
        'provider_transport_capabilities', 'solver_backend_contract_version', 'execution_profile',
        'solver_backend', 'solver_license_class', 'scientific_system', 'system_label', 'codegen_policy',
        'trusted_fallback_permitted', 'deterministic_codegen_fallback_disabled', 'automatic_codegen_backend',
        'fresh_initial_formulation_required', 'cross_repetition_memory_allowed', 'candidate_id'
    }
    meta = {key: value for key, value in spec['metadata'].items() if key in retained_policy}
    spec['metadata'] = meta
    meta.update(plan_role='prospective_sensitivity', cohort_role='new_sensitivity_not_historical',
                sensitivity_study=study_id, sensitivity_controls=controls,
                reference_objective_available=False)
    spec['experiment_id'] = study_id
    spec['prompt'] = (
        f'Formulate and solve the Maharashtra HLRD case with baseline profile MH3 and a prospective demand override. '
        f'The profile label is not the dataset instance identifier; dataset identity is resolved deterministically. '
        f'Use W={weight} as target total OD demand, p=3, access-service limit T_a=7 hours and '
        f'hub-route service limit T_h=11 hours. For PIR/schema purposes W_unit=native_demand_units; '
        f'physically these units are tons. Scale the grounded OD matrix proportionally to W, preserving OD shares. '
        f'W is not vehicle capacity or route workload. Use single allocation and minimize total access-route '
        f'and inter-hub vehicle operating cost. Use standard operation with strict access-route policy. '
        f'Generate a fresh formulation and follow normal M2 verification and human review.')
    spec['scenario'] = 'standard'
    spec['primary_access_policy'] = 'strict'
    spec['recovery_allowed'] = False
    spec['scenario_payload'] = {'type': 'normal', 'failed_hubs': [], 'blocked_arcs': [],
                                'arc_direction': 'directed', 'recovery_policy': 'strict_only',
                                'scenario_conditioned_route_pool': True}
    if spec['repair_budget'].get('code_repairs') != 3:
        raise ValueError('Expected the qualified three-code-repair M2 policy')
    return spec, old_id


def load_study(path):
    folder = Path(path).resolve()
    plan = l.read(folder / 'study.json')
    binding = l.read(folder / 'study_binding.json')
    if l.sha(folder / 'study.json') != binding['sha256']:
        raise ValueError('Study plan changed')
    if plan['weights'] != list(WEIGHTS) or plan['controls'] != CONTROLS:
        raise ValueError('Study design differs')
    return folder, plan


def prepare(a):
    source, plan_hash = l.template('M2', 'MH3', 'standard')
    study_id = 'm2_mh3_sensitivity_' + dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:8]
    folder = Path(a.study_dir).resolve() if a.study_dir else l.WORK / 'sensitivity_studies' / study_id
    folder.mkdir(parents=True, exist_ok=False)
    specs = {}
    for w in WEIGHTS:
        spec, old_id = make_spec(source, w, a.model, a.endpoint, study_id)
        specs[str(w)] = {'spec': spec, 'source_run_id': old_id}
    l.write_new(folder / 'study.json', {'version': '54296_m2_sensitivity_v1', 'study_id': study_id,
        'weights': list(WEIGHTS), 'controls': CONTROLS, 'source_plan_sha256': plan_hash,
        'source_template': source, 'points': specs, 'included_in_historical_results': False})
    l.write_new(folder / 'study_binding.json', {'sha256': l.sha(folder / 'study.json')})
    return {'status': 'PREPARED', 'study_directory': str(folder), 'provider_calls': 0, 'solver_runs': 0,
            'next': 'Run one point with: python3.12 scripts/demand_sensitivity.py run --study-dir "' + str(folder) + '" --W 50 --live'}


def run_point(a):
    if not a.live:
        raise ValueError('Fresh execution requires --live')
    folder, plan = load_study(a.study_dir)
    point = plan['points'][str(a.W)]
    binding = folder / ('W_' + str(a.W) + '_run.json')
    if binding.exists():
        raise ValueError('Point already allocated. Use reviewer.py review/decide/resume/recover on its existing run; no automatic rerun.')
    q = Path(l.read(l.WORK / 'settings_M2.json')['qualification'])
    l.qualification_env('M2', q)
    spec = point['spec']
    run = l.WORK / 'runs' / spec['run_id']
    run.mkdir(parents=True, exist_ok=False)
    l.write_new(run / 'source_spec_template.json', plan['source_template'])
    l.write_new(run / 'run_spec.json', spec)
    ident = {'version': '5.42.96', 'system': 'M2', 'run_id': spec['run_id'],
             'source_run_id': point['source_run_id'], 'source_plan_sha256': plan['source_plan_sha256'],
             'spec_sha256': l.sha(run / 'run_spec.json'), 'qualification': str(q),
             'qualification_sha256': l.sha(q), 'included_in_published_results': False,
             'sensitivity_study': plan['study_id'], 'sensitivity_plan_sha256': l.sha(folder / 'study.json'),
             'engine_revision': l.read(l.engine('M2') / 'reviewer96_identity.json')['checker_revision']}
    l.write_new(run / 'reviewer96_run.json', ident)
    l.write_new(binding, {'run_directory': str(run.resolve()), 'spec_sha256': ident['spec_sha256']})
    return l.execute(run, ident)


def point_run(folder, plan, w):
    binding = folder / ('W_' + str(w) + '_run.json')
    if not binding.exists():
        return None
    record = l.read(binding)
    run, ident = l.checked_run(record['run_directory'])
    expected = plan['points'][str(w)]['spec']
    if run.name != expected['run_id'] or l.stable(l.read(run / 'run_spec.json')) != l.stable(expected):
        raise ValueError('Point run differs from sealed study specification')
    if l.sha(run / 'run_spec.json') != record['spec_sha256']:
        raise ValueError('Point specification changed')
    return run


def summarize(a):
    from .final_report import collect
    folder, plan = load_study(a.study_dir)
    rows = []
    for w in WEIGHTS:
        row = {'W': w, **CONTROLS, 'status': 'NOT_STARTED', 'run_id': None}
        run = point_run(folder, plan, w)
        if run:
            row.update(run_id=run.name, run_directory=str(run), status='INCOMPLETE')
            if (run / 'run_result.json').exists():
                result = l.read(run / 'run_result.json')
                row.update(status=result.get('status'), next_action=result.get('next_action'),
                           validated_feasible=result.get('validated_feasible'))
                if row['status'] in ('PASS', 'FAIL'):
                    data, reader = collect(run)
                    d = data['decisions']
                    row.update(cost_reconciliation=d['cost_reconciliation']['status'], solver=data['solver'],
                               repair_counts=data['repair_counts'], assignments=d['assignments'])
                    if row['status'] == 'PASS' and row['validated_feasible'] and row['cost_reconciliation'] == 'PASS':
                        costs = d['costs']
                        row.update(total_cost=costs['recomputed_total'], access_cost=costs['access'],
                                   inter_hub_cost=costs['inter_hub'], truck_cost=costs['truck'],
                                   trailer_cost=costs['trailer'], rail_cost=costs['rail'],
                                   hubs=[h['id'] for h in d['selected_hubs']])
                        allocations = d['vehicle_allocations']
                        row['fleet'] = sum(v['count'] for v in allocations)
                        row['fleet_by_type'] = {v: sum(x['count'] for x in allocations if x['vehicle'] == v)
                                               for v in sorted({x['vehicle'] for x in allocations})}
        rows.append(row)
    if a.action == 'status':
        return {'study_id': plan['study_id'], 'points': rows, 'provider_calls': 0, 'solver_runs': 0}
    out = folder / ('summary_' + uuid.uuid4().hex[:10])
    out.mkdir()
    l.write_new(out / 'summary.json', {'study_id': plan['study_id'], 'points': rows,
        'fleet_definition': 'Sum of allocated inter-hub vehicle counts; excludes access vehicles.',
        'scope': 'New M2 runs, one attempt per point. Feasible incumbents, not a proof of exact optimality.',
        'study_sha256': l.sha(folder / 'study.json')})
    columns = ['W', 'p', 'T_a', 'T_h', 'status', 'run_id', 'validated_feasible', 'cost_reconciliation',
               'total_cost', 'access_cost', 'inter_hub_cost', 'truck_cost', 'trailer_cost', 'rail_cost', 'hubs', 'fleet', 'fleet_by_type']
    with (out / 'summary.csv').open('x', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction='ignore')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v) if isinstance(v, (list, dict)) else v for k, v in row.items()})
    # Optional plotting uses analysis dependencies already installed by setup.
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(2, 1, figsize=(6.5, 6), sharex=True)
        for ax, key, label in zip(axes, ('total_cost', 'fleet'), ('Transportation cost', 'Allocated inter-hub vehicles')):
            ax.plot(WEIGHTS, [r.get(key, float('nan')) for r in rows], marker='o')
            ax.set_ylabel(label)
            ax.set_xticks(WEIGHTS)
        axes[-1].set_xlabel('Total OD demand W (tons)')
        fig.suptitle('MH3 sensitivity: p=3, Ta=7 h, Th=11 h — M2')
        fig.tight_layout()
        fig.savefig(out / 'sensitivity.pdf')
        fig.savefig(out / 'sensitivity.png', dpi=300)
        plt.close(fig)
    except ImportError:
        l.write_new(out / 'plot_unavailable.json', {'reason': 'Install matplotlib or run setup; CSV/JSON available.'})
    l.write_new(out / 'manifest.json', {p.name: l.sha(p) for p in out.iterdir() if p.is_file()})
    return {'status': 'SUMMARY_CREATED', 'output': str(out), 'points': rows, 'provider_calls': 0, 'solver_runs': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    p = sub.add_parser('prepare')
    p.add_argument('--study-dir')
    p.add_argument('--model', default='gpt-5.6-terra')
    p.add_argument('--endpoint', default='https://api.scalemax.pro/token/v1')
    p = sub.add_parser('run')
    p.add_argument('--study-dir', required=True)
    p.add_argument('--W', type=int, choices=WEIGHTS, required=True)
    p.add_argument('--live', action='store_true')
    for name in ('status', 'summarize'):
        p = sub.add_parser(name)
        p.add_argument('--study-dir', required=True)
    a = parser.parse_args()
    try:
        result = prepare(a) if a.action == 'prepare' else run_point(a) if a.action == 'run' else summarize(a)
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, OSError, KeyError) as e:
        print(json.dumps({'status': 'BLOCKED', 'reason': str(e)}))
        return 2
