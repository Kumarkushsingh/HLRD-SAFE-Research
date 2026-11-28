"""Audit the supplied clarification export; missing submission evidence stays missing."""
import json,hashlib,zipfile,stat,importlib.util
from pathlib import Path,PurePosixPath
from collections import Counter
parser=__import__('argparse').ArgumentParser(description='Inspect the pinned 16-run clarification export without paid calls or optimization.')
parser.add_argument('--archive',type=Path,required=True)
parser.add_argument('--validator',type=Path,required=True,help='Trusted retained solution_validation_report.py; bytes must match the recorded validator hash.')
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
archive=args.archive;validator=args.validator
if args.output.exists():raise ValueError('Choose a new audit output file')
if validator.is_symlink() or hashlib.sha256(validator.read_bytes()).hexdigest()!='49aec47c7aa94970af467a5f02c03a094526406678de2f16ec9d5be045f5501c':
 raise ValueError('Trusted residual-validator identity differs')
sha=lambda b:hashlib.sha256(b).hexdigest()
stable=lambda v:sha(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())
digest=lambda v:sha(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
z=zipfile.ZipFile(archive);names=z.namelist();name_set=set(names);idx=json.loads(z.read('QUALIFICATION_INDEX.json'))
assert sha(archive.read_bytes())=='e5827a45e1334ba34da4722f4939c911c634f43857d076fa179db83abc2b6958'
assert len(names)==len(name_set) and z.testzip() is None
for i in z.infolist():
 p=PurePosixPath(i.filename);assert not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename and not stat.S_ISLNK(i.external_attr>>16)
assert len(idx['files'])==len({f['path'] for f in idx['files']})
assert name_set=={f['path'] for f in idx['files']}|{'QUALIFICATION_INDEX.json'}
for f in idx['files']:
 raw=z.read(f['path']);assert len(raw)==f['bytes'] and sha(raw)==f['sha256'],f['path']
def read(n):return json.loads(z.read(n))
def logical(value):
 parts=PurePosixPath(value).parts
 for prefix in ('runs','reviews','reports'):
  if prefix in parts:return '/'.join(parts[parts.index(prefix):])
 raise ValueError('Unrecognised retained reference')
def decode(v):
 if isinstance(v,list):return [decode(x) for x in v]
 if isinstance(v,dict):
  tag=v.get('__hlrd_transport_type__')
  if tag=='mapping':return {decode(k):decode(val) for k,val in v['items']}
  if tag=='tuple':return tuple(decode(x) for x in v['items'])
  if tag=='set':return set(decode(x) for x in v['items'])
  if tag=='string':return str(v.get('value',''))
  return {k:decode(x) for k,x in v.items()}
 return v
report={'archive_sha256':sha(archive.read_bytes()),'archive_size_bytes':archive.stat().st_size,'archive_crc':'PASS','unique_safe_paths':'PASS','indexed_files_verified':len(idx['files']),'scope':'Read-only inspection of fresh Mac qualification evidence, separate from published experiments. No generated code or archived engine is executed. Retained primal validation uses a source-manifest-matched trusted validator.','runs':[],'clarifications':[],'review_bundles':[],'final_reports':[],'provider_calls':0,'solver_runs':0,'historical_results_modified':False}
vs=importlib.util.spec_from_file_location('trusted_residuals',validator);mod=importlib.util.module_from_spec(vs);vs.loader.exec_module(mod)
qualifications={}
for n in names:
 if n.startswith('qualifications/') and n.endswith('/backend_qualification.json'):
  filehash=n.split('/')[1];assert sha(z.read(n))==filehash
  q=read(n);body=dict(q);internal=body.pop('qualification_sha256');assert digest(body)==internal
  assert q['status']=='PASS' and not q['failed_checks'] and all(q['checks'].values())
  sm=read(str(PurePosixPath(n).parent/'source_manifest.json'))
  rows=[dict(path=k,**sm['files'][k]) for k in sorted(sm['files'])]
  assert digest(rows)==sm['tree_sha256']==q['binding']['source_tree_sha256'] and len(rows)==sm['file_count']
  qualifications[filehash]=(q,sm)
for rec in idx['records']:
 rid=rec['run_id'];base='runs/'+rid+'/';ident=read(base+'reviewer96_run.json');spec=read(base+'run_spec.json');result=read(base+'run_result.json');state_paths=[n for n in names if n.startswith(base+'state/') and n.endswith('.json')];assert len(state_paths)<=1;state=read(state_paths[0]) if state_paths else {}
 assert ident['run_id']==spec['run_id']==result['run_id']==rid and (not state or state['run_id']==rid)
 assert not ident['included_in_published_results'] and not rec['included_in_published_results']
 assert sha(z.read(base+'run_spec.json'))==ident['spec_sha256']==rec['run_spec_sha256']
 assert sha(z.read(base+'run_result.json'))==rec['run_result_sha256']
 assert rec['status']==result['status'] and rec['validated_feasible']==result['validated_feasible']
 # Resolve the preserved append-only qualification chain.
 current={'path':ident['qualification'],'sha256':ident['qualification_sha256']};tail=None
 events=sorted(n for n in names if n.startswith(base+'qualification_bindings/') and n.endswith('.json'))
 for sequence,n in enumerate(events,1):
  e=read(n);body=dict(e);seal=body.pop('binding_sha256');assert stable(body)==seal
  assert e['from_qualification']==current and e['previous_binding_sha256']==tail and e['sequence']==sequence and e['run_id']==rid
  assert e['original_run_identity_sha256']==sha(z.read(base+'reviewer96_run.json'))
  current=e['to_qualification'];tail=seal
 if events:
  pointer=read(base+'active_qualification.json');assert pointer['qualification']==current and pointer['binding_sha256']==tail
 q,sm=qualifications[current['sha256']]
 item={'run_id':rid,'system':rec['system'],'status':result['status'],'validated_feasible':result['validated_feasible'],'identity_and_qualification_bindings':'PASS','engine_revision':ident.get('engine_revision','legacy'),'platform':{k:q['binding'][k] for k in ('system','machine','python_version')},'clarification_inventory':rec['clarification_inventory'],'missing_referenced_sources':rec['candidate_source_inventory']['missing_referenced_sources']}
 if result['status']=='PASS':
  ch=result['generated_solver_sha256'];assert any(n.startswith(base) and n.endswith('generated_solver.py') and sha(z.read(n))==ch for n in names)
  bind=result['terminal_stage_evidence']['solver_execution']['container_result_binding'];bn=logical(bind['path']);assert sha(z.read(bn))==bind['sha256']==result['container_result_sha256']
  assert bind['generated_solver_sha256']==ch
  native=read(bn);solution=state.get('solution') or native.get('solution');assert solution
  ctxn=str(PurePosixPath(bn).parent.parent/'replay_input/solver_context.json');context=decode(read(ctxn))
  assert sha(validator.read_bytes())==sm['files']['src/hlrd_safe/validation/solution_validation_report.py']['sha256']
  replay=mod.build_residual_validation_report(solution,context);assert replay['status']=='PASS',rid
  item['numerical_replay']={'status':'PASS','aggregate':replay['aggregate'],'tolerance':replay['tolerance'],'validator_sha256':sha(validator.read_bytes()),'solver_context_sha256':sha(z.read(ctxn)),'solution_digest':digest(solution)}
  item['recorded_outcome']={k:result.get(k) for k in ('solver_status','objective_value','reference_objective','formulation_repairs','human_guided_formulation_repairs','code_repairs','runtime_seconds','total_tokens')}
  item['replayed_objective_value']=solution.get('objective_value')
  if rec['system']=='M2':
   approval=state['hitl_decision'];assert approval['expert_decision']=='APPROVED' and approval['approved_for_codegen'] is True
   keys=('formulation_id','expert_decision','expert_name','reviewer_role','reviewed_at','attestation')
   matches=[n for n in names if n.startswith('reviews/') and PurePosixPath(n).name.startswith('SAVED_DECISION_') and n.endswith('.json') and not n.endswith('.receipt.json') and all(read(n).get(k)==approval.get(k) for k in keys)]
   assert matches
   mf=read(str(PurePosixPath(matches[-1]).parent/'COMPLETE_MANIFEST.json'))
   assert mf['identity']['formulation_sha256']==state['active_formulation_sha256']==state['approved_formulation_hash']
   item['saved_final_approval_binding']='PASS'
   receipts=[read(n) for n in names if n.startswith(base+'questionnaire_records/')]
   for receipt in receipts:
    target=logical(receipt['file']);assert sha(z.read(target))==receipt['file_sha256']
    mn=str(PurePosixPath(target).parent/('FEEDBACK_MANIFEST.json' if receipt['kind']=='feedback' else 'COMPLETE_MANIFEST.json'))
    assert sha(z.read(mn))==receipt['manifest_sha256']
    manifest=read(mn);assert manifest.get('state_sha256',(manifest.get('identity') or {}).get('state_sha256'))==receipt['state_sha256']
   item['questionnaire_receipts_verified']=len(receipts)
 else:item['numerical_replay']={'status':'NOT_APPLICABLE','reason':'No validated feasible solution'}
 report['runs'].append(item)
for n in names:
 if n.endswith(('COMPLETE_MANIFEST.json','FEEDBACK_MANIFEST.json')):
  m=read(n);folder=str(PurePosixPath(n).parent)
  for file,h in m['immutable_outputs'].items():assert sha(z.read(folder+'/'+file))==h
  report['review_bundles'].append({'run_id':m['run_id'],'type':PurePosixPath(n).name,'status':m['status'],'immutable_file_hashes':'PASS'})
 if n.endswith('CLARIFICATION_MANIFEST.json'):
  m=read(n);rid=m['run_id'];folder=str(PurePosixPath(n).parent);assert not m['approval_permitted'] and m['status']=='CLARIFICATION_ONLY'
  for file,h in m['immutable_outputs'].items():assert sha(z.read(folder+'/'+file))==h
  original=read(folder+'/CURRENT_PIR.json');template=read(folder+'/ORIGINAL_CLARIFICATION_TEMPLATE.json')
  assert stable(original)==m['pir_sha256'] and original==template['clarified_pir']
  cp='clarification_checkpoints/'+rid+'/'+m['state_sha256']+'/'
  for file,key in [('state.json','state_sha256'),('run_spec.json','spec_sha256'),('run_result.json','result_sha256')]:assert sha(z.read(cp+file))==m[key]
  paused=read(cp+'state.json');assert paused['next_action']=='await_human_clarification' and paused['pir']==original
  item={'run_id':rid,'manifest_sha256':sha(z.read(n)),'pause_checkpoint_hashes':'PASS','original_questions':original.get('clarification_questions'),'original_missing_information':original.get('missing_information'),'original_p':original['control_parameters'].get('p'),'saved_answers':[]}
  for sn in names:
   if sn.startswith(folder+'/SAVED_CLARIFICATION_') and sn.endswith('.json') and not sn.endswith('.receipt.json'):
    response=read(sn);rn=sn[:-5]+'.receipt.json';receipt=read(rn)
    assert receipt['response_sha256']==sha(z.read(sn)) and receipt['manifest_sha256']==sha(z.read(n)) and receipt['approval_recorded'] is False
    assert response['run_id']==rid and response['pause_type']=='human_clarification' and 'expert_decision' not in response
    final=read('runs/'+rid+'/state/'+rid+'.json');spec=read('runs/'+rid+'/run_spec.json')
    p=response['clarified_pir'];assert p['status']=='complete' and not any(p.get(k) for k in ('clarification_questions','missing_information','conflicts','unsupported_elements'))
    assert p['control_parameters']==final['pir']['control_parameters']
    assert all(p['control_parameters'][k]==spec['instance'][k] for k in ('p','W','T_a','T_h'))
    assert p['operational_specification']==final['pir']['operational_specification']
    assert p['llm_permissions']==final['pir']['llm_permissions'] and p['modelling_specification']==final['pir']['modelling_specification']
    assert final['grounded_pir']['control_parameters']['p']==p['control_parameters']['p'] and final['pir_context_compatibility']['status']=='PASS'
    assert receipt['saved_at_utc']<final['hitl_decision']['reviewed_at']
    item['saved_answers'].append({'response_sha256':sha(z.read(sn)),'receipt_sha256':sha(z.read(rn)),'p':p['control_parameters']['p'],'identity_fields_present':bool(response['respondent_name'] and response['respondent_role']),'receipt_binding':'PASS','controls_permissions_and_modelling_fields_match_completed_state':'PASS','grounded_p_and_alignment':'PASS','clarification_precedes_separate_approval':'PASS'})
  seals=[n for n in names if n.startswith('runs/'+rid+'/clarification_') and n.endswith('.binding.json')]
  item['sealed_submission_bindings_present']=len(seals)
  item['submission_binding_scope']='Exact sealed input and its submission receipt are absent from this export; do not infer invocation identity from a saved answer alone.' if not seals else 'PRESENT'
  report['clarifications'].append(item)
 if n.endswith('REPORT_MANIFEST.json'):
  m=read(n);folder=str(PurePosixPath(n).parent)
  assert m['status']=='FINAL_REPORT_CREATED'
  for file,h in m['outputs'].items():
   if Path(file).suffix.lower() in ('.json','.csv','.pdf','.tex'):assert sha(z.read(folder+'/'+file))==h
  pdf=folder+'/FINAL_RUN_REPORT.pdf';assert z.read(pdf).startswith(b'%PDF-') and sha(z.read(pdf))==m['compilation']['pdf_sha256']==m['outputs']['FINAL_RUN_REPORT.pdf']
  matches={}
  for file,h in m['input_files'].items():
   key='runs/'+m['run_id']+'/'+file;matches[file]=key in name_set and sha(z.read(key))==h
  report['final_reports'].append({'run_id':m['run_id'],'manifest_sha256':sha(z.read(n)),'output_hashes':'PASS','pdf_sha256':sha(z.read(pdf)),'input_matches_current_run':matches,'run_status':m['run_status']})
report['qualification_reports_verified']=len(qualifications)
report['summary']={'run_records':len(report['runs']),'validated_feasible':sum(r['validated_feasible'] for r in report['runs']),'review_bundles':len(report['review_bundles']),'clarification_bundles':len(report['clarifications']),'saved_clarification_answers':sum(len(r['saved_answers']) for r in report['clarifications']),'sealed_clarification_submissions':sum(r['sealed_submission_bindings_present'] for r in report['clarifications']),'final_report_bundles':len(report['final_reports'])}
report['status']='AUDITED_WITH_SUBMISSION_PROVENANCE_QUALIFICATION'
report['limitations']=['Two original clarification pause checkpoints and one terminal saved answer/receipt are verified; no run-local sealed clarification response or submission-binding receipt is included. The earlier structured clarification has no exported saved answer.','This completes inspection of the supplied archive; it does not establish missing exact submission identities. No response or receipt is reconstructed.','Final PIR controls, permissions and modelling fields agree with the saved terminal answer, and grounding/alignment, separate approval and successful saved-primal replay are verified for the terminal canary. This supports the observed workflow within the recorded evidence scope.','Full invocation archives/logs, qualified source trees and qualification handoff artifacts are not included. Source digests are checked but are not proof of every historical invocation.','Final report output bytes and core run/specification/result inputs verify; four trusted-bridge source inputs per report are not exported and therefore are not independently rehashed here.',
'Saved-primal replay is not a new solve, a proof of global optimality or a complete re-execution of historical acceptance gates. Live scope is the recorded Mac configuration only.']
args.output.parent.mkdir(parents=True,exist_ok=True)
with args.output.open('x') as stream:stream.write(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':report['status'],'indexed_files':len(idx['files']),'summary':report['summary'],'report_input_mismatches':sum(not all(x['input_matches_current_run'].values()) for x in report['final_reports'])},indent=2))
