import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import m1_history as history

spec = importlib.util.spec_from_file_location('baseline_summaries', ROOT / 'scripts/reproduce_baseline_summaries.py')
summary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(summary)


def metrics():
    return {'fixed_profile_metrics': {
        'verification_profile_id': 'normal_standard', 'denominator': 60,
        'verification_profile_denominator': 60, 'mandatory_unevaluable_policy': 'count_as_failure',
        'checks': [{'check_id': str(i), 'mandatory': True, 'status': 'PASS'} for i in range(60)],
        'failed_count': 0, 'cvr_percent': 0, 'status': 'PASS', 'metric_registry_sha256': 'a' * 64}}


class BaselineSummaryTests(unittest.TestCase):
    def test_unevaluable_required_check_counts_as_failure(self):
        report = metrics()
        fixed = report['fixed_profile_metrics']
        fixed['checks'][0]['status'] = 'NOT_EVALUABLE'
        fixed.update(failed_count=1, cvr_percent=1.6667, status='FAIL')
        result = history.formulation_counts(report, 'standard')
        self.assertEqual((result['failed_checks'], result['non_evaluable_checks']), (0, 1))
        self.assertAlmostEqual(result['fcvr_percent'], 100 / 60)

    def test_duplicate_or_inconsistent_atomic_counts_are_refused(self):
        report = metrics()
        report['fixed_profile_metrics']['checks'][1]['check_id'] = '0'
        with self.assertRaisesRegex(ValueError, 'coverage differs'):
            history.formulation_counts(report, 'standard')
        report = metrics()
        report['fixed_profile_metrics']['failed_count'] = 1
        with self.assertRaisesRegex(ValueError, 'counts disagree'):
            history.formulation_counts(report, 'standard')

    def test_code_count_is_check_family_count_not_number_of_messages(self):
        report = {'status': 'FAIL', 'failed_checks': ['mapping'],
                  'checks': {'mapping': {'status': 'FAIL', 'violations': ['a', 'b']},
                             'syntax': {'status': 'PASS'}}}
        self.assertEqual(history.code_counts(report)['failed_checks'], 1)
        report['failed_checks'] = []
        with self.assertRaisesRegex(ValueError, 'counts disagree'):
            history.code_counts(report)

    def test_endpoint_only_export_needs_no_evidence_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'tables'
            result = summary.reproduce(ROOT, out)
            self.assertEqual(result['tables'], ['tableS4', 'tableS7'])
            self.assertFalse((out / 'tableS5.csv').exists())
            self.assertEqual(summary.shown(1, 'Code repairs used'), '1')
            self.assertEqual(summary.shown(100 / 60, 'Initial FCVR (%)'), '1.67')
            self.assertEqual(summary.shown(109.456, 'Runtime (s)'), '109.46')
            self.assertEqual(summary.shown(11891, 'Total tokens'), '11,891')
            import csv
            with (out / 'tableS4.csv').open() as stream:
                first = next(csv.DictReader(stream))
            self.assertEqual(first['FCVR (%)'], '15.00')
            self.assertEqual(first['Runtime (s)'], '109.46')
            self.assertEqual(first['Total tokens'], '11891')
            self.assertTrue((out / 'tableS4_full_precision.csv').is_file())
            self.assertEqual(summary.shown(-1e-12, 'Deviation (%)'), '0.00')

    def test_archive_histories_reproduce_all_four_committed_tables(self):
        if not (ROOT / 'artifacts/published-evidence.zip').is_file():
            self.skipTest('Pinned evidence asset not installed')
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'tables'
            summary.reproduce(ROOT, out, with_history=True)
            audit = json.loads((out / 'AUDIT.json').read_text())
            self.assertEqual(len(audit['runs']), 108)
            self.assertEqual(len(audit['stages']), 282)
            self.assertEqual(audit['provider_calls'], 0)
            for source in (ROOT / 'experiments/system_results/supplementary').iterdir():
                if source.name in {f'tableS{i}.{ext}' for i in range(4, 8) for ext in ('csv', 'tex')} or source.name in ('tableS4_full_precision.csv', 'tableS5_full_precision.csv', 'tableS7_full_precision.csv', 'TABLES.md', 'AUDIT.json'):
                    self.assertEqual(source.read_bytes(), (out / source.name).read_bytes(), source.name)
            s5, s6, _ = history.collect_history(ROOT, {s: summary.records(ROOT, s) for s in ('M0', 'M1')})
            def row(rows, case, scenario):
                return next(r for r in rows if r['Case'] == case and r['Scenario'] == scenario)
            self.assertAlmostEqual(row(s5, 'MH12', 'Standard')['Initial FCVR (%)'], 100 * 4 / 60)
            self.assertAlmostEqual(row(s5, 'MH16', 'Route Blockage')['Initial FCVR (%)'], 100 / 61)
            self.assertAlmostEqual(row(s5, 'MH18', 'Standard')['Initial FCVR (%)'], 100 / 60)
            for case in ('MH12', 'MH18'):
                self.assertEqual(row(s6, case, 'Standard')['Initial'], 'FAIL (3)')
            self.assertEqual([row(s6, 'MH2', 'Hub Failure')[k] for k in ('Initial', 'Repair 1', 'Repair 2', 'Repair 3')],
                             ['FAIL (2)', 'PASS (0)', 'FAIL (1)', 'PASS (0)'])
            self.assertIsNone(row(s6, 'MH3', 'Hub Failure')['Initial'])
            with self.assertRaisesRegex(ValueError, 'new output directory'):
                summary.reproduce(ROOT, out, with_history=True)

    def test_changed_published_result_cannot_borrow_another_runs_stages(self):
        if not (ROOT / 'artifacts/published-evidence.zip').is_file():
            self.skipTest('Pinned evidence asset not installed')
        records = summary.records(ROOT, 'M1')
        records[0]['run_id'] = 'different_run'
        with self.assertRaisesRegex(ValueError, 'Published fields differ'):
            history.collect_history(ROOT, {'M1': records})
