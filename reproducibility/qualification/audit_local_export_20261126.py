import argparse, hashlib, json, zipfile, stat, importlib.util
from pathlib import Path, PurePosixPath
parser=argparse.ArgumentParser(description='Audit the 2026-11-26 local qualification export without executing generated code or solving models.')
parser.add_argument('--archive',type=Path,required=True)
parser.add_argument('--validator',type=Path,required=True,help='Trusted retained solution_validation_report.py; hash must match qualified source manifest')
parser.add_argument('--output',type=Path,required=True)
a=parser.parse_args(); archive=a.archive
sha=lambda raw:hashlib.sha256(raw).hexdigest()
digest=lambda d:sha(json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
z=zipfile.ZipFile(archive); names=z.namelist(); idx=json.loads(z.read('QUALIFICATION_INDEX.json'))
assert sha(archive.read_bytes())=='3b90dd83e82ee7791daf5ae9ec9c1903965a8fc9ab54047e7f4c887abcee77da'
assert z.testzip() is None and len(names)==len(set(names))
for i in z.infolist():
 p=PurePosixPath(i.filename)
 assert not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename and not stat.S_ISLNK(i.external_attr>>16)
assert set(names)=={f['path'] for f in idx['files']}|{'QUALIFICATION_INDEX.json'}
for f in idx['files']:
 raw=z.read(f['path']);assert len(raw)==f['bytes'] and sha(raw)==f['sha256']
read=lambda n:json.loads(z.read(n))
report={'archive_sha256':sha(archive.read_bytes()),'archive_crc':'PASS','safe_unique_paths':'PASS','inventory_hashes_and_sizes':'PASS','inventory_files':len(idx['files']),'runs':[], 'review_bundles':[], 'scope':'Offline inspection of exported fresh-run evidence; separate from published campaign.', 'provider_calls':0,'solver_runs':0}
for rec in idx['records']:
 rid=rec['run_id'];base='runs/'+rid+'/'
 ident=read(base+'reviewer96_run.json');spec=read(base+'run_spec.json');res=read(base+'run_result.json')
 assert rec['run_result_sha256']==sha(z.read(base+'run_result.json'))
 assert rec['run_spec_sha256']==ident['spec_sha256']==sha(z.read(base+'run_spec.json'))
 assert rid==ident['run_id']==spec['run_id']==res['run_id']
 assert ident['included_in_published_results'] is False and rec['included_in_published_results'] is False
 for k in ('status','validated_feasible','failure_classification'):assert rec[k]==res[k]
 qsha=ident['qualification_sha256'];qb='qualifications/'+qsha+'/'
 assert sha(z.read(qb+'backend_qualification.json'))==qsha
 q=read(qb+'backend_qualification.json');sm=read(qb+'source_manifest.json')
 qbody=dict(q);internal=qbody.pop('qualification_sha256');assert digest(qbody)==internal
 rows=[dict(path=k,**sm['files'][k]) for k in sorted(sm['files'])]
 assert digest(rows)==sm['tree_sha256']==q['binding']['source_tree_sha256']
 assert sm['file_count']==len(sm['files']) and q['status']=='PASS' and not q['failed_checks']
 assert all(v is True for v in q['checks'].values())
 item={k:rec[k] for k in ('run_id','system','status','validated_feasible','failure_classification','run_result_sha256','run_spec_sha256','included_in_published_results')}
 item.update(configuration_binding='PASS',qualification_binding='PASS',qualification_sha256=qsha,source_manifest_binding='PASS',source_tree_sha256=sm['tree_sha256'],source_file_count=sm['file_count'],source_checker_files={k:v['sha256'] for k,v in sm['files'].items() if k in ('src/hlrd_safe/coding/codegen_validator.py','src/hlrd_safe/coding/route_arc_copy_proof.py')},platform={k:q['binding'][k] for k in ('system','machine','python_version')},solver_status=res['solver_status'],solver_executed=res['solver_executed'],code_validation_status=res['code_validation_status'],solution_validation_status=res['solution_validation_status'],formulation_repairs=res['formulation_repairs'],code_repairs=res['code_repairs'],model=spec['model_name'],endpoint=spec['provider_base_url'])
 codehash=res.get('generated_solver_sha256')
 if codehash:
  matches=[n for n in names if n.startswith(base) and n.endswith('generated_solver.py') and sha(z.read(n))==codehash]
  assert matches
  item['accepted_code_binding']='PASS';item['generated_solver_sha256']=codehash
  ci=res['terminal_stage_evidence']['accepted_candidate']['identity'];assert ci['generated_solver_sha256']==codehash
  maps=[n for n in names if n.startswith(base) and n.endswith('variable_constraint_map.json') and sha(z.read(n))==ci['variable_map_sha256']];assert maps
  item['variable_map_binding']='PASS'
 if rec['system']=='M2':
  state=read(base+'state/'+rid+'.json')
  assert state['hitl_decision']['expert_decision']=='APPROVED' and state['hitl_decision']['approved_for_codegen'] is True
  keys=('formulation_id','expert_decision','expert_name','reviewer_role','reviewed_at','attestation','comments','issues','required_revisions')
  matched=[]
  for n in names:
   if n.startswith('reviews/') and '/'+rid+'_' in n and Path(n).name.startswith('SAVED_DECISION_'):
    d=read(n)
    if all(d.get(k)==state['hitl_decision'].get(k) for k in keys):matched.append(n)
  assert matched
  item['saved_approval_matches_final_state']='PASS'
  receipts=[read(n) for n in names if n.startswith(base+'questionnaire_records/')]
  for receipt in receipts:
   candidates=[n for n in names if n.endswith('/'+Path(receipt['file']).name)]
   assert len(candidates)==1 and sha(z.read(candidates[0]))==receipt['file_sha256']
   mf=str(PurePosixPath(candidates[0]).parent/'COMPLETE_MANIFEST.json')
   assert sha(z.read(mf))==receipt['manifest_sha256']
   assert read(mf)['identity']['state_sha256']==receipt['state_sha256']
   assert read(mf)['identity']['formulation_sha256']==state['active_formulation_sha256']==state['approved_formulation_hash']
  item['approved_formulation_binding']='PASS';item['questionnaire_receipt_bindings']='PASS';item['saved_decision_count']=len(receipts)
  ctxnames=[n for n in names if n.startswith(base) and n.endswith('/replay_input/solver_context.json')];assert len(ctxnames)==1
  def decode(v):
   if isinstance(v,list):return [decode(x) for x in v]
   if isinstance(v,dict):
    tag=v.get('__hlrd_transport_type__')
    if tag=='mapping':return {decode(k):decode(val) for k,val in v['items']}
    if tag=='tuple':return tuple(decode(x) for x in v['items'])
    if tag=='set':return set(decode(x) for x in v['items'])
    if tag=='string':return str(v.get('value',''))
    return {k:decode(val) for k,val in v.items()}
   return v
  ctx=decode(read(ctxnames[0]))
  vp=a.validator
  assert sha(vp.read_bytes())==sm['files']['src/hlrd_safe/validation/solution_validation_report.py']['sha256']
  vs=importlib.util.spec_from_file_location('trusted_residual_validator',vp);mod=importlib.util.module_from_spec(vs);vs.loader.exec_module(mod)
  replay=mod.build_residual_validation_report(state['solution'],ctx)
  assert replay['status']=='PASS'
  item['numerical_replay']={'status':replay['status'],'validator_sha256':sha(vp.read_bytes()),'context_sha256':sha(z.read(ctxnames[0])),'solution_digest':digest(state['solution']),'aggregate':replay['aggregate'],'tolerance':replay['tolerance'],'scope':'Recomputed saved primal residuals using the retained validator; no optimization or code execution.'}
 else:
  item['numerical_replay']={'status':'NOT_APPLICABLE' if not res['solver_executed'] else 'UNAVAILABLE','reason':'No solver execution' if not res['solver_executed'] else 'Export contains recorded validation outcomes and solver context, but no standalone or embedded M1 primal solution.'}
 report['runs'].append(item)
for n in names:
 if n.endswith('COMPLETE_MANIFEST.json'):
  m=read(n);folder=str(PurePosixPath(n).parent);assert m['status']=='COMPILED'
  for filename,h in m['immutable_outputs'].items():assert sha(z.read(folder+'/'+filename))==h
  assert m['pdf_sha256']==m['immutable_outputs']['COMPLETE_DOSSIER.pdf']
  for field,filename in [('dossier_sha256','ORIGINAL_DOSSIER.md'),('review_card_sha256','ORIGINAL_REVIEW_CARD.md'),('template_sha256','ORIGINAL_DECISION_TEMPLATE.json')]:assert m['identity'][field]==m['immutable_outputs'][filename]
  report['review_bundles'].append({'run_id':m['run_id'],'manifest_sha256':sha(z.read(n)),'status':'COMPILED','immutable_hashes':'PASS','immutable_files':len(m['immutable_outputs']),'pdf_sha256':m['pdf_sha256'],'state_sha256':m['identity']['state_sha256'],'formulation_sha256':m['identity']['formulation_sha256']})
report['limitations']=['M1 successful-run primal payload is not included; its numerical PASS is a recorded outcome, not an independently recomputed result in this audit.','Final M2 checkpoint approval content matches saved questionnaire decisions and their receipts; sealed run-local decision files and pre-resume state snapshots are not included.','Source-manifest digests and qualification bindings are verified; full qualified source trees, handoff artifacts, logs and provider response bodies are not contained in this export.','Saved-primal residual replay does not independently certify global optimality, model fidelity or live recovery.','M2 revision to second review, live recovery with replacement qualification, and additional live platforms remain unqualified.']
out=a.output;out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'files':report['inventory_files'],'reviews':len(report['review_bundles']),'runs':[{k:r[k] for k in ('system','status','code_repairs','numerical_replay')} for r in report['runs']]},indent=2))
