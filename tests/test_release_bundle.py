import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.verify_ablation_release_bundle import verify_release_bundle


ARCHIVES = (
    "HLRD-SAFE-paired-ablation.zip",
    "HLRD_54295_ablation_source.zip",
    "HLRD_paired_ablation_design.zip",
    "HLRD-SAFE-paired-ablation-source-guard-fix.zip",
)


class ReleaseBundleTests(unittest.TestCase):
    def make_fixture(self, root):
        archive_rows = []
        nested = {}
        for name in ARCHIVES:
            import io
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("fixture.txt", name + "\n")
            raw = stream.getvalue()
            nested[name] = raw
            archive_rows.append({
                "filename": name,
                "size_bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "file_count": 1,
                "crc_status": "PASS",
            })
        report_dir = root / "evidence/ablation_recovery"
        report_dir.mkdir(parents=True)
        (report_dir / "report.json").write_text(
            json.dumps({"archives": archive_rows}), encoding="utf-8"
        )
        bundle = root / "bundle.zip"
        with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as z:
            for name, raw in nested.items():
                z.writestr("archives/" + name, raw)
        digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
        sidecar = root / "bundle.zip.sha256"
        sidecar.write_text(digest + "  bundle.zip\n", encoding="ascii")
        return bundle, sidecar, digest

    def test_verifies_sidecar_and_all_four_nested_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bundle, sidecar, digest = self.make_fixture(root)
            output = root / "extracted"
            result = verify_release_bundle(bundle, sidecar, root, output, digest)
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(set(result["source_archives"]), set(ARCHIVES))
            self.assertEqual(result["sidecar"], "PASS")
            self.assertEqual(result["outer_zip_crc"], "PASS")
            self.assertTrue((output / ARCHIVES[0]).is_file())

    def test_rejects_sidecar_checksum_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bundle, sidecar, digest = self.make_fixture(root)
            sidecar.write_text("0" * 64 + "  bundle.zip\n", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "RELEASE_SIDECAR_DIGEST_MISMATCH"):
                verify_release_bundle(bundle, sidecar, root, root / "out", digest)

    def test_rejects_bundle_checksum_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bundle, sidecar, digest = self.make_fixture(root)
            bundle.write_bytes(bundle.read_bytes() + b"tampered")
            with self.assertRaisesRegex(ValueError, "RELEASE_BUNDLE_SHA256_MISMATCH"):
                verify_release_bundle(bundle, sidecar, root, root / "out", digest)

    def test_rejects_nonempty_output_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bundle, sidecar, digest = self.make_fixture(root)
            output = root / "out"
            output.mkdir()
            (output / "unexpected").write_text("do not overwrite")
            with self.assertRaisesRegex(ValueError, "OUTPUT_DIRECTORY_NOT_EMPTY"):
                verify_release_bundle(bundle, sidecar, root, output, digest)
