import argparse
import ast
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from reviewer96 import launcher as l, clarification as c


def valid_pir():
    return {'task_type': 'formulation_generation', 'problem_family': 'HLRD',
        'formulation_target': 'compact_IPHLRD', 'formulation_spec_id': 'compact_IPHLRD_v1',
        'instance_id': 'mh_10', 'control_parameters': {'p': 3, 'W': 100, 'T_a': 8, 'T_h': 10},
        'scenario': {'type': 'normal', 'failed_hubs': [], 'blocked_arcs': [], 'arc_direction': 'directed', 'recovery_policy': 'strict_only'},
        'llm_permissions': {k: False for k in ('route_generation_allowed', 'data_generation_allowed', 'constraint_relaxation_allowed', 'code_generation_allowed')},
        'required_output': ['sets', 'parameters', 'variables', 'objective', 'constraints'],
        'status': 'complete', 'missing_information': [], 'clarification_questions': [], 'conflicts': [], 'unsupported_elements': []}


class ClarificationTests(unittest.TestCase):
    def fixture(self, root):
        work = root / 'work'; run = work / 'runs' / 'reviewer96_m2_clarification'; run.mkdir(parents=True)
        spec = {'run_id': run.name, 'configuration': l.SYSTEMS['M2'][2], 'scenario': 'standard',
                'instance': {'instance_id': 'MH1', 'p': 3, 'W': 100, 'T_a': 8, 'T_h': 10}, 'scenario_payload': valid_pir()['scenario']}
        l.write_new(run / 'run_spec.json', spec)
        l.write_new(run / 'reviewer96_run.json', {'run_id': run.name, 'system': 'M2',
                     'included_in_published_results': False, 'spec_sha256': l.sha(run / 'run_spec.json')})
        pir = valid_pir(); pir.update(status='incomplete', clarification_questions=['Confirm the number of hubs.'], missing_information=['p'])
        pir['control_parameters']['p'] = None
        dossier = run / 'artifacts/questions.md'; dossier.parent.mkdir(); dossier.write_text('Confirm p; no formulation is approved.')
        template = run / 'artifacts/template.json'
        l.write_new(template, {'pause_type': 'human_clarification', 'run_id': run.name, 'comments': '', 'clarified_pir': pir})
        state = {'run_id': run.name, 'status': 'paused', 'next_action': c.ACTION, 'pir': pir, 'nl_prompt': 'Synthetic request.',
                 'repair_attempts': [{'human_feedback': False}], 'code_repair_attempts': [], 'hitl_dossier_path': str(dossier)}
        l.write_new(run / 'state/state.json', state)
        l.write_new(run / 'run_result.json', {'run_id': run.name, 'status': 'AWAITING_HITL', 'next_action': c.ACTION,
                     'hitl_dossier_path': str(dossier), 'details': {'human_decision_template_path': str(template)}})
        return work, run

    def response(self, work, run):
        with patch.object(l, 'WORK', work):
            prepared = c.prepare(argparse.Namespace(run_dir=run))
        source = Path(prepared['clarification_working_copy']); data = l.read(source)
        data.update(respondent_name='Respondent', respondent_role='Researcher', clarified_pir=valid_pir())
        source.write_text(json.dumps(data)); return source

    def test_prepare_shows_actual_questions_and_makes_no_calls_or_state_edits(self):
        with tempfile.TemporaryDirectory() as t:
            work, run = self.fixture(Path(t)); before = (run / 'state/state.json').read_bytes()
            with patch.object(l, 'WORK', work), patch.object(l, 'execute') as execute, \
                    patch.object(c.sys.stdin, 'isatty', return_value=False), \
                    patch('builtins.input', side_effect=AssertionError('Read-only check must never request terminal input')):
                result = c.clarify(argparse.Namespace(run_dir=run, live=False, clarification_file=None))
                self.assertEqual(result['questions'], ['Confirm the number of hubs.'])
                self.assertFalse(result['approval_permitted']); self.assertFalse(result['engine_invoked'])
                self.assertEqual(c.prepare(argparse.Namespace(run_dir=run))['output_dir'], result['output_dir'])
            execute.assert_not_called(); self.assertEqual((run / 'state/state.json').read_bytes(), before)

    def test_valid_submission_uses_original_engine_slot_and_preserves_counters(self):
        with tempfile.TemporaryDirectory() as t:
            work, run = self.fixture(Path(t)); source = self.response(work, run)
            before = (run / 'state/state.json').read_bytes()
            with patch.object(l, 'WORK', work), patch.object(c, 'preflight', return_value=valid_pir()), patch.object(l, 'execute', return_value={'status': 'AWAITING_HITL'}) as execute:
                out = c.clarify(argparse.Namespace(run_dir=run, live=True, clarification_file=source))
                sealed = execute.call_args.args[2]; data = l.read(sealed)
                self.assertEqual(data['pause_type'], 'human_clarification'); self.assertNotIn('expert_decision', data)
                binding = l.read(sealed.with_suffix('.binding.json'))
                self.assertFalse(binding['approval_recorded']); self.assertEqual(binding['repair_counts_before']['formulation_repairs'], 1)
                self.assertTrue(out['clarification_submitted'])
            self.assertEqual((run / 'state/state.json').read_bytes(), before)

    def test_approval_or_other_run_cannot_be_submitted_as_clarification(self):
        for update in ({'expert_decision': 'APPROVED'}, {'approved_for_codegen': True}, {'run_id': 'other'}):
            with self.subTest(update=update), tempfile.TemporaryDirectory() as t:
                work, run = self.fixture(Path(t)); source = self.response(work, run); data = l.read(source)
                data.update(update); source.write_text(json.dumps(data))
                with patch.object(l, 'WORK', work), patch.object(l, 'execute') as execute, self.assertRaisesRegex(ValueError, 'approval fields'):
                    c.clarify(argparse.Namespace(run_dir=run, live=True, clarification_file=source))
                execute.assert_not_called()

    def test_changed_state_spec_result_or_original_dossier_rejected(self):
        for name in ('state/state.json', 'run_spec.json', 'run_result.json', 'dossier'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as t:
                work, run = self.fixture(Path(t)); source = self.response(work, run)
                if name == 'dossier': (source.parent / 'ORIGINAL_CLARIFICATION_DOSSIER.md').write_text('tampered')
                else:
                    p = run / name; data = l.read(p); data['extra'] = True; p.write_text(json.dumps(data))
                with patch.object(l, 'WORK', work), self.assertRaises(ValueError):
                    c.verify_bundle(source.parent, run, l.current_state(run))

    def test_completed_wrong_pause_and_baseline_runs_are_rejected(self):
        for system, action, status in [('M1', c.ACTION, 'paused'), ('M2', 'await_hitl_review', 'paused'), ('M2', 'complete', 'complete')]:
            with self.subTest(system=system, action=action), tempfile.TemporaryDirectory() as t:
                work, run = self.fixture(Path(t)); state = l.current_state(run); state.update(next_action=action, status=status)
                (run / 'state/state.json').write_text(json.dumps(state))
                with self.assertRaisesRegex(ValueError, 'active M2 clarification'):
                    c.paused(run, {'system': system})

    def test_fixed_controls_scenario_targets_and_permissions_cannot_be_changed(self):
        with tempfile.TemporaryDirectory() as t:
            _, run = self.fixture(Path(t)); spec = l.read(run / 'run_spec.json')
            for field, value in [('p', 4), ('W', 150), ('T_a', 7), ('T_h', 11)]:
                pir = valid_pir(); pir['control_parameters'][field] = value
                with self.assertRaisesRegex(ValueError, 'fixed run control'):
                    c.check_contract(pir, spec)
            for key, value in [('type', 'hub_failure'), ('failed_hubs', [5]), ('blocked_arcs', [[1, 6]]), ('recovery_policy', 'relaxed_multi_vehicle')]:
                pir = valid_pir(); pir['scenario'][key] = value
                with self.assertRaisesRegex(ValueError, 'scenario|disruption target'):
                    c.check_contract(pir, spec)
            pir = valid_pir(); pir['llm_permissions']['constraint_relaxation_allowed'] = True
            with self.assertRaisesRegex(ValueError, 'permissions'): c.check_contract(pir, spec)

    def test_readonly_file_submission_requires_explicit_live(self):
        with self.assertRaisesRegex(ValueError, '--live'):
            c.clarify(argparse.Namespace(live=False, clarification_file=Path('response.json')))

    def test_schema_failure_never_invokes_engine(self):
        with tempfile.TemporaryDirectory() as t:
            work, run = self.fixture(Path(t)); source = self.response(work, run)
            with patch.object(l, 'WORK', work), patch.object(c, 'preflight', side_effect=ValueError('invalid PIR')), patch.object(l, 'execute') as execute, self.assertRaisesRegex(ValueError, 'invalid PIR'):
                c.clarify(argparse.Namespace(run_dir=run, live=True, clarification_file=source))
            execute.assert_not_called(); self.assertFalse(list(run.glob('clarification_*.json')))

    def test_review_and_decide_route_clarification_without_approving(self):
        from reviewer96 import questionnaire as q
        with tempfile.TemporaryDirectory() as t:
            work, run = self.fixture(Path(t))
            with patch.object(l, 'WORK', work), patch.object(l, 'execute') as execute, \
                    patch.object(c.sys.stdin, 'isatty', return_value=False), \
                    patch('builtins.input', side_effect=AssertionError('Read-only check must never request terminal input')):
                self.assertEqual(l.review(argparse.Namespace(run_dir=run, open=False))['status'], 'CLARIFICATION_READY')
                self.assertEqual(q.questionnaire(argparse.Namespace(run_dir=run, open=False))['status'], 'CLARIFICATION_READY')
            execute.assert_not_called()

    def terminal(self, run, answers):
        from contextlib import ExitStack
        stack = ExitStack()
        stack.enter_context(patch.object(c.sys.stdin, 'isatty', return_value=True))
        stack.enter_context(patch('builtins.input', side_effect=answers))
        stack.enter_context(patch.object(c, 'preflight', side_effect=lambda run, path: l.read(path)['clarified_pir']))
        return stack

    def test_terminal_saves_typed_hub_answer_without_execution(self):
        with tempfile.TemporaryDirectory() as t:
            work, run = self.fixture(Path(t)); before = (run / 'state/state.json').read_bytes()
            with patch.object(l, 'WORK', work), patch.object(l, 'execute') as execute, self.terminal(run, ['Respondent', 'Researcher', '3', '', 'SAVE']):
                result = c.clarify(argparse.Namespace(run_dir=run, live=False, clarification_file=None))
                data = l.read(Path(result['file'])); pir = data['clarified_pir']
                self.assertEqual(pir['control_parameters']['p'], 3)
                self.assertEqual(pir['operational_specification']['number_of_hubs'], 3)
                self.assertEqual(pir['missing_information'], [])
                self.assertEqual(pir['clarification_questions'], [])
                self.assertFalse(result['approval_recorded'])
                self.assertEqual(c.saved_response(run, l.current_state(run)), Path(result['file']))
            execute.assert_not_called(); self.assertEqual(before, (run / 'state/state.json').read_bytes())

    def test_terminal_invalid_or_different_control_reprompts(self):
        with tempfile.TemporaryDirectory() as t:
            work, run = self.fixture(Path(t))
            with patch.object(l, 'WORK', work), self.terminal(run, ['R', 'Researcher', '3.5', 'nan', '0', '-1', '4', '3', '', 'SAVE']):
                out = c.questionnaire(argparse.Namespace(run_dir=run))
                self.assertEqual(l.read(Path(out['file']))['clarified_pir']['control_parameters']['p'], 3)

    def test_terminal_demand_and_time_controls_update_mirrors(self):
        cases = [('W', '100', 'demand', 100), ('T_a', '8', 'access_route_time_limit', 8),
                 ('T_h', '10', 'hub_route_time_limit', 10)]
        for key, answer, field, expected in cases:
            with self.subTest(key=key), tempfile.TemporaryDirectory() as t:
                work,run=self.fixture(Path(t));state=l.current_state(run);pir=valid_pir()
                pir.update(status='incomplete',missing_information=[key],clarification_questions=['Confirm '+key])
                pir['control_parameters'][key]=None
                state['pir']=pir;(run/'state/state.json').write_text(json.dumps(state))
                template=run/'artifacts/template.json';data=l.read(template);data['clarified_pir']=pir;template.write_text(json.dumps(data))
                with patch.object(l,'WORK',work),self.terminal(run,['R','Role',answer,'','SAVE']):
                    result=c.questionnaire(argparse.Namespace(run_dir=run))
                    response=l.read(Path(result['file']))['clarified_pir']
                    self.assertEqual(response['control_parameters'][key],expected)
                    self.assertEqual(response['operational_specification'][field]['value'],expected)

    def test_terminal_cancellation_or_eof_never_saves_or_executes(self):
        for answers in [[':cancel'], ['R', ':cancel'], ['R','Role',':cancel'], ['R','Role','3',':cancel'],
                        ['R','Role','3','','no'], ['R','Role','3','',' :cancel'], [EOFError()]]:
            with self.subTest(answers=answers), tempfile.TemporaryDirectory() as t:
                work, run = self.fixture(Path(t))
                with patch.object(l, 'WORK', work), patch.object(l, 'execute') as execute, self.terminal(run, answers):
                    self.assertEqual(c.questionnaire(argparse.Namespace(run_dir=run))['status'], 'CANCELLED')
                self.assertFalse(list(work.glob('reviews/*/SAVED_CLARIFICATION_*'))); execute.assert_not_called()

    def test_terminal_unrecognised_question_is_not_cleared(self):
        with tempfile.TemporaryDirectory() as t:
            work, run = self.fixture(Path(t)); state=l.current_state(run)
            state['pir']['clarification_questions'].append('Which unsupported transport mode is intended?')
            (run/'state/state.json').write_text(json.dumps(state))
            template=run/'artifacts/template.json'; data=l.read(template);data['clarified_pir']=state['pir'];template.write_text(json.dumps(data))
            with patch.object(l,'WORK',work), patch.object(c.sys.stdin,'isatty',return_value=True), patch('builtins.input') as ask:
                result=c.questionnaire(argparse.Namespace(run_dir=run))
                self.assertEqual(result['terminal_questionnaire'],'UNSUPPORTED_QUESTION')
                self.assertIn('Which unsupported transport mode is intended?',result['unresolved_questions'])
            ask.assert_not_called()

    def test_terminal_checks_binding_again_after_save_confirmation(self):
        with tempfile.TemporaryDirectory() as t:
            work,run=self.fixture(Path(t))
            def changed():
                state=l.current_state(run);state['extra']=True;(run/'state/state.json').write_text(json.dumps(state));return 'SAVE'
            answers=iter(['R','Role','3','',changed])
            def answer(prompt=''):
                item=next(answers);return item() if callable(item) else item
            with patch.object(l,'WORK',work), self.terminal(run,[]), patch('builtins.input',side_effect=answer), self.assertRaisesRegex(ValueError,'stale'):
                c.questionnaire(argparse.Namespace(run_dir=run))
            self.assertFalse(list(work.glob('reviews/*/SAVED_CLARIFICATION_*')))

    def test_saved_terminal_response_tamper_blocks_live(self):
        with tempfile.TemporaryDirectory() as t:
            work,run=self.fixture(Path(t))
            with patch.object(l,'WORK',work), self.terminal(run,['R','Role','3','','SAVE']):
                result=c.questionnaire(argparse.Namespace(run_dir=run))
            source=Path(result['file']);data=l.read(source);data['comments']='changed';source.write_text(json.dumps(data))
            with patch.object(l,'WORK',work),patch.object(l,'execute') as execute,self.assertRaisesRegex(ValueError,'receipt changed'):
                c.clarify(argparse.Namespace(run_dir=run,live=True,clarification_file=None))
            execute.assert_not_called()

    def test_saved_terminal_response_live_uses_separate_engine_call(self):
        with tempfile.TemporaryDirectory() as t:
            work,run=self.fixture(Path(t))
            with patch.object(l,'WORK',work),self.terminal(run,['R','Role','3','','SAVE']):
                c.questionnaire(argparse.Namespace(run_dir=run))
            with patch.object(l,'WORK',work),patch.object(c,'preflight',return_value=valid_pir()),patch.object(l,'execute',return_value={'status':'AWAITING_HITL'}) as execute:
                result=c.clarify(argparse.Namespace(run_dir=run,live=True,clarification_file=None))
                self.assertTrue(result['clarification_submitted']);execute.assert_called_once()

    def test_multi_control_question_requires_all_mentioned_controls(self):
        self.assertFalse(c.control_issue('Confirm p and W', {'p'}))
        self.assertTrue(c.control_issue('Confirm p and W', {'p','W'}))
        self.assertFalse(c.control_issue('Explain the routing policy', {'p'}))

    def test_terminal_answer_passes_real_preserved_schema(self):
        engine=l.engine('M2')
        if not engine.exists(): self.skipTest('Preserved engine not installed')
        with tempfile.TemporaryDirectory() as t:
            work,run=self.fixture(Path(t))
            with patch.object(l,'WORK',work),patch.object(l,'engine',return_value=engine),patch.object(l,'python_path',return_value=Path(sys.executable)),patch.object(c.sys.stdin,'isatty',return_value=True),patch('builtins.input',side_effect=['R','Role','3','','SAVE']):
                result=c.questionnaire(argparse.Namespace(run_dir=run))
                self.assertEqual(c.preflight(run,Path(result['file']))['control_parameters']['p'],3)

    def test_preserved_engine_schema_and_router_boundaries(self):
        engine = l.engine('M2')
        if not engine.exists(): self.skipTest('Preserved engine not installed')
        with tempfile.TemporaryDirectory() as t:
            work, run = self.fixture(Path(t)); source = self.response(work, run)
            with patch.object(l, 'WORK', work), patch.object(l, 'engine', return_value=engine), patch.object(l, 'python_path', return_value=Path(sys.executable)):
                pir = c.preflight(run, source)
                self.assertEqual(pir['status'], 'complete'); self.assertEqual(pir['control_parameters']['p'], 3)
            code = '''
import ast,json,sys
from pathlib import Path
from hlrd_safe.pipeline.state import HLRDSafeState
from hlrd_safe.orchestration.transition_router import TransitionRouter
from scripts import run_three_configuration_case as runner
run_dir=Path(sys.argv[1]); payload=json.loads(Path(sys.argv[2]).read_text())
state=HLRDSafeState(run_id=run_dir.name,nl_prompt='Synthetic request.',pir={'status':'incomplete'},next_action='await_human_clarification',status='paused',grounded_context={'old':True},pir_context_compatibility={'status':'PASS'},formulation={'old':True},semantic_report={'status':'PASS'},structural_report={'status':'PASS'},verification_metrics={'old':True},repair_attempts=[{'human_feedback':False}],code_repair_attempts=[])
# Execute the actual saved runner's clarification branch, with no provider/solver stages.
tree=ast.parse(Path(runner.__file__).read_text()); fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='proposed_run')
branch=next(n for n in fn.body if isinstance(n,ast.If) and 'state.next_action' in ast.unparse(n.test) and "'await_human_clarification'" in ast.unparse(n.test))
scope={'state':state,'hitl_decision_path':Path(sys.argv[2]),'run_dir':run_dir,'load_json':runner.load_json,'save_json_artifact':runner.save_json_artifact,'human_input_applied':False}
exec(compile(ast.Module(body=[branch],type_ignores=[]),runner.__file__,'exec'),scope)
assert scope['human_input_applied'] and state.status=='human_clarification_applied'
assert state.formulation is None and state.hitl_decision is None and state.grounded_context is None and state.pir_context_compatibility is None
assert len(state.repair_attempts)==1 and not state.code_repair_attempts
router=TransitionRouter(); assert router.next_action(state).action=='ground_instance'
state.grounded_context={'deterministic_context':True}; assert router.next_action(state).action=='check_pir_context_compatibility'
state.pir_context_compatibility={'status':'FAIL'}; assert router.next_action(state).action=='await_human_clarification'
state.pir_context_compatibility={'status':'PASS'}; assert router.next_action(state).action=='compile_formulation_package'
state.formulation_package={'ok':True}; state.formulation_plan={'ok':True}; state.formulation={'ok':True}; state.semantic_report={'status':'PASS'}; state.structural_report={'status':'PASS'}
assert router.next_action(state).action=='await_hitl_review'
print('PRESERVED_CLARIFICATION_BOUNDARIES_PASS')
'''
            result = subprocess.run([sys.executable, '-c', code, str(run), str(source)], env=l.child_env('M2'), cwd=engine, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('PRESERVED_CLARIFICATION_BOUNDARIES_PASS', result.stdout)
