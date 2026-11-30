"""A recovered source chain must reject altered bytes and cross-case bindings."""
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from scripts import verify_controller_linkage as audit


class ControllerLinkageTests(unittest.TestCase):
    def altered(self, root, transform):
        with zipfile.ZipFile(audit.ARCHIVE) as source:
            members = {name: source.read(name) for name in source.namelist()}
        transform(members)
        target = root / 'changed.zip'
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as output:
            for name, raw in members.items():
                output.writestr(name, raw)
        return target

    def test_all_case_controller_chains_verify_without_execution(self):
        result = audit.verify()
        self.assertEqual(result['cases_verified'], 30)
        self.assertEqual(result['main_runner_manifest_bindings'], 30)
        self.assertEqual(result['all_three_controllers_in_manifest'], 10)
        self.assertEqual(result['additional_campaign_controller_bindings_via_authorized_qualification'], 20)
        self.assertEqual(result['provider_calls'], 0)
        self.assertEqual(result['solver_runs'], 0)

    def test_changed_archive_is_rejected_by_public_pin(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / 'not-the-published-proof.zip'
            p.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'PINNED_ARCHIVE_HASH_MISMATCH'):
                audit.verify(p)

    def test_changed_controller_bytes_are_rejected(self):
        def change(members):
            index = json.loads(members['bindings.json'])
            sha = index['cases'][0]['all_controller_bindings'][audit.CONTROLLERS[0]]['sha256']
            members['objects/' + sha] += b'\n# altered\n'
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, 'OBJECT_BYTES_MISMATCH'):
                audit.audit_archive(self.altered(Path(directory), change))

    def test_other_case_authorization_cannot_replace_original(self):
        def change(members):
            index = json.loads(members['bindings.json'])
            index['cases'][0]['authorization_sha256'] = index['cases'][-1]['authorization_sha256']
            members['bindings.json'] = json.dumps(index).encode()
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, 'AUTHORIZATION_MANIFEST_MISMATCH'):
                audit.audit_archive(self.altered(Path(directory), change))

    def test_missing_case_is_not_a_successful_partial_audit(self):
        def change(members):
            index = json.loads(members['bindings.json'])
            index['cases'].pop()
            members['bindings.json'] = json.dumps(index).encode()
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, 'CASE_COVERAGE_MISMATCH'):
                audit.audit_archive(self.altered(Path(directory), change))

    def test_unindexed_member_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            p = self.altered(Path(directory), lambda members: members.update({'extra.py': b'not part of retained evidence'}))
            with self.assertRaisesRegex(ValueError, 'ARCHIVE_INVENTORY_MISMATCH'):
                audit.audit_archive(p)
