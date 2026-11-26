import argparse
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from reviewer96 import launcher as l

class DecisionBindingTests(unittest.TestCase):
    def fixture(self, root):
        work=root/'work';run=work/'runs'/'reviewer96_test';run.mkdir(parents=True)
        l.write_new(run/'run_spec.json',{'configuration':l.SYSTEMS['M2'][2]})
        l.write_new(run/'reviewer96_run.json',{'system':'M2','run_id':run.name,'included_in_published_results':False,'spec_sha256':l.sha(run/'run_spec.json')})
        state={'next_action':'await_hitl_review','formulation':{'x':1}}
        l.write_new(run/'state/s.json',state);l.write_new(run/'run_result.json',{'status':'AWAITING_HITL'})
        view=root/'view';view.mkdir();d=view/'SUBMITTED_DECISION.json'
        l.write_new(d,{'formulation_id':run.name,'expert_decision':'APPROVED','expert_name':'Reviewer','reviewer_role':'researcher','reviewed_at':'2026-11-26T00:00:00Z','attestation':'Reviewed'})
        names=['COMPLETE_DOSSIER.pdf','COMPLETE_DOSSIER.tex','ORIGINAL_DOSSIER.md','ORIGINAL_REVIEW_CARD.md','ORIGINAL_DECISION_TEMPLATE.json','compile_complete.log']
        for name in names:(view/name).write_bytes(b'%PDF-1.4 test fixture' if name.endswith('.pdf') else name.encode())
        l.write_new(view/'COMPLETE_MANIFEST.json',{'status':'COMPILED','run_id':run.name,
            'complete_pdf':str(view/'COMPLETE_DOSSIER.pdf'),'pdf_sha256':l.sha(view/'COMPLETE_DOSSIER.pdf'),
            'immutable_outputs':{name:l.sha(view/name) for name in names},
            'identity':{'state_sha256':l.sha(run/'state/s.json'),'formulation_sha256':l.stable(state['formulation'])}})
        return work,run,d

    def test_valid_current_decision_is_sealed_without_modifying_template(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,d=self.fixture(Path(t));before=d.read_bytes()
            with patch.object(l,'WORK',work),patch.object(l,'execute',return_value={'status':'called'}) as execute:
                self.assertEqual(l.resume(argparse.Namespace(live=True,run_dir=run,decision_file=d))['status'],'called')
                sealed=execute.call_args.args[2];self.assertEqual(sealed.read_bytes(),before)
                self.assertNotEqual(sealed,d)
            self.assertEqual(d.read_bytes(),before)

    def test_stale_decision_refused_before_execution(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,d=self.fixture(Path(t));s=l.read(run/'state/s.json');s['formulation']['x']=2
            (run/'state/s.json').write_text(json.dumps(s))
            with patch.object(l,'WORK',work),patch.object(l,'execute') as execute,self.assertRaisesRegex(ValueError,'stale'):
                l.resume(argparse.Namespace(live=True,run_dir=run,decision_file=d))
            execute.assert_not_called()

    def test_terminal_failure_not_restarted(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,d=self.fixture(Path(t));(run/'run_result.json').write_text('{"status":"FAIL"}')
            with patch.object(l,'WORK',work),self.assertRaisesRegex(ValueError,'terminal'):
                l.resume(argparse.Namespace(live=True,run_dir=run,decision_file=d))

    def test_other_run_decision_refused(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,d=self.fixture(Path(t));v=l.read(d);v['formulation_id']='other';d.write_text(json.dumps(v))
            with patch.object(l,'WORK',work),self.assertRaisesRegex(ValueError,'another'):
                l.resume(argparse.Namespace(live=True,run_dir=run,decision_file=d))

    def test_missing_model_never_reaches_provider(self):
        with self.assertRaisesRegex(ValueError,'Explicit'):
            l.start(argparse.Namespace(live=True,model=None,endpoint=None))

    def test_endpoint_rejects_embedded_secret(self):
        with self.assertRaisesRegex(ValueError,'HTTPS'):
            l.start(argparse.Namespace(live=True,model='m',endpoint='https://secret@example.org/v1'))

    def test_unavailable_review_never_reaches_engine(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,d=self.fixture(Path(t));p=d.parent/'COMPLETE_MANIFEST.json'
            m=l.read(p);m['status']='UNAVAILABLE';p.write_text(json.dumps(m))
            with patch.object(l,'WORK',work),patch.object(l,'execute') as execute,self.assertRaisesRegex(ValueError,'COMPILED'):
                l.resume(argparse.Namespace(live=True,run_dir=run,decision_file=d))
            execute.assert_not_called()

    def test_pdf_tamper_never_reaches_engine(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,d=self.fixture(Path(t));(d.parent/'COMPLETE_DOSSIER.pdf').write_bytes(b'%PDF-1.4 changed')
            with patch.object(l,'WORK',work),patch.object(l,'execute') as execute,self.assertRaisesRegex(ValueError,'hash mismatch'):
                l.resume(argparse.Namespace(live=True,run_dir=run,decision_file=d))
            execute.assert_not_called()

    def test_original_dossier_tamper_refused(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,d=self.fixture(Path(t));(d.parent/'ORIGINAL_DOSSIER.md').write_text('changed')
            with patch.object(l,'WORK',work),self.assertRaisesRegex(ValueError,'hash mismatch'):
                l.resume(argparse.Namespace(live=True,run_dir=run,decision_file=d))

    def test_incomplete_presentation_inventory_refused(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,d=self.fixture(Path(t));p=d.parent/'COMPLETE_MANIFEST.json'
            m=l.read(p);m['immutable_outputs']={};p.write_text(json.dumps(m))
            with patch.object(l,'WORK',work),self.assertRaisesRegex(ValueError,'incomplete'):
                l.resume(argparse.Namespace(live=True,run_dir=run,decision_file=d))

    def test_presentation_inventory_traversal_refused(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,d=self.fixture(Path(t));p=d.parent/'COMPLETE_MANIFEST.json'
            m=l.read(p);m['immutable_outputs']['../outside']='0'*64;p.write_text(json.dumps(m))
            with patch.object(l,'WORK',work),self.assertRaisesRegex(ValueError,'Unsafe'):
                l.resume(argparse.Namespace(live=True,run_dir=run,decision_file=d))

    def test_wrong_pdf_path_refused(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,d=self.fixture(Path(t));p=d.parent/'COMPLETE_MANIFEST.json'
            m=l.read(p);m['complete_pdf']=str(d.parent/'different.pdf');p.write_text(json.dumps(m))
            with patch.object(l,'WORK',work),self.assertRaisesRegex(ValueError,'PDF path'):
                l.resume(argparse.Namespace(live=True,run_dir=run,decision_file=d))
