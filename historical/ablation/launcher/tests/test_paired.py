import copy
import csv
import json
import io
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from paired_ablation.core import Study,Blocked,BRANCHES,digest,envelope,immutable,sealed,write,read

BASE=Path(__file__).resolve().parents[1]
class FakeEngine:
    def __init__(self,fail_until=0):self.calls=[];self.fail_until=fail_until
    def begin(self,d,s):pass
    def plan(self,cid,ctx):self.calls.append((cid,'plan'));return {'formulation_plan':{'fresh':cid}}
    def generate(self,cid,ctx,plan):
        self.calls.append((cid,'initial'))
        return {'formulation':{'id':cid,'revision':0},'formulation_plan':plan['formulation_plan'],'repair_attempts':[],'assessment':{'automatic_pass':self.fail_until==0,'cvr_percent':0 if self.fail_until==0 else 10}}
    def repair(self,cid,ctx,saved,human):
        self.calls.append((cid,'human' if human else 'auto'))
        saved=copy.deepcopy(saved);saved['formulation']['revision']+=1
        saved['repair_attempts'].append({'human_feedback':human,'repair_engine':'fake'})
        passed=bool(human) or saved['formulation']['revision']>=self.fail_until
        saved['assessment']={'automatic_pass':passed,'cvr_percent':0 if passed else 10};return saved
    def dossier(self,path,r):Path(path).write_text('A3 ONLY: '+json.dumps(r))

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'study'
        self.design=read(BASE/'design.json');self.engine=FakeEngine()
        m={'design':self.design,'repo':'unused','token_ceiling':2000000}
        write(self.root/'manifest.json',envelope(m))
        for p in ('MH2','MH9','MH17'):
            for sc in ('standard','hub_failure','route_blockage'):
                write(self.root/'contexts'/f'{p}_{sc}.json',envelope({'pir':{},'grounded_context':{'context':p+sc}}))
        self.s=Study(self.root,self.engine);self.cid=self.design['initial_generation_schedule'][0]
    def tearDown(self):self.tmp.cleanup()
    def automatic(self,fail=0):self.engine.fail_until=fail;self.s.generate();self.s.automatic()
    def decision(self,which='APPROVED'):
        info=self.s.review(self.cid);binding=sealed(info['binding'])
        d={k:binding[k] for k in ('candidate_id','phase','formulation_sha256','A2_history_sha256','reviewed_state_sha256')}
        d.update(decision=which,reviewer_name='Offline test reviewer',reviewer_role='unit_test',attestation='Offline fixture, not a scientific approval',review_seconds=5,comments='Fixture',intervention_type='approval_only' if which=='APPROVED' else 'reviewer_rejection' if which=='REJECTED' else 'mathematical_revision',issues=[{'issue_id':'t','category':'objective','affected_elements':['OBJ'],'required_change':'fix'}],required_revisions=['fix'])
        return d
    def test_matrix_135(self):
        self.assertEqual(len(self.s.candidates),27)
        self.assertEqual(len({v for c in self.s.candidates.values() for v in c['branch_ids'].values()}),135)
    def test_all_initials_before_repair(self):
        with self.assertRaises(Blocked):self.s.automatic()
        self.assertEqual(self.engine.calls,[])
    def test_fresh_plans_and_initials_once(self):
        self.s.generate();self.s.generate()
        self.assertEqual(sum(t=='plan' for _,t in self.engine.calls),27)
        self.assertEqual(sum(t=='initial' for _,t in self.engine.calls),27)
    def test_unchanged_A0_A1_and_no_repairs(self):
        self.automatic()
        for cid in self.s.candidates:
            self.assertEqual(self.s.endpoint(cid,'A0')['formulation_sha256'],self.s.endpoint(cid,'A1')['formulation_sha256'])
        self.assertFalse(any(t=='auto' for _,t in self.engine.calls))
    def test_two_automatic_repairs_maximum(self):
        self.automatic(99)
        self.assertEqual(sum(t=='auto' for _,t in self.engine.calls),54)
        self.assertFalse(self.s.endpoint(self.cid,'A2')['automatic_pass'])
    def test_extra_carries_passing_A2(self):
        self.automatic();n=len(self.engine.calls);self.s.extra()
        self.assertEqual(len(self.engine.calls),n)
        self.assertEqual(self.s.endpoint(self.cid,'A2plus')['formulation_sha256'],self.s.endpoint(self.cid,'A2')['formulation_sha256'])
    def test_extra_one_and_same_parent(self):
        self.automatic(3);self.s.extra();n=len(self.engine.calls);self.s.extra()
        self.assertEqual(len(self.engine.calls),n)
        self.assertEqual(sum(t=='auto' for _,t in self.engine.calls),81)
        self.assertTrue(self.s.endpoint(self.cid,'A2plus')['automatic_pass'])
        self.assertEqual(self.s.endpoint(self.cid,'A2plus')['parent_A2_sha256'],digest(self.s.endpoint(self.cid,'A2')))
    def test_A3_pauses_without_decision(self):
        self.automatic();n=len(self.engine.calls)
        self.assertEqual(self.s.human(self.cid)['status'],'AWAITING_HUMAN_REVIEW')
        self.assertEqual(n,len(self.engine.calls))
    def test_failed_A2_is_reviewable_but_not_approvable(self):
        self.automatic(99)
        with self.assertRaises(Blocked):self.s.decision(self.cid,self.decision())
    def test_identity_attestation_required(self):
        self.automatic();d=self.decision();d['attestation']=''
        with self.assertRaises(Blocked):self.s.decision(self.cid,d)
    def test_hash_mismatch_rejected(self):
        self.automatic();d=self.decision();d['formulation_sha256']='wrong'
        with self.assertRaises(Blocked):self.s.decision(self.cid,d)
    def test_review_seconds_required(self):
        self.automatic();d=self.decision();d['review_seconds']=None
        with self.assertRaises(Blocked):self.s.decision(self.cid,d)
    def test_approval_no_repair(self):
        self.automatic();self.s.decision(self.cid,self.decision());n=len(self.engine.calls);self.s.human(self.cid)
        self.assertEqual(len(self.engine.calls),n);self.assertTrue(self.s.endpoint(self.cid,'A3')['operational_acceptance'])
    def test_human_branches_from_A2_not_A2plus(self):
        self.automatic(99);self.s.extra();a2=self.s.endpoint(self.cid,'A2')
        self.s.decision(self.cid,self.decision('NEEDS_REVISION'));self.s.human(self.cid)
        revised=sealed(self.s.base(self.cid)/'operations/human_1/result.json')
        self.assertEqual(revised['formulation']['revision'],a2['state']['formulation']['revision']+1)
        self.assertEqual(revised['repair_attempts'][-1]['human_feedback']['decision'],'NEEDS_REVISION')
        self.s.decision(self.cid,self.decision());self.s.human(self.cid)
        self.assertEqual(self.s.endpoint(self.cid,'A3')['parent_A2_sha256'],digest(a2))
    def test_single_human_budget(self):
        self.automatic(99);self.s.decision(self.cid,self.decision('NEEDS_REVISION'));self.s.human(self.cid);self.s.human(self.cid)
        self.assertEqual(sum(t=='human' for _,t in self.engine.calls),1)
        with self.assertRaises(Blocked):self.s.decision(self.cid,self.decision('NEEDS_REVISION'))
    def test_A3_dossier_excludes_extra(self):
        self.automatic(3);self.s.extra();view=self.s.review(self.cid);text=Path(view['dossier']).read_text()
        self.assertNotIn('A2plus',text)
        self.assertEqual(sealed(view['binding'])['state']['formulation']['revision'],2)
    def test_revision_requires_structured_feedback(self):
        self.automatic(99);d=self.decision('NEEDS_REVISION');d['issues']=[]
        with self.assertRaises(Blocked):self.s.decision(self.cid,d)
    def test_rejection_terminal_not_success(self):
        self.automatic(99);self.s.decision(self.cid,self.decision('REJECTED'));self.s.human(self.cid)
        self.assertFalse(self.s.endpoint(self.cid,'A3')['operational_acceptance'])
    def test_immutable_endpoints(self):
        self.automatic();p=self.s.base(self.cid)/'branches/A2.json'
        with self.assertRaises(Blocked):immutable(p,{'anything':'different'})
    def test_corruption_detected(self):
        self.automatic();p=self.s.base(self.cid)/'branches/A2.json';d=read(p);d['payload']['automatic_pass']=False;write(p,d)
        with self.assertRaises(Blocked):self.s.endpoint(self.cid,'A2')
    def test_A0_invalid_admitted_A1_blocked(self):
        self.automatic(99)
        self.assertTrue(self.s.endpoint(self.cid,'A0')['operational_acceptance'])
        self.assertFalse(self.s.endpoint(self.cid,'A1')['operational_acceptance'])
    def test_no_inferred_mathematical_success(self):
        self.automatic();self.s.export();rows=list(csv.DictReader(io.StringIO((self.root/'exports/branches.csv').read_text())))
        self.assertTrue(all(r['mathematical_status']=='NOT_ADJUDICATED' for r in rows))
    def test_independent_assessment_hash_bound(self):
        self.automatic()
        for cid in self.s.candidates:
            original=self.cid;self.cid=cid;self.s.decision(cid,self.decision());self.s.human(cid);self.cid=original
        self.s.assessment_pack()
        self.s.adjudicate({'formulation_sha256':self.s.endpoint(self.cid,'A2')['formulation_sha256'],'status':'VALID','assessor':'offline assessor','rationale':'fixture','independent_of_A3_reviewer':True,'checklist':{k:'PASS' for k in ('objective','domains','hub_count','assignment','access_incidence','origin_balance','destination_balance','hub_pair_allocation','route_activation','arc_capacity','scenario')}})
        self.s.export();rows=list(csv.DictReader(io.StringIO((self.root/'exports/branches.csv').read_text())))
        self.assertEqual(next(r for r in rows if r['candidate_id']==self.cid)['mathematical_status'],'VALID')
    def test_bad_assessment_hash_rejected(self):
        with self.assertRaises(Blocked):self.s.adjudicate({'formulation_sha256':'bad','status':'VALID','assessor':'a','rationale':'x','checklist':{'x':'PASS'}})
    def test_no_repeat_after_completed_operation(self):
        n=[0]
        def op():n[0]+=1;return {'v':n[0]}
        a=self.s.operation(self.cid,'test',op);b=self.s.operation(self.cid,'test',op)
        self.assertEqual(a,b);self.assertEqual(n[0],1)
    def test_pending_generations_do_not_export_success(self):
        self.s.export();self.assertEqual(self.s.status()['initials'],0)
        self.assertEqual(self.s.status()['completed_branches']['A3'],0)

    def test_unavailable_initial_is_not_admitted_or_repaired(self):
        self.s.generate()
        p=self.s.base(self.cid)/'initial.json';initial=sealed(p)
        initial.update(available=False,formulation=None,assessment={'automatic_pass':False,'cvr_percent':None})
        write(p,envelope(initial));self.s.automatic();self.s.extra()
        self.assertFalse(self.s.endpoint(self.cid,'A0')['operational_acceptance'])
        self.assertFalse(any(cid==self.cid and t=='auto' for cid,t in self.engine.calls))
        with self.assertRaises(Blocked):self.s.decision(self.cid,self.decision('NEEDS_REVISION'))
        self.s.decision(self.cid,self.decision('REJECTED'));self.s.human(self.cid)
        self.s.export()
        rows=list(csv.DictReader(io.StringIO((self.root/'exports/branches.csv').read_text())))
        self.assertEqual(next(r for r in rows if r['candidate_id']==self.cid)['mathematical_status'],'NOT_EVALUABLE')
    def test_paired_summary_does_not_invent_rescues(self):
        self.automatic();self.s.extra();self.s.export()
        report=read(self.root/'exports/paired_comparisons.json')
        self.assertTrue(all(x['rescues_invalid_to_valid']==0 for x in report['comparisons']))
        self.assertTrue(all(x['mathematically_adjudicated_pairs']==0 for x in report['comparisons']))
    def test_retry_requires_receipt_inside_study(self):
        with self.assertRaises(Blocked):self.s.retry_delivery('/tmp/delivery.json','retry')
    def test_retry_preserves_uncertain_usage(self):
        p=self.s.base(self.cid)/'operations/test/calls/0001/delivery.json'
        write(p,{'status':'DELIVERY_FAILED_OR_UNKNOWN','accounted_tokens':100,'request_sha256':'h'})
        self.s.retry_delivery(p,'Offline recovery fixture')
        self.assertFalse(p.exists());self.assertEqual(self.s.ledger()['conservative_accounted_tokens'],100)
    def test_saved_response_cannot_be_redrawn(self):
        p=self.s.base(self.cid)/'operations/test/calls/0001/delivery.json'
        write(p,{'status':'DELIVERY_FAILED_OR_UNKNOWN'});write(p.parent/'response.json',envelope({'text':'{}'}))
        with self.assertRaises(Blocked):self.s.retry_delivery(p,'retry')
    def test_representation_revision_is_separate(self):
        self.automatic(99);d=self.decision('NEEDS_REVISION');d['intervention_type']='representation_only_revision'
        self.s.decision(self.cid,d);self.s.human(self.cid);self.s.decision(self.cid,self.decision());self.s.human(self.cid);self.s.export()
        rows=list(csv.DictReader(io.StringIO((self.root/'exports/branches.csv').read_text())))
        row=next(r for r in rows if r['candidate_id']==self.cid and r['branch']=='A3')
        self.assertEqual(row['human_revision_type'],'representation_only_revision')
        self.assertEqual(row['mathematical_content_changed_claimed'],'False')

    def test_blinded_assessment_waits_for_A3(self):
        self.automatic()
        with self.assertRaises(Blocked):self.s.assessment_pack()

class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.cfg=SimpleNamespace(model='m',temperature=None,max_output_tokens=10,reasoning_effort='medium')
        class Delegate:
            def __init__(self,owner):
                self.owner=owner;self.default_config=owner.cfg;self.no_schema_json_transport='json_object';self.last_response=None;self.last_request_metadata={}
            def complete(self,**kw):
                self.owner.count+=1
                return SimpleNamespace(text='{}',model='m',raw_response={'usage':{'input_tokens':7,'output_tokens':2,'total_tokens':9}})
        self.count=0;self.delegate=Delegate(self);self.study=SimpleNamespace(root=self.root,manifest={'token_ceiling':1000000})
    def tearDown(self):self.tmp.cleanup()
    def client(self):
        from paired_ablation.engine import JournalClient
        return JournalClient(self.delegate,self.root/'candidates/c/operations/o',self.study)
    def test_responses_reused(self):
        # Replay returns native LLMTextResponse; requires the qualified engine on PYTHONPATH.
        self.client().complete(system_prompt='s',user_prompt='u')
        self.client().complete(system_prompt='s',user_prompt='u');self.assertEqual(self.count,1)
    def test_changed_prompt_rejected(self):
        self.client().complete(system_prompt='s',user_prompt='u')
        with self.assertRaises(Blocked):self.client().complete(system_prompt='s',user_prompt='changed')
    def test_ceiling_prevents_network(self):
        self.study.manifest['token_ceiling']=1
        with self.assertRaises(Blocked):self.client().complete(system_prompt='s',user_prompt='u')
        self.assertEqual(self.count,0)
    def test_pending_delivery_not_resent(self):
        directory=self.root/'candidates/c/operations/o/calls/0001';write(directory/'delivery.json',{'status':'IN_FLIGHT'})
        with self.assertRaises(Blocked):self.client().complete(system_prompt='s',user_prompt='u')
        self.assertEqual(self.count,0)
    def test_input_output_usage_preserved(self):
        self.client().complete(system_prompt='s',user_prompt='u')
        d=read(self.root/'candidates/c/operations/o/calls/0001/delivery.json')
        self.assertEqual(d['measured_terminal_usage'],{'input_tokens':7,'output_tokens':2,'total_tokens':9})
    def test_missing_usage_not_zero(self):
        self.delegate.complete=lambda **kw:SimpleNamespace(text='{}',model='m',raw_response={})
        self.client().complete(system_prompt='s',user_prompt='u')
        d=read(self.root/'candidates/c/operations/o/calls/0001/delivery.json')
        self.assertIsNone(d['measured_terminal_usage']);self.assertFalse(d['transport_usage_complete']);self.assertGreater(d['accounted_tokens'],0)

if __name__=='__main__':unittest.main()
