"""Reproduce supplementary M0/M1 endpoint tables from canonical saved records."""
import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ('standard', 'hub_failure', 'route_blockage')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def records(root, system):
    path = root / 'results/published' / system / (system + '.jsonl')
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    require(len(rows) == 54 and len({r['case_id'] for r in rows}) == 54, 'Campaign coverage differs')
    require({(r['instance_id'], r['scenario']) for r in rows} ==
            {(f'MH{i}', s) for i in range(1, 19) for s in SCENARIOS}, 'Profile-scenario coverage differs')
    return sorted(rows, key=lambda r: (int(r['instance_id'][2:]), SCENARIOS.index(r['scenario'])))


def collect(root):
    s4, s7 = [], []
    for r in records(root, 'M0'):
        require(r['formulation_repairs'] == r['code_repairs'] == 0 and not r['validated_feasible'] and
                r['initial_atomic_cvr_percent'] == r['final_atomic_cvr_percent'] and
                r['failure_classification'] == 'invalid_formulation', 'M0 outcome differs')
        s4.append({'Case': r['instance_id'], 'Scenario': r['scenario_label'], 'FCVR (%)': r['final_atomic_cvr_percent'],
                   'Final outcome': 'Invalid formulation', 'Validated feasible': 'No',
                   'Runtime (s)': r['runtime_seconds'], 'Total tokens': r['total_tokens'], 'Run ID': r['run_id']})
    for r in records(root, 'M1'):
        deviation = None
        if r['validated_feasible']:
            reference = r['reference_objective']
            require(reference not in (None, 0) and r['objective_value'] is not None, 'Missing comparable objective')
            deviation = 100 * abs(r['objective_value'] - reference) / abs(reference)
            require(math.isclose(deviation, r['objective_gap_percent'], rel_tol=1e-9, abs_tol=1e-6), 'Reference deviation differs')
            if deviation == 0:
                deviation = 0
        s7.append({'Case': r['instance_id'], 'Scenario': r['scenario_label'], 'Solver status': r['solver_status'],
                   'Solution validation': r['solution_validation_status'],
                   'Validated feasible': 'Yes' if r['validated_feasible'] else 'No',
                   'Objective value': r['objective_value'], 'Reference objective': r['reference_objective'],
                   'Deviation (%)': deviation, 'Run ID': r['run_id']})
    return {'tableS4': s4, 'tableS7': s7}


def shown(value, key):
    if value is None:
        return '—'
    if key == 'Total tokens':
        return f'{value:,}'
    if isinstance(value, (int, float)):
        text = f'{value:.1f}'
        return '0.0' if text == '-0.0' else text
    return str(value)


def tex(value):
    return str(value).replace('%', r'\%').replace('_', r'\_').replace('&', r'\&').replace('—', '--')


def reproduce(root, output):
    output = Path(output)
    require(not output.exists(), 'Choose a new output directory')
    tables = collect(Path(root).resolve())
    output.mkdir(parents=True)
    titles = {'tableS4': 'Table S4. Standalone LLM (M0) Formulation Outcomes and Recorded Computational Cost',
              'tableS7': 'Table S7. M1 Solver Outcomes and Final Validation'}
    notes = {
        'tableS4': 'FCVR is measured on the unrepaired formulation; initial and final values coincide. All 54 recorded attempts terminate with the invalid-formulation classification. No formulation or code repairs were performed. Runtime and tokens cover each recorded attempt through termination. MH1 was previously used for development and qualification.',
        'tableS7': 'Deviation is 100 × |objective − reference objective| / |reference objective|. NOT_RUN denotes an unreached solver or solution-validation stage; a dash denotes an unavailable value. Costs and percentages use one decimal for presentation. Small nonzero deviations can display as 0.0%; CSV data retain full precision. OPTIMAL is subject to recorded solver tolerances.'}
    markdown = ['# M0 and M1 Supplementary Results', '']
    for name, rows in tables.items():
        keys = [key for key in rows[0] if key != 'Run ID']
        with (output / (name + '.csv')).open('x', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        markdown.extend(['## ' + titles[name], '', '| ' + ' | '.join(keys) + ' |',
                         '| ' + ' | '.join(['---'] * len(keys)) + ' |'])
        markdown.extend('| ' + ' | '.join(shown(r[k], k) for k in keys) + ' |' for r in rows)
        markdown.extend(['', notes[name], ''])
        lines = [r'\begin{longtable}{' + 'l' * len(keys) + '}', r'\hline',
                 ' & '.join(tex(k) for k in keys) + r' \\', r'\hline', r'\endhead']
        lines.extend(' & '.join(tex(shown(r[k], k)) for k in keys) + r' \\' for r in rows)
        lines.extend([r'\hline', r'\end{longtable}', ''])
        (output / (name + '.tex')).write_text('\n'.join(lines), encoding='utf-8')
    (output / 'TABLES.md').write_text('\n'.join(markdown), encoding='utf-8')
    return {'status': 'PASS', 'M0_records': 54, 'M1_records': 54, 'provider_calls': 0, 'solver_runs': 0}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(reproduce(args.repository, args.output), indent=2))
