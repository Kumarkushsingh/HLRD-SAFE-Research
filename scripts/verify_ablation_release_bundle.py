"""Verify and safely unpack the published paired-ablation source bundle.

This checks the release sidecar, pinned outer bundle digest, all four embedded
source-archive identities and ZIP CRCs. It writes only the two archives needed
by the full data-only source audit to a caller-selected temporary directory.
No archived code is extracted or executed.
"""
import argparse
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

PINNED_BUNDLE_SHA256 = "6b54b38038d3b3e1e25dec5fd7562a712a95f02dbbf8afc7f23343d3273433a9"
REQUIRED_ARCHIVES = (
    "HLRD-SAFE-paired-ablation.zip",
    "HLRD_54295_ablation_source.zip",
    "HLRD_paired_ablation_design.zip",
    "HLRD-SAFE-paired-ablation-source-guard-fix.zip",
)


def sha256_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def verify_release_bundle(bundle, sidecar, repository, output_dir,
                          expected_bundle_sha256=PINNED_BUNDLE_SHA256):
    bundle = Path(bundle).resolve(strict=True)
    sidecar = Path(sidecar).resolve(strict=True)
    root = Path(repository).resolve(strict=True)
    output = Path(output_dir).resolve()
    report_path = root / "evidence/ablation_recovery/report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))

    sidecar_text = sidecar.read_text(encoding="ascii").strip()
    digests = re.findall(r"(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])", sidecar_text)
    if len(digests) != 1 or digests[0] != expected_bundle_sha256:
        raise ValueError("RELEASE_SIDECAR_DIGEST_MISMATCH")
    if sha256_bytes(bundle.read_bytes()) != expected_bundle_sha256:
        raise ValueError("RELEASE_BUNDLE_SHA256_MISMATCH")

    expected = {row["filename"]: row for row in report["archives"]}
    if any(name not in expected for name in REQUIRED_ARCHIVES):
        raise ValueError("RECOVERY_REPORT_ARCHIVE_MISSING")

    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ValueError("OUTPUT_DIRECTORY_NOT_EMPTY")

    extracted = {}
    with zipfile.ZipFile(bundle) as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            raise ValueError("OUTER_BUNDLE_CRC_FAILURE:" + bad_member)

        for filename in REQUIRED_ARCHIVES:
            matches = [info for info in archive.infolist()
                       if not info.is_dir() and Path(info.filename).name == filename]
            if len(matches) != 1:
                raise ValueError("BUNDLE_MEMBER_MISSING_OR_DUPLICATE:" + filename)
            info = matches[0]
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("BUNDLE_MEMBER_SYMLINK:" + filename)
            raw = archive.read(info)
            row = expected[filename]
            if len(raw) != row["size_bytes"]:
                raise ValueError("SOURCE_ARCHIVE_SIZE_MISMATCH:" + filename)
            if sha256_bytes(raw) != row["sha256"]:
                raise ValueError("SOURCE_ARCHIVE_SHA256_MISMATCH:" + filename)
            with zipfile.ZipFile(io.BytesIO(raw)) as nested:
                bad_nested = nested.testzip()
                if bad_nested is not None:
                    raise ValueError("SOURCE_ARCHIVE_CRC_FAILURE:" + filename + ":" + bad_nested)
                count = sum(1 for item in nested.infolist() if not item.is_dir())
                if count != row["file_count"]:
                    raise ValueError("SOURCE_ARCHIVE_ENTRY_COUNT_MISMATCH:" + filename)
            destination = output / filename
            destination.write_bytes(raw)
            extracted[filename] = {
                "path": str(destination),
                "size_bytes": len(raw),
                "sha256": row["sha256"],
                "file_entries": row["file_count"],
                "crc_status": "PASS",
            }

    return {
        "status": "PASS",
        "bundle_sha256": expected_bundle_sha256,
        "sidecar": "PASS",
        "outer_zip_crc": "PASS",
        "source_archives": extracted,
        "code_executed": False,
        "archives_extracted_as_files_only": True,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True)
    parser.add_argument("--sidecar", required=True)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args(argv)
    result = verify_release_bundle(
        args.bundle, args.sidecar, args.repository, args.output_dir
    )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
