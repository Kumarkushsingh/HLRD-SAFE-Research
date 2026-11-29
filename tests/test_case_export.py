import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from hlrd_safe.case_export import export_case, verify_case_export


class CaseExportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.run_id = "rep1_m2_0001_mh1_standard_rep01"
        self.case_id = "rep1_m2_0001_mh1_standard_rep01"
        self.result_entry = "outputs/fixture/runs/" + self.run_id + "/run_result.json"
        self.artifact_entry = "outputs/fixture/runs/" + self.run_id + "/artifacts/check.json"
        self.unrelated_entry = "outputs/fixture/runs/another-run/run_result.json"
        self.result_bytes = b'{"validated_feasible":true,"solver_status":"OPTIMAL"}'
        self.artifact_bytes = b'{"check":"PASS"}'
        self.unrelated_bytes = b'{"other":true}'
        objects = {
            self.result_entry: self.result_bytes,
            self.artifact_entry: self.artifact_bytes,
            self.unrelated_entry: self.unrelated_bytes,
        }
        rows = []
        pack_path = self.root / "artifacts" / "published-evidence.zip"
        pack_path.parent.mkdir(parents=True)
        with zipfile.ZipFile(pack_path, "w") as archive:
            for entry, content in objects.items():
                digest = hashlib.sha256(content).hexdigest()
                archive.writestr("objects/" + digest, content)
                rows.append({
                    "path": "runs/" + entry.split("/runs/", 1)[1],
                    "original_archive_entry": entry,
                    "sha256": digest,
                    "size_bytes": len(content),
                })
        pack_sha = hashlib.sha256(pack_path.read_bytes()).hexdigest()
        catalog_path = self.root / "evidence" / "manifests" / "catalog.json"
        catalog_path.parent.mkdir(parents=True)
        catalog_path.write_text(json.dumps({
            "pack": "artifacts/published-evidence.zip",
            "pack_sha256": pack_sha,
            "groups": {"M2_final": {"files": rows}},
        }), encoding="utf-8")
        config_path = self.root / "configs" / "systems" / "M2.json"
        config_path.parent.mkdir(parents=True)
        config_path.write_text(json.dumps({"system": "M2", "source_group": "M2_source"}), encoding="utf-8")
        source_map = self.root / "historical" / "SOURCE_MAP.md"
        source_map.parent.mkdir(parents=True)
        source_map.write_text("# source map\n", encoding="utf-8")
        prompt_path = self.root / "prompts" / "published" / "M2_final_plan_prompts.json"
        prompt_path.parent.mkdir(parents=True)
        prompt_path.write_text(json.dumps([{
            "run_id": self.run_id,
            "prompt": "Use the recorded MH1 standard request.",
        }]), encoding="utf-8")
        self.row = {
            "scientific_system": "M2",
            "reporting_view": "final",
            "case_id": self.case_id,
            "run_id": self.run_id,
            "recorded_execution_release": "5.42.85",
            "recorded_result_entry": self.result_entry,
            "recorded_result_sha256": hashlib.sha256(self.result_bytes).hexdigest(),
            "validated_feasible": True,
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_export_and_verify_exact_case_files(self):
        output = self.root / "case-evidence.zip"
        with patch("hlrd_safe.case_export.load_results", return_value=[self.row]):
            result = export_case(self.root, "M2", self.case_id, output)
        self.assertEqual(result["status"], "PASS")
        self.assertTrue(result["prompt_included"])
        verified = verify_case_export(output)
        self.assertEqual(verified["status"], "PASS")
        self.assertEqual(verified["case_id"], self.case_id)
        with zipfile.ZipFile(output) as archive:
            names = set(archive.namelist())
            self.assertIn("prompt.json", names)
            self.assertIn("historical_run/" + self.result_entry, names)
            self.assertIn("historical_run/" + self.artifact_entry, names)
            self.assertNotIn("historical_run/" + self.unrelated_entry, names)
            manifest = json.loads(archive.read("case_manifest.json"))
            self.assertIn("M2_final", manifest["source_archive_groups"])
            self.assertEqual(manifest["policy_source_group"], "M2_source")

    def test_prompt_is_not_guessed_from_case_id(self):
        output = self.root / "case-no-prompt.zip"
        prompt_path = self.root / "prompts" / "published" / "M2_final_plan_prompts.json"
        prompt_path.write_text(json.dumps([{"run_id": "another-run", "prompt": "Do not borrow this prompt."}]), encoding="utf-8")
        with patch("hlrd_safe.case_export.load_results", return_value=[self.row]):
            result = export_case(self.root, "M2", self.case_id, output)
        self.assertFalse(result["prompt_included"])
        with zipfile.ZipFile(output) as archive:
            manifest = json.loads(archive.read("case_manifest.json"))
            self.assertEqual(manifest["prompt_resolution"]["status"], "NO_EXACT_RUN_ID_MATCH")
            self.assertNotIn("prompt.json", archive.namelist())
        self.assertEqual(verify_case_export(output)["status"], "PASS")

    def test_export_refuses_overwrite(self):
        output = self.root / "existing.zip"
        output.write_bytes(b"keep")
        with patch("hlrd_safe.case_export.load_results", return_value=[self.row]):
            with self.assertRaisesRegex(ValueError, "DESTINATION_EXISTS"):
                export_case(self.root, "M2", self.case_id, output)
        self.assertEqual(output.read_bytes(), b"keep")

    def test_original_archive_path_traversal_is_blocked(self):
        output = self.root / "unsafe.zip"
        catalog_path = self.root / "evidence" / "manifests" / "catalog.json"
        doc = json.loads(catalog_path.read_text())
        doc["groups"]["M2_final"]["files"][0]["original_archive_entry"] = "../escape.json"
        catalog_path.write_text(json.dumps(doc), encoding="utf-8")
        with patch("hlrd_safe.case_export.load_results", return_value=[self.row]):
            with self.assertRaisesRegex(ValueError, "UNSAFE_MANIFEST_PATH"):
                export_case(self.root, "M2", self.case_id, output)
        self.assertFalse(output.exists())

    def test_corrupted_case_export_is_rejected(self):
        output = self.root / "corrupt.zip"
        output.write_bytes(b"not a zip")
        with self.assertRaisesRegex(ValueError, "CASE_EXPORT_NOT_A_VALID_ZIP"):
            verify_case_export(output)


if __name__ == "__main__":
    unittest.main()
