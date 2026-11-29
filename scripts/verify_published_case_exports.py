"""End-to-end check against the pinned GitHub prerelease evidence asset."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile


CASE_ID = "rep1_m1_0034_mh12_standard_rep01"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repository", required=True)
    args = parser.parse_args()
    root = Path(args.repository).resolve()

    asset_meta = json.loads((root / "artifacts/asset.json").read_text(encoding="utf-8"))
    asset = root / "artifacts" / asset_meta["file"]
    if not asset.is_file():
        raise SystemExit("published evidence asset is missing")
    actual_hash = sha256(asset)
    if actual_hash != asset_meta["sha256"] or asset.stat().st_size != asset_meta["size_bytes"]:
        raise SystemExit("published evidence asset checksum or size mismatch")

    summaries = {}
    with tempfile.TemporaryDirectory(prefix="hlrd-safe-case-export-") as temp:
        for view in ("original", "reconciled"):
            inspected = subprocess.run(
                [
                    "hlrd-safe", "show-results", "--system", "M1", "--view", view,
                    "--case-id", CASE_ID,
                ],
                check=True, capture_output=True, text=True,
            )
            inspection = json.loads(inspected.stdout)
            if inspection["cases"] != 1 or inspection["records"][0]["case_id"] != CASE_ID:
                raise SystemExit("CLI case inspection did not return the selected case: " + view)

            output = Path(temp) / ("m1-" + view + ".zip")
            exported = subprocess.run(
                [
                    "hlrd-safe", "export-case", "--system", "M1", "--view", view,
                    "--case-id", CASE_ID, "--output", str(output), "--repository", str(root),
                ],
                check=True, capture_output=True, text=True,
            )
            result = json.loads(exported.stdout)
            verified_run = subprocess.run(
                ["hlrd-safe", "verify-case-export", "--archive", str(output)],
                check=True, capture_output=True, text=True,
            )
            verified = json.loads(verified_run.stdout)
            if result["status"] != "PASS" or verified["status"] != "PASS":
                raise SystemExit("case export verification did not pass: " + view)

            with zipfile.ZipFile(output, "r") as archive:
                names = set(archive.namelist())
                case_manifest = json.loads(archive.read("case_manifest.json"))
                result_record = json.loads(archive.read("result_record.json"))
                expected_result = "historical_run/" + result_record["recorded_result_entry"]
                if expected_result not in names:
                    raise SystemExit("exact historical result missing from case export: " + view)
                run_prefix = "historical_run/" + result_record["recorded_result_entry"].rsplit("/", 1)[0] + "/"
                if not any(name.startswith(run_prefix) for name in names):
                    raise SystemExit("historical run evidence missing: " + view)
                has_prompt = "prompt.json" in names
                if view == "original" and not has_prompt:
                    raise SystemExit("original M1 run's exact recorded prompt was not exported")
                if view == "reconciled" and has_prompt:
                    raise SystemExit("corrective M1 run incorrectly borrowed an original prompt")
                if case_manifest["case_id"] != CASE_ID or case_manifest["view"] != view:
                    raise SystemExit("case/view identity mismatch: " + view)
                expected_group = "M1_original_continuation" if view == "original" else "M1_S4_corrective"
                if expected_group not in case_manifest["source_archive_groups"]:
                    raise SystemExit("exact archived evidence group missing: " + view)
                summaries[view] = {
                    "run_id": result_record["run_id"],
                    "recorded_result_sha256": result_record["recorded_result_sha256"],
                    "prompt_included": has_prompt,
                    "historical_run_files": case_manifest["historical_run_file_count"],
                    "export_sha256": verified["archive_sha256"],
                    "files_verified": verified["files_verified"],
                }

    if summaries["original"]["run_id"] == summaries["reconciled"]["run_id"]:
        raise SystemExit("M1 original and reconciled views resolved to the same run ID")
    if summaries["original"]["recorded_result_sha256"] == summaries["reconciled"]["recorded_result_sha256"]:
        raise SystemExit("M1 original and reconciled views resolved to the same result bytes")

    print(json.dumps({
        "status": "PASS",
        "release_asset": asset_meta["file"],
        "release_asset_sha256": actual_hash,
        "case_id": CASE_ID,
        "views": summaries,
        "provider_calls": 0,
        "solver_runs": 0,
    }, indent=2))


if __name__ == "__main__":
    main()
