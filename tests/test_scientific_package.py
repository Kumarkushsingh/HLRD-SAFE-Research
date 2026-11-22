import csv
import hashlib
import gzip
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from hlrd_safe.registry import load_results,policies
from hlrd_safe.evidence import safe_relative,materialize,verify_evidence
from hlrd_safe.reproduction import reproduce

class ScientificPackageTests(unittest.TestCase):
    def test_original_and_reconciled_m1_are_distinct(self):
        original=load_results('M1','original');reconciled=load_results('M1','reconciled')
        self.assertEqual(sum(r['validated_feasible'] for r in original),48)
        self.assertEqual(sum(r['validated_feasible'] for r in reconciled),51)
        changed=[(a,b) for a,b in zip(original,reconciled) if a['run_id']!=b['run_id']]
        self.assertEqual(len(changed),3)
        for a,b in changed:
            self.assertEqual(a['case_id'],b['case_id']);self.assertEqual(a['status'],'FAIL');self.assertEqual(b['status'],'PASS')
    def test_coverage_and_release_identity(self):
        self.assertEqual(len(load_results('M0')),54)
        self.assertEqual(sum(r['validated_feasible'] for r in load_results('M0')),0)
        rows=load_results('M2');self.assertEqual(sum(r['validated_feasible'] for r in rows),54)
        self.assertEqual(sum(r['recorded_execution_release']=='5.42.95' for r in rows),24)
        self.assertEqual(len({r['case_id'] for r in rows}),54)
    def test_policies_do_not_leak(self):
        p=policies();self.assertEqual(p['M0']['repair_budgets']['formulation_repairs'],0)
        self.assertEqual(p['M0']['repair_budgets']['code_repairs'],0)
        self.assertFalse(p['M1']['hitl_required']);self.assertTrue(p['M2']['hitl_required'])
        self.assertEqual(p['M1']['repair_budgets']['code_repairs'],3)
        self.assertTrue(all(not v['live_execution_enabled'] for v in p.values()))
    def test_deterministic_regeneration(self):
        with tempfile.TemporaryDirectory() as t:
            a=Path(t)/'a';b=Path(t)/'b';reproduce(a);reproduce(b)
            snapshot = lambda root: {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*') if p.is_file()}
            self.assertEqual(snapshot(a), snapshot(b))
            self.assertNotIn(b'\r', (a / 'README.md').read_bytes())
            with self.assertRaisesRegex(ValueError,'DESTINATION_EXISTS'):reproduce(a)

    def test_main_comparison_has_one_final_m1_and_preserves_history(self):
        expected = {'M0': 0, 'M1': 51, 'M2': 54}
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'results'
            reproduce(output)
            with (output / 'system_summary.csv').open(encoding='utf-8', newline='') as summary:
                rows = list(csv.DictReader(summary))
            self.assertEqual(
                [(row['view'], int(row['cases']), int(row['validated_feasible'])) for row in rows],
                [(view, 54, feasible) for view, feasible in expected.items()],
            )
            for view, feasible in expected.items():
                with self.subTest(view=view):
                    with (output / f'{view}_cases.csv').open(encoding='utf-8', newline='') as cases:
                        records = list(csv.DictReader(cases))
                    self.assertEqual(len(records), 54)
                    self.assertEqual(sum(row['validated_feasible'] == 'True' for row in records), feasible)
            with (output / 'historical/M1_original_cases.csv').open(encoding='utf-8', newline='') as cases:
                historical = list(csv.DictReader(cases))
            self.assertEqual(len(historical), 54)
            self.assertEqual(sum(r['validated_feasible'] == 'True' for r in historical), 48)
            self.assertFalse((output / 'M1_original_cases.csv').exists())
            chart = (output / 'validated_feasible.svg').read_text(encoding='utf-8')
            self.assertIn('51/54', chart)
            self.assertNotIn('48/54', chart)
            self.assertNotIn('M1_original', chart)
            self.assertIn('M1 — LLM + Verification &amp; Repair', chart)

    def test_regenerated_adjudication_bundle_preserves_raw_records_and_provenance(self):
        import hashlib
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'results'
            reproduce(output)
            provenance = json.loads((output / 'ablation_adjudication_provenance.json').read_text(encoding='utf-8'))
            records = list((output / 'ablation_adjudications').glob('*.json'))
            self.assertEqual(len(records), 58)
            self.assertEqual(len(provenance['records']), 58)
            for row in provenance['records']:
                name = row['path'].rsplit('/', 1)[-1]
                raw = (output / 'ablation_adjudications' / name).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), row['sha256'])
                item = json.loads(raw.decode('utf-8'))
                self.assertEqual(item['sha256'], row['sealed_payload_sha256'])
            self.assertIn(b'historical pre-adjudication snapshot', (output / 'README.md').read_bytes())
            self.assertTrue((output / 'ablation_status.json').is_file())
            self.assertTrue((output / 'ablation_mathematical_assessment_summary.json').is_file())

    def test_manifest_paths_reject_escape(self):
        for path in ('../escape','/tmp/x','C:/x','a\\b','a/../../b',''):
            with self.subTest(path=path),self.assertRaises(ValueError):safe_relative(path)

class EvidenceBoundaryTests(unittest.TestCase):
    def fixture(self,root,content=b'archived text',logical='src/example.py'):
        digest=hashlib.sha256(content).hexdigest();pack=root/'artifacts/published-evidence.zip';pack.parent.mkdir()
        with zipfile.ZipFile(pack,'w') as z:z.writestr('objects/'+digest,content)
        d=dict(pack='artifacts/published-evidence.zip',pack_sha256=hashlib.sha256(pack.read_bytes()).hexdigest(),groups={'example':dict(files=[dict(path=logical,sha256=digest,size_bytes=len(content))])})
        p=root/'evidence/manifests/catalog.json';p.parent.mkdir(parents=True);p.write_text(json.dumps(d));return pack,p
    def test_roundtrip_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);self.fixture(root)
            self.assertEqual(verify_evidence(root)['verified_objects'],1)
            target=root/'restored';materialize(root,'example',target)
            self.assertEqual((target/'src/example.py').read_bytes(),b'archived text')
            with self.assertRaisesRegex(ValueError,'DESTINATION_EXISTS'):materialize(root,'example',target)
    def test_corrupt_asset_is_blocked(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);pack,_=self.fixture(root);pack.write_bytes(b'corrupted')
            with self.assertRaisesRegex(ValueError,'HASH_MISMATCH'):verify_evidence(root)
    def test_path_escape_is_blocked_before_creation(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);self.fixture(root,logical='../escape');target=root/'restored'
            with self.assertRaisesRegex(ValueError,'UNSAFE_MANIFEST_PATH'):materialize(root,'example',target)
            self.assertFalse(target.exists())
    def test_forged_object_with_resealed_pack_is_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);pack,path=self.fixture(root);d=json.loads(path.read_text());key=d['groups']['example']['files'][0]['sha256']
            with zipfile.ZipFile(pack,'w') as z:z.writestr('objects/'+key,b'altered')
            d['pack_sha256']=hashlib.sha256(pack.read_bytes()).hexdigest();path.write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError,'OBJECT_HASH_MISMATCH'):verify_evidence(root)

if __name__=='__main__':unittest.main()
