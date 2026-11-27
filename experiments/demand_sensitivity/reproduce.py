"""Audit saved sensitivity evidence without executing generated code or solving."""
import ast,csv,hashlib,importlib.util,json,math,stat,sys,zipfile
from collections import Counter
from pathlib import Path,PurePosixPath
sha=lambda b:hashlib.sha256(b).hexdigest()
stable=lambda x:sha(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())
import argparse
ROOT=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--evidence',type=Path,default=ROOT/'selected-evidence.zip')
args=parser.parse_args()
manifest=json.loads((ROOT/'MANIFEST.json').read_text())
for name,expected in manifest['files'].items():
 p=ROOT/name
 if not p.is_file() or p.is_symlink() or sha(p.read_bytes())!=expected:
  raise ValueError('Study asset checksum mismatch: '+name)
archive=args.evidence
if sha(archive.read_bytes())!=manifest['files']['selected-evidence.zip']:
 raise ValueError('Evidence archive identity differs')
out=args.output
out.mkdir(parents=True,exist_ok=False)
z=zipfile.ZipFile(archive);names=z.namelist();read=lambda p:json.loads(z.read(p))
idx=read('QUALIFICATION_INDEX.json')
assert z.testzip() is None and len(names)==len(set(names))
assert set(names)=={x['path'] for x in idx['files']}|{'QUALIFICATION_INDEX.json'}
for i in z.infolist():
 p=PurePosixPath(i.filename)
 assert not p.is_absolute() and '..' not in p.parts and not stat.S_ISLNK(i.external_attr>>16)
for row in idx['files']:
 b=z.read(row['path']);assert sha(b)==row['sha256'] and len(b)==row['bytes']
source_files=0
for name in names:
 if name.startswith('qualifications/') and name.endswith('/backend_qualification.json'):
  q=read(name);expected=PurePosixPath(name).parent.name
  assert sha(z.read(name))==expected and q['status']=='PASS'
  body=dict(q);inner=body.pop('qualification_sha256');assert stable(body)==inner
  manifest=read(str(PurePosixPath(name).parent/'source_manifest.json'))
  tree=[dict(path=k,**manifest['files'][k]) for k in sorted(manifest['files'])]
  assert stable(tree)==manifest['tree_sha256']==q['binding']['source_tree_sha256']
for rec in idx['records']:
 base='runs/'+rec['run_id']+'/'
 identity=read(base+'reviewer96_run.json');result=read(base+'run_result.json')
 assert sha(z.read(base+'run_spec.json'))==identity['spec_sha256']==rec['run_spec_sha256']
 assert sha(z.read(base+'run_result.json'))==rec['run_result_sha256']
 assert identity['included_in_published_results'] is False
 for item in rec['candidate_source_inventory']['available']:
  assert sha(z.read(base+item['path']))==item['sha256'];source_files+=1
 assert not rec['candidate_source_inventory']['missing_referenced_sources']
reviews=0;unavailable_reviews=0
for name in names:
 if not name.endswith('/COMPLETE_MANIFEST.json'):continue
 m=read(name);parent=str(PurePosixPath(name).parent)
 assert m['status'] in ('COMPILED','UNAVAILABLE')
 for file,h in m['immutable_outputs'].items():assert sha(z.read(parent+'/'+file))==h
 if m['status']=='COMPILED':
  assert m['pdf_sha256']==m['immutable_outputs']['COMPLETE_DOSSIER.pdf'];reviews+=1
 else:unavailable_reviews+=1

def decode(x):
 if isinstance(x,list):return [decode(v) for v in x]
 if not isinstance(x,dict):return x
 t=x.get('__hlrd_transport_type__')
 if t=='mapping':return {decode(k):decode(v) for k,v in x['items']}
 if t=='tuple':return tuple(decode(v) for v in x['items'])
 if t=='set':return set(decode(v) for v in x['items'])
 if t=='string':return str(x.get('value',''))
 return {k:decode(v) for k,v in x.items()}
validator_path=ROOT/'archived_residual_validator.py'
loader=importlib.util.spec_from_file_location('trusted_residual_validator',validator_path)
validator=importlib.util.module_from_spec(loader);loader.loader.exec_module(validator)
SELECTED_RUNS={50: 'reviewer96_m2_20261127T102446Z_d257056b5c', 75: 'reviewer96_m2_20261127T102446Z_6afaf69e67', 100: 'reviewer96_m2_20261127T102446Z_124eabb0c8', 125: 'reviewer96_m2_20261127T102446Z_71afcf2cfe', 150: 'reviewer96_m2_20261127T201340Z_94bd072592'}
rows=[];details=[];shares=None
for rec in idx['records']:
 rid=rec['run_id'];base='runs/'+rid+'/'
 spec=read(base+'run_spec.json')
 if rid not in SELECTED_RUNS.values():continue
 assert SELECTED_RUNS[spec['instance']['W']]==rid
 identity=read(base+'reviewer96_run.json');r=read(base+'run_result.json');s=read(base+'state/'+rid+'.json')
 w=spec['instance']['W']
 assert spec['instance']['p']==3 and spec['instance']['T_a']==7 and spec['instance']['T_h']==11
 assert spec['configuration']=='hlrd_safe_agentic' and spec['scenario']=='standard'
 assert spec['repair_budget']['code_repairs']==3 and r['status']=='PASS' and r['validated_feasible']
 sm=read('qualifications/'+identity['qualification_sha256']+'/source_manifest.json')
 assert sm['files']['src/hlrd_safe/validation/solution_validation_report.py']['sha256']==sha(validator_path.read_bytes())
 solution=s['solution']
 context_path=next(n for n in names if n.startswith(base) and n.endswith('/replay_input/solver_context.json'))
 ctx=decode(read(context_path))
 assert len(ctx['w'])==90 and math.isclose(sum(ctx['w'].values()),w,abs_tol=1e-9)
 normalized={str(k):v/w for k,v in ctx['w'].items()}
 if shares:
  assert normalized.keys()==shares.keys()
  assert all(math.isclose(normalized[k],shares[k],rel_tol=1e-12,abs_tol=1e-14) for k in shares)
 shares=normalized
 replay=validator.build_residual_validation_report(solution,ctx)
 assert replay['status']=='PASS' and replay['aggregate']['total_constraint_families']==13
 accepted=r['generated_solver_sha256']
 code_path=base+'artifacts/codegen/generated_solver.py'
 assert sha(z.read(code_path))==accepted==s['generated_solver_sha256']
 binding=r['terminal_stage_evidence']['solver_execution']['container_result_binding']
 assert binding['generated_solver_sha256']==accepted
 result_path=next(n for n in names if n.startswith(base) and n.endswith('/container_result.json') and sha(z.read(n))==binding['sha256'])
 payload=read(result_path)
 assert payload['solution']==solution and payload['model_sha256']==binding['model_sha256']
 formhash=stable(s['formulation'])
 for k in ('active_formulation_sha256','semantic_verified_formulation_sha256','structural_verified_formulation_sha256','approved_formulation_hash'):assert s[k]==formhash
 receipts=[read(n) for n in names if n.startswith(base+'questionnaire_records/')]
 assert len(receipts)==1
 receipt=receipts[0]
 decision_path=next(n for n in names if n.startswith('reviews/') and n.endswith('/'+Path(receipt['file']).name))
 mp=str(PurePosixPath(decision_path).parent/'COMPLETE_MANIFEST.json');m=read(mp)
 assert sha(z.read(decision_path))==receipt['file_sha256'] and sha(z.read(mp))==receipt['manifest_sha256']
 assert m['identity']['formulation_sha256']==formhash and m['identity']['state_sha256']==receipt['state_sha256']
 decision=read(decision_path)
 assert decision['expert_decision']=='APPROVED' and decision['reviewed_at']==s['hitl_decision']['reviewed_at']
 access=sum(ctx['c_rho'][rho] for rho in solution['selected_access_routes'])
 allocations=solution['vehicle_assignments'];types=Counter();costs=Counter()
 assert len({(a['vehicle'],a['route']) for a in allocations})==len(allocations)
 for a in allocations:
  n=a['count'];assert n>=0 and math.isclose(n,round(n),abs_tol=1e-5)
  if 'vehicle_counts' in solution:
   assert n==solution['vehicle_counts'][a['vehicle']+','+a['route']]
  types[a['vehicle']]+=n;costs[a['vehicle']]+=n*ctx['c_v_pi'][(a['vehicle'],a['route'])]
 inter=sum(costs.values());total=access+inter
 assert math.isclose(total,solution['objective_value'],rel_tol=1e-9,abs_tol=1e-5)
 recorded=solution['objective_breakdown']['hub_route_vehicle_cost']
 breakdown_ok=math.isclose(recorded,inter,rel_tol=1e-9,abs_tol=1e-5)
 assert breakdown_ok
 assert math.isclose(solution['objective_breakdown']['access_route_selection_cost'],access,rel_tol=1e-9,abs_tol=1e-5)
 security=(s.get('code_execution_report') or {}).get('security') or {}
 # Native attributes retained inside execution evidence; locate recursively without executing code.
 def native(v):
  if isinstance(v,dict):
   if isinstance(v.get('native_solver_attributes'),dict):return v['native_solver_attributes']
   for child in v.values():
    x=native(child)
    if x:return x
  elif isinstance(v,list):
   for child in v:
    x=native(child)
    if x:return x
  return None
 attrs=native(r) or native(s)
 assert attrs and math.isclose(attrs['ObjVal'],total,abs_tol=1e-5)
 row={'W':w,'p':3,'Ta':7,'Th':11,'total_cost':total,'access_cost':access,'inter_hub_cost':inter,
      'truck_cost':costs['truck'],'trailer_cost':costs['trailer'],'rail_cost':costs['freight_train'],
      'fleet':sum(types.values()),'trucks':types['truck'],'trailers':types['trailer'],'freight_trains':types['freight_train'],
      'hubs':','.join(map(str,solution['selected_hubs'])),'native_runtime_seconds':attrs['Runtime'],
      'achieved_gap_percent':100*attrs['MIPGap'],'recorded_subtotal':recorded,
      'original_breakdown_consistent':breakdown_ok,'derived_objective_reconciliation':'PASS',
      'saved_primal_replay':'PASS','run_id':rid}
 rows.append(row)
 details.append({'row':row,'source_run_spec_sha256':identity['spec_sha256'],
   'solution_sha256':stable(solution),'context_sha256':sha(z.read(context_path)),
   'container_result_sha256':binding['sha256'],'accepted_code_sha256':accepted,
   'approved_formulation_sha256':formhash,'approval_decision_sha256':receipt['file_sha256'],
   'review_pdf_sha256':m['pdf_sha256'],'primal_replay':replay,
   'original_objective_breakdown':solution['objective_breakdown'],
   'derived_cost_breakdown':dict(access=access,inter_hub=inter,total=total,vehicle_types=dict(costs)),
   'fleet_by_type':dict(types),'derivation_note':'Count-weighted reconstruction from saved context and solution. Original evidence is unchanged.'})
rows.sort(key=lambda r:r['W']);details.sort(key=lambda r:r['row']['W'])
assert [r['W'] for r in rows]==[50,75,100,125,150]
report={'audit_status':'PASS','archive_sha256':sha(archive.read_bytes()),
        'indexed_files_verified':len(idx['files']),'run_records':len(idx['records']),'compiled_review_bundles_verified':reviews,
        'preserved_unavailable_review_attempts':unavailable_reviews,'retained_sources_verified':source_files,'missing_referenced_sources':0,'sensitivity_runs':details,
        'selected_runs':SELECTED_RUNS,
        'selection_note':'Final five-point series uses the four original W=50..125 runs and the explicitly identified W=150 replacement. Prior W=150 attempt is retained outside the primary series.',
        'limitation':'Saved-primal residual replay checks 13 feasibility families. It does not independently rerun every formulation/code gate, solve the MILP or certify global optimality. Diagnostic subtotal arithmetic is checked separately.',
        'provider_calls':0,'solver_runs':0,'generated_code_executed':False,'original_evidence_modified':False,'source_export_sha256':idx['source_archive_sha256'],'published_results_modified':False}
# Deterministic SVG from recomputed rows, without importing plotting libraries.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="360" viewBox="0 0 900 360">',
     '<rect width="900" height="360" fill="white"/>',
     '<text x="450" y="25" text-anchor="middle" font-size="16">M2 demand sensitivity: p=3, Ta=7 h, Th=11 h</text>']
for left,key,maximum,title in [(65,'total_cost',21000,'Transportation cost (dataset units)'),(515,'fleet',10,'Allocated inter-hub vehicles')]:
 svg.append(f'<rect x="{left}" y="55" width="330" height="225" fill="none" stroke="black"/>')
 points=[]
 for row in rows:
  x=left+20+(row['W']-50)/100*290;y=280-row[key]/maximum*210
  points.append(f'{x},{y}')
  svg.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#4477aa"/><text x="{x}" y="{y-9}" text-anchor="middle" font-size="12">{row[key]:,.2f}</text>')
  svg.append(f'<text x="{x}" y="300" text-anchor="middle" font-size="12">{row["W"]:g}</text>')
 svg.append('<polyline points="'+' '.join(points)+'" fill="none" stroke="#4477aa" stroke-width="2"/>')
 svg.append(f'<text x="{left+165}" y="45" text-anchor="middle" font-size="13">{title}</text>')
 svg.append(f'<text x="{left+165}" y="330" text-anchor="middle" font-size="13">Total OD demand W (tons)</text>')
svg.append('</svg>')
(out/'sensitivity.svg').write_text(''.join(svg))
(out/'AUDIT.json').write_text(json.dumps(report,indent=2)+'\n')
with (out/'sensitivity.csv').open('w',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
expected_rows=list(csv.DictReader((ROOT/'results.csv').open()))
assert len(expected_rows)==len(rows)
for actual,expected in zip(rows,expected_rows):
 for key,value in actual.items():
  if isinstance(value,bool):assert str(value)==expected[key]
  elif isinstance(value,(float,int)):assert math.isclose(value,float(expected[key]),rel_tol=1e-12,abs_tol=1e-9)
  else:assert str(value)==expected[key]
print(json.dumps({'archive_sha256':report['archive_sha256'],'files':len(idx['files']),'runs':len(idx['records']),'reviews':reviews,'sources':source_files,'results':rows},indent=2))
