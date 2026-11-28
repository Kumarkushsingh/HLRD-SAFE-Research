import copy
import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import m2_history as history
import reproduce_m2_summaries as summary


def report():
    return {'status': 'FAIL', 'failed_checks': ['static:syntax'],
            'static': {'status': 'FAIL', 'failed_checks': ['syntax'],
                       'checks': {'syntax': {'status': 'FAIL', 'violations': ['a', 'b']}}},
            'fidelity': {'status': 'PASS', 'failed_checks': [], 'checks': {'scope': {'status': 'PASS'}}},
            'semantic_ir': {'status': 'PASS', 'failed_checks': [], 'checks': {'shape': {'status': 'PASS'}}}}


class M2SummaryTests(unittest.TestCase):
    def test_combined_counts_are_check_counts_and_support_nested_reports(self):
        r = report()
        self.assertEqual(history.gate_counts(r)['failed_checks'], 1)
        nested = copy.deepcopy(r)
        nested['subreports'] = {name: nested.pop(key) for key, name in
                               [('static', 'executable_code_validation'), ('fidelity', 'formulation_fidelity'),
                                ('semantic_ir', 'semantic_ir_validation')]}
        self.assertEqual(history.gate_counts(r), history.gate_counts(nested))

    def test_missing_layers_or_inconsistent_combined_counts_are_refused(self):
        r = report(); del r['semantic_ir']
        with self.assertRaisesRegex(ValueError, 'layer unavailable'):
            history.gate_counts(r)
        r = report(); r['failed_checks'] = []
        with self.assertRaisesRegex(ValueError, 'failures differ'):
            history.gate_counts(r)
        r = report(); r['status'] = 'PASS'
        with self.assertRaisesRegex(ValueError, 'status differs'):
            history.gate_counts(r)

    def test_all_saved_stages_and_native_results_reproduce_committed_tables(self):
        if not (ROOT / 'artifacts/published-evidence.zip').is_file():
            self.skipTest('Pinned evidence asset not installed')
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'tables'
            result = summary.reproduce(ROOT, out)
            self.assertEqual(result['M2_records'], 54)
            audit = json.loads((out / 'M2_AUDIT.json').read_text())
            self.assertEqual(len(audit['runs']), 54)
            self.assertEqual(sum(r['human_repairs'] for r in audit['runs']), 1)
            self.assertTrue(all(r['saved_primal_validation']['rows'] > 0 for r in audit['runs']))
            self.assertFalse(audit['generated_code_executed'])
            self.assertEqual((audit['provider_calls'], audit['solver_runs']), (0, 0))
            for p in out.iterdir():
                self.assertEqual(p.read_bytes(), (ROOT / 'experiments/system_results/supplementary' / p.name).read_bytes(), p.name)
            def row(table, case, scenario):
                with (out / (table + '.csv')).open() as stream:
                    return next(r for r in csv.DictReader(stream) if r['Case'] == case and r['Scenario'] == scenario)
            human = row('tableS8', 'MH11', 'Standard')
            self.assertEqual(float(human['After HITL repair (%)']), 0.0)
            self.assertEqual((human['Automatic repairs used'], human['HITL repairs used']), ('2', '1'))
            for case in ('MH9', 'MH10'):
                r = row('tableS9', case, 'Hub Failure')
                self.assertEqual((r['Code repairs (final path)'], r['Accepted candidate'], r['Repair 1']), ('1', 'llm_repair_1', 'PASS (0)'))
                self.assertEqual((r['Repair 2'], r['Repair 3']), ('', ''))
            selected = [r for r in audit['runs'] if r['reported_final_path_code_repairs'] != r['code_repairs']]
            self.assertEqual(len(selected), 2)
            self.assertTrue(all(r['code_repairs'] == 3 and r['reported_final_path_code_repairs'] == 1 for r in selected))
            self.assertEqual(row('tableS9', 'MH4', 'Standard')['Repair 2'], 'Invalid JSON')
            self.assertEqual(row('tableS9', 'MH9', 'Route Blockage')['Repair 1'], 'Hash mismatch')
            with self.assertRaisesRegex(ValueError, 'new output directory'):
                summary.reproduce(ROOT, out)

    def test_accepted_ordinal_alone_cannot_erase_recorded_attempts(self):
        provenance = {'repair_ordinal': 1, 'candidate_source': 'llm_repair_1', 'generated_solver_sha256': 'a' * 64}
        with self.assertRaisesRegex(ValueError, 'matching corrective continuation'):
            history.final_path_repairs(3, provenance, [])
        event = {'event': 'action_completed', 'action': 'reconcile_pir_stage_boundary',
                 'details': {'capacity_revalidation': {'corrective_revalidation': True,
                    'counters_reset': False, 'provider_calls_started': False, 'active_code_sha256': 'a' * 64,
                    'source_proof': {'active_candidate_source': 'llm_repair_1', 'code_repairs_preserved': 3}}}}
        self.assertEqual(history.final_path_repairs(3, provenance, [event]), 1)
        event['details']['capacity_revalidation']['active_code_sha256'] = 'b' * 64
        with self.assertRaisesRegex(ValueError, 'matching corrective continuation'):
            history.final_path_repairs(3, provenance, [event])

    def test_published_field_tampering_is_rejected_before_output(self):
        if not (ROOT / 'artifacts/published-evidence.zip').is_file():
            self.skipTest('Pinned evidence asset not installed')
        records = summary.records(ROOT, 'M2'); records[0]['code_repairs'] = 0
        with self.assertRaisesRegex(ValueError, 'Published field differs: code_repairs'):
            history.collect_history(ROOT, records)
