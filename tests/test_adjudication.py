import copy
import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from hlrd_safe.registry import data_root
from hlrd_safe.adjudication import audit_adjudications, canonical_hash
from hlrd_safe.ablation import audit_packaged_adjudications


class CompletedVerdictLinkTests(unittest.TestCase):
    def setUp(self):
        folder = data_root().joinpath('ablation')
        self.records = [json.loads(line) for line in folder.joinpath('adjudications.jsonl').read_text(encoding='utf-8').splitlines()]
        self.old = list(csv.DictReader(folder.joinpath('branches.csv').read_text(encoding='utf-8').splitlines()))
        self.new = list(csv.DictReader(folder.joinpath('adjudicated_branches.csv').read_text(encoding='utf-8').splitlines()))
        self.summary = json.loads(folder.joinpath('mathematical_assessment_summary.json').read_text(encoding='utf-8'))
        self.hashes = {r['formulation_sha256'] for r in self.old}

    def audit(self):
        return audit_adjudications(self.records, self.old, self.new, self.hashes, self.summary)

    def test_complete_recorded_verdict_mapping(self):
        result = self.audit()
        self.assertEqual(result['per_artifact_verdicts_verified'], 58)
        self.assertEqual(result['completed_branch_rows_verified'], 135)
        self.assertEqual(result['completed_representation_unresolved_verdicts'], 3)
        self.assertFalse(result['assessor_independent'])

    def test_changed_verdict_without_resealing_rejected(self):
        self.records[0]['payload']['status'] = 'INVALID'
        with self.assertRaisesRegex(ValueError, 'SEAL_MISMATCH'):
            self.audit()

    def test_missing_record_rejected(self):
        self.records.pop()
        with self.assertRaisesRegex(ValueError, 'FORMULATION_COVERAGE'):
            self.audit()

    def test_resealed_independence_claim_rejected(self):
        self.records[0]['payload']['independent_of_A3_reviewer'] = True
        self.records[0]['sha256'] = canonical_hash(self.records[0]['payload'])
        with self.assertRaisesRegex(ValueError, 'INDEPENDENCE_DISCLOSURE'):
            self.audit()

    def test_wrong_branch_verdict_rejected(self):
        self.new[0]['mathematical_status'] = 'INVALID' if self.new[0]['mathematical_status'] != 'INVALID' else 'VALID'
        with self.assertRaisesRegex(ValueError, 'ROW_VERDICT_MISMATCH'):
            self.audit()

    def test_installed_package_audits_all_raw_records_and_provenance(self):
        result = audit_packaged_adjudications(data_root().joinpath('ablation'))
        self.assertEqual(result['raw_assessment_records_verified'], 58)
        self.assertEqual(result['original_assessment_archive_crc_recorded'], 'PASS')
        self.assertFalse(result['original_assessment_archive_bytes_rechecked'])
        self.assertEqual(result['mathematical_adjudication'], 'COMPLETE_58_AUTHOR_ASSESSMENTS')
        self.assertFalse(result['assessor_independent'])
        self.assertFalse(result['solver_feasibility_evaluated'])

    def test_tampered_raw_assessment_file_is_rejected(self):
        source = data_root().joinpath('ablation')
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'ablation'
            shutil.copytree(source, target)
            raw = next((target / 'adjudications').glob('*.json'))
            raw.write_bytes(raw.read_bytes() + b' ')
            with self.assertRaisesRegex(ValueError, 'ADJUDICATION_PROVENANCE_RAW_FILE_HASH'):
                audit_packaged_adjudications(target)

    def test_operational_history_change_rejected(self):
        self.new[0]['operational_acceptance'] = 'False'
        with self.assertRaisesRegex(ValueError, 'HISTORICAL_OPERATIONAL_FIELDS_CHANGED'):
            self.audit()
