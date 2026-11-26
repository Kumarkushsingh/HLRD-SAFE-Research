import argparse
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from reviewer96 import launcher as l
from reviewer96 import continuation as c

class ContinuationTests(unittest.TestCase):
    def fixture(self,root):
        work=root/'work';run=work/'runs'/'reviewer96_feedback';run.mkdir(parents=True)
        l.write_new(run/'run_spec.json',{'configuration':l.SYSTEMS['M2'][2]})
        l.write_new(run/'reviewer96_run.json',{'system':'M2','run_id':run.name,'included_in_published_results':False,'spec_sha256':l.sha(run/'run_spec.json')})
        dossier=run/'artifacts/dossier.md';dossier.parent.mkdir();dossier.write_text('Verifier failing: give guidance only')
        template=run/'artifacts/template.json'
        l.write_new(template,{'pause_type':'human_repair_feedback','run_id':run.name,'comments':'','issues':[],'required_revisions':[]})
        state={'run_id':run.name,'next_action':'await_human_repair_feedback','status':'paused','formulation':{'x':1},
               'repair_attempts':[{'human_feedback':False},{'human_feedback':False}],'code_repair_attempts':[],'hitl_dossier_path':str(dossier)}
        l.write_new(run/'state/state.json',state)
        l.write_new(run/'run_result.json',{'status':'AWAITING_HITL','hitl_dossier_path':str(dossier),'details':{'human_decision_template_path':str(template)}})
        return work,run,state

    def submitted(self,work,run):
        with patch.object(l,'WORK',work):view=c.feedback_view(argparse.Namespace(run_dir=run))
        p=Path(view['feedback_working_copy']);d=l.read(p)
        d.update(expert_name='Reviewer',reviewer_role='researcher',reviewed_at='2026-11-26T00:00:00Z',comments='Restrict the route activation domain to visited nodes.')
        p.write_text(json.dumps(d));return p

    def test_guidance_routes_to_original_input_slot_without_editing_state(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,state=self.fixture(Path(t));p=self.submitted(work,run);before=(run/'state/state.json').read_bytes()
            with patch.object(l,'WORK',work),patch.object(l,'execute',return_value={'status':'delegated'}) as execute:
                out=c.feedback(argparse.Namespace(run_dir=run,feedback_file=p,live=True))
                self.assertEqual(out['status'],'delegated')
                sealed=execute.call_args.args[2]
                self.assertEqual(l.read(sealed)['pause_type'],'human_repair_feedback')
                self.assertNotIn('expert_decision',l.read(sealed))
            self.assertEqual((run/'state/state.json').read_bytes(),before)
            self.assertEqual(c.counts(l.read(run/'state/state.json'))['formulation_repairs'],2)

    def test_feedback_cannot_approve(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,state=self.fixture(Path(t));p=self.submitted(work,run);d=l.read(p);d['expert_decision']='APPROVED';p.write_text(json.dumps(d))
            with patch.object(l,'WORK',work),patch.object(l,'execute') as execute,self.assertRaisesRegex(ValueError,'forbids approval'):
                c.feedback(argparse.Namespace(run_dir=run,feedback_file=p,live=True))
            execute.assert_not_called()

    def test_stale_feedback_is_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,state=self.fixture(Path(t));p=self.submitted(work,run);state['formulation']={'x':2};(run/'state/state.json').write_text(json.dumps(state))
            with patch.object(l,'WORK',work),self.assertRaisesRegex(ValueError,'stale'):
                c.feedback(argparse.Namespace(run_dir=run,feedback_file=p,live=True))

    def test_changed_feedback_dossier_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,state=self.fixture(Path(t));p=self.submitted(work,run);(p.parent/'ORIGINAL_FEEDBACK_DOSSIER.md').write_text('changed')
            with patch.object(l,'WORK',work),self.assertRaisesRegex(ValueError,'evidence changed'):
                c.feedback(argparse.Namespace(run_dir=run,feedback_file=p,live=True))

    def test_feedback_needs_explicit_live(self):
        with self.assertRaisesRegex(ValueError,'--live'):c.feedback(argparse.Namespace(live=False))

    def test_recovery_needs_explicit_live(self):
        with self.assertRaisesRegex(ValueError,'--live'):c.recover(argparse.Namespace(live=False))

    def test_provider_retry_needs_typed_nonsemantic_evidence(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);s={'next_action':'generate_code','status':'provider_transport_retry_required'}
            r={'status':'AWAITING_RETRY','failure_classification':'provider_transport_retry_required','details':{'repair_budget_consumed':False}}
            self.assertEqual(c.recovery_classification(p,{'system':'M2'},s,r),'typed_provider_transport_retry')
            r['details']['repair_budget_consumed']=True
            with self.assertRaisesRegex(ValueError,'inconsistent'):c.recovery_classification(p,{'system':'M2'},s,r)

    def test_scientific_failure_not_retried(self):
        with self.assertRaisesRegex(ValueError,'Terminal'):
            c.recovery_classification(Path('.'),{'system':'M2'},{'next_action':'failed','status':'code_repair_budget_exhausted'},{'status':'FAIL'})

    def test_baseline_is_not_silently_restarted(self):
        with self.assertRaisesRegex(ValueError,'M2 only'):
            c.recovery_classification(Path('.'),{'system':'M1'},{'next_action':'generate_code'},None)

    def test_expired_container_licence_requires_worker_evidence(self):
        with tempfile.TemporaryDirectory() as t:
            run=Path(t);p=run/'artifacts/container_execution/attempt/export.log';p.parent.mkdir(parents=True)
            p.write_text(json.dumps({'version':'hlrd_safe_worker_exception_v1','phase':'export','origin':'worker_or_environment','error_type':'GurobiError','message':'License expired 2026-11-23'}))
            s={'next_action':'execute_code','status':'execute_code_error','code_validation_report':{'status':'PASS'}}
            self.assertEqual(c.recovery_classification(run,{'system':'M2'},s,{'status':'FAIL'}),'container_export_licence_expiry')
            p.write_text('generated model invalid')
            with self.assertRaisesRegex(ValueError,'No supported'):c.recovery_classification(run,{'system':'M2'},s,{'status':'FAIL'})

    def test_interrupted_result_absent_requires_lifecycle_evidence(self):
        with tempfile.TemporaryDirectory() as t:
            run=Path(t);s={'status':'running','next_action':'generate_code'}
            with self.assertRaisesRegex(ValueError,'checkpoint'):c.recovery_classification(run,{'system':'M2'},s,None)
            p=run/'artifacts/event_log.jsonl';p.parent.mkdir();p.write_text('{"event":"transition_selected"}\\n')
            self.assertEqual(c.recovery_classification(run,{'system':'M2'},s,None),'interrupted_m2_invocation')

    def test_attempt_archive_preserves_failed_result_and_partial_usage(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);work,run,state=self.fixture(root)
            usage=run/'artifacts/partial_usage.json';usage.write_text('{"usage_complete":false}')
            result=(run/'run_result.json').read_bytes()
            with patch.object(l,'WORK',work):snapshot=c.preserve_attempt(run,'test interruption')
            (run/'run_result.json').write_text('{"status":"PASS"}')
            self.assertEqual((snapshot/'run_result.json').read_bytes(),result)
            self.assertEqual((snapshot/'artifacts/partial_usage.json').read_bytes(),usage.read_bytes())
            self.assertTrue((snapshot/'INVOCATION_SNAPSHOT.json').exists())
