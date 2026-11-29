import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
spec = importlib.util.spec_from_file_location('paired_input_identity', ROOT / 'scripts/verify_paired_inputs.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class PairedInputIdentityTests(unittest.TestCase):
    def test_full_retained_pairs_and_existing_reference_flags(self):
        if not (ROOT / 'artifacts/published-evidence.zip').is_file():
            self.skipTest('Published evidence asset required')
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'audit'
            summary = m.audit(ROOT, output)
            self.assertEqual(summary['status'], 'PASS')
            self.assertEqual(summary['byte_identical_pairs'], 51)
            self.assertEqual(summary['executed_contexts_verified'], 102)
            self.assertEqual(summary['benchmark_reference_matches'], 102)
            self.assertEqual(summary['flagged_reference_pairs'], 7)
            self.assertEqual(summary['unflagged_sensitivity_pairs'], 44)
            self.assertEqual((summary['provider_calls'], summary['solver_runs']), (0, 0))
            report = json.loads((output / 'AUDIT.json').read_text())
            corrected = [p for p in report['pairs'] if p['M1']['group'] == 'M1_S4_corrective']
            self.assertEqual(len(corrected), 3)
            self.assertEqual({(p['profile'], p['scenario']) for p in corrected},
                             {('MH12', 'standard'), ('MH16', 'route_blockage'), ('MH18', 'standard')})
            self.assertEqual(len(report['pairs']), 51)
            self.assertTrue(all(p['M2']['archived_benchmark_present'] for p in report['pairs']))

    def test_existing_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, 'new output'):
                m.audit(ROOT, Path(folder))

    def test_changed_registry_is_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            base = root / 'reproducibility/paired_identity'
            base.mkdir(parents=True)
            (base / 'reference_registry.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'registry mismatch'):
                m.load_reference_tools(root)

    def test_different_execution_input_cannot_pass_as_same_pair(self):
        left = dict(solver_context_sha256='a'*64, benchmark_manifest_sha256='c'*64)
        right = dict(solver_context_sha256='b'*64, benchmark_manifest_sha256='c'*64)
        with self.assertRaisesRegex(ValueError, 'not byte-identical'):
            m.verify_pair_contexts(left, right)

    def test_changed_reference_is_rejected_before_output(self):
        refs, helper = m.load_reference_tools(ROOT)
        refs['ref5420_mh1_standard']['objective'] += 1
        if not (ROOT / 'artifacts/published-evidence.zip').is_file():
            self.skipTest('Published evidence asset required')
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'audit'
            with patch.object(m, 'load_reference_tools', return_value=(refs, helper)):
                with self.assertRaisesRegex(ValueError, 'Reference objective differs'):
                    m.audit(ROOT, output)
            self.assertFalse(output.exists())

    def test_execution_path_must_belong_to_selected_run(self):
        with self.assertRaisesRegex(ValueError, 'Wrong bound run'):
            m.run_relative('/runs/other/artifacts/replay_out/container_result.json', 'selected')
        with self.assertRaises(ValueError):
            m.run_relative('/runs/selected/../other/container_result.json', 'selected')

    def test_duplicate_transport_key_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate transported key'):
            m.decode({'__hlrd_transport_type__': 'mapping', 'items': [['p', 3], ['p', 4]]})
