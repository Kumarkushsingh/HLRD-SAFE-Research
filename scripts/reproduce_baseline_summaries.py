"""Reproduce supplementary M0/M1 endpoint tables from canonical saved records."""
import argparse
import csv
import hashlib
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
    if key in ('Formulation repairs used', 'Code repairs used'):
        return str(value)
    if isinstance(value, (int, float)):
        places = 2
        text = f'{value:.{places}f}'
        return f'{0:.{places}f}' if text.startswith('-') and float(text) == 0 else text
    return str(value)


PUBLICATION_COLUMNS = ('Objective value', 'Reference objective', 'Deviation (%)')


def write_csv(output, name, rows, publication=False, publication_columns=PUBLICATION_COLUMNS):
    def write(filename, data):
        with (output / filename).open('x', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
    if publication:
        write(name + '_full_precision.csv', rows)
        displayed = [{k: shown(v, k) if k in publication_columns and v is not None else v
                      for k, v in row.items()} for row in rows]
        write(name + '.csv', displayed)
    else:
        write(name + '.csv', rows)


def tex(value):
    return str(value).replace('%', r'\%').replace('_', r'\_').replace('&', r'\&').replace('—', '--')


def reproduce(root, output, with_history=False):
    root = Path(root).resolve()
    output = Path(output)
    require(not output.exists(), 'Choose a new output directory')
    tables = collect(root)
    audit = {'status': 'PASS', 'scope': 'Canonical saved endpoint summaries; no archive replay.',
             'provider_calls': 0, 'solver_runs': 0,
             'canonical_sha256': {system: hashlib.sha256((root / f'results/published/{system}/{system}.jsonl').read_bytes()).hexdigest()
                                  for system in ('M0', 'M1')}}
    if with_history:
        from m1_history import collect_history
        s5, s6, audit = collect_history(root, {s: records(root, s) for s in ('M0', 'M1')})
        tables = {'tableS4': tables['tableS4'], 'tableS5': s5, 'tableS6': s6, 'tableS7': tables['tableS7']}
    output.mkdir(parents=True)
    titles = {'tableS4': 'Table S4. Standalone LLM (M0) Formulation Outcomes and Recorded Computational Cost',
              'tableS5': 'Table S5. M1 Formulation Verification and Repair Progression',
              'tableS6': 'Table S6. M1 Code-generation and Repair Progression',
              'tableS7': 'Table S7. M1 Solver Outcomes and Final Validation'}
    notes = {
        'tableS4': 'FCVR is measured on the unrepaired formulation; initial and final values coincide. All 54 recorded attempts terminate with the invalid-formulation classification. No formulation or code repairs were performed. Runtime and tokens cover each recorded attempt through termination. MH1 was previously used for development and qualification.',
        'tableS5': 'FCVR is reconstructed from required failed plus non-evaluable atomic checks, using frozen denominators of 60 (standard), 62 (hub failure) and 61 (route blockage). Each required check is counted once. A dash marks an unattempted repair. Rows follow the final published M1 run identities, including the three corrective executions; earlier histories are not spliced into those rows. Separate full-precision CSVs retain source values; display uses two decimals.',
        'tableS6': 'Entries give the saved code-validation status and failed-check count. A code-validation PASS can precede a downstream failure and another repair. Dashes mark stages not reached or repairs not attempted. Accepted candidates are bound to saved validation reports and executed-code identities. These are saved report checks, not a fresh code-validator execution.',
        'tableS7': 'Deviation is 100 × |objective − reference objective| / |reference objective|. NOT_RUN denotes an unreached solver or solution-validation stage; a dash denotes an unavailable value. Objective values, reference objectives and deviations use two decimal places. Small nonzero deviations can display as 0.00%; the separate full-precision CSV retains unrounded values. OPTIMAL is subject to recorded solver tolerances.'}
    markdown = ['# M0 and M1 Supplementary Results', '']
    for name, rows in tables.items():
        keys = [key for key in rows[0] if key != 'Run ID']
        write_csv(output, name, rows, publication=name != 'tableS6',
                  publication_columns=tuple(k for k in keys if k.endswith('(%)') or k == 'Runtime (s)' or k in PUBLICATION_COLUMNS))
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
    audit['outputs'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())}
    (output / 'AUDIT.json').write_text(json.dumps(audit, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return {'status': 'PASS', 'M0_records': 54, 'M1_records': 54, 'with_history': with_history,
            'tables': list(tables), 'provider_calls': 0, 'solver_runs': 0}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--with-history', action='store_true', help='Verify retained archive stages and export Tables S4-S7.')
    args = parser.parse_args()
    print(json.dumps(reproduce(args.repository, args.output, args.with_history), indent=2))
