import argparse
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from reviewer96 import launcher as l
from reviewer96 import continuation as c
from reviewer96 import qualification_binding as q


class QualificationBindingTests(unittest.TestCase):
    def fixture(self, root):
        root=root.resolve()
        work=root/'work';run=work/'runs'/'reviewer96_requalification';run.mkdir(parents=True)
        reports=[root/(name+'.json') for name in ('old','new','third')]
        for p in reports:l.write_new(p,{'label':p.stem,'status':'PASS'})
        old,new,third=reports
        l.write_new(run/'run_spec.json',{'configuration':l.SYSTEMS['M2'][2]})
        ident={'system':'M2','run_id':run.name,'included_in_published_results':False,
               'spec_sha256':l.sha(run/'run_spec.json'),'qualification':str(old),'qualification_sha256':l.sha(old)}
        l.write_new(run/'reviewer96_run.json',ident)
        state={'run_id':run.name,'next_action':'generate_code','status':'provider_transport_retry_required',
               'formulation':{'x':1},'repair_attempts':[{'human_feedback':False}],'code_repair_attempts':[]}
        l.write_new(run/'state/state.json',state)
        l.write_new(run/'run_result.json',{'status':'AWAITING_RETRY','failure_classification':'provider_transport_retry_required',
                                        'details':{'repair_budget_consumed':False}})
        l.write_new(work/'settings_M2.json',{'qualification':str(new)})
        return work,run,ident,old,new,third

    def view(self, root, run):
        view=root/'compiled_view';view.mkdir();decision=view/'SUBMITTED_DECISION.json'
        l.write_new(decision,{'formulation_id':run.name,'expert_decision':'APPROVED','expert_name':'Reviewer',
                            'reviewer_role':'researcher','reviewed_at':'2026-11-26T00:00:00Z','attestation':'Reviewed'})
        names=['COMPLETE_DOSSIER.pdf','COMPLETE_DOSSIER.tex','ORIGINAL_DOSSIER.md','ORIGINAL_REVIEW_CARD.md',
               'ORIGINAL_DECISION_TEMPLATE.json','compile_complete.log']
        for name in names:(view/name).write_bytes(b'%PDF-1.4 fixture' if name.endswith('.pdf') else name.encode())
        state_path=run/'state/state.json'
        l.write_new(view/'COMPLETE_MANIFEST.json',{'status':'COMPILED','run_id':run.name,
                   'complete_pdf':str(view/'COMPLETE_DOSSIER.pdf'),'pdf_sha256':l.sha(view/'COMPLETE_DOSSIER.pdf'),
                   'immutable_outputs':{name:l.sha(view/name) for name in names},
                   'identity':{'state_sha256':l.sha(state_path),'formulation_sha256':l.stable(l.read(state_path)['formulation'])}})
        return decision

    def test_recover_new_qualification_then_review_resume_keeps_new_binding(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);work,run,ident,old,new,third=self.fixture(root)
            original=(run/'reviewer96_run.json').read_bytes();seen=[];engine_calls=[]
            def qualification(system,report):
                self.assertEqual(system,'M2');self.assertEqual(Path(report),new);seen.append(Path(report));return {}
            def child(command,**kw):
                if Path(str(command[-1])).name!='run_three_configuration_case.py':return
                engine_calls.append(command);state=l.read(run/'state/state.json')
                state.update(status='paused' if len(engine_calls)==1 else 'complete',
                             next_action='await_hitl_review' if len(engine_calls)==1 else 'complete')
                (run/'state/state.json').write_text(json.dumps(state))
                (run/'run_result.json').write_text(json.dumps({'status':'AWAITING_HITL' if len(engine_calls)==1 else 'PASS',
                                  'next_action':state['next_action'],'run_id':run.name}))
            with patch.object(l,'WORK',work),patch.object(l,'qualification_env',side_effect=qualification),patch.object(l,'backend_probe'),patch.object(l,'licence',return_value='/test/licence'),patch.object(l,'call',side_effect=child),patch.dict(os.environ,{'OPENAI_API_KEY':'test-only'}):
                result=c.recover(argparse.Namespace(live=True,run_dir=run,use_current_qualification=True))
                self.assertEqual(result['status'],'AWAITING_HITL')
                self.assertEqual(result['execution_qualification_sha256'],l.sha(new))
                (work/'settings_M2.json').write_text(json.dumps({'qualification':str(third)}))
                result=l.resume(argparse.Namespace(live=True,run_dir=run,decision_file=self.view(root,run)))
                self.assertEqual(result['status'],'PASS')
                self.assertEqual(result['execution_qualification_sha256'],l.sha(new))
            self.assertEqual(len(engine_calls),2);self.assertEqual(seen,[new,new,new])
            self.assertEqual((run/'reviewer96_run.json').read_bytes(),original)
            self.assertEqual(q.effective_identity(run,ident)['qualification'],str(new))
            self.assertEqual(len(list((run/'qualification_bindings').glob('*.json'))),1)

    def test_multiple_promotions_preserve_original_and_hash_chain(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,ident,old,new,third=self.fixture(Path(t));original=(run/'reviewer96_run.json').read_bytes()
            with patch.object(l,'qualification_env'):
                first=q.promote(run,ident,new,reason='first recovery')
                q.promote(run,ident,third,reason='second recovery')
            events=[l.read(p) for p in sorted((run/'qualification_bindings').glob('*.json'))]
            self.assertEqual(events[0]['from_qualification']['sha256'],l.sha(old))
            self.assertEqual(events[1]['previous_binding_sha256'],first['binding_sha256'])
            self.assertEqual(events[1]['from_qualification']['sha256'],l.sha(new))
            self.assertEqual(q.effective_identity(run,ident)['qualification'],str(third))
            self.assertEqual((run/'reviewer96_run.json').read_bytes(),original)

    def test_tampered_active_report_does_not_fall_back(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,ident,old,new,third=self.fixture(Path(t))
            with patch.object(l,'qualification_env'):q.promote(run,ident,new,reason='recovery')
            new.write_text('{"changed":true}')
            with self.assertRaisesRegex(ValueError,'no fallback'):q.effective_identity(run,ident)

    def test_missing_active_pointer_does_not_fall_back(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,ident,old,new,third=self.fixture(Path(t))
            with patch.object(l,'qualification_env'):q.promote(run,ident,new,reason='recovery')
            (run/'active_qualification.json').unlink()
            with self.assertRaisesRegex(ValueError,'no fallback'):q.effective_identity(run,ident)

    def test_modified_history_is_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,ident,old,new,third=self.fixture(Path(t))
            with patch.object(l,'qualification_env'):q.promote(run,ident,new,reason='recovery')
            p=run/'qualification_bindings/00000001.json';event=l.read(p);event['reason']='changed';p.write_text(json.dumps(event))
            with self.assertRaisesRegex(ValueError,'hash mismatch'):q.effective_identity(run,ident)

    def test_invalid_replacement_is_not_published(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,ident,old,new,third=self.fixture(Path(t))
            with patch.object(l,'qualification_env',side_effect=ValueError('not qualified')):
                with self.assertRaisesRegex(ValueError,'not qualified'):q.promote(run,ident,new,reason='recovery')
            self.assertFalse((run/'active_qualification.json').exists())
            self.assertEqual(q.effective_identity(run,ident)['qualification'],str(old))

    def test_same_qualification_does_not_duplicate_history(self):
        with tempfile.TemporaryDirectory() as t:
            work,run,ident,old,new,third=self.fixture(Path(t))
            with patch.object(l,'qualification_env'):
                q.promote(run,ident,new,reason='first recovery')
                result=q.promote(run,ident,new,reason='same qualification')
            self.assertEqual(result['status'],'UNCHANGED')
            self.assertEqual(len(list((run/'qualification_bindings').glob('*.json'))),1)
