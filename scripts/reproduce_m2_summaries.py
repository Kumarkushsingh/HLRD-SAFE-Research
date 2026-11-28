"""Export saved M2 formulation/HITL progression, code stages and solver results."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from reproduce_baseline_summaries import ROOT, records, tex, require
from m2_history import collect_history


def present(value, key):
    if value is None:
        return '—'
    if key == 'Total tokens':
        return f'{value:,}'
    if key.endswith('repairs used') or key == 'Code repairs (final path)':
        return str(value)
    if isinstance(value, (int, float)):
        text = f'{value:.2f}'
        return '0.00' if text == '-0.00' else text
    return str(value)


def reproduce(root, output):
    root, output = Path(root).resolve(), Path(output)
    require(not output.exists(), 'Choose a new output directory')
    tables, audit = collect_history(root, records(root, 'M2'))
    output.mkdir(parents=True)
    titles = {'tableS8': 'Table S8. M2 Formulation Verification and HITL Progression',
              'tableS9': 'Table S9. M2 Code-generation and Repair Progression',
              'tableS10': 'Table S10. M2 Solver Outcomes and Computational Cost'}
    notes = {'tableS8': 'FCVR counts failed or non-evaluable required checks against the frozen scenario denominator. Approval denotes no human-guided repair; Repair requested denotes guidance followed by repair and final approval. Each stage shows its final recorded verification outcome. A dash marks an unattempted stage.',
             'tableS9': 'Entries give saved deterministic code-validation status and failed-check count. Invalid JSON and Hash mismatch denote rejection before validation. A validation PASS does not by itself establish final executable acceptance. Stages and repair counts follow the final accepted path; a dash marks a stage outside that path.',
             'tableS10': 'Deviation is 100 × |objective − reference objective| / |reference objective|. Runtime is the recorded workflow time, not native solver time. All 54 cases were validated feasible. Display uses two decimal places; full-precision CSVs retain small nonzero deviations. OPTIMAL is subject to recorded solver tolerances.'}
    lines = ['# M2 Supplementary Results', '']
    for name, rows in tables.items():
        keys = [k for k in rows[0] if k != 'Run ID']
        with (output / (name + '.csv')).open('x', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
        lines.extend(['## ' + titles[name], '', '| ' + ' | '.join(keys) + ' |', '| ' + ' | '.join(['---'] * len(keys)) + ' |'])
        lines.extend('| ' + ' | '.join(present(row[k], k) for k in keys) + ' |' for row in rows)
        lines.extend(['', notes[name], ''])
        latex = [r'\begin{longtable}{' + 'l' * len(keys) + '}', r'\hline',
                 ' & '.join(tex(k) for k in keys) + r' \\', r'\hline', r'\endhead']
        latex.extend(' & '.join(tex(present(row[k], k)) for k in keys) + r' \\' for row in rows)
        latex.extend([r'\hline', r'\end{longtable}', ''])
        (output / (name + '.tex')).write_text('\n'.join(latex), encoding='utf-8')
    (output / 'M2_TABLES.md').write_text('\n'.join(lines), encoding='utf-8')
    audit['outputs'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.iterdir())}
    (output / 'M2_AUDIT.json').write_text(json.dumps(audit, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return {'status': 'PASS', 'M2_records': len(audit['runs']), 'tables': list(tables), 'artifacts_verified': audit['artifacts_verified'],
            'provider_calls': 0, 'solver_runs': 0}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--repository', type=Path, default=ROOT); p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(); print(json.dumps(reproduce(a.repository, a.output), indent=2))
