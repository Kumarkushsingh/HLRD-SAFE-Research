"""Regenerate descriptive tables and an SVG from frozen result records."""
import csv
import json
from pathlib import Path
from .registry import load_results, data_root

FIELDS=['case_id','run_id','instance_id','scenario','status','validated_feasible','solver_status','solution_validation_status','objective_value','reference_objective','objective_gap_percent','runtime_seconds','input_tokens','output_tokens','total_tokens','formulation_repairs','human_guided_formulation_repairs','code_repairs','recorded_execution_release','recorded_result_sha256']

def write_csv(path,rows,fields):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)

def reproduce(destination):
    out=Path(destination)
    if out.exists():raise ValueError('DESTINATION_EXISTS: preserve previous outputs or choose a new directory')
    out.mkdir(parents=True)
    summary=[];scenarios=[]
    for name,system,view in [('M0','M0',None),('M1_original','M1','original'),('M1_reconciled','M1','reconciled'),('M2','M2',None)]:
        rows=load_results(system,view)
        write_csv(out/(name+'_cases.csv'),rows,FIELDS)
        passed=sum(r.get('validated_feasible') is True for r in rows)
        summary.append(dict(system=system,view=name,cases=len(rows),validated_feasible=passed,failed=len(rows)-passed,validated_feasible_percent=round(100*passed/len(rows),6)))
        for scenario in sorted({r['scenario'] for r in rows}):
            subset=[r for r in rows if r['scenario']==scenario]
            scenarios.append(dict(view=name,scenario=scenario,cases=len(subset),validated_feasible=sum(r.get('validated_feasible') is True for r in subset)))
    write_csv(out/'system_summary.csv',summary,list(summary[0]))
    write_csv(out/'scenario_summary.csv',scenarios,list(scenarios[0]))
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="320" viewBox="0 0 760 320"><rect width="760" height="320" fill="white"/><g font-family="sans-serif" fill="#152b40"><text x="24" y="30" font-size="19">HLRD-SAFE: recorded validated-feasible outcomes</text><text x="24" y="55" font-size="12">Original and reconciled M1 are distinct reporting views; 54 cases per view.</text>']
    for i,row in enumerate(summary):
        y=82+i*48
        svg.extend([f'<text x="24" y="{y+19}" font-size="13">{row["view"]}</text>',f'<rect x="170" y="{y}" width="480" height="28" fill="#e8eef2"/>',f'<rect x="170" y="{y}" width="{480*row["validated_feasible"]/54}" height="28" fill="#286c83"/>',f'<text x="665" y="{y+19}" font-size="13">{row["validated_feasible"]}/54</text>'])
    svg.append('<text x="24" y="301" font-size="11">Descriptive comparison; acceptance-policy differences also affect M1–M2 interpretation.</text></g></svg>')
    (out/'validated_feasible.svg').write_text(''.join(svg),encoding='utf-8')
    for name in ('branches.csv','paired_comparisons.json','status.json','adjudicated_branches.csv','adjudications.jsonl','mathematical_assessment_summary.csv','mathematical_assessment_summary.json','adjudication_provenance.json'):
        (out/('ablation_'+name)).write_bytes(data_root().joinpath('ablation/'+name).read_bytes())
    raw_source = data_root().joinpath('ablation/adjudications')
    raw_output = out / 'ablation_adjudications'
    raw_output.mkdir()
    for source in sorted(raw_source.iterdir(), key=lambda item: item.name):
        if source.is_file() and source.suffix == '.json':
            (raw_output / source.name).write_bytes(source.read_bytes())
    (out / 'README.md').write_bytes(
        b'Regenerated from preserved records; no optimizer or provider was called.\n'
        b'M1 reconciled includes three S4 replacements. M2 includes 30 carried results.\n'
        b'Ablation: branches.csv is the immutable pre-assessment export; adjudicated_branches.csv links completed author verdicts.\n'
        b'The 58 original sealed assessment JSON files and their archive provenance are included under ablation_adjudications/.\n'
        b'ablation_status.json is the historical pre-adjudication snapshot; ablation_mathematical_assessment_summary.json is the completed assessment summary.\n'
        b'The assessments are not independent and do not evaluate solver feasibility.\n'
        b'Original numeric values are retained; this is descriptive regeneration, not fresh replication.\n'
    )
    return dict(status='PASS',output=str(out.resolve()),summary=summary,provider_calls=0,solver_runs=0)
