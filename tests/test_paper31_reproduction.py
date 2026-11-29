import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('paper31_reproduction', ROOT / 'scripts/reproduce_paper31.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Paper31ReproductionTests(unittest.TestCase):
    def test_saved_data_reproduce_paper_values_and_preserve_na(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'paper'
            result = module.reproduce(ROOT, output)
            self.assertEqual((result['provider_calls'], result['solver_runs']), (0, 0))
            read = lambda name: module.csv_rows(output / name)
            pairs = read('table11_paired_objectives.csv')
            self.assertEqual([int(r['eligible_pairs']) for r in pairs[:4]], [17, 16, 18, 51])
            self.assertEqual(int(pairs[-1]['eligible_pairs']), 44)
            self.assertAlmostEqual(float(pairs[0]['m1_mean_percent']), 0.019797173206403614)
            resources = read('table12_resources.csv')
            self.assertEqual([int(r['runs']) for r in resources], [17, 18, 18, 1])
            self.assertEqual([round(float(r['mean_runtime_seconds'])) for r in resources], [705, 741, 724, 774])
            self.assertIn('N/A (n=0/18)', (output / 'figure6_absolute_reference_deviation.svg').read_text())
            stage = read('table10_stage_counts.csv')
            self.assertEqual([int(r['records']) for r in stage if r['stage'] == 'final_code_pass'], [0, 51, 54])
            builders = read('table13_saved_builder_medians.csv')
            self.assertEqual([round(float(r['construction_seconds']), 3) for r in builders], [0.096, 0.098, 0.102, 0.119])
            self.assertEqual(len(read('tableA14_blockage_costs.csv')), 18)
            with self.assertRaisesRegex(ValueError, 'new output'):
                module.reproduce(ROOT, output)

    def test_mutated_supporting_record_is_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            file = root / 'supplementary/paper31/manifest.json'
            file.parent.mkdir(parents=True)
            (root / 'tampered.csv').write_text('changed')
            file.write_text(json.dumps({'files': [{'path': 'tampered.csv', 'bytes': 7, 'sha256': '0' * 64}]}))
            output = root / 'output'
            with self.assertRaisesRegex(ValueError, 'identity changed'):
                module.reproduce(root, output)
            self.assertFalse(output.exists())

    def test_saved_builder_medians_come_from_trials_not_summary(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'matched_builders').mkdir()
            original = ROOT / 'supplementary/paper31/matched_builders/comparator_MH9.json'
            data = json.loads(original.read_text())
            data['summary']['deterministic']['median_build_wall_s'] = 999
            (root / 'matched_builders/comparator_MH9.json').write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'medians disagree'):
                module.builder_summary(root)
