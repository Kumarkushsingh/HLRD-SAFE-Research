import tempfile
import contextlib
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from reviewer96 import launcher as l, final_report as f


def fixture(work, status='PASS'):
    run = work / 'runs' / 'reviewer96_m2_report_fixture'; run.mkdir(parents=True)
    spec = {'run_id': run.name, 'configuration': l.SYSTEMS['M2'][2], 'instance': {'instance_id': 'MH1', 'W': 100, 'T_a': 8, 'T_h': 10, 'p': 1}, 'scenario': 'standard', 'prompt': 'Synthetic reporting fixture; no experiment.'}
    l.write_new(run / 'run_spec.json', spec)
    l.write_new(run / 'reviewer96_run.json', {'run_id': run.name, 'system': 'M2', 'spec_sha256': l.sha(run / 'run_spec.json'), 'included_in_published_results': False})
    code = run / 'artifacts/codegen/generated_solver.py'; code.parent.mkdir(parents=True)
    code.write_text('raise AssertionError("Never execute a report input")\n# \\end{Verbatim} \\input{/etc/passwd}\n# ' + 'long_line_' * 80 + '\n')
    l.write_new(run / 'run_result.json', {'run_id': run.name, 'status': status, 'validated_feasible': status == 'PASS', 'solver_executed': status == 'PASS', 'generated_solver_sha256': l.sha(code) if status == 'PASS' else None})
    ctx = {'N': [1, 2], 'P_k': {'1': ['rho']}, 'route_members': {'rho': [2, 1]}, 'route_nodes': {'pi': [1, 2]}, 'c_rho': {'rho': 4}, 'c_v_pi': {'truck,pi': 3}}
    l.write_new(run / 'artifacts/container_execution/attempt/replay_input/solver_context.json', ctx)
    sol = {'selected_hubs': [1], 'selected_access_routes': ['rho'], 'vehicle_assignments': [{'vehicle': 'truck', 'route': 'pi', 'count': 2}], 'objective_value': 10}
    l.write_new(run / 'state' / (run.name + '.json'), {'solution': sol if status == 'PASS' else None, 'grounded_context': {'nodes': {'1': {'name': 'Hub City'}, '2': {'name': 'Served City'}}}})
    return run, sol, ctx


class FinalReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name); self.run, self.sol, self.ctx = fixture(self.work)

    def decisions(self): return f.compute_decisions(self.sol, self.ctx, {})

    def test_cost_components_reconcile_without_double_counting(self):
        d = self.decisions(); self.assertEqual(d['costs']['recomputed_total'], 10)
        self.assertEqual(d['costs']['inter_hub'], d['costs']['truck'])
        self.assertEqual(d['cost_reconciliation']['status'], 'PASS')
        self.assertEqual({r['node']: r['hub'] for r in d['assignments']}, {'1': '1', '2': '1'})

    def test_missing_coefficient_is_unavailable_not_zero(self):
        self.ctx['c_v_pi'] = {}; d = self.decisions()
        self.assertIsNone(d['costs']['inter_hub']); self.assertIsNone(d['costs']['truck'])
        self.assertEqual(d['cost_reconciliation']['status'], 'UNAVAILABLE')

    def test_objective_mismatch_visible(self):
        self.sol['objective_value'] = 99
        self.assertEqual(self.decisions()['cost_reconciliation']['status'], 'FAIL')

    def test_conflicting_vehicle_exports_unavailable(self):
        self.sol['vehicle_counts'] = {'truck,pi': 3}
        self.assertIsNone(self.decisions()['costs']['inter_hub'])

    def test_unknown_vehicle_kept_in_other_subtotal(self):
        self.sol['vehicle_assignments'][0]['vehicle'] = 'custom'; self.ctx['c_v_pi'] = {'custom,pi': 3}
        self.assertEqual(self.decisions()['costs']['other'], 6)

    def test_conflicting_assignment_unresolved(self):
        self.ctx['P_k']['2'] = ['rho']
        self.assertEqual(self.decisions()['assignments'][1]['status'], 'UNRESOLVED')

    def test_source_only_read_and_run_unchanged(self):
        before = {p: p.read_bytes() for p in self.run.rglob('*') if p.is_file()}
        with patch.object(l, 'WORK', self.work), patch.object(f, 'compile_pdf', return_value={'status': 'UNAVAILABLE'}): r = f.generate(self.run)
        self.assertTrue(all(p.read_bytes() == raw for p, raw in before.items()))
        d = l.read(Path(r['output_dir']) / 'FINAL_RUN_REPORT.json')
        self.assertEqual(d['code_candidates'][0]['role'], 'EXECUTED_ACCEPTED_CANDIDATE')
        self.assertTrue((Path(r['output_dir']) / 'assignments.csv').is_file())

    def test_failed_run_report_no_invented_solution(self):
        result = l.read(self.run / 'run_result.json'); result['status'] = 'FAIL'
        (self.run / 'run_result.json').write_text(__import__('json').dumps(result))
        state = self.run / 'state' / (self.run.name + '.json'); state.write_text('{}')
        with patch.object(l, 'WORK', self.work), patch.object(f, 'compile_pdf', side_effect=OSError('no Docker')): r = f.generate(self.run)
        self.assertEqual(r['run_status'], 'FAIL'); self.assertEqual(r['compilation']['status'], 'UNAVAILABLE')
        self.assertIsNone(l.read(Path(r['output_dir']) / 'FINAL_RUN_REPORT.json')['decisions'])

    def test_reader_detects_changed_input(self):
        _, reader = f.collect(self.run); (self.run / 'run_result.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'changed during'): reader.verify()

    def test_linked_source_refused(self):
        outside = self.work / 'outside.py'; outside.write_text('secret')
        try: (self.run / 'artifacts/linked.py').symlink_to(outside)
        except OSError: self.skipTest('Symlinks unavailable')
        with self.assertRaisesRegex(ValueError, 'Linked artifact'): f.collect(self.run)

    def test_tex_escapes_injected_command(self):
        self.assertNotIn(r'\input{evil}', f.tex(r'\input{evil}&%'))
        self.assertIn('textbackslash', f.tex(r'\input{evil}&%'))

    def test_transport_tuple_keys_preserved(self):
        self.assertEqual(f.decode({'__hlrd_transport_type__': 'mapping', 'items': [[{'__hlrd_transport_type__': 'tuple', 'items': ['truck', 'pi']}, 4]]}), {('truck', 'pi'): 4})

    def test_automatic_report_failure_does_not_change_successful_run(self):
        output = io.StringIO()
        with patch.object(l, 'start', return_value={'status': 'PASS', 'validated_feasible': True, 'run_directory': str(self.run)}), patch.object(f, 'generate', side_effect=OSError('renderer absent')), contextlib.redirect_stdout(output):
            rc = l.main(['run', '--system', 'M2', '--model', 'fixture', '--endpoint', 'https://example.invalid/v1', '--live'])
        result = json.loads(output.getvalue())
        self.assertEqual(rc, 0)
        self.assertEqual(result['status'], 'PASS')
        self.assertTrue(result['validated_feasible'])
        self.assertEqual(result['final_report']['status'], 'UNAVAILABLE')
