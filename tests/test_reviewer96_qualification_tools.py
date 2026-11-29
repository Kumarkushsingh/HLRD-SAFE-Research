import argparse
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from reviewer96 import launcher as l
from reviewer96.compatibility import summarize
from reviewer96.qualification_export import export, check_json
from reviewer96 import questionnaire as q
import test_reviewer96_questionnaire as questionnaire_tests


class QualificationToolTests(unittest.TestCase):
    def test_compatibility_summary_preserves_regressions_and_baseline_disagreement(self):
        rows=[{'system':'M1','baseline_status':a,'corrected_status':b}
              for a,b in [('PASS','PASS'),('FAIL','PASS'),('FAIL','FAIL'),('PASS','FAIL'),('ERROR','PASS')]]
        s=summarize(rows)['M1']
        self.assertEqual(s,{'cases':5,'both_pass':1,'newly_recognized':1,'baseline_disagreement':1,'regressions':1,'errors':1})

    def test_decide_open_never_starts_questionnaire(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,view,template=questionnaire_tests.QuestionnaireTests().fixture(Path(t))
            with patch.object(l,'WORK',work),patch('sys.stdin.isatty',return_value=True),patch.object(q,'open_pdf') as opened,patch('builtins.input',side_effect=AssertionError('Prompt before reading')),contextlib.redirect_stdout(io.StringIO()):
                r=q.questionnaire(argparse.Namespace(run_dir=run,open=True))
            self.assertEqual(r['status'],'DOSSIER_READY');opened.assert_called_once()
            self.assertFalse((run/'questionnaire_ready.json').exists())

    def test_new_dossier_preparation_returns_before_questions(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,view,template=questionnaire_tests.QuestionnaireTests().fixture(Path(t))
            with patch.object(l,'WORK',work),patch('sys.stdin.isatty',return_value=True),patch.object(q,'find_view',side_effect=[None,view]),patch.object(l,'review') as render,patch('builtins.input',side_effect=AssertionError('Prompt before reading')),contextlib.redirect_stdout(io.StringIO()):
                r=q.questionnaire(argparse.Namespace(run_dir=run,open=False))
            self.assertEqual(r['status'],'DOSSIER_READY');render.assert_called_once()
            self.assertFalse((run/'questionnaire_ready.json').exists())

    def make_run(self,work,rid,status='PASS'):
        run=work/'runs'/rid;run.mkdir(parents=True)
        qpath=work/'qualifications'/rid/'backend_qualification.json'
        l.write_new(qpath,{'status':'PASS'})
        l.write_new(run/'run_spec.json',{'configuration':l.SYSTEMS['M1'][2]})
        l.write_new(run/'reviewer96_run.json',{'system':'M1','run_id':rid,'included_in_published_results':False,
            'spec_sha256':l.sha(run/'run_spec.json'),'qualification':str(qpath),'qualification_sha256':l.sha(qpath)})
        l.write_new(run/'run_result.json',{'run_id':rid,'status':status,'validated_feasible':status=='PASS'})
        return run

    def test_export_keeps_failed_attempt_and_success_separate_and_excludes_secrets(self):
        with tempfile.TemporaryDirectory() as t:
            work=Path(t).resolve();a=self.make_run(work,'reviewer96_m1_failed','FAIL');b=self.make_run(work,'reviewer96_m1_passed')
            (a/'.env').write_text('OPENAI_API_KEY=DO_NOT_EXPORT')
            (a/'invocation_secret.log').write_text('DO_NOT_EXPORT')
            originals={p:p.read_bytes() for p in work.rglob('*') if p.is_file()}
            with patch.object(l,'WORK',work):result=export()
            with zipfile.ZipFile(result['output']) as z:
                index=json.loads(z.read('QUALIFICATION_INDEX.json'))
                self.assertEqual(len(index['records']),2)
                self.assertEqual({r['status'] for r in index['records']},{'PASS','FAIL'})
                self.assertFalse(any('.env' in n or 'invocation_' in n for n in z.namelist()))
                self.assertTrue(all(b'DO_NOT_EXPORT' not in z.read(n) for n in z.namelist()))
            self.assertTrue(all(p.read_bytes()==raw for p,raw in originals.items()))

    def test_export_refuses_credential_bearing_json(self):
        with self.assertRaisesRegex(ValueError,'Credential-bearing'):
            check_json(b'{"nested":{"OPENAI_API_KEY":"secret"}}','fixture')

    def test_export_refuses_changed_qualification(self):
        with tempfile.TemporaryDirectory() as t:
            work=Path(t).resolve();run=self.make_run(work,'reviewer96_m1_passed')
            Path(l.read(run/'reviewer96_run.json')['qualification']).write_text('{}')
            with patch.object(l,'WORK',work),self.assertRaisesRegex(ValueError,'Qualification report changed'):
                export()

    def test_export_retains_candidate_materialized_sources_and_reports_missing_references(self):
        with tempfile.TemporaryDirectory() as t:
            work=Path(t).resolve();run=self.make_run(work,'reviewer96_m1_candidates')
            folder=run/'artifacts/codegen';folder.mkdir(parents=True)
            candidate=folder/'code_repair_1_candidate_generated_solver.py'
            materialized=folder/'code_repair_1_materialized_generated_solver.py'
            candidate.write_text('raise AssertionError("Never execute export inputs")')
            materialized.write_text('# retained materialized source')
            l.write_new(folder/'code_repair_1_candidate_variable_constraint_map.json',{'mapping':'retained'})
            l.write_new(folder/'code_repair_1_repair_progress.json',{'status':'FAIL'})
            missing=folder/'code_repair_2_candidate_generated_solver.py'
            result=l.read(run/'run_result.json');result['code_repair_attempts']=[{'candidate':str(candidate),'materialized':str(materialized),'missing':str(missing)}]
            (run/'run_result.json').write_text(json.dumps(result))
            originals={p:p.read_bytes() for p in run.rglob('*') if p.is_file()}
            with patch.object(l,'WORK',work):r=export()
            with zipfile.ZipFile(r['output']) as z:
                base='runs/'+run.name+'/'
                self.assertEqual(z.read(base+candidate.relative_to(run).as_posix()),candidate.read_bytes())
                self.assertEqual(z.read(base+materialized.relative_to(run).as_posix()),materialized.read_bytes())
                self.assertIn(base+'artifacts/codegen/code_repair_1_candidate_variable_constraint_map.json',z.namelist())
                self.assertIn(base+'artifacts/codegen/code_repair_1_repair_progress.json',z.namelist())
                inv=json.loads(z.read('QUALIFICATION_INDEX.json'))['records'][0]['candidate_source_inventory']
                self.assertEqual(len(inv['available']),2)
                self.assertEqual(inv['missing_referenced_sources'],[missing.relative_to(run).as_posix()])
                self.assertFalse(inv['source_regenerated'])
            self.assertTrue(all(p.read_bytes()==raw for p,raw in originals.items()))

    def test_export_includes_existing_primal_container_result(self):
        with tempfile.TemporaryDirectory() as t:
            work=Path(t).resolve();run=self.make_run(work,'reviewer96_m1_primal')
            path=run/'artifacts/container_execution/attempt/replay_out/container_result.json'
            l.write_new(path,{'solution':{'objective_value':10}})
            with patch.object(l,'WORK',work):r=export()
            with zipfile.ZipFile(r['output']) as z:
                self.assertEqual(z.read('runs/'+run.name+'/'+path.relative_to(run).as_posix()),path.read_bytes())
