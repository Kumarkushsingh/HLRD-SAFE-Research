"""Regenerate paper (31) summaries from saved data; never execute candidate code."""
import argparse
import csv
import hashlib
import html
import io
import json
import math
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[1]


def csv_rows(path):
    return list(csv.DictReader(io.StringIO(path.read_text(encoding='utf-8'))))


def write_csv(path, rows):
    with path.open('x', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(left, right):
    return math.isclose(float(left), float(right), rel_tol=1e-12, abs_tol=1e-9)


def load_inputs(root):
    base = root / 'supplementary/paper31'
    manifest = json.loads((base / 'manifest.json').read_text())
    for row in manifest['files']:
        relative = Path(row['path'])
        require(not relative.is_absolute() and '..' not in relative.parts, 'Unsafe supporting-analysis path')
        path = root / relative
        require(not path.is_symlink(), 'Linked supporting-analysis input')
        raw = path.read_bytes()
        require(len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256'],
                'Supporting-analysis identity changed: ' + row['path'])
    systems = {}
    for system in ('M0', 'M1', 'M2'):
        raw = (root / f'results/published/{system}/{system}.jsonl').read_text()
        rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
        require(len(rows) == 54 and len({r['case_id'] for r in rows}) == 54, 'Campaign coverage differs')
        systems[system] = rows
    return base, systems


def check_objective_records(base, systems):
    records = csv_rows(base / 'paired_objective/objective_quality_162_cells.csv')
    require(len(records) == 162, 'Objective audit coverage differs')
    canonical = {(system, r['instance_id'], r['scenario']): r
                 for system, rows in systems.items() for r in rows}
    seen = set()
    for row in records:
        key = (row['system'], row['profile'], row['scenario'])
        require(key not in seen and key in canonical, 'Unknown or duplicate objective record')
        seen.add(key)
        original = canonical[key]
        require(row['run_id'] == original['run_id'] and row['run_result_sha256'] == original['recorded_result_sha256'],
                'Objective record not bound to published run')
        valid = row['validated_feasible'] == 'True'
        require(valid == (original['validated_feasible'] is True), 'Outcome disagreement')
        if valid:
            require(close(row['candidate_incumbent'], original['objective_value']) and
                    close(row['reference_incumbent'], original['reference_objective']), 'Objective disagreement')
            reference = float(row['reference_incumbent'])
            require(reference != 0, 'Zero reference requires separate percentage handling')
            deviation = 100 * abs(float(row['candidate_incumbent']) - reference) / abs(reference)
            require(close(row['absolute_deviation_percent'], deviation), 'Absolute deviation disagreement')
    require(seen == set(canonical), 'Missing objective record')
    pairs = csv_rows(base / 'paired_objective/matched_pairs_51.csv')
    require(len(pairs) == 51, 'Paired objective coverage differs')
    seen = set()
    for row in pairs:
        key = (row['profile'], row['scenario'])
        require(key not in seen, 'Duplicate paired case')
        seen.add(key)
        for system in ('M1', 'M2'):
            original = canonical[(system, *key)]
            require(original['validated_feasible'] is True and original['run_id'] == row[system.lower() + '_run_id'],
                    'Paired run disagreement')
            require(close(original['objective_value'], row[system.lower() + '_incumbent']) and
                    close(original['reference_objective'], row['reference_incumbent']), 'Paired objective disagreement')
            deviation = 100 * abs(original['objective_value'] - original['reference_objective']) / abs(original['reference_objective'])
            require(close(row[system.lower() + '_absolute_deviation_percent'], deviation), 'Paired deviation disagreement')
        require(close(float(row['m2_absolute_deviation_percent']) - float(row['m1_absolute_deviation_percent']),
                      row['m2_minus_m1_deviation_percentage_points']), 'Paired difference disagreement')
    return pairs


def paired_summary(pairs):
    rows = []
    for view in ('all_shared_eligible', 'exclude_flagged_reference_metadata'):
        eligible = [r for r in pairs if view == 'all_shared_eligible' or r['reference_bound_gap_audit'] == 'consistent']
        for scenario in ('standard', 'hub_failure', 'route_blockage', 'all'):
            group = [r for r in eligible if scenario == 'all' or r['scenario'] == scenario]
            a = [float(r['m1_absolute_deviation_percent']) for r in group]
            b = [float(r['m2_absolute_deviation_percent']) for r in group]
            require(bool(group), 'Empty paired group')
            rows.append({'view': view, 'scenario': scenario, 'eligible_pairs': len(group),
                         'planned_pairs': 54 if scenario == 'all' else 18,
                         'm1_mean_percent': statistics.mean(a), 'm2_mean_percent': statistics.mean(b),
                         'm1_sample_sd_percent': statistics.stdev(a) if len(a) > 1 else None,
                         'm2_sample_sd_percent': statistics.stdev(b) if len(b) > 1 else None,
                         'mean_m2_minus_m1_pp': statistics.mean(y - x for x, y in zip(a, b))})
    return rows


def builder_summary(base):
    rows = []
    for profile in ('MH9', 'MH11'):
        data = json.loads((base / f'matched_builders/comparator_{profile}.json').read_text())
        for builder, trials in data['trials'].items():
            require(len(trials) == 5 and all(t['primal_validation']['status'] == 'PASS' for t in trials),
                    'Recorded builder trial coverage/status differs')
            fields = {'construction_seconds': 'build_wall_s', 'solve_seconds': 'solve_wall_s',
                      'incumbent': 'incumbent', 'achieved_gap_percent': 'achieved_gap'}
            row = {'profile': profile, 'builder': builder, 'measured_trials': len(trials)}
            for output, field in fields.items():
                row[output] = statistics.median(t[field] for t in trials) * (100 if output.endswith('percent') else 1)
            recorded = data['summary'][builder]
            require(close(row['construction_seconds'], recorded['median_build_wall_s']) and
                    close(row['solve_seconds'], recorded['median_solve_wall_s']) and
                    close(row['incumbent'], recorded['median_incumbent']) and
                    close(row['achieved_gap_percent'], 100 * recorded['median_achieved_gap']),
                    'Recorded builder medians disagree with trials')
            rows.append(row)
    return rows


def route_summary(base):
    rows = csv_rows(base / 'route_blockage/profiles.csv')
    require(len(rows) == 18 and len({r['profile'] for r in rows}) == 18, 'Blockage profile coverage differs')
    result = []
    for row in rows:
        baseline = float(row['relaxed_normal_objective'])
        delta = 100 * (float(row['blockage_reference_objective']) - baseline) / baseline
        require(close(delta, row['cost_increase_percent']), 'Blockage cost ratio differs')
        result.append({'profile': row['profile'], 'relaxed_normal_hubs': row['reported_relaxed_normal_hubs'],
                       'blocked_link': row['frozen_physical_link'], 'reoptimised_hubs': row['blockage_reference_hubs'],
                       'cost_increase_percent': delta})
    return result


def chart(path, title, rows, value_key):
    """New descriptive rendering; does not claim pixel identity with manuscript art."""
    values = [r[value_key] for r in rows if r[value_key] is not None]
    maximum = max(values, default=0) or 1
    height = 95 + 35 * len(rows)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" viewBox="0 0 1000 {height}">',
           '<rect width="100%" height="100%" fill="white"/>',
           '<g font-family="sans-serif" font-size="13" fill="#162e40">',
           f'<text x="20" y="25" font-size="18">{html.escape(title)}</text>']
    for i, row in enumerate(rows):
        y = 55 + i * 35
        value = row[value_key]
        text = 'N/A' if value is None else f'{value:.6g}'
        width = 0 if value is None else 450 * value / maximum
        label = html.escape(row['system'] + ' / ' + row['scenario'])
        available = row['fcvr_available_records'] if value_key == 'terminal_fcvr_recorded_mean_percent' else row['eligible_records']
        svg.extend([f'<text x="20" y="{y+16}">{label}</text>',
                    f'<rect x="270" y="{y}" width="{width}" height="22" fill="#26748d"/>',
                    f'<text x="740" y="{y+16}">{text} (n={available}/18)</text>'])
    svg.extend([f'<text x="20" y="{height-12}">Saved-record reproduction; percentages. See CSV for full precision and scope.</text>', '</g></svg>'])
    path.write_text('\n'.join(svg) + '\n', encoding='utf-8')


def reproduce(root, output):
    root, output = Path(root).resolve(), Path(output)
    require(not output.exists(), 'Choose a new output directory')
    base, systems = load_inputs(root)
    pairs = check_objective_records(base, systems)
    paired = paired_summary(pairs)
    builders, routes = builder_summary(base), route_summary(base)
    require(next(r for r in paired if r['view'] != 'all_shared_eligible' and r['scenario'] == 'all')['eligible_pairs'] == 44,
            'Reference-flag sensitivity count differs')
    output.mkdir(parents=True)
    write_csv(output / 'table11_paired_objectives.csv', paired)
    write_csv(output / 'table13_saved_builder_medians.csv', builders)
    write_csv(output / 'tableA14_blockage_costs.csv', routes)
    stage_rows, resources, metrics = [], [], []
    for system, records in systems.items():
        stages = {'formulation_generated': sum(r.get('initial_semantic_status') is not None for r in records),
                  'final_formulation_pass': sum(r.get('final_semantic_status') == 'PASS' and r.get('final_structural_status') == 'PASS' for r in records),
                  'code_generation_reached': sum(r.get('code_validation_status') not in (None, 'NOT_RUN') for r in records),
                  'final_code_pass': sum(r.get('code_validation_status') == 'PASS' for r in records),
                  'solver_reached': sum(r.get('solver_status') not in (None, 'NOT_RUN') for r in records),
                  'solution_validation_pass': sum(r.get('solution_validation_status') == 'PASS' for r in records)}
        stage_rows.extend({'system': system, 'stage': stage, 'records': count, 'planned': 54} for stage, count in stages.items())
        for scenario in ('standard', 'hub_failure', 'route_blockage'):
            group = [r for r in records if r['scenario'] == scenario]
            require(len(group) == 18, 'Scenario denominator differs')
            deviations = [100 * abs(r['objective_value'] - r['reference_objective']) / abs(r['reference_objective'])
                          for r in group if r.get('validated_feasible') is True and r.get('reference_objective') not in (None, 0)]
            fcvr = [r['final_atomic_cvr_percent'] for r in group if r.get('final_atomic_cvr_percent') is not None]
            metrics.append({'system': system, 'scenario': scenario, 'planned_records': 18,
                            'eligible_records': len(deviations),
                            'validated_feasible_percent': 100 * sum(r['validated_feasible'] is True for r in group) / 18,
                            'mean_absolute_deviation_percent': statistics.mean(deviations) if deviations else None,
                            'sample_sd_deviation_percent': statistics.stdev(deviations) if len(deviations) > 1 else None,
                            'terminal_fcvr_recorded_mean_percent': statistics.mean(fcvr) if fcvr else None,
                            'fcvr_available_records': len(fcvr)})
    for guided, scenario in [(False, 'standard'), (False, 'hub_failure'), (False, 'route_blockage'), (True, 'standard')]:
        group = [r for r in systems['M2'] if r['scenario'] == scenario and bool(r.get('human_guided_formulation_repairs')) == guided]
        row = {'intervention': 'guided_repair' if guided else 'approval_only', 'scenario': scenario, 'runs': len(group)}
        for key in ('runtime_seconds', 'input_tokens', 'output_tokens', 'total_tokens'):
            measured = [r[key] for r in group if r.get(key) is not None]
            row['measured_' + key] = len(measured)
            row['mean_' + key] = statistics.mean(measured) if measured else None
        resources.append(row)
    write_csv(output / 'table10_stage_counts.csv', stage_rows)
    write_csv(output / 'table12_resources.csv', resources)
    write_csv(output / 'figures5_6_7_source.csv', metrics)
    chart(output / 'figure5_terminal_recorded_fcvr.svg', 'Terminal recorded formulation check-failure rate (%)', metrics, 'terminal_fcvr_recorded_mean_percent')
    chart(output / 'figure6_absolute_reference_deviation.svg', 'Absolute reference-objective deviation (%)', metrics, 'mean_absolute_deviation_percent')
    chart(output / 'figure7_validated_feasible.svg', 'Validated Feasible-Model Rate (%)', metrics, 'validated_feasible_percent')
    report = {'status': 'PASS', 'provider_calls': 0, 'solver_runs': 0, 'candidate_code_executed': False,
              'scope': 'Saved-data arithmetic and identity checks; new descriptive plots, not pixel-identical manuscript figures.',
              'limitations': ['FCVR uses saved terminal percentage fields; frozen atomic counts are not reconstructed here.',
                             'Paired manifest identity is recorded in the supplied audit; this script does not reopen every grounded input.',
                             'Builder medians and recorded validation statuses are replayed; models are not built or solved.',
                             'Original blockage scoring-solution identity remains unresolved; frozen targets are not changed.'],
              'files': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir()) if p.is_file()}}
    (output / 'REPRODUCTION_REPORT.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(reproduce(args.repository, args.output), indent=2))
