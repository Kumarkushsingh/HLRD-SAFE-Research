import csv
import hashlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

from hlrd_safe.ablation import audit_records, audit_assessment_summary, BRANCHES


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def fixture():
    # Synthetic records test pairing and tamper detection; they are not study evidence.
    files = {}
    hashes = []
    for i in range(58):
        form = {'synthetic_test_fixture': i}
        h = hashlib.sha256(encoded(form)).hexdigest()
        hashes.append(h)
        files['assessment_pack/' + h + '.json'] = encoded(dict(formulation_sha256=h, formulation=form))
        files['assessment_pack/' + h + '_assessment_template.json'] = encoded(dict(formulation_sha256=h, status='', assessor=''))
    rows = []
    for i in range(27):
        for b in BRANCHES:
            rows.append(dict(candidate_id=str(i), profile='MH1', scenario='normal', draw=str(i), branch=b,
                             formulation_sha256=hashes[i if b in ('A0', 'A1') else i + 27],
                             source_initial_sha256=hashes[i], parent_A2_sha256='f' * 64 if b in ('A2plus', 'A3') else '',
                             operational_acceptance=str(b in ('A0', 'A3')), automatic_pass='False',
                             mathematical_status='NOT_ADJUDICATED', automatic_repairs=str(0 if b in ('A0', 'A1') else 2),
                             human_revision_requests='0', human_decision='APPROVED' if b == 'A3' else ''))
    files['exports/paired_comparisons.json'] = encoded(dict(paired_unit='initial_candidate', independent_branch_observations=False,
        branches=[dict(branch=b, completed_n=27, planned_n=27, pending_or_unresolved=27,
                       operationally_accepted=27 if b in ('A0', 'A3') else 0,
                       mathematically_valid=0, mathematically_invalid=0) for b in BRANCHES]))
    files['exports/status.json'] = encoded(dict(initials=27, evaluable_initials=27, completed_branches=dict.fromkeys(BRANCHES, 27),
        adjudication_pending_artifacts=58, mathematical_adjudications=0, code_generation_runs=0, solver_runs=0,
        usage_ledger=dict(usage_complete=False, total_measured_tokens=None, measured_terminal_usage_lower_bound={})))
    return files, rows


def with_rows(files, rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return dict(files, **{'exports/branches.csv': stream.getvalue().encode()})


class AblationAuditTests(unittest.TestCase):
    def test_recorded_parent_is_not_compared_to_formulation_hash(self):
        files, rows = fixture()
        result = audit_records(with_rows(files, rows))
        self.assertEqual(result['paired_units'], 27)
        self.assertEqual(result['historical_assessment_handoff_status'], 'PRE_ADJUDICATION_HANDOFF_SNAPSHOT')
        self.assertIsNone(result['total_measured_tokens'])
        self.assertIn('PARENT_BYTES_UNAVAILABLE', result['parent_state_binding'])

    def test_rejects_duplicate_branch(self):
        files, rows = fixture()
        rows[1]['branch'] = 'A0'
        with self.assertRaisesRegex(ValueError, 'DUPLICATE'):
            audit_records(with_rows(files, rows))

    def test_rejects_different_initial(self):
        files, rows = fixture()
        rows[1]['formulation_sha256'] = rows[2]['formulation_sha256']
        with self.assertRaisesRegex(ValueError, 'A0_A1_INITIAL_MISMATCH'):
            audit_records(with_rows(files, rows))

    def test_rejects_different_fork_parent(self):
        files, rows = fixture()
        rows[4]['parent_A2_sha256'] = 'e' * 64
        with self.assertRaisesRegex(ValueError, 'FORK_PARENT_MISMATCH'):
            audit_records(with_rows(files, rows))

    def test_rejects_restarted_automatic_budget_after_human_review(self):
        files, rows = fixture()
        rows[4]['automatic_repairs'] = '3'
        with self.assertRaisesRegex(ValueError, 'REPAIR_BUDGET_MISMATCH'):
            audit_records(with_rows(files, rows))

    def test_rejects_changed_formulation(self):
        files, rows = fixture()
        name = next(n for n in files if not n.endswith('_template.json'))
        item = json.loads(files[name])
        item['formulation'] = {'tampered': True}
        files[name] = encoded(item)
        with self.assertRaisesRegex(ValueError, 'FORMULATION_HASH_MISMATCH'):
            audit_records(with_rows(files, rows))

    def test_rejects_summary_mismatch(self):
        files, rows = fixture()
        name = 'exports/paired_comparisons.json'
        item = json.loads(files[name])
        item['branches'][0]['operationally_accepted'] = 0
        files[name] = encoded(item)
        with self.assertRaisesRegex(ValueError, 'SUMMARY_MISMATCH'):
            audit_records(with_rows(files, rows))


class SourceCollectorTests(unittest.TestCase):
    @staticmethod
    def collector():
        script = Path(__file__).resolve().parents[1] / 'scripts/collect_ablation_source.py'
        spec = importlib.util.spec_from_file_location('collector', script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.collect

    def test_only_launcher_allowlist_and_no_overwrite(self):
        import zipfile
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'launcher'
            root.mkdir()
            for name in ('ABLATION.sh', 'run_ablation.py', 'expected_engine_source.json', 'paired_ablation/core.py', 'paired_ablation/engine.py'):
                path = root / name
                path.parent.mkdir(exist_ok=True)
                path.write_text('preserved bytes\n')
            (root / '.env').write_text('secret')
            (root / 'outputs').mkdir()
            (root / 'outputs/result.json').write_text('do not collect')
            out = Path(folder) / 'source.zip'
            result = self.collector()(root, out)
            self.assertEqual(result['files'], 5)
            with zipfile.ZipFile(out) as archive:
                self.assertFalse(any('.env' in n or 'outputs' in n for n in archive.namelist()))
                manifest = json.loads(archive.read('collection_manifest.json'))
                for row in manifest['files']:
                    self.assertEqual(hashlib.sha256(archive.read('launcher/' + row['path'])).hexdigest(), row['sha256'])
            before = out.read_bytes()
            with self.assertRaises(ValueError):
                self.collector()(root, out)
            self.assertEqual(before, out.read_bytes())

    def test_wrong_directory_fails_without_export(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'source.zip'
            with self.assertRaisesRegex(ValueError, 'incomplete launcher'):
                self.collector()(folder, out)
            self.assertFalse(out.exists())


class CompletedAssessmentSummaryTests(unittest.TestCase):
    @staticmethod
    def summary():
        branches = [
            ('A0', 21, 3, 3, 27),
            ('A1', 21, 3, 3, 0),
            ('A2', 27, 0, 0, 24),
            ('A2plus', 27, 0, 0, 25),
            ('A3', 27, 0, 0, 27),
        ]
        return {
            'assessment_status': 'COMPLETE',
            'distinct_formulation_artifacts': 58,
            'initial_candidates': 27,
            'branch_evaluations': 135,
            'assessment_dispositions': {'valid': 52, 'invalid': 3, 'representation_unresolved': 3},
            'branches': [
                {'branch': b, 'evaluations': 27, 'mathematically_valid': v,
                 'invalid': i, 'representation_unresolved': u,
                 'operationally_accepted': a}
                for b, v, i, u, a in branches
            ],
            'assessor': {'role': 'author', 'same_person_as_A3_reviewer': True,
                         'independent_assessment': False},
            'solver_feasibility_evaluated': False,
            'A3_review': {'approval_only': 24, 'representation_only_revisions': 3,
                          'mathematical_content_changed_in_revisions': 0,
                          'unresolved_A2plus_cases_resolved': 2},
            'token_usage': {'usage_complete': False, 'total_measured_tokens': None},
        }

    def test_accepts_completed_assessment_counts_and_scope(self):
        result = audit_assessment_summary(self.summary())
        self.assertEqual(result['mathematical_adjudication'], 'COMPLETE_58_AUTHOR_ASSESSMENTS')
        self.assertFalse(result['assessor_independent'])
        self.assertFalse(result['solver_feasibility_evaluated'])

    def test_rejects_pending_or_inconsistent_branch_counts(self):
        summary = self.summary()
        summary['branches'][2]['mathematically_valid'] = 26
        with self.assertRaisesRegex(ValueError, 'BRANCH_COUNTS:A2'):
            audit_assessment_summary(summary)

    def test_rejects_false_independence_claim(self):
        summary = self.summary()
        summary['assessor']['independent_assessment'] = True
        with self.assertRaisesRegex(ValueError, 'ASSESSOR_INDEPENDENCE'):
            audit_assessment_summary(summary)
