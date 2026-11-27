"""Export paper network-design tables from saved M2 campaign evidence; no execution."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from hlrd_safe.evidence import catalog, digest
from hlrd_safe.replay import primal_check


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(a, b):
    return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-5)


def transport_view(value):
    """Render typed transport keys like the saved JSON context, without execution."""
    if isinstance(value, list):
        return [transport_view(item) for item in value]
    if not isinstance(value, dict):
        return value
    kind = value.get('__hlrd_transport_type__')
    if kind in ('tuple', 'set'):
        return [transport_view(item) for item in value['items']]
    if kind == 'mapping':
        result = {}
        for key, item in value['items']:
            key = transport_view(key)
            key = ','.join(map(str, key)) if isinstance(key, list) else str(key)
            require(key not in result, 'Transport key collision')
            result[key] = transport_view(item)
        return result
    if kind == 'string':
        return str(value['value'])
    return {key: transport_view(item) for key, item in value.items()}


def hubs(values):
    normalized = []
    for value in values:
        if isinstance(value, list):
            require(len(value) == 2 and value[0] == value[1], 'Non-diagonal selected hub')
            value = value[0]
        normalized.append(int(value))
    require(len(normalized) == len(set(normalized)), 'Duplicate selected hub')
    return sorted(normalized)


def costs(solution, context, model, native, identity):
    names, values = identity['variables'], native['values']
    require(len(names) == len(set(names)) == len(values), 'Variable identity differs')
    access_terms, vehicle_terms = [], {}
    selected, allocations = set(), {}
    for name, variable, value in zip(names, model['variables'], values):
        if name.startswith('z[') and name.endswith(']'):
            route = name[2:-1]
            coefficient = context['c_rho'][route]
            require(close(variable['obj'], coefficient), 'Access coefficient differs')
            access_terms.append(value * coefficient)
            if value > 0.5:
                selected.add(route)
        elif name.startswith('u[') and name.endswith(']'):
            key = name[2:-1]
            vehicle, route = key.split(',')
            coefficient = context['c_v_pi'][key]
            require(close(variable['obj'], coefficient), 'Vehicle coefficient differs')
            vehicle_terms.setdefault(vehicle, []).append(value * coefficient)
            if value > 0.5:
                allocations[(vehicle, route)] = round(value)
        else:
            require(variable['obj'] == 0, 'Unexpected objective term')
    require(model['constant'] == 0, 'Unexpected objective constant')
    require(selected == set(solution['selected_access_routes']), 'Selected access routes differ from native primal')
    saved_allocations = {(r['vehicle'], r['route']): r['count'] for r in solution['vehicle_assignments'] if r['count'] > 0}
    require(len(saved_allocations) == len(solution['vehicle_assignments']) and saved_allocations == allocations, 'Vehicle allocation differs from native primal')
    access = math.fsum(access_terms)
    vehicle_costs = {vehicle: math.fsum(terms) for vehicle, terms in vehicle_terms.items()}
    require(set(vehicle_costs) <= {'truck', 'trailer', 'freight_train'}, 'Unknown vehicle type')
    inter = math.fsum(vehicle_costs.values())
    require(close(access + inter, solution['objective_value']), 'Objective does not reconcile')
    for name, value in [('access_route_selection_cost', access), ('hub_route_vehicle_cost', inter)]:
        if name in solution.get('objective_breakdown', {}):
            require(close(value, solution['objective_breakdown'][name]), 'Saved subtotal does not reconcile: ' + name)
    return {'Total cost': solution['objective_value'], 'Access cost': access, 'Inter-hub cost': inter,
            'Truck cost': vehicle_costs.get('truck', 0), 'Trailer cost': vehicle_costs.get('trailer', 0),
            'Rail cost': vehicle_costs.get('freight_train', 0)}


def baseline_rows(root):
    path = 'supplementary/paper31/route_blockage/profiles.csv'
    manifest = json.loads((root / 'supplementary/paper31/manifest.json').read_text())
    entry = next(row for row in manifest['files'] if row['path'] == path)
    raw = (root / path).read_bytes()
    require(len(raw) == entry['bytes'] and hashlib.sha256(raw).hexdigest() == entry['sha256'], 'Baseline source identity changed')
    rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8'))))
    require(len(rows) == 18 and {r['profile'] for r in rows} == {f'MH{i}' for i in range(1, 19)}, 'Baseline coverage differs')
    require(all(float(r['relaxed_normal_objective']) > 0 for r in rows), 'Invalid baseline denominator')
    return {row['profile']: row for row in rows}, {'path': path, 'sha256': entry['sha256']}


def collect(root):
    root = Path(root).resolve()
    document = catalog(root)
    asset = root / document['pack']
    require(digest(asset) == document['pack_sha256'], 'Evidence archive identity changed')
    rows_raw = (root / 'results/published/M2/M2.jsonl').read_bytes()
    records = [json.loads(line) for line in rows_raw.splitlines() if line.strip()]
    require(len(records) == 54 and len({r['run_id'] for r in records}) == 54, 'M2 coverage differs')
    require({(r['instance_id'], r['scenario']) for r in records} ==
            {(f'MH{i}', scenario) for i in range(1, 19) for scenario in ('standard', 'hub_failure', 'route_blockage')}, 'M2 cells differ')
    baseline, baseline_source = baseline_rows(root)
    index = {row['path']: row for row in document['groups']['M2_final']['files']}
    tables = {'table8': [], 'table9': [], 'tableA14': []}
    audit = []
    mh6 = None
    with zipfile.ZipFile(asset) as archive:
        used = {}
        def read(path):
            entry = index[path]
            raw = archive.read('objects/' + entry['sha256'])
            require(len(raw) == entry['size_bytes'] and hashlib.sha256(raw).hexdigest() == entry['sha256'], 'Artifact identity changed: ' + path)
            used[path] = entry['sha256']
            return json.loads(raw)
        for record in sorted(records, key=lambda r: (int(r['instance_id'][2:]), r['scenario'])):
            require(record['validated_feasible'] is True and record['status'] == 'PASS', 'M2 run not successful')
            rid, profile, scenario = record['run_id'], record['instance_id'], record['scenario']
            prefix = 'runs/' + rid + '/'
            result_path = prefix + 'run_result.json'
            result = read(result_path)
            require(index[result_path]['sha256'] == record['recorded_result_sha256'], 'Published result binding differs')
            require(result['run_id'] == rid and result['instance_id'] == profile and result['scenario'] == scenario, 'Result identity differs')
            require(result['validated_feasible'] is True and close(result['objective_value'], record['objective_value']), 'Published outcome differs')
            candidates = [entry for entry in index.values() if entry['path'].startswith(prefix) and entry['path'].endswith('/container_result.json') and entry['sha256'] == record['container_result_sha256']]
            require(len(candidates) == 1, 'Executed container result not unique')
            container_path = candidates[0]['path']
            binding = result['terminal_stage_evidence']['solver_execution']['container_result_binding']
            require(binding['sha256'] == record['container_result_sha256'] and
                    binding['generated_solver_sha256'] == record['generated_solver_sha256'] and
                    binding['path'].endswith(container_path.split('/artifacts/', 1)[1]), 'Executed candidate binding differs')
            container = read(container_path)
            solution = container['solution']
            context = transport_view(read(container_path.rsplit('/', 2)[0] + '/source_input/solver_context.json'))
            ready = read(prefix + 'artifacts/solver_ready_context.json')
            require(context == ready, 'Executed and ready contexts differ')
            spec = read(prefix + 'run_spec.json')
            require(spec['run_id'] == rid and spec['instance']['instance_id'] == profile and spec['scenario'] == scenario, 'Run specification differs')
            require(close(solution['objective_value'], record['objective_value']), 'Executed objective differs')
            selected = hubs(solution['selected_hubs'])
            instance = spec['instance']
            require(len(selected) == instance['p'] == context['p'], 'Selected hub count differs')
            execution = container_path.rsplit('/', 2)[0]
            model = read(execution + '/validated_model.json')
            native = read(execution + '/native_result.json')
            identity = read(execution + '/export_out/model_identity.json')
            model_hash = hashlib.sha256(json.dumps(model, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
            identity_hash = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
            require(model_hash == native['model_sha256'] == container['model_sha256'] == identity['model_sha256'], 'Native model binding differs')
            require(model_hash == binding['model_sha256'], 'Terminal model binding differs')
            require(identity_hash == native['capacity_boundary']['identity_sha256'], 'Variable identity binding differs')
            validation = primal_check(model, native)
            native_hubs = sorted(int(name[2:-1].split(',')[0]) for name, value in zip(identity['variables'], native['values']) if name.startswith('x[') and name[2:-1].split(',')[0] == name[2:-1].split(',')[1] and value > 0.5)
            require(selected == native_hubs, 'Selected hubs differ from native primal')
            try:
                components = costs(solution, context, model, native, identity)
            except ValueError as error:
                raise ValueError(rid + ': ' + str(error)) from error
            controls = {'Profile': profile, 'W': instance['W'], 'Ta': instance['T_a'], 'Th': instance['T_h'], 'p': instance['p']}
            common = {**controls, 'Hubs': ','.join(map(str, selected)), **components, 'Run ID': rid}
            if scenario == 'standard':
                tables['table8'].append(common)
            else:
                base = baseline[profile]
                base_hubs = sorted(int(h) for h in base['reported_relaxed_normal_hubs'].split())
                metadata = instance['metadata']['hub_failure_selection']
                require(hubs(metadata['selected_hubs']) == base_hubs, 'Relaxed-normal hub sources disagree')
                require(len(base_hubs) == instance['p'], 'Baseline hub count differs')
                row = {**controls, 'Relaxed-normal hubs': ','.join(map(str, base_hubs)),
                       'Relaxed-normal cost': float(base['relaxed_normal_objective']),
                       'Reoptimised hubs': common['Hubs'], 'M2 cost': common['Total cost'],
                       'Cost increase (%)': 100 * (common['Total cost'] - float(base['relaxed_normal_objective'])) / float(base['relaxed_normal_objective']), 'Run ID': rid}
                if scenario == 'hub_failure':
                    failed = metadata['failed_hub']
                    require(context['scenario']['failed_hubs'] == [failed] and failed in base_hubs and failed not in selected, 'Failed hub binding differs')
                    row['Failed hub'] = failed
                    tables['table9'].append(row)
                else:
                    link = tuple(sorted(int(n) for n in base['frozen_physical_link'].split('-')))
                    blocked = context['scenario']['blocked_arcs']
                    require(blocked and all(tuple(sorted(arc)) == link for arc in blocked), 'Blocked link binding differs')
                    row['Blocked link'] = '-'.join(map(str, link))
                    tables['tableA14'].append(row)
                    if profile == 'MH6':
                        closed = {link, link[::-1]}
                        pool_arcs = [arc for arcs in context['route_arcs'].values() for arc in arcs]
                        pool_arcs += [arc for arcs in context['access_route_arcs'].values() for arc in arcs]
                        require(all(tuple(arc) not in closed for arc in pool_arcs), 'Closed link remains in MH6 route pool')
                        mh6 = {**row, 'components': components,
                               'routes': [{'nodes': context['route_nodes'][r['route']], **r} for r in solution['vehicle_assignments']],
                               'closed_link_absent_from_access_and_hub_route_pools': True,
                               'native_primal_validation': validation,
                               'baseline_flow_comparison': 'Unavailable: the original relaxed-normal solution/context pair is not included in the pinned evidence archive. Cost equality does not establish that the baseline used or avoided the closed link.'}
            audit.append({'profile': profile, 'scenario': scenario, 'run_id': rid,
                          'recorded_result_sha256': record['recorded_result_sha256'],
                          'container_result_sha256': record['container_result_sha256'],
                          'cost_reconciliation': 'PASS', 'native_primal_validation': validation,
                          'objective_reconstruction_residual': components['Access cost'] + components['Inter-hub cost'] - components['Total cost']})
    require(all(len(rows) == 18 for rows in tables.values()), 'Table coverage differs')
    return tables, {'status': 'PASS', 'source': 'Published M2 campaign candidates',
                    'evidence_archive_sha256': document['pack_sha256'],
                    'published_m2_sha256': hashlib.sha256(rows_raw).hexdigest(),
                    'baseline_source': baseline_source, 'artifacts_verified': len(used),
                    'artifact_index_sha256': hashlib.sha256(json.dumps(used, sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
                    'runs': audit, 'mh6_route_blockage': mh6,
                    'cost_tolerance': {'relative': 1e-9, 'absolute': 1e-5},
                    'cost_method': 'Unrounded native primal values times grounded coefficients, matched to the executed model and variable identity. Displayed vehicle quantities alone are insufficient at full precision.',
                    'provider_calls': 0, 'solver_runs': 0, 'candidate_code_executed': False,
                    'scope': 'Hash-bound saved-result extraction and cost reconciliation; not a new solve or optimality proof. Baseline costs/hubs are retained supporting records, not M2 campaign runs. Original scoring-solution provenance qualifications remain.'}


FIELDS = {
    'table8': ['Profile', 'W', 'Ta', 'Th', 'p', 'Total cost', 'Access cost', 'Inter-hub cost', 'Hubs', 'Truck cost', 'Trailer cost', 'Rail cost'],
    'table9': ['Profile', 'Ta', 'Th', 'p', 'Relaxed-normal hubs', 'Failed hub', 'Reoptimised hubs', 'Cost increase (%)'],
    'tableA14': ['Profile', 'Ta', 'Th', 'p', 'Relaxed-normal hubs', 'Blocked link', 'Reoptimised hubs', 'Cost increase (%)'],
}
TITLES = {'table8': 'Table 8. Standard-operation M2 costs and selected hubs.',
          'table9': 'Table 9. Relaxed-normal baseline and M2 hub-failure reoptimisation.',
          'tableA14': 'Table A.14. Relaxed-normal baseline and M2 route-blockage reoptimisation.'}


def display(value, key):
    if key == 'Cost increase (%)':
        text = f'{value:.1f}'
        return '0.0' if text == '-0.0' else text
    if 'cost' in key.lower():
        return f'{value:.1f}'
    return f'{value:g}' if isinstance(value, (int, float)) else str(value)


def reproduce(root, output):
    output = Path(output)
    require(not output.exists(), 'Choose a new output directory')
    tables, audit = collect(root)
    output.mkdir(parents=True)
    markdown = ['# M2 Network Design Results', '', 'Generated from the 54 published M2 candidate runs. Costs are saved feasible incumbents, not exact-optimum claims.', '']
    for name, rows in tables.items():
        with (output / (name + '.csv')).open('x', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader(); writer.writerows(rows)
        fields = FIELDS[name]
        markdown.extend(['## ' + TITLES[name], '', '| ' + ' | '.join(fields) + ' |', '| ' + ' | '.join(['---'] * len(fields)) + ' |'])
        markdown.extend('| ' + ' | '.join(display(row[k], k) for k in fields) + ' |' for row in rows)
        markdown.append('')
        tex = ['\\begin{tabular}{' + 'l' * len(fields) + '}', '\\hline', ' & '.join(k.replace('%', r'\%') for k in fields) + r' \\', r'\hline']
        tex.extend(' & '.join(display(row[k], k) for k in fields) + r' \\' for row in rows)
        tex.extend([r'\hline', r'\end{tabular}'])
        if name == 'tableA14':
            markdown.extend(['Note. MH6 retains the same cost to reported precision after closure of link 1–6.', ''])
            tex.append(r'\par\smallskip\noindent\textit{Note.} MH6 retains the same cost to reported precision after closure of link 1--6.')
        (output / (name + '.tex')).write_text('\n'.join(tex) + '\n', encoding='utf-8')
    markdown.extend(['Costs retain dataset units. Vehicle-type costs partition the inter-hub subtotal. Rounded cells may not sum exactly.', '', 'Disruption cost increases use the saved relaxed-normal objectives, not strict standard-operation costs. Blocked links close both traversal directions; frozen target-selection qualifications remain in the protocol guide.', ''])
    (output / 'TABLES.md').write_text('\n'.join(markdown), encoding='utf-8')
    audit['outputs'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())}
    (output / 'AUDIT.json').write_text(json.dumps(audit, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return audit


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = reproduce(args.repository, args.output)
    print(json.dumps({'status': result['status'], 'runs': len(result['runs']), 'output': str(args.output), 'provider_calls': 0, 'solver_runs': 0}, indent=2))
