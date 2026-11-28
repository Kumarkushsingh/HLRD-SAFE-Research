"""Completed clarification export is bound, read-only and independently inspectable."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile
from unittest.mock import patch
from reviewer96 import launcher as l, clarification as c
from reviewer96.qualification_export import export
import test_reviewer96_clarification as clarification_tests
valid_pir = clarification_tests.valid_pir


class ClarificationExportTests(unittest.TestCase):
    def fixture(self, root, checkpoint=True):
        work,run=clarification_tests.ClarificationTests().fixture(root)
        q=work/'qualifications/test/backend_qualification.json';l.write_new(q,{'status':'PASS'})
        p=run/'reviewer96_run.json';ident=l.read(p);ident.update(qualification=str(q),qualification_sha256=l.sha(q));p.write_text(json.dumps(ident))
        a=argparse.Namespace(run_dir=run,live=False,clarification_file=None)
        with patch.object(l,'WORK',work),patch.object(c.sys.stdin,'isatty',return_value=True),patch('builtins.input',side_effect=['R','Role','3','','SAVE']),patch.object(c,'preflight',return_value=valid_pir()),contextlib.redirect_stdout(io.StringIO()):
            saved=c.questionnaire(a)
            a.live=True
            with patch.object(l,'execute',return_value={'status':'AWAITING_HITL'}):c.clarify(a)
        if checkpoint:
            snapshot=work/'invocation_evidence'/run.name/'before_clarify'
            for name in ['state/state.json','run_spec.json','run_result.json']:
                dst=snapshot/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(run/name,dst)
        state=l.current_state(run);state.update(status='completed',next_action='complete',pir=valid_pir());(run/'state/state.json').write_text(json.dumps(state))
        (run/'run_result.json').write_text(json.dumps({'run_id':run.name,'status':'PASS','validated_feasible':True}))
        return work,run,Path(saved['file'])

    def do_export(self,work):
        with patch.object(l,'WORK',work),patch.object(l,'execute',side_effect=AssertionError('Exporter cannot execute a run')):
            return export()

    def test_keeps_original_questions_saved_answer_sealed_binding_and_pause_checkpoint(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,saved=self.fixture(Path(t));before={p:p.read_bytes() for p in work.rglob('*') if p.is_file()}
            result=self.do_export(work)
            with zipfile.ZipFile(result['output']) as z:
                index=json.loads(z.read('QUALIFICATION_INDEX.json'));record=index['records'][0];inv=record['clarification_inventory']
                self.assertEqual((inv['bundles'],inv['sealed_responses'],inv['saved_receipts'],inv['checkpoints']),(1,1,1,1))
                self.assertEqual(inv['missing_referenced_files'],[])
                self.assertTrue(any(n.endswith('ORIGINAL_CLARIFICATION_DOSSIER.md') for n in z.namelist()))
                self.assertTrue(any(n.endswith(saved.name) for n in z.namelist()))
                checkpoint=next(n for n in z.namelist() if n.startswith('clarification_checkpoints/') and n.endswith('/state.json'))
                self.assertIsNone(json.loads(z.read(checkpoint))['pir']['control_parameters']['p'])
                self.assertTrue(any(n.endswith('.binding.json') and '/clarification_' in n for n in z.namelist()))
                for row in index['files']:
                    import hashlib
                    self.assertEqual(hashlib.sha256(z.read(row['path'])).hexdigest(),row['sha256'])
            self.assertTrue(all(p.read_bytes()==raw for p,raw in before.items()))

    def test_os_alias_above_work_is_supported_but_evidence_links_are_not(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);physical=root/'physical';physical.mkdir();alias=root/'os_alias';alias.symlink_to(physical,target_is_directory=True)
            work,run,saved=self.fixture(alias)
            result=self.do_export(work)
            with zipfile.ZipFile(result['output']) as z:
                inv=json.loads(z.read('QUALIFICATION_INDEX.json'))['records'][0]['clarification_inventory']
                self.assertEqual(inv['checkpoints'],1)
                self.assertEqual(inv['missing_referenced_files'],[])

    def test_missing_checkpoint_is_inventory_gap_not_synthetic_evidence(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,saved=self.fixture(Path(t),checkpoint=False)
            result=self.do_export(work)
            with zipfile.ZipFile(result['output']) as z:
                inv=json.loads(z.read('QUALIFICATION_INDEX.json'))['records'][0]['clarification_inventory']
                self.assertEqual(inv['checkpoints'],0);self.assertTrue(inv['missing_referenced_files'])
                self.assertFalse(any(n.startswith('clarification_checkpoints/') for n in z.namelist()))

    def test_changed_original_answer_receipt_or_sealed_response_is_rejected(self):
        for kind in ['original','answer','receipt','sealed']:
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as t:
                work,run,saved=self.fixture(Path(t))
                p={'original':saved.parent/'CURRENT_PIR.json','answer':saved,'receipt':saved.with_suffix('.receipt.json'),
                   'sealed':next(p for p in run.glob('clarification_*.json') if not p.name.endswith('.binding.json'))}[kind]
                data=l.read(p)
                data['response_sha256' if kind=='receipt' else 'changed']='altered'
                p.write_text(json.dumps(data))
                with self.assertRaises(ValueError):self.do_export(work)
                self.assertFalse(list((work/'qualification_exports').glob('*/*.zip')))

    def test_linked_clarification_response_and_escaping_inventory_are_rejected(self):
        for kind in ['link','escape']:
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as t:
                work,run,saved=self.fixture(Path(t))
                if kind=='link':
                    copy=saved.with_name('copy.json');copy.write_bytes(saved.read_bytes());saved.unlink();saved.symlink_to(copy)
                else:
                    m=saved.parent/'CLARIFICATION_MANIFEST.json';data=l.read(m);data['immutable_outputs']['../outside.json']='bad';m.write_text(json.dumps(data))
                with self.assertRaises(ValueError):self.do_export(work)

    def report(self,work,run):
        folder=work/'reports'/(run.name+'_final');folder.mkdir(parents=True)
        (folder/'FINAL_RUN_REPORT.pdf').write_bytes(b'%PDF-1.4\nfixture\n')
        l.write_new(folder/'FINAL_RUN_REPORT.json',{'run_id':run.name,'status':'PASS'})
        (folder/'costs.csv').write_bytes(b'cost\r\n12.34\r\n')
        (folder/'FINAL_RUN_REPORT.tex').write_text('deterministic report source')
        (folder/'compile.log').write_text('compile output')
        (folder/'.env').write_text('MUST_NOT_EXPORT')
        outputs={p.name:l.sha(p) for p in folder.iterdir() if p.name!='.env'}
        l.write_new(folder/'REPORT_MANIFEST.json',{'status':'FINAL_REPORT_CREATED','run_id':run.name,'run_status':'PASS',
            'compilation':{'status':'COMPILED','pdf_sha256':l.sha(folder/'FINAL_RUN_REPORT.pdf')},'outputs':outputs,
            'input_files':{name:l.sha(run/name) for name in ['reviewer96_run.json','run_spec.json','run_result.json']}})
        return folder

    def test_report_pdf_json_csv_source_and_manifest_are_hashed_without_extra_files(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,saved=self.fixture(Path(t));folder=self.report(work,run);result=self.do_export(work)
            with zipfile.ZipFile(result['output']) as z:
                prefix='reports/'+folder.name+'/'
                for name in ['REPORT_MANIFEST.json','FINAL_RUN_REPORT.pdf','FINAL_RUN_REPORT.json','costs.csv','FINAL_RUN_REPORT.tex']:
                    self.assertEqual(z.read(prefix+name),(folder/name).read_bytes())
                self.assertNotIn(prefix+'compile.log',z.namelist());self.assertNotIn(prefix+'.env',z.namelist())
                inv=json.loads(z.read('QUALIFICATION_INDEX.json'))['records'][0]['final_report_inventory']
                self.assertEqual(inv['bundles'],1);self.assertEqual(inv['reports'][0]['input_binding_status'],'MATCHES_CURRENT_RUN')

    def test_report_output_tamper_rejected_and_historical_input_binding_is_explicit(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,saved=self.fixture(Path(t));folder=self.report(work,run)
            p=folder/'REPORT_MANIFEST.json';m=l.read(p);m['input_files']['run_result.json']='prior_attempt_hash';p.write_text(json.dumps(m))
            result=self.do_export(work)
            with zipfile.ZipFile(result['output']) as z:
                report=json.loads(z.read('QUALIFICATION_INDEX.json'))['records'][0]['final_report_inventory']['reports'][0]
                self.assertEqual(report['input_binding_status'],'HISTORICAL_OR_UNAVAILABLE')
            (folder/'FINAL_RUN_REPORT.pdf').write_bytes(b'%PDF-1.4\nchanged')
            with self.assertRaisesRegex(ValueError,'report output changed'):self.do_export(work)
