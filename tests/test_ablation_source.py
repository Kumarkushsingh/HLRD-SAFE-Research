import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from test_ablation import fixture, with_rows, encoded
from hlrd_safe.ablation_source import canonical_hash, audit_study, read_zip, verify_file_inventory, _archive_file_entry_count


def source_fixture():
    files, rows = fixture()
    study = {'study/' + n: b for n, b in files.items()}
    candidates = []
    launcher = {'core.py': b'synthetic offline test fixture\n'}
    freeze = {n: hashlib.sha256(b).hexdigest() for n, b in launcher.items()}
    study.update(launcher)
    seal = lambda x: encoded(dict(payload=x, sha256=canonical_hash(x)))
    context = {'synthetic_context': True}
    study['study/contexts/MH1_normal.json'] = seal(context)
    for i in range(27):
        cid = str(i)
        candidates.append(dict(candidate_id=cid, profile='MH1', scenario='normal'))
        group = {r['branch']: r for r in rows if r['candidate_id'] == cid}
        initial = {'formulation': json.loads(files['assessment_pack/' + group['A0']['formulation_sha256'] + '.json'])['formulation']}
        terminal = {'formulation': json.loads(files['assessment_pack/' + group['A2']['formulation_sha256'] + '.json'])['formulation']}
        base = 'study/candidates/' + cid + '/'
        study[base + 'initial.json'] = seal(initial)
        endpoints = {}
        for b in ('A0', 'A1', 'A2', 'A2plus', 'A3'):
            state = initial if b in ('A0', 'A1') else terminal
            ep = dict(candidate_id=cid, branch=b, source_initial_sha256=canonical_hash(initial['formulation']),
                      context_sha256=canonical_hash(context), formulation_sha256=canonical_hash(state['formulation']),
                      state=state, automatic_pass=b not in ('A0', 'A1'), operational_acceptance=b != 'A1')
            group[b]['automatic_pass'] = str(ep['automatic_pass'])
            group[b]['operational_acceptance'] = str(ep['operational_acceptance'])
            if b in ('A2plus', 'A3'):
                ep['parent_A2_sha256'] = canonical_hash(endpoints['A2'])
                group[b]['parent_A2_sha256'] = ep['parent_A2_sha256']
            endpoints[b] = ep
        binding = dict(candidate_id=cid, phase='initial', formulation_sha256=canonical_hash(terminal['formulation']),
                       A2_history_sha256=canonical_hash(endpoints['A2']), reviewed_state_sha256=canonical_hash(terminal),
                       automatic_pass=True, state=terminal, grounding=context)
        decision = {k: binding[k] for k in ('candidate_id', 'phase', 'formulation_sha256', 'A2_history_sha256', 'reviewed_state_sha256')}
        decision.update(decision='APPROVED', reviewer_name='Test fixture', reviewer_role='Test', attestation='Synthetic fixture')
        endpoints['A3']['human_decision'] = decision
        for b, ep in endpoints.items():
            study[base + 'branches/' + b + '.json'] = seal(ep)
        study[base + 'review/initial_binding.json'] = seal(binding)
        study[base + 'review/initial_decision.json'] = seal(decision)
    comparison = json.loads(files['exports/paired_comparisons.json'])
    for row in comparison['branches']:
        row['operationally_accepted'] = 0 if row['branch'] == 'A1' else 27
    study['study/exports/paired_comparisons.json'] = encoded(comparison)
    study['study/exports/branches.csv'] = with_rows(files, rows)['exports/branches.csv']
    design = {'core_27_candidates': candidates}
    manifest = dict(design=design, codegen_enabled=False, solver_enabled=False, launcher_source=freeze, engine_source={})
    study['design.json'] = encoded(design)
    study['study/manifest.json'] = seal(manifest)
    study['qualification.json'] = encoded(dict(engine_source={}, launcher_source=freeze))
    return study


class RecoveredSourceTests(unittest.TestCase):
    def test_full_stored_bindings(self):
        r = audit_study(source_fixture())
        self.assertEqual(r['fork_parent_states_rederived'], 54)
        self.assertEqual(r['branch_endpoints_verified'], 135)
        self.assertEqual(r['mathematical_adjudication'], 'PENDING_58_ARTIFACTS')

    def test_resealed_wrong_parent_still_rejected(self):
        files = source_fixture()
        name = 'study/candidates/0/branches/A3.json'
        doc = json.loads(files[name]);doc['payload']['parent_A2_sha256'] = 'e' * 64
        doc['sha256'] = canonical_hash(doc['payload']);files[name] = encoded(doc)
        with self.assertRaisesRegex(ValueError, 'PARENT_STATE_MISMATCH'):
            audit_study(files)

    def test_resealed_wrong_review_still_rejected(self):
        files = source_fixture()
        name = 'study/candidates/0/review/initial_decision.json'
        doc = json.loads(files[name]);doc['payload']['reviewed_state_sha256'] = 'e' * 64
        doc['sha256'] = canonical_hash(doc['payload']);files[name] = encoded(doc)
        with self.assertRaisesRegex(ValueError, 'REVIEW_BINDING_MISMATCH'):
            audit_study(files)

    def test_changed_historical_launcher_rejected(self):
        files = source_fixture();files['core.py'] += b'changed'
        with self.assertRaisesRegex(ValueError, 'LAUNCHER_HASH_MISMATCH'):
            audit_study(files)


    def test_exact_inventory_matches_bytes(self):
        raw = b"inventory-bound source"
        rows = [dict(path="src/module.py", size_bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())]
        self.assertEqual(verify_file_inventory({"src/module.py": raw}, rows, "TEST"), 1)

    def test_inventory_rejects_missing_and_extra_files(self):
        raw = b"inventory-bound source"
        rows = [dict(path="src/module.py", size_bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())]
        with self.assertRaisesRegex(ValueError, "TEST_FILE_SET_MISMATCH"):
            verify_file_inventory({}, rows, "TEST")
        with self.assertRaisesRegex(ValueError, "TEST_FILE_SET_MISMATCH"):
            verify_file_inventory({"src/module.py": raw, "extra.py": b"x"}, rows, "TEST")

    def test_inventory_rejects_same_size_hash_change(self):
        raw = b"inventory-bound source"
        changed = b"inventory-bound sourcf"
        rows = [dict(path="src/module.py", size_bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())]
        with self.assertRaisesRegex(ValueError, "TEST_HASH_MISMATCH"):
            verify_file_inventory({"src/module.py": changed}, rows, "TEST")

    def test_archive_entry_count_includes_macos_sidecars_but_not_directories(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "metadata.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("root/", "")
                archive.writestr("root/source.py", "print('ok')\n")
                archive.writestr("__MACOSX/root/._source.py", "sidecar")
            self.assertEqual(_archive_file_entry_count(path), 2)

    def test_launcher_archive_rejects_unexpected_root_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("outside.txt", "unexpected")
            with self.assertRaisesRegex(ValueError, "ARCHIVE_PREFIX_MISMATCH"):
                read_zip(path, "HLRD-SAFE-paired-ablation/")

    def test_zip_path_escape_rejected_without_extraction(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'bad.zip'
            with zipfile.ZipFile(path, 'w') as z:
                z.writestr('../escape', '{}')
            with self.assertRaisesRegex(ValueError, 'UNSAFE_MANIFEST_PATH'):
                read_zip(path)
            self.assertFalse((Path(folder).parent / 'escape').exists())
