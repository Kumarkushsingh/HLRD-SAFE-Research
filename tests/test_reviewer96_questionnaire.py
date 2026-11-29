import argparse
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from reviewer96 import launcher as l
from reviewer96 import questionnaire as q


class QuestionnaireTests(unittest.TestCase):
    def fixture(self, root, guidance=False, completed=False):
        root=root.resolve(); work=root/'work';run=work/'runs'/'reviewer96_m2_questionnaire'
        run.mkdir(parents=True)
        l.write_new(run/'run_spec.json',{'configuration':l.SYSTEMS['M2'][2]})
        l.write_new(run/'reviewer96_run.json',{'system':'M2','run_id':run.name,
            'included_in_published_results':False,'spec_sha256':l.sha(run/'run_spec.json')})
        state={'run_id':run.name,'formulation':{'x':1},
               'next_action':'complete' if completed else ('await_human_repair_feedback' if guidance else 'await_hitl_review'),
               'repair_attempts':[],'code_repair_attempts':[]}
        l.write_new(run/'state/state.json',state)
        l.write_new(run/'run_result.json',{'status':'PASS' if completed else 'AWAITING_HITL',
                                           'next_action':state['next_action'],'validated_feasible':completed})
        view=work/'reviews'/'example';view.mkdir(parents=True)
        original={'run_id':run.name,'pause_type':'human_repair_feedback'} if guidance else {
            'formulation_id':run.name,'attestation':'I reviewed this exact candidate.','expert_decision':''}
        template=view/('ORIGINAL_FEEDBACK_TEMPLATE.json' if guidance else 'ORIGINAL_DECISION_TEMPLATE.json')
        l.write_new(template,original)
        if guidance:
            names=['ORIGINAL_FEEDBACK_DOSSIER.md','FAILING_FORMULATION.json','CHECKER_REPORTS.json','REPAIR_GUIDANCE.md']
            for name in names:(view/name).write_text('fixture')
            l.write_new(view/'FEEDBACK_MANIFEST.json',{'status':'GUIDANCE_ONLY','run_id':run.name,
                'state_sha256':l.sha(run/'state/state.json'),'formulation_sha256':l.stable(state['formulation']),
                'repair_counts':{'formulation_repairs':0,'human_guided_repairs':0,'code_repairs':0},
                'immutable_outputs':{p.name:l.sha(p) for p in view.iterdir()}})
        else:
            names=['COMPLETE_DOSSIER.pdf','COMPLETE_DOSSIER.tex','ORIGINAL_DOSSIER.md',
                   'ORIGINAL_REVIEW_CARD.md','compile_complete.log']
            for name in names:(view/name).write_bytes(b'%PDF-1.4 fixture' if name.endswith('.pdf') else b'fixture')
            l.write_new(view/'COMPLETE_MANIFEST.json',{'status':'COMPILED','run_id':run.name,
                'identity':{'state_sha256':l.sha(run/'state/state.json'),'formulation_sha256':l.stable(state['formulation'])},
                'complete_pdf':str(view/'COMPLETE_DOSSIER.pdf'),'pdf_sha256':l.sha(view/'COMPLETE_DOSSIER.pdf'),
                'immutable_outputs':{p.name:l.sha(p) for p in view.iterdir()}})
        return work,run,view,template

    def interact(self,work,run,answers):
        with patch.object(l,'WORK',work),patch('sys.stdin.isatty',return_value=True),\
             patch('builtins.input',side_effect=answers),contextlib.redirect_stdout(io.StringIO()),\
             patch.object(l,'execute',side_effect=AssertionError('Questionnaire invoked engine')):
            return q.questionnaire(argparse.Namespace(run_dir=run,open=False))

    def test_approval_saves_timestamp_and_bound_json_without_engine(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,view,template=self.fixture(Path(t));before=template.read_bytes();state=(run/'state/state.json').read_bytes()
            r=self.interact(work,run,['Reviewer','Researcher','1','','','REVIEWED','SAVE'])
            self.assertEqual(r['status'],'DECISION_SAVED')
            d=l.read(r['file']);self.assertEqual(d['expert_decision'],'APPROVED')
            self.assertTrue(d['reviewed_at'].endswith('+00:00'))
            self.assertEqual(d['attestation'],'I reviewed this exact candidate.')
            self.assertEqual(template.read_bytes(),before);self.assertEqual((run/'state/state.json').read_bytes(),state)
            with patch.object(l,'WORK',work):
                self.assertEqual(q.saved_input(run,'decision'),Path(r['file']))

    def test_no_default_decision_and_required_revision_multiline(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,view,template=self.fixture(Path(t))
            r=self.interact(work,run,['Reviewer','Researcher','','2','','','Correct route scope','Keep OD nodes','.','REVIEWED','SAVE'])
            d=l.read(r['file']);self.assertEqual(d['expert_decision'],'NEEDS_REVISION')
            self.assertEqual(d['required_revisions'],['Correct route scope','Keep OD nodes'])

    def test_guidance_cannot_approve(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,view,template=self.fixture(Path(t),guidance=True)
            r=self.interact(work,run,['Reviewer','Researcher','','Correct the missing index','.','REVIEWED','SAVE'])
            d=l.read(r['file']);self.assertNotIn('expert_decision',d)
            self.assertEqual(r['status'],'GUIDANCE_SAVED')
            with patch.object(l,'WORK',work):
                self.assertEqual(q.saved_input(run,'feedback'),Path(r['file']))
                with self.assertRaises(ValueError):q.saved_input(run,'decision')

    def test_cancel_during_each_prompt_saves_nothing(self):
        answers=['Reviewer','Researcher','1','','','REVIEWED','SAVE']
        for position in range(len(answers)):
            with self.subTest(position=position),tempfile.TemporaryDirectory() as t:
                work,run,view,template=self.fixture(Path(t))
                r=self.interact(work,run,answers[:position]+[':cancel'])
                self.assertEqual(r['status'],'CANCELLED')
                self.assertFalse((run/'questionnaire_ready.json').exists())
                self.assertFalse(list(view.glob('SAVED_*.json')))

    def test_eof_saves_nothing(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,view,template=self.fixture(Path(t))
            r=self.interact(work,run,[EOFError()])
            self.assertEqual(r['status'],'CANCELLED')
            self.assertFalse((run/'questionnaire_ready.json').exists())

    def test_completed_run_is_readonly_and_creates_no_decision(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,view,template=self.fixture(Path(t),completed=True)
            before={str(p):p.read_bytes() for p in work.rglob('*') if p.is_file()}
            r=self.interact(work,run,[])
            self.assertEqual(r['status'],'READ_ONLY')
            self.assertEqual(before,{str(p):p.read_bytes() for p in work.rglob('*') if p.is_file()})

    def test_candidate_change_before_save_is_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,view,template=self.fixture(Path(t))
            answers=iter(['Reviewer','Researcher','1','','','REVIEWED','SAVE'])
            def reply(*args):
                value=next(answers)
                if value=='SAVE':
                    p=run/'state/state.json';d=l.read(p);d['formulation']={'x':2};p.write_text(json.dumps(d))
                return value
            with self.assertRaisesRegex(ValueError,'Candidate changed'):
                self.interact(work,run,reply)
            self.assertFalse(list(view.glob('SAVED_*.json')))

    def test_pdf_change_before_save_is_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,view,template=self.fixture(Path(t))
            answers=iter(['Reviewer','Researcher','1','','','REVIEWED','SAVE'])
            def reply(*args):
                value=next(answers)
                if value=='SAVE':(view/'COMPLETE_DOSSIER.pdf').write_bytes(b'%PDF-tampered')
                return value
            with self.assertRaisesRegex(ValueError,'hash mismatch'):
                self.interact(work,run,reply)
            self.assertFalse(list(view.glob('SAVED_*.json')))

    def test_saved_file_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,view,template=self.fixture(Path(t))
            r=self.interact(work,run,['Reviewer','Researcher','1','','','REVIEWED','SAVE'])
            Path(r['file']).write_text('{}')
            with patch.object(l,'WORK',work),self.assertRaisesRegex(ValueError,'changed'):
                q.saved_input(run,'decision')

    def test_automatic_run_selection_needs_no_dossier_or_json_path(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,view,template=self.fixture(Path(t))
            with patch.object(l,'WORK',work):
                selected,ident=q.choose_run()
                self.assertEqual(selected,run)

    def test_resume_resolves_saved_decision_and_keeps_existing_gate(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,view,template=self.fixture(Path(t))
            r=self.interact(work,run,['Reviewer','Researcher','1','','','REVIEWED','SAVE'])
            with patch.object(l,'WORK',work),patch.object(l,'execute',return_value={'status':'test-only'}) as execute:
                result=l.resume(argparse.Namespace(live=True,run_dir=run,decision_file=None))
                self.assertEqual(result['status'],'test-only');self.assertEqual(execute.call_count,1)
                self.assertEqual(l.read(execute.call_args.args[2])['expert_decision'],'APPROVED')
