import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('m2_tables', ROOT / 'scripts/reproduce_m2_tables.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class M2TableTests(unittest.TestCase):
    def test_unrounded_native_quantities_determine_costs(self):
        solution = {'objective_value': 299.9999, 'selected_access_routes': ['r'],
                    'vehicle_assignments': [{'vehicle': 'truck', 'route': 'pi', 'count': 2}]}
        context = {'c_rho': {'r': 100}, 'c_v_pi': {'truck,pi': 100}}
        model = {'constant': 0, 'variables': [{'obj': 100}, {'obj': 100}]}
        native = {'values': [0.999999, 2]}
        identity = {'variables': ['z[r]', 'u[truck,pi]']}
        result = m.costs(solution, context, model, native, identity)
        self.assertAlmostEqual(result['Access cost'], 99.9999)
        self.assertEqual(result['Inter-hub cost'], 200)
        self.assertAlmostEqual(result['Total cost'], result['Access cost'] + result['Inter-hub cost'])
        model['variables'][1]['obj'] = 99
        with self.assertRaisesRegex(ValueError, 'Vehicle coefficient differs'):
            m.costs(solution, context, model, native, identity)

    def test_transport_and_hub_shapes_do_not_change_identifiers(self):
        self.assertEqual(m.transport_view({'__hlrd_transport_type__': 'mapping', 'items': [
            [{'__hlrd_transport_type__': 'tuple', 'items': ['truck', 'pi']}, 15]]}), {'truck,pi': 15})
        self.assertEqual(m.hubs([[6, 6], [1, 1]]), [1, 6])
        with self.assertRaisesRegex(ValueError, 'Non-diagonal'):
            m.hubs([[1, 6]])

    def test_baseline_changes_fail_identity_check(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('manifest.json', 'route_blockage/profiles.csv'):
                target = root / 'supplementary/paper31' / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / 'supplementary/paper31' / name).read_bytes())
            m.baseline_rows(root)
            target.write_bytes(target.read_bytes().replace(b'10608.128811218223', b'10609.128811218223'))
            with self.assertRaisesRegex(ValueError, 'Baseline source identity changed'):
                m.baseline_rows(root)

    def test_small_negative_percentage_displays_zero_without_changing_data(self):
        self.assertEqual(m.display(-1e-12, 'Cost increase (%)'), '0.0')

    def test_full_campaign_reproduces_committed_tables(self):
        if not (ROOT / 'artifacts/published-evidence.zip').exists():
            self.skipTest('Pinned evidence asset not installed')
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / 'tables'
            result = m.reproduce(ROOT, out)
            self.assertEqual(len(result['runs']), 54)
            mh6 = result['mh6_route_blockage']
            self.assertTrue(mh6['closed_link_absent_from_access_and_hub_route_pools'])
            self.assertAlmostEqual(mh6['M2 cost'], mh6['Relaxed-normal cost'])
            self.assertEqual(m.display(mh6['Cost increase (%)'], 'Cost increase (%)'), '0.0')
            self.assertTrue(all(r['cost_reconciliation'] == 'PASS' for r in result['runs']))
            for source in (ROOT / 'experiments/system_results/tables').iterdir():
                self.assertEqual(source.read_bytes(), (out / source.name).read_bytes(), source.name)
            with self.assertRaisesRegex(ValueError, 'new output directory'):
                m.reproduce(ROOT, out)


if __name__ == '__main__':
    unittest.main()
