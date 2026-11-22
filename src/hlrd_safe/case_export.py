"""Deterministic, data-only export of one published run and its archived evidence."""
import hashlib
import json
from pathlib import Path
import zipfile

from .evidence import catalog, safe_relative, verify_evidence
from .registry import load_results


_PROMPT_BUNDLES = {
    "M0": ("prompts/published/M0_campaign_plan_prompts.json",),
    "M1": (
        "prompts/published/M1_original_first_plan_prompts.json",
        "prompts/published/M1_original_continuation_plan_prompts.json",
    ),
    "M2": ("prompts/published/M2_final_plan_prompts.json",),
}

_CASE_README = """# Published case evidence export

This is a self-contained, data-only export of one recorded HLRD-SAFE case.
It contains the normalized reporting record, the exact archived run directory,
the system policy descriptor, source mapping, and the recorded first-request
prompt only when that prompt is bound to the exact run ID.

No generated Python is executed. No provider is called and no optimization is
run. An integrity check establishes the hashes and archive bindings listed in
the export manifest; it does not prove formulation fidelity, mathematical
correctness, or optimality.

For M1, original and reconciled are separate reporting views. A reconciled
case can refer to a corrective run. The exporter never substitutes a prompt
from another run merely because its logical case ID matches.
"""


def _json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def _sha256_bytes(value):
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _prompt_for_run(root, system, run_id):
    matches = []
    for relative in _PROMPT_BUNDLES[system]:
        path = root / safe_relative(relative)
        if not path.is_file():
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, list):
            raise ValueError("PROMPT_BUNDLE_INVALID:" + relative)
        for item in payload:
            if item.get("run_id") == run_id and isinstance(item.get("prompt"), str):
                matches.append((relative, item["prompt"]))
    if not matches:
        return None, {
            "status": "NO_EXACT_RUN_ID_MATCH",
            "source_paths": list(_PROMPT_BUNDLES[system]),
        }
    distinct = {prompt for _, prompt in matches}
    if len(distinct) != 1:
        raise ValueError("AMBIGUOUS_PROMPT_BINDING:" + run_id)
    source_paths = sorted({relative for relative, _ in matches})
    return {
        "run_id": run_id,
        "prompt": matches[0][1],
        "source_paths": source_paths,
        "prompt_type": "recorded_first_user_request",
    }, {
        "status": "MATCHED_EXACT_RUN_ID",
        "source_paths": source_paths,
    }


def export_case(root, system, case_id, output, view=None):
    """Export one exact case; no execution or historical mutation occurs."""
    root = Path(root).resolve()
    if system not in ("M0", "M1", "M2"):
        raise ValueError("UNKNOWN_SYSTEM")
    if system != "M1" and view is not None:
        raise ValueError("VIEW_APPLIES_ONLY_TO_M1")
    selected_view = view or ("reconciled" if system == "M1" else "original")

    rows = load_results(system, view)
    matches = [row for row in rows if row.get("case_id") == case_id]
    if len(matches) != 1:
        raise ValueError("CASE_NOT_FOUND_OR_NOT_UNIQUE:" + str(case_id))
    row = matches[0]
    run_id = row.get("run_id")
    result_entry = row.get("recorded_result_entry")
    result_sha = row.get("recorded_result_sha256")
    if not isinstance(run_id, str) or not run_id or not isinstance(result_entry, str):
        raise ValueError("CASE_RESULT_BINDING_INCOMPLETE")
    safe_relative(result_entry)
    if "/runs/" + run_id + "/" not in result_entry:
        raise ValueError("RUN_ID_PATH_MISMATCH")

    verification = verify_evidence(root)
    document = catalog(root)
    by_original = {}
    groups_for_entry = {}
    for group_name, group in document["groups"].items():
        for item in group.get("files", []):
            original_entry = item.get("original_archive_entry")
            if not original_entry:
                continue
            safe_relative(original_entry)
            previous = by_original.get(original_entry)
            if previous and previous.get("sha256") != item.get("sha256"):
                raise ValueError("AMBIGUOUS_ARCHIVE_ENTRY:" + original_entry)
            by_original[original_entry] = item
            groups_for_entry.setdefault(original_entry, set()).add(group_name)

    result_ref = by_original.get(result_entry)
    if not result_ref or result_ref.get("sha256") != result_sha:
        raise ValueError("RESULT_ARCHIVE_BINDING_MISMATCH")
    run_prefix = result_entry.rsplit("/", 1)[0] + "/"
    run_entries = sorted(entry for entry in by_original if entry.startswith(run_prefix))
    if result_entry not in run_entries or not run_entries:
        raise ValueError("RUN_EVIDENCE_NOT_FOUND")

    policy_path = root / safe_relative("configs/systems/" + system + ".json")
    source_map_path = root / safe_relative("historical/SOURCE_MAP.md")
    if not policy_path.is_file() or not source_map_path.is_file():
        raise ValueError("CASE_SOURCE_METADATA_MISSING")
    policy_bytes = policy_path.read_bytes()
    policy = json.loads(policy_bytes.decode("utf-8"))
    if policy.get("system") != system:
        raise ValueError("SYSTEM_POLICY_IDENTITY_MISMATCH")

    prompt, prompt_resolution = _prompt_for_run(root, system, run_id)
    source_archive_groups = sorted({
        group for entry in run_entries for group in groups_for_entry.get(entry, set())
    })
    files = {
        "README.md": _CASE_README.encode("utf-8"),
        "case_manifest.json": _json_bytes({
            "schema_version": 1,
            "export_type": "published_case_evidence",
            "system": system,
            "view": selected_view,
            "case_id": case_id,
            "run_id": run_id,
            "reporting_view": row.get("reporting_view"),
            "recorded_execution_release": row.get("recorded_execution_release"),
            "recorded_result_entry": result_entry,
            "recorded_result_sha256": result_sha,
            "source_evidence_pack_sha256": document["pack_sha256"],
            "policy_source_group": policy.get("source_group"),
            "source_archive_groups": source_archive_groups,
            "prompt_resolution": prompt_resolution,
            "historical_run_file_count": len(run_entries),
            "scope": "archived case evidence; no execution, formulation proof, or optimality proof",
        }),
        "result_record.json": _json_bytes(row),
        "system_policy.json": policy_bytes,
        "source/SOURCE_MAP.md": source_map_path.read_bytes(),
    }
    if prompt is not None:
        files["prompt.json"] = _json_bytes(prompt)

    pack_path = root / safe_relative(document["pack"])
    with zipfile.ZipFile(pack_path, "r") as source_pack:
        for entry in run_entries:
            item = by_original[entry]
            object_name = "objects/" + item["sha256"]
            raw = source_pack.read(object_name)
            if len(raw) != item["size_bytes"] or _sha256_bytes(raw) != item["sha256"]:
                raise ValueError("OBJECT_HASH_MISMATCH:" + entry)
            archive_path = "historical_run/" + entry
            safe_relative(archive_path)
            if archive_path in files:
                raise ValueError("DUPLICATE_EXPORT_PATH:" + archive_path)
            files[archive_path] = raw

    file_rows = [
        {"path": name, "size_bytes": len(content), "sha256": _sha256_bytes(content)}
        for name, content in sorted(files.items())
    ]
    export_manifest = {
        "schema_version": 1,
        "export_type": "published_case_evidence",
        "system": system,
        "view": selected_view,
        "case_id": case_id,
        "run_id": run_id,
        "source_evidence_pack_sha256": document["pack_sha256"],
        "source_reporting_rows": len(rows),
        "source_archive_groups": source_archive_groups,
        "prompt_resolution": prompt_resolution,
        "files": file_rows,
        "verification_scope": "SHA-256 and size verification of exported bytes; no execution or mathematical adjudication",
        "source_evidence_verification": verification,
    }

    target = Path(output).expanduser().absolute()
    if target.is_symlink():
        raise ValueError("SYMLINK_OUTPUT_PATH")
    target = target.parent.resolve() / target.name
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise ValueError("DESTINATION_EXISTS: choose a new file path")
    try:
        with target.open("xb") as stream:
            with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
                for name, content in sorted(files.items()):
                    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.external_attr = 0o100644 << 16
                    archive.writestr(info, content, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
                info = zipfile.ZipInfo("export_manifest.json", date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, _json_bytes(export_manifest), compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    except Exception:
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass
        raise

    return {
        "status": "PASS",
        "export_type": "published_case_evidence",
        "system": system,
        "view": selected_view,
        "case_id": case_id,
        "run_id": run_id,
        "output": str(target.resolve()),
        "archive_sha256": _sha256_file(target),
        "files": len(files),
        "historical_run_files": len(run_entries),
        "prompt_included": prompt is not None,
        "prompt_resolution": prompt_resolution["status"],
        "provider_calls": 0,
        "solver_runs": 0,
    }


def verify_case_export(archive_path):
    """Verify a case export's exact file inventory, sizes and SHA-256 values."""
    path = Path(archive_path).expanduser()
    if path.is_symlink():
        raise ValueError("SYMLINK_EXPORT_ARCHIVE")
    if not path.is_file():
        raise ValueError("CASE_EXPORT_NOT_FOUND")
    try:
        with zipfile.ZipFile(path, "r") as archive:
            names = archive.namelist()
            if len(names) != len(set(names)):
                raise ValueError("DUPLICATE_EXPORT_ENTRIES")
            if archive.testzip() is not None:
                raise ValueError("CASE_EXPORT_CRC_FAILURE")
            if "export_manifest.json" not in names:
                raise ValueError("CASE_EXPORT_MANIFEST_MISSING")
            manifest = json.loads(archive.read("export_manifest.json").decode("utf-8"))
            if manifest.get("schema_version") != 1 or manifest.get("export_type") != "published_case_evidence":
                raise ValueError("CASE_EXPORT_SCHEMA_UNSUPPORTED")
            file_rows = manifest.get("files")
            if not isinstance(file_rows, list):
                raise ValueError("CASE_EXPORT_FILE_LIST_INVALID")
            expected = set()
            for item in file_rows:
                name = item.get("path")
                safe_relative(name)
                if name in expected or name == "export_manifest.json":
                    raise ValueError("DUPLICATE_EXPORT_PATH")
                expected.add(name)
                raw = archive.read(name)
                if len(raw) != item.get("size_bytes") or _sha256_bytes(raw) != item.get("sha256"):
                    raise ValueError("CASE_EXPORT_FILE_HASH_MISMATCH:" + name)
            if set(names) != expected | {"export_manifest.json"}:
                raise ValueError("CASE_EXPORT_INVENTORY_MISMATCH")
    except zipfile.BadZipFile as exc:
        raise ValueError("CASE_EXPORT_NOT_A_VALID_ZIP") from exc
    except KeyError as exc:
        raise ValueError("CASE_EXPORT_FILE_MISSING") from exc
    return {
        "status": "PASS",
        "system": manifest["system"],
        "view": manifest["view"],
        "case_id": manifest["case_id"],
        "run_id": manifest["run_id"],
        "files_verified": len(file_rows),
        "archive_sha256": _sha256_file(path),
        "scope": manifest["verification_scope"],
    }
