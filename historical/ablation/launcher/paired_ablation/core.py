"""Paired formulation experiment. No production campaign writes or solver imports."""
from __future__ import annotations
import copy
import csv
import hashlib
import json
import os
from pathlib import Path
import time
from datetime import datetime, timezone

BRANCHES = ('A0', 'A1', 'A2', 'A2plus', 'A3')
class Blocked(RuntimeError): pass

def now(): return datetime.now(timezone.utc).isoformat()
def digest(x): return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
def read(p): return json.loads(Path(p).read_text())
def write(p, x):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + '.tmp')
    with tmp.open('w') as f:
        json.dump(x, f, indent=2, ensure_ascii=False); f.write('\n'); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p)
def immutable(p, x):
    p = Path(p)
    if p.exists():
        if read(p) != x: raise Blocked('Immutable artifact differs: ' + str(p))
        return
    write(p, x)

def envelope(payload): return {'payload': payload, 'sha256': digest(payload)}
def sealed(p):
    d = read(p)
    if d.get('sha256') != digest(d.get('payload')): raise Blocked('Artifact hash mismatch: ' + str(p))
    return d['payload']
def snapshot_paths(repo):
    """Engine sources/configuration only; never follows symlinks or hashes credentials."""
    files = []
    for name in ('src', 'prompts', 'configs'):
        for p in (repo / name).rglob('*'):
            if p.is_file() and not p.is_symlink() and p.suffix in {'.py', '.json', '.md', '.yaml', '.yml', '.toml'} and '__pycache__' not in p.parts:
                files.append(p)
    files += [repo / 'pyproject.toml']
    return {str(p.relative_to(repo)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}

# The user export excluded directories named "evidence" at every depth,
# including this source package. Only these two identified omissions may be
# enrolled from the local installation; uploaded baseline bytes stay mandatory.
KNOWN_EXPORT_OMISSIONS = frozenset({
    'src/hlrd_safe/evidence/__init__.py',
    'src/hlrd_safe/evidence/sprint5_package.py',
})

def compare_source_inventory(expected, actual):
    changed_or_missing = sorted(k for k, value in expected.items() if actual.get(k) != value)
    additions = set(actual) - set(expected)
    unexpected_additions = sorted(additions - KNOWN_EXPORT_OMISSIONS)
    enrolled_omissions = {k: actual[k] for k in sorted(additions & KNOWN_EXPORT_OMISSIONS)}
    return {'status':'PASS' if not changed_or_missing and not unexpected_additions else 'BLOCKED',
            'changed_or_missing':changed_or_missing,
            'unexpected_additions':unexpected_additions,
            'locally_enrolled_export_omissions':enrolled_omissions}

def launcher_snapshot():
    base=Path(__file__).resolve().parents[1]
    paths=list((base/'paired_ablation').glob('*.py'))+list((base/'tests').glob('*.py'))+[base/'run_ablation.py',base/'QUALIFY.py',base/'design.json']
    return {str(p.relative_to(base)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}

def prepare(repo, root, design, token_ceiling, max_output_tokens):
    repo, root = Path(repo).resolve(), Path(root).resolve()
    if root == repo or repo in root.parents: raise Blocked('Study output must be outside the frozen M2 repository.')
    if root.exists() and any(root.iterdir()): raise Blocked('Study output already exists; use status or resume, not prepare.')
    if token_ceiling <= 0 or max_output_tokens <= 0: raise Blocked('Positive token ceiling and output cap required.')
    if '0.5.42.95' not in (repo/'pyproject.toml').read_text(): raise Blocked('Expected the current 5.42.95 engine.')
    campaign = Path(read(repo/'outputs/m2_54295_settings.json')['campaign']).resolve()
    summary = read(campaign/'experiment_summary.json')
    if summary.get('status') != 'COMPLETE' or summary.get('validated_feasible_runs') != 54:
        raise Blocked('Completed 54-run M2 campaign required as context source.')
    candidates = design['core_27_candidates']
    if len(candidates) != 27 or len({c['candidate_id'] for c in candidates}) != 27: raise Blocked('Invalid 27-draw design.')
    expected = {(p,s,d) for p in ('MH2','MH9','MH17') for s in ('standard','hub_failure','route_blockage') for d in (1,2,3)}
    if {(c['profile'],c['scenario'],c['draw']) for c in candidates} != expected: raise Blocked('Unexpected profile/scenario/draw matrix.')
    contexts = {}
    for profile in ('MH2','MH9','MH17'):
        for offset, scenario in enumerate(('standard','hub_failure','route_blockage'), 1):
            rid = f'rep1_m2_{(int(profile[2:])-1)*3+offset:04d}_{profile.lower()}_{scenario}_rep01'
            path = campaign/'runs'/rid/'state'/f'{rid}.json'; s = read(path)
            context = s.get('grounded_context') or {}; pir = s.get('grounded_pir') or s.get('pir')
            if not pir or context.get('grounding_certificate',{}).get('status') != 'PASS': raise Blocked('Grounding not PASS: '+rid)
            if (s.get('pir_context_compatibility') or {}).get('status') != 'PASS': raise Blocked('PIR/context not PASS: '+rid)
            expected_scenario = 'normal' if scenario=='standard' else scenario
            if context.get('scenario',{}).get('type') != expected_scenario: raise Blocked('Scenario mismatch: '+rid)
            if str(context.get('access_policy')) != ('strict' if scenario=='standard' else 'recovery'): raise Blocked('Access-policy mismatch: '+rid)
            contexts[f'{profile}/{scenario}'] = {'pir':pir,'grounded_context':context,'source_run_id':rid,'source_state_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    manifest = {'study_version':'paired_ablation_live_v1','created_at':now(),'repo':str(repo),'output':str(root),'model':'gpt-5.6-terra','reasoning_effort':'medium','temperature':None,'provider_base_url':'https://api.scalemax.pro/token/v1','max_output_tokens':max_output_tokens,'token_ceiling':token_ceiling,'engine_source':snapshot_paths(repo),'launcher_source':launcher_snapshot(),'design':design,'context_keys':list(contexts),'codegen_enabled':False,'solver_enabled':False,'planning_policy':'fresh_plan_per_draw_before_initial_generation','usage_policy':'provider_terminal_usage_plus_transport_uncertainty_guard','prompt_byte_reservation_policy':'utf8_bytes_plus_output_cap_plus_4096_overhead','schedule_seed_is_model_seed':False}
    root.mkdir(parents=True)
    immutable(root/'manifest.json', envelope(manifest))
    for key, context in contexts.items(): immutable(root/'contexts'/(key.replace('/','_')+'.json'), envelope(context))
    return {'status':'PREPARED','initial_candidates':27,'branch_evaluations':135,'live_api_calls_started':False,'output':str(root)}

class Study:
    def __init__(self, root, engine=None):
        self.root = Path(root).resolve(); self.manifest = sealed(self.root/'manifest.json'); self.engine = engine
        self.design = self.manifest['design']; self.candidates = {c['candidate_id']:c for c in self.design['core_27_candidates']}
    def validate_sources(self):
        if self.manifest.get('launcher_source') != launcher_snapshot():raise Blocked('Frozen study launcher changed.')
        if snapshot_paths(Path(self.manifest['repo'])) != self.manifest['engine_source']: raise Blocked('Frozen 5.42.95 source changed. No calls started.')
    def context(self, cid):
        c = self.candidates[cid]
        return sealed(self.root/'contexts'/f"{c['profile']}_{c['scenario']}.json")
    def base(self,cid): return self.root/'candidates'/cid
    def operation(self,cid,kind,fn):
        p = self.base(cid)/'operations'/kind/'result.json'
        if p.exists(): return sealed(p)
        start = time.monotonic()
        directory = p.parent; directory.mkdir(parents=True,exist_ok=True)
        attempts=directory/'runtime_attempts';attempts.mkdir(exist_ok=True)
        attempt_number=len(list(attempts.glob('*.json')))+1
        attempt=attempts/f'{attempt_number:04d}.json'
        write(attempt,{'status':'RUNNING','started_at':now()})
        if self.engine: self.engine.begin(directory, self)
        try: result = fn()
        except Blocked:
            write(attempt,{'status':'BLOCKED','elapsed_seconds':time.monotonic()-start})
            raise
        except Exception as exc:
            # Preserve candidate/schema/provider error identity; never silently regenerate.
            write(attempt,{'status':'ERROR','elapsed_seconds':time.monotonic()-start})
            write(directory/'error.json',{'type':type(exc).__name__,'message':str(exc),'recorded_at':now()})
            raise Blocked('Operation interrupted: '+cid+'/'+kind+'. Saved evidence retained. '+type(exc).__name__+': '+str(exc)) from exc
        write(attempt,{'status':'COMPLETE','elapsed_seconds':time.monotonic()-start})
        sessions=[read(x) for x in attempts.glob('*.json')]
        result['runtime_complete']=all(x.get('status')!='RUNNING' for x in sessions)
        result['operation_runtime_seconds']=sum(x.get('elapsed_seconds',0) for x in sessions) if result['runtime_complete'] else None
        immutable(p,envelope(result)); return result
    def endpoint(self,cid,branch):
        p=self.base(cid)/'branches'/f'{branch}.json'
        return sealed(p) if p.exists() else None
    def save_endpoint(self,cid,branch,state,*,parent=None,decision=None):
        auto = bool(state['assessment']['automatic_pass'])
        value={'candidate_id':cid,'branch':branch,'source_initial_sha256':digest(sealed(self.base(cid)/'initial.json')['formulation']),'context_sha256':digest(self.context(cid)),'parent_A2_sha256':parent,'formulation_sha256':digest(state['formulation']),'state':state,'automatic_pass':auto,'operational_acceptance':bool(state.get('formulation')) if branch=='A0' else auto if branch!='A3' else auto and (decision or {}).get('decision')=='APPROVED','human_decision':decision,'mathematical_status':'NOT_ADJUDICATED'}
        immutable(self.base(cid)/'branches'/f'{branch}.json',envelope(value));return value
    def generate(self):
        for cid in self.design['initial_generation_schedule']:
            if (self.base(cid)/'initial.json').exists(): sealed(self.base(cid)/'initial.json');continue
            context = self.context(cid)
            plan = self.operation(cid,'planning',lambda:self.engine.plan(cid,context))
            result = self.operation(cid,'initial',lambda:self.engine.generate(cid,context,plan))
            # Same deterministic normalization/evaluation for A0/A1/A2. Raw provider bytes are separate.
            immutable(self.base(cid)/'initial.json',envelope(result))
        return self.status()
    def require_initials(self):
        for cid in self.candidates:
            if not (self.base(cid)/'initial.json').exists(): raise Blocked('Generate all 27 initials before branch repair.')
    def automatic(self):
        self.require_initials()
        for cid in self.design['initial_generation_schedule']:
            initial = sealed(self.base(cid)/'initial.json')
            for b in ('A0','A1'):
                if not self.endpoint(cid,b): self.save_endpoint(cid,b,initial)
            if not self.endpoint(cid,'A2'):
                state=initial
                for ordinal in (1,2):
                    if state['assessment']['automatic_pass'] or state.get('available') is False:break
                    parent=copy.deepcopy(state)
                    state=self.operation(cid,f'auto_{ordinal}',lambda:self.engine.repair(cid,self.context(cid),parent,None))
                self.save_endpoint(cid,'A2',state)
        return self.status()
    def extra(self):
        if any(not self.endpoint(cid,'A2') for cid in self.candidates): raise Blocked('Complete all A2 endpoints first.')
        for cid in self.design['initial_generation_schedule']:
            if self.endpoint(cid,'A2plus'):continue
            a2=self.endpoint(cid,'A2');state=a2['state']
            if not a2['automatic_pass'] and state.get('available') is not False:
                state=self.operation(cid,'auto_plus',lambda:self.engine.repair(cid,self.context(cid),copy.deepcopy(a2['state']),None))
            self.save_endpoint(cid,'A2plus',state,parent=digest(a2))
        return self.status()
    def review(self,cid):
        if cid not in self.candidates:raise Blocked('Unknown candidate ID.')
        a2=self.endpoint(cid,'A2')
        if not a2:raise Blocked('A2 not complete.')
        revised=self.base(cid)/'operations/human_1/result.json'
        state=sealed(revised) if revised.exists() else a2['state']
        phase='final' if revised.exists() else 'initial'
        directory=self.base(cid)/'review';directory.mkdir(exist_ok=True)
        review={'candidate_id':cid,'phase':phase,'formulation_sha256':digest(state['formulation']),'A2_history_sha256':digest(a2),'reviewed_state_sha256':digest(state),'automatic_pass':state['assessment']['automatic_pass'],'state':state,'grounding':self.context(cid)}
        immutable(directory/f'{phase}_binding.json',envelope(review))
        if self.engine:self.engine.dossier(directory/f'{phase}_dossier.md',review)
        template={k:review[k] for k in ('candidate_id','phase','formulation_sha256','A2_history_sha256','reviewed_state_sha256')}
        template.update({'decision':'','reviewer_name':'','reviewer_role':'','attestation':'','review_seconds':None,'comments':'','intervention_type':'','issues':[],'required_revisions':[]})
        template_path=directory/f'{phase}_decision_template.json'
        if not template_path.exists():write(template_path,template)
        return {'status':'AWAITING_HUMAN_REVIEW','dossier':str(directory/f'{phase}_dossier.md'),'decision_template':str(template_path),'binding':str(directory/f'{phase}_binding.json'),'automatic_pass':review['automatic_pass']}
    def decision(self,cid,data):
        view=self.review(cid);phase=data.get('phase');directory=self.base(cid)/'review'
        if phase not in ('initial','final'):raise Blocked('Unknown review phase.')
        binding=sealed(directory/f'{phase}_binding.json')
        for k in ('candidate_id','phase','formulation_sha256','A2_history_sha256','reviewed_state_sha256'):
            if data.get(k)!=binding[k]:raise Blocked('Decision binding mismatch: '+k)
        if data.get('decision') not in ('APPROVED','NEEDS_REVISION','REJECTED'):raise Blocked('Explicit reviewer decision required.')
        if any(not str(data.get(k) or '').strip() for k in ('reviewer_name','reviewer_role','attestation')):raise Blocked('Reviewer identity, role and attestation required.')
        if not isinstance(data.get('review_seconds'),(int,float)) or isinstance(data['review_seconds'],bool) or data['review_seconds']<0:raise Blocked('Actual nonnegative review_seconds required.')
        if data['decision']=='APPROVED' and not binding['automatic_pass']:raise Blocked('Cannot approve failed automatic acceptance gates.')
        if phase=='final' and data['decision']=='NEEDS_REVISION':raise Blocked('Single human repair budget exhausted; approve eligible candidate or reject.')
        if data['decision']=='NEEDS_REVISION':
            if binding['state'].get('available') is False:raise Blocked('No evaluable candidate was delivered; record rejection without a replacement draw.')
            if not data.get('issues') or not data.get('required_revisions'):raise Blocked('Structured issues and required revisions required.')
            if data.get('intervention_type') not in ('mathematical_revision','representation_only_revision'):raise Blocked('Classify mathematical or representation-only revision.')
        elif data.get('intervention_type') not in ('approval_only','reviewer_rejection'):
            raise Blocked('Use approval_only or reviewer_rejection for an endpoint decision.')
        target=directory/f'{phase}_decision.json'
        immutable(target,envelope(data))
        return {'status':'RECORDED','candidate_id':cid,'decision':data['decision'],'next':'resume --live'}
    def human(self,cid):
        if self.endpoint(cid,'A3'):return {'status':'COMPLETE','candidate_id':cid}
        a2=self.endpoint(cid,'A2')
        if not a2:raise Blocked('A2 not complete.')
        directory=self.base(cid)/'review';first=directory/'initial_decision.json'
        if not first.exists():return self.review(cid)
        data=sealed(first)
        if data['decision'] in ('APPROVED','REJECTED'):
            self.save_endpoint(cid,'A3',a2['state'],parent=digest(a2),decision=data);return {'status':'COMPLETE','candidate_id':cid}
        result=self.operation(cid,'human_1',lambda:self.engine.repair(cid,self.context(cid),copy.deepcopy(a2['state']),data))
        final=directory/'final_decision.json'
        if not final.exists():return self.review(cid)
        end=sealed(final);self.save_endpoint(cid,'A3',result,parent=digest(a2),decision={'initial_revision_request':data,**end})
        return {'status':'COMPLETE','candidate_id':cid}
    def adjudicate(self,data):
        if any(not self.endpoint(cid,'A3') for cid in self.candidates):raise Blocked('Complete all A3 reviews before mathematical adjudication.')
        if data.get('status') not in ('VALID','INVALID','REPRESENTATION_UNRESOLVED','NOT_EVALUABLE'):raise Blocked('Invalid mathematical assessment status.')
        if not data.get('assessor') or not data.get('rationale') or not data.get('checklist'):raise Blocked('Assessor, rationale and checklist required.')
        required={'objective','domains','hub_count','assignment','access_incidence','origin_balance','destination_balance','hub_pair_allocation','route_activation','arc_capacity','scenario'}
        if set(data['checklist'])!=required or any(v not in ('PASS','FAIL','UNRESOLVED','NOT_APPLICABLE') for v in data['checklist'].values()):raise Blocked('Complete frozen 11-item checklist required.')
        if not isinstance(data.get('independent_of_A3_reviewer'),bool):raise Blocked('Declare assessor independence explicitly.')
        if data['status']=='VALID' and any(v in ('FAIL','UNRESOLVED') for v in data['checklist'].values()):raise Blocked('VALID contradicts mathematical checklist.')
        reviewers={sealed(p).get('reviewer_name','').strip().casefold() for p in self.root.glob('candidates/*/review/*_decision.json')}
        if data['independent_of_A3_reviewer'] and data['assessor'].strip().casefold() in reviewers:raise Blocked('Assessor is an A3 reviewer; independent assessment cannot be claimed.')
        h=data.get('formulation_sha256');found=False
        for cid in self.candidates:
            for b in BRANCHES:
                ep=self.endpoint(cid,b)
                if ep and ep['formulation_sha256']==h:found=True
        if not found:raise Blocked('Unknown assessed formulation hash.')
        immutable(self.root/'adjudications'/f'{h}.json',envelope(data));return {'status':'RECORDED'}
    def status(self):
        counts={b:sum(self.endpoint(cid,b) is not None for cid in self.candidates) for b in BRANCHES}
        all_complete=all(n==27 for n in counts.values())
        eligible={ep['formulation_sha256'] for cid in self.candidates for b in BRANCHES if (ep:=self.endpoint(cid,b)) and ep['state'].get('available') is not False}
        assessed={sealed(p)['formulation_sha256'] for p in (self.root/'adjudications').glob('*.json')}
        pending=len(eligible-assessed)
        status='COMPLETE' if all_complete and pending==0 else 'BRANCHES_COMPLETE_AUDIT_PENDING' if all_complete else 'INCOMPLETE'
        return {'status':status,'adjudication_pending_artifacts':pending,'initials':sum((self.base(cid)/'initial.json').exists() for cid in self.candidates),'completed_branches':counts,'evaluable_initials':sum(sealed(self.base(cid)/'initial.json').get('available') is not False for cid in self.candidates if (self.base(cid)/'initial.json').exists()),'usage_ledger':self.ledger(),'mathematical_adjudications':len(list((self.root/'adjudications').glob('*.json'))),'code_generation_runs':0,'solver_runs':0}
    def retry_delivery(self,path,reason):
        path=Path(path).resolve()
        if self.root not in path.parents or path.name!='delivery.json' or path.parent.parent.name!='calls':raise Blocked('Expected a study call delivery.json.')
        if not reason.strip():raise Blocked('Explicit recovery reason required.')
        if (path.parent/'response.json').exists():raise Blocked('A response is already saved; it must be replayed, not regenerated.')
        receipt=read(path)
        if receipt.get('status') not in ('IN_FLIGHT','DELIVERY_FAILED_OR_UNKNOWN'):raise Blocked('Delivery is not eligible for explicit retry.')
        directory=path.parent/'attempts';directory.mkdir(exist_ok=True)
        target=directory/f"{len(list(directory.glob('*.json')))+1:04d}.json"
        immutable(target,{**receipt,'operator_retry_reason':reason,'retry_authorized_at':now()})
        path.unlink()
        return {'status':'RETRY_ENABLED','same_request_sha256':receipt.get('request_sha256'),'prior_uncertain_usage_retained':True,'next':'resume --live'}
    def assessment_pack(self):
        if any(not self.endpoint(cid,'A3') for cid in self.candidates):raise Blocked('Complete all A3 reviews before exporting the blinded assessment pack.')
        directory=self.root/'assessment_pack';directory.mkdir(exist_ok=True)
        seen=set()
        for cid in self.candidates:
            for b in BRANCHES:
                ep=self.endpoint(cid,b)
                if not ep or ep['state'].get('available') is False or ep['formulation_sha256'] in seen:continue
                h=ep['formulation_sha256'];seen.add(h)
                immutable(directory/f'{h}.json',{'formulation_sha256':h,'formulation':ep['state']['formulation'],'grounded_problem':self.context(cid)['grounded_context'],'pir':self.context(cid)['pir']})
                template=directory/f'{h}_assessment_template.json'
                if not template.exists():write(template,{'formulation_sha256':h,'status':'','assessor':'','independent_of_A3_reviewer':None,'rationale':'','checklist':{k:'' for k in ('objective','domains','hub_count','assignment','access_incidence','origin_balance','destination_balance','hub_pair_allocation','route_activation','arc_capacity','scenario')}})
        return {'status':'PACK_EXPORTED','unique_exact_artifacts':len(seen),'directory':str(directory),'branch_labels_included':False}
    def costs(self,cid,branch):
        names=['planning','initial']
        if branch in ('A2','A2plus','A3'):
            names += [n for n in ('auto_1','auto_2') if (self.base(cid)/'operations'/n/'result.json').exists()]
        if branch=='A2plus':names+=['auto_plus']
        if branch=='A3':names+=['human_1']
        measured={'input_tokens':0,'output_tokens':0,'total_tokens':0};complete=True;runtime=0;runtime_complete=True;calls=0
        for name in names:
            directory=self.base(cid)/'operations'/name
            if (directory/'result.json').exists():
                result=sealed(directory/'result.json');value=result.get('operation_runtime_seconds')
                if value is None:runtime_complete=False
                else:runtime+=value
            for path in list(directory.glob('calls/*/delivery.json'))+list(directory.glob('calls/*/attempts/*.json')):
                receipt=read(path);calls+=1;usage=receipt.get('measured_terminal_usage')
                if not usage or not receipt.get('transport_usage_complete'):complete=False
                if usage:
                    for key in measured:measured[key]+=usage[key]
        return {**{key:value if complete else None for key,value in measured.items()},'usage_complete':complete,'logical_call_envelopes':calls,'runtime_complete':runtime_complete,'cumulative_machine_seconds':runtime if runtime_complete else None}
    def ledger(self):
        receipts=list(self.root.glob('candidates/*/operations/*/calls/*/delivery.json'))+list(self.root.glob('candidates/*/operations/*/calls/*/attempts/*.json'))
        totals={k:0 for k in ('input_tokens','output_tokens','total_tokens')};complete=True;reserved=0
        for p in receipts:
            receipt=read(p);reserved+=receipt.get('accounted_tokens',receipt.get('reserved_tokens',0));usage=receipt.get('measured_terminal_usage')
            if not usage or not receipt.get('transport_usage_complete'):complete=False
            if usage:
                for k in totals:totals[k]+=usage[k]
        return {'logical_call_envelopes':len(receipts),'observed_provider_attempts':sum(read(p).get('request_metadata',{}).get('provider_transport_attempt_count',0) for p in receipts),'measured_terminal_usage_lower_bound':totals,'usage_complete':complete,'total_measured_tokens':totals['total_tokens'] if complete else None,'conservative_accounted_tokens':reserved,'token_ceiling':self.manifest.get('token_ceiling')}
    def compare(self,rows):
        by={(r['candidate_id'],r['branch']):r for r in rows};comparisons=[]
        for before,after in [('A0','A1'),('A1','A2'),('A2','A2plus'),('A2','A3'),('A2plus','A3')]:
            counts={'complete_pairs':0,'mathematically_adjudicated_pairs':0,'rescues_invalid_to_valid':0,'regressions_valid_to_invalid':0,'unchanged_valid':0,'unchanged_invalid':0,'pending_or_unresolved_pairs':0}
            for cid in self.candidates:
                a=by.get((cid,before));b=by.get((cid,after))
                if not a or not b:continue
                counts['complete_pairs']+=1
                x,y=a['mathematical_status'],b['mathematical_status']
                if x not in ('VALID','INVALID') or y not in ('VALID','INVALID'):
                    counts['pending_or_unresolved_pairs']+=1;continue
                counts['mathematically_adjudicated_pairs']+=1
                key='rescues_invalid_to_valid' if (x,y)==('INVALID','VALID') else 'regressions_valid_to_invalid' if (x,y)==('VALID','INVALID') else 'unchanged_valid' if x=='VALID' else 'unchanged_invalid'
                counts[key]+=1
            comparisons.append({'before':before,'after':after,'primary':before=='A2plus' and after=='A3',**counts})
        branches=[]
        for b in BRANCHES:
            group=[r for r in rows if r['branch']==b]
            branches.append({'branch':b,'planned_n':27,'completed_n':len(group),'mathematically_valid':sum(r['mathematical_status']=='VALID' for r in group),'mathematically_invalid':sum(r['mathematical_status']=='INVALID' for r in group),'pending_or_unresolved':sum(r['mathematical_status'] not in ('VALID','INVALID') for r in group),'operationally_accepted':sum(r['operational_acceptance'] for r in group),'invalid_admitted':sum(r['mathematical_status']=='INVALID' and r['operational_acceptance'] for r in group),'valid_blocked':sum(r['mathematical_status']=='VALID' and not r['operational_acceptance'] for r in group)})
        return {'paired_unit':'initial_candidate','independent_branch_observations':False,'branches':branches,'comparisons':comparisons,'usage_ledger':self.ledger(),'warning':'Branch cumulative tokens share inherited work and must not be summed as physical expenditure.'}
    def export(self):
        rows=[]
        for cid,c in self.candidates.items():
            for b in BRANCHES:
                ep=self.endpoint(cid,b)
                if not ep:continue
                if ep['source_initial_sha256'] != digest(sealed(self.base(cid)/'initial.json')['formulation']):raise Blocked('Initial binding mismatch.')
                if b in ('A2plus','A3') and ep['parent_A2_sha256'] != digest(self.endpoint(cid,'A2')):raise Blocked('A2 fork binding mismatch.')
                assessment_path=self.root/'adjudications'/f"{ep['formulation_sha256']}.json"
                adjudication=sealed(assessment_path) if assessment_path.exists() else {}
                state=ep['state']; human=ep.get('human_decision') or {};revision=human.get('initial_revision_request')
                rows.append({'candidate_id':cid,'profile':c['profile'],'scenario':c['scenario'],'draw':c['draw'],'branch':b,'formulation_sha256':ep['formulation_sha256'],'source_initial_sha256':ep['source_initial_sha256'],'parent_A2_sha256':ep.get('parent_A2_sha256'),'automatic_pass':ep['automatic_pass'],'operational_acceptance':ep['operational_acceptance'],'mathematical_status':adjudication.get('status','NOT_EVALUABLE' if state.get('available') is False else 'NOT_ADJUDICATED'),'final_atomic_cvr_percent':state['assessment'].get('cvr_percent'),'automatic_repairs':sum(not x.get('human_feedback') for x in state.get('repair_attempts',[])),'human_revision_requests':int(bool(revision)),'human_revision_type':(revision or {}).get('intervention_type',''),'human_decision':human.get('decision',''),'human_review_seconds':(human.get('review_seconds',0)+(revision or {}).get('review_seconds',0)) if b=='A3' else 0,'mathematical_content_changed_claimed':None if not revision else revision.get('intervention_type')=='mathematical_revision',**self.costs(cid,b)})
        report=self.root/'exports';report.mkdir(exist_ok=True)
        with (report/'branches.csv').open('w',newline='') as f:
            if rows:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        write(report/'status.json',self.status())
        write(report/'paired_comparisons.json',self.compare(rows))
        return {'status':'EXPORTED','rows':len(rows),'directory':str(report)}
