import importlib.util
import json
import hashlib
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('freeze_verifier', ROOT/'scripts/verify_phase1_freeze.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class FreezePackageTests(unittest.TestCase):
    def test_actual_candidate_is_verified_but_not_final(self):
        report = module.verify(ROOT)
        self.assertEqual(report['source_files_verified'], 316)
        self.assertEqual(report['pending_author_decisions'], [])
        self.assertEqual(report['status'], 'OFFLINE_METADATA_VERIFIED_REQUIRES_REMOTE_RELEASE_REVIEW')
        self.assertFalse(report['release_asset_bytes_freshly_downloaded'])

    def test_final_gate_requires_resolved_tag(self):
        with patch.object(module, 'verify_final_target', side_effect=ValueError('FINAL_TAG_NOT_AVAILABLE')):
            with self.assertRaisesRegex(ValueError, 'FINAL_TAG_NOT_AVAILABLE'):
                module.verify(ROOT, require_final=True)

    def test_changed_baseline_byte_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory);folder = root/'release/phase1-freeze';folder.mkdir(parents=True)
            (root/'source.py').write_bytes(b'changed')
            original = b'original'
            inventory = dict(source_baseline_commit='a'*40, git_tree_sha='b'*40,
                files=[dict(path='source.py', size_bytes=len(original), sha256=hashlib.sha256(original).hexdigest(),
                    git_blob_sha=hashlib.sha1(b'blob 8\0'+original).hexdigest())])
            raw=json.dumps(inventory).encode();(folder/'source_inventory.json').write_bytes(raw)
            manifest=dict(source_inventory_file='release/phase1-freeze/source_inventory.json',
                source_inventory_sha256=hashlib.sha256(raw).hexdigest(),source_baseline_commit='a'*40,
                source_baseline_tree='b'*40,source_inventory_files=1)
            (folder/'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'FREEZE_SOURCE_BYTES_CHANGED'):
                module.verify(root)


class CheckoutByteTests(unittest.TestCase):
    def row(self, raw):
        return dict(path='example', size_bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                    git_blob_sha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

    def test_text_checkout_crlf_is_reported(self):
        self.assertTrue(module.verify_source(b'line\r\n', self.row(b'line\n'), 'unspecified'))

    def test_evidence_minus_text_never_normalized(self):
        with self.assertRaisesRegex(ValueError, 'FREEZE_SOURCE_BYTES_CHANGED'):
            module.verify_source(b'line\r\n', self.row(b'line\n'), 'unset')


class AuthorMetadataTests(unittest.TestCase):
    def test_real_author_licence_updates_are_explicit(self):
        report = module.verify(ROOT)
        self.assertIn('LICENSE', report['authorized_metadata_updates'])
        self.assertIn('pyproject.toml', report['authorized_metadata_updates'])
        self.assertIn('src/hlrd_safe/reproduction.py', report['authorized_metadata_updates'])
        self.assertIn('CITATION.cff', report['authorized_metadata_updates'])

    def test_executable_source_override_refused(self):
        with self.assertRaisesRegex(ValueError, 'UNAUTHORIZED_BASELINE_UPDATE'):
            module.apply_author_metadata([], [dict(path='src/engine.py', reason='AUTHOR_APPROVED_PRIMARY_M1_REPORTING')], [])

    def test_licence_change_without_approval_refused(self):
        row = dict(path='LICENSE', sha256='a'*64)
        with self.assertRaisesRegex(ValueError, 'SOFTWARE_LICENCE_APPROVAL_MISSING'):
            module.apply_author_metadata([row], [dict(path='LICENSE', reason='AUTHOR_APPROVED_SOFTWARE_LICENCE')], [])


class PrimaryReportingApprovalTests(unittest.TestCase):
    def test_reporting_change_requires_separate_author_approval(self):
        with self.assertRaisesRegex(ValueError, 'PRIMARY_M1_REPORTING_APPROVAL_MISSING'):
            module.apply_author_metadata([dict(path='README.md', sha256='a'*64)],
                [dict(path='README.md', reason='AUTHOR_APPROVED_PRIMARY_M1_REPORTING')], [])

    def test_historical_result_override_is_never_allowed(self):
        with self.assertRaisesRegex(ValueError, 'UNAUTHORIZED_BASELINE_UPDATE'):
            module.apply_author_metadata([], [dict(path='results/published/M1/cases.jsonl',
                reason='AUTHOR_APPROVED_PRIMARY_M1_REPORTING')], [])


class SoftwareAuthorshipTests(unittest.TestCase):
    def test_software_citation_lists_kumar_kush_singh_only(self):
        citation = (ROOT / 'CITATION.cff').read_text(encoding='utf-8')
        self.assertIn('family-names: Singh', citation)
        self.assertIn('given-names: Kumar Kush', citation)
        self.assertNotIn('Rony Mitra', citation)
        decisions = json.loads((ROOT / 'release/phase1-freeze/author_decisions.json').read_text(encoding='utf-8'))
        record = next(d for d in decisions['decisions'] if d['id'] == 'citation')
        self.assertEqual(record['approved_value']['paper_authors_in_order'], ['Kumar Kush Singh', 'Rony Mitra'])
        self.assertEqual(record['approved_value']['software_authors_in_order'], ['Kumar Kush Singh'])


class EvidenceRightsAndCitationTests(unittest.TestCase):
    def test_mit_software_licence_does_not_grant_evidence_redistribution(self):
        decisions = json.loads((ROOT / 'release/phase1-freeze/author_decisions.json').read_text(encoding='utf-8'))
        rights = next(d for d in decisions['decisions'] if d['id'] == 'licence_and_rights')
        self.assertEqual(rights['software_licence_decision']['status'], 'APPROVED')
        self.assertEqual(rights['software_licence_decision']['licence'], 'MIT')
        self.assertEqual(rights['status'], 'APPROVED')
        self.assertTrue(rights['provided_details']['public_evidence_distribution_approved'])
        policy = (ROOT / 'docs/EVIDENCE_RIGHTS.md').read_text(encoding='utf-8').lower()
        self.assertIn('place every file in the research repository', policy)
        self.assertIn('no separate evidence licence', policy)
        self.assertIn('hashes establish byte identity, not copyright ownership', policy)

    def test_both_disclosures_are_approved_without_final_release_authority(self):
        decisions = json.loads((ROOT / 'release/phase1-freeze/author_decisions.json').read_text(encoding='utf-8'))
        for decision_id in ('usage_disclosure', 'controller_disclosure'):
            record = next(d for d in decisions['decisions'] if d['id'] == decision_id)
            self.assertEqual(record['status'], 'APPROVED')
            self.assertEqual(record['approved_value'], record['proposed_text'])
            self.assertTrue(record['proposed_text'])

    def test_prepared_citation_metadata_matches_package_and_cff(self):
        decisions = json.loads((ROOT / 'release/phase1-freeze/author_decisions.json').read_text(encoding='utf-8'))
        record = next(d for d in decisions['decisions'] if d['id'] == 'citation')
        details = record['provided_details']
        cff = (ROOT / 'CITATION.cff').read_text(encoding='utf-8')
        project = (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
        self.assertEqual(details['software_title'], 'HLRD-SAFE Research')
        self.assertEqual(details['software_version'], '0.1.0')
        self.assertIn('title: "HLRD-SAFE Research"', cff)
        # The original approval is preserved; maintenance metadata has its own binding.
        candidate = ROOT/'release/v0.1.1/CANDIDATE.json'
        version = json.loads(candidate.read_text(encoding='utf-8'))['version'] if candidate.exists() else '0.1.0'
        self.assertIn('version: '+version, cff)
        self.assertIn('version = "'+version+'"', project)
        self.assertEqual(details['paper_status'], 'Manuscript in preparation')
        self.assertIsNone(details['paper_doi'])
        self.assertEqual(details['final_release_tag'], 'v0.1.0')
        self.assertEqual(details['proposed_release_tag'], 'v0.1.0')
        self.assertIn('repository-code: "https://github.com/Kumarkushsingh/HLRD-SAFE-Research"', cff)
        final = next(d for d in decisions['decisions'] if d['id'] == 'final_freeze')
        self.assertEqual(final['status'], 'APPROVED')
        self.assertEqual(final['approved_value']['final_tag'], 'v0.1.0')
        for action in ('merge_authorized', 'tagging_authorized', 'publication_authorized'):
            self.assertIs(final[action], True)



class DocumentationRevisionTests(unittest.TestCase):
    def row(self, data, path='README.md'):
        return dict(path=path, size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                    git_blob_sha=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest())

    def revision(self):
        return dict(path='README.md', reason='REVIEWER_ENTRY_POINTS_AND_QUALIFICATION_SCOPE',
                    changed_in_commit='30544c372107cb8d1ec11d6c74c4b88ec18037c5',
                    authorization_basis='Author requested reviewer entry points and explicit freeze reconciliation.',
                    previous=self.row(b'previous'), replacement=self.row(b'current'))

    def test_revision_preserves_prior_identity_and_checks_new_bytes(self):
        old = self.row(b'previous')
        revision = self.revision()
        rows = module.apply_documentation_revisions([old], [revision])
        self.assertEqual(old, self.row(b'previous'))
        self.assertEqual(revision['previous'], old)
        self.assertFalse(module.verify_source(b'current', rows[0]))
        with self.assertRaisesRegex(ValueError, 'FREEZE_SOURCE_BYTES_CHANGED'):
            module.verify_source(b'tampered', rows[0])

    def test_status_document_revision_is_hash_bound_and_unlisted_docs_are_refused(self):
        for path in ('docs/PHASE_1_STATUS.md', 'docs/QUALIFICATIONS.md',
                     'docs/SUBMISSION_FREEZE_READINESS.md', 'docs/SYSTEMS_AND_PROVENANCE.md',
                     'docs/phase-0-audit-qualifications.md', 'docs/CASE_EXPORT.md',
                     'configs/protocols/published/README.md', 'results/published/README.md',
                     'reproducibility/README.md'):
            revision = self.revision()
            revision.update(path=path, previous=self.row(b'previous', path),
                            replacement=self.row(b'current', path))
            rows = module.apply_documentation_revisions([self.row(b'previous', path)], [revision])
            self.assertFalse(module.verify_source(b'current', rows[0]))
            with self.assertRaisesRegex(ValueError, 'FREEZE_SOURCE_BYTES_CHANGED'):
                module.verify_source(b'tampered', rows[0])
        revision = self.revision()
        revision['path'] = 'docs/unreviewed.md'
        with self.assertRaisesRegex(ValueError, 'UNAUTHORIZED_DOCUMENTATION_REVISION'):
            module.apply_documentation_revisions([self.row(b'previous', revision['path'])], [revision])

    def test_wrong_predecessor_refused(self):
        revision = self.revision()
        revision['previous']['sha256'] = 'a'*64
        with self.assertRaisesRegex(ValueError, 'DOCUMENTATION_REVISION_BINDING_MISMATCH'):
            module.apply_documentation_revisions([self.row(b'previous')], [revision])

    def test_scientific_source_revision_refused(self):
        revision = self.revision()
        revision['path'] = 'src/engine.py'
        with self.assertRaisesRegex(ValueError, 'UNAUTHORIZED_DOCUMENTATION_REVISION'):
            module.apply_documentation_revisions([self.row(b'previous', 'src/engine.py')], [revision])

    def test_wrong_reason_or_missing_provenance_refused(self):
        revision = self.revision()
        revision['reason'] = 'ARBITRARY_UPDATE'
        with self.assertRaisesRegex(ValueError, 'UNAUTHORIZED_DOCUMENTATION_REVISION'):
            module.apply_documentation_revisions([self.row(b'previous')], [revision])
        revision = self.revision()
        revision['changed_in_commit'] = ''
        with self.assertRaisesRegex(ValueError, 'DOCUMENTATION_REVISION_PROVENANCE_MISSING'):
            module.apply_documentation_revisions([self.row(b'previous')], [revision])

    def test_real_manifest_keeps_original_readme_and_reporting_update(self):
        manifest = json.loads((ROOT/'release/phase1-freeze/manifest.json').read_text())
        inventory = json.loads((ROOT/manifest['source_inventory_file']).read_text())
        baseline = next(r for r in inventory['files'] if r['path'] == 'README.md')
        reporting = next(r for r in manifest['authorized_metadata_updates'] if r['path'] == 'README.md')
        revision = manifest['documentation_revisions'][0]
        self.assertEqual(baseline['sha256'], reporting['baseline_sha256'])
        self.assertEqual(revision['previous'], reporting['replacement'])
        current = (ROOT/'README.md').read_bytes()
        revisions = [r for r in manifest['documentation_revisions'] if r['path'] == 'README.md']
        previous = reporting['replacement']
        for item in revisions:
            self.assertEqual(item['previous'], previous)
            previous = item['replacement']
        self.assertTrue(module.source_matches(current, previous))
        report = module.verify(ROOT)
        self.assertEqual([r for r in report['documentation_revisions_verified'] if r['path'] == 'README.md'][-1]['current_sha256'],
                         previous['sha256'])


class M1RelocationTests(unittest.TestCase):
    def move(self):
        return dict(
            **{'from': 'results/published/M1/M1_original.jsonl',
               'to': 'historical/M1/M1_original.jsonl'},
            reason='AUTHOR_REQUESTED_SINGLE_PRIMARY_M1_FILE',
            authorization_basis='Author requested a single primary M1 file.',
            source_identity=dict(path='results/published/M1/M1_original.jsonl',
                                 size_bytes=3, sha256=hashlib.sha256(b'old').hexdigest(),
                                 git_blob_sha=hashlib.sha1(b'blob 3'+bytes([0])+b'old').hexdigest()))

    def test_relocation_preserves_identity_and_detects_changed_bytes(self):
        move = self.move()
        old = move['source_identity'].copy()
        row = module.apply_source_relocations([old], [move])[0]
        self.assertEqual(row['path'], move['to'])
        self.assertEqual(row['sha256'], old['sha256'])
        self.assertEqual(old['path'], move['from'])
        self.assertFalse(module.verify_source(b'old', row))
        with self.assertRaisesRegex(ValueError, 'FREEZE_SOURCE_BYTES_CHANGED'):
            module.verify_source(b'new', row)

    def test_unbound_or_scientific_relocation_refused(self):
        move = self.move()
        move['source_identity'] = dict(move['source_identity'], sha256='a'*64)
        with self.assertRaisesRegex(ValueError, 'SOURCE_RELOCATION_BINDING_MISMATCH'):
            module.apply_source_relocations([self.move()['source_identity']], [move])
        move = self.move()
        move['to'] = 'src/engine.py'
        with self.assertRaisesRegex(ValueError, 'UNAUTHORIZED_SOURCE_RELOCATION'):
            module.apply_source_relocations([move['source_identity']], [move])

    def test_published_m1_is_one_final_dataset_with_preserved_history(self):
        directory = ROOT/'results/published/M1'
        self.assertEqual(sorted(p.name for p in directory.glob('*.jsonl')), ['M1.jsonl'])
        published = (directory/'M1.jsonl').read_bytes()
        original = (ROOT/'historical/M1/M1_original.jsonl').read_bytes()
        self.assertEqual(hashlib.sha256(published).hexdigest(),
                         '2b007aa5e2b0342e669125a0e14c4b804fcf337135e9cbbf7e68c4396eeb9f87')
        self.assertEqual(hashlib.sha256(original).hexdigest(),
                         '758687252df336ab49497dd4f9af11ab9ae5f13e8747060784143a83d239b807')
        records = [json.loads(line) for line in published.splitlines()]
        self.assertEqual(len(records), 54)
        self.assertEqual(len({r['case_id'] for r in records}), 54)
        self.assertEqual(sum(r['validated_feasible'] is True for r in records), 51)
        from hlrd_safe.registry import load_results
        self.assertEqual(load_results('M1'), records)
        report = module.verify(ROOT)
        self.assertEqual(len(report['source_relocations_verified']), 4)

    def test_phase0_m1_export_is_one_final_54_case_dataset(self):
        import csv
        folder = ROOT/'docs/phase0/campaign_reconciliation'
        result_names = {'M1.csv', 'M1_original_54_results.csv', 'M1_reconciled_54_results.csv'}
        self.assertEqual(sorted(p.name for p in folder.iterdir() if p.name in result_names), ['M1.csv'])
        final = folder/'M1.csv'
        earlier = ROOT/'historical/M1/campaign_reconciliation/M1_original_54_results.csv'
        self.assertEqual(hashlib.sha256(final.read_bytes()).hexdigest(),
                         'bd9e31b11107a420adfeb199c698963878e748f6ccf3e7aadc89a45084d907dc')
        self.assertEqual(hashlib.sha256(earlier.read_bytes()).hexdigest(),
                         '19e1d38590e50cbee1dd13fffbb7671ed5ac9efae69095a8af4acb2f2d2021ed')
        with final.open(newline='', encoding='utf-8') as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 54)
        self.assertEqual(len({r['run_id'] for r in rows}), 54)
        self.assertEqual(sum(r['validated_feasible'] == 'True' for r in rows), 51)
        canonical = {r['case_id']: r for r in
                     (json.loads(line) for line in (ROOT/'results/published/M1/M1.jsonl').read_text().splitlines())}
        for row in rows:
            selected = canonical[row['run_id']]
            self.assertEqual(row['corrective_run_id'] or row['run_id'], selected['run_id'])
            self.assertEqual(row['validated_feasible'] == 'True', selected['validated_feasible'])
        relocation_file = json.loads((ROOT/'docs/phase0/path_relocations.json').read_text())
        original_manifest = json.loads((ROOT/'docs/phase0/bundle_manifest.json').read_text())
        original_rows = {r['path']: r for r in original_manifest['files']}
        for move in relocation_file['relocations']:
            source = original_rows[move['original_bundle_path']]
            raw = (ROOT/move['current_repository_path']).read_bytes()
            self.assertEqual(len(raw), source['size'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), source['sha256'])
