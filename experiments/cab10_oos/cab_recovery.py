#!/usr/bin/env python3
"""CAB-only incident classification and bounded infrastructure restarts.

No scientific candidate, verifier, result, or native engine is edited.
"""
from __future__ import annotations
import argparse
import copy
import datetime as dt
import fcntl
import json
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

from prepare import read, sha, dump, require

MAX_FRESH_RESTARTS = 2
TRANSPORT_TERMINAL = {"case_executor_exception", "provider_transport_retry_required",
                      "provider_transport_error", "provider_response_invalid"}
SCIENTIFIC_FIELDS = ("initial_semantic_status", "initial_structural_status",
                     "final_semantic_status", "final_structural_status",
                     "code_validation_status", "solver_status", "solution_validation_status",
                     "hitl_decision", "initial_atomic_cvr_percent")


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def classify(run):
    """Only zero-candidate transport failures or pre-invocation stops permit fresh restart."""
    result_path = run / "run_result.json"
    usage_path = run / "artifacts/llm_usage.json"
    result = read(result_path) if result_path.exists() else None
    if result is None:
        if not (list(run.glob("invocation_*.log")) or (run / "artifacts").exists()
                or (run / "state").exists()):
            return "pre_invocation_stop"
        return "inspect_native_checkpoint_or_incident"
    if result.get("status") == "PASS" or result.get("validated_feasible") is True:
        return "retain_scientific_outcome"
    if result.get("status") != "FAIL" or result.get("failure_classification") not in TRANSPORT_TERMINAL:
        return "retain_or_inspect_native_outcome"
    if any(result.get(key) not in (None, "NOT_RUN") for key in SCIENTIFIC_FIELDS):
        return "retain_or_inspect_native_outcome"
    # Native baseline exception fallback assigns a conservative 100% CVR
    # when no verification evidence exists. Distinguish that exact penalty
    # from an actual measured CVR, then verify no downstream artifacts exist.
    if result.get("final_atomic_cvr_percent") is not None and not (
        result["final_atomic_cvr_percent"] == 100.0 and
        (result.get("details") or {}).get("cvr_basis") == "non_evaluable_formulation_penalty"
        and result.get("atomic_cvr_coverage_complete") is False):
        return "retain_or_inspect_native_outcome"
    if any(result.get(key) not in (None, 0, []) for key in
           ("formulation_repairs", "code_repairs", "hitl_rejections", "final_failed_check_ids",
            "codegen_attempt_count", "repair_attempt_evidence", "codegen_attempt_evidence")):
        return "retain_or_inspect_native_outcome"
    if not usage_path.is_file():
        return "inspect_native_checkpoint_or_incident"
    calls = read(usage_path).get("calls")
    if not isinstance(calls, list) or len(calls) != 1 or calls[0].get("outcome") != "ERROR":
        return "inspect_native_checkpoint_or_incident"
    call = calls[0]
    attempts = call.get("transport_attempts")
    if (not isinstance(attempts, list) or not attempts or
        any(a.get("outcome") != "ERROR" or a.get("retryable") is not True
            or a.get("error_type") in ("LLMJSONDecodeError", "JSONDecodeError")
            for a in attempts) or
        attempts[-1].get("retry_disposition") != "retry_exhausted"):
        return "inspect_native_checkpoint_or_incident"
    if call.get("error_type") in ("LLMJSONDecodeError", "JSONDecodeError"):
        return "retain_or_inspect_native_outcome"
    # Only the baseline's known pre-request files and diagnostic ledger are
    # permitted. Unknown artifacts may contain scientific evidence.
    allowed = {"00_formulation_information_regime.json", "01_evaluation_pir.json",
               "02_strict_context.json", "02b_recovery_context.json",
               "03_formulation_prompt.json", "llm_usage.json", "event_log.jsonl"}
    if any(p.is_file() and p.relative_to(run / "artifacts").as_posix() not in allowed
           for p in (run / "artifacts").rglob("*")):
        return "inspect_native_checkpoint_or_incident"
    # A saved proposal or checkpoint might represent scientific work; do not regenerate it.
    if (run / "state").exists():
        return "inspect_native_checkpoint_or_incident"
    return "typed_first_request_transport_exhausted"


def inventory(run):
    files = {}
    for p in sorted(run.rglob("*")):
        require(not p.is_symlink(), "Linked evidence refused")
        if p.is_file():
            files[p.relative_to(run).as_posix()] = sha(p)
    return files


def native():
    import cab_reviewer as c
    c.l.call = c.run_bound_call
    return c


def checked(c, path):
    run, ident = c.l.checked_run(path)
    binding = read(run / "cab_binding.json")
    require(ident.get("cab_binding_sha256") == sha(run / "cab_binding.json"), "Binding changed")
    spec = read(run / "run_spec.json")
    require(spec["run_id"] == run.name and spec["instance"]["instance_id"] == binding["profile"]
            and spec["scenario"] == binding["scenario"], "Cell identity differs")
    pf = c.check_stage(Path(binding["stage"]), ident["system"])
    require(binding["preflight_sha256"] == sha(Path(binding["stage"]) / "native_preflight.json")
            and binding["engine_identity_sha256"] == pf["engine_identity_sha256"][ident["system"]],
            "Preflight or engine differs")
    return run, ident, binding, spec


def cell_prefix(ident, binding):
    return f"cab10_{ident['system'].lower()}_{binding['profile'].lower()}_{binding['scenario']}_"


def chain(c, run, ident, binding):
    paths = list((c.l.WORK / "runs").glob(cell_prefix(ident, binding) + "*"))
    require(run in paths, "Unknown original attempt")
    parent = {}
    for p in paths:
        receipt = p / "cab_restart_receipt.json"
        if receipt.exists():
            r = read(receipt)
            prev = run.parent / r["previous_run_id"]
            require(prev in paths and prev != p and r["new_run_id"] == p.name,
                    "Invalid retry lineage")
            require(inventory(prev) == r["previous_files"], "Prior evidence changed")
            parent[p] = prev
    roots = set(paths) - set(parent)
    leaves = set(paths) - set(parent.values())
    require(len(roots) == len(leaves) == 1 and len(parent) == len(paths) - 1,
            "Ambiguous attempt lineage")
    require(run in leaves, "Only the latest attempt may be restarted")
    visited = set()
    p = run
    while p in parent:
        require(p not in visited, "Circular lineage")
        visited.add(p)
        p = parent[p]
    require(p in roots and len(visited) == len(paths) - 1, "Disconnected lineage")
    return len(parent)


def open_incidents(c, ident, binding):
    return sorted((c.l.WORK / "incidents").glob(cell_prefix(ident, binding) + "*.json"))


def restart(c, args):
    require(args.live and args.confirm_stopped, "Explicit --live and --confirm-stopped required")
    require(args.reason.strip(), "Document the technical error")
    run, ident, binding, spec = checked(c, args.run_dir)
    lock_dir = c.l.WORK / "recovery_locks"
    lock_dir.mkdir(parents=True, exist_ok=True)
    with (lock_dir / (cell_prefix(ident, binding) + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        n = chain(c, run, ident, binding)
        classification = classify(run)
        require(classification in ("pre_invocation_stop", "typed_first_request_transport_exhausted"),
                "Fresh restart refused: " + classification + ". Use native recover for supported M2 checkpoint or record an incident.")
        require(n < MAX_FRESH_RESTARTS, "Fresh infrastructure restart limit reached; investigate")
        require(not open_incidents(c, ident, binding),
                "Open incident: resolve scientific/implementation issue under a separate protocol")
        before = inventory(run)
        q = Path(ident["qualification"])
        if args.use_current_qualification:
            q = Path(read(c.l.WORK / ("settings_" + ident["system"] + ".json"))["qualification"])
        else:
            require(sha(q) == ident["qualification_sha256"], "Original qualification changed")
        c.l.qualification_env(ident["system"], q)
        rid = cell_prefix(ident, binding) + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid.uuid4().hex[:8]
        candidate = copy.deepcopy(spec)
        candidate.update(run_id=rid, experiment_id=rid)
        candidate["metadata"]["candidate_id"] = "candidate_" + rid
        next_ident = copy.deepcopy(ident)
        next_ident.update(run_id=rid, qualification=str(q), qualification_sha256=sha(q))
        # Stage atomically; never remove or overwrite the previous attempt.
        with tempfile.TemporaryDirectory(prefix="cab_restart_", dir=c.l.WORK) as tmp:
            p = Path(tmp) / rid
            p.mkdir()
            shutil.copyfile(run / "source_spec_template.json", p / "source_spec_template.json")
            shutil.copyfile(run / "cab_binding.json", p / "cab_binding.json")
            if (run / ".private").exists():
                shutil.copytree(run / ".private", p / ".private")
            dump(p / "run_spec.json", candidate)
            next_ident["spec_sha256"] = sha(p / "run_spec.json")
            dump(p / "reviewer96_run.json", next_ident)
            dump(p / "cab_restart_receipt.json", {
                "schema": "cab_infrastructure_restart_v1", "previous_run_id": run.name,
                "new_run_id": rid, "classification": classification,
                "operator_reason": args.reason, "created_utc": now(),
                "restart_number": n + 1, "previous_files": before,
                "previous_qualification_sha256": ident["qualification_sha256"],
                "new_qualification_sha256": next_ident["qualification_sha256"],
                "scientific_budget_changed": False, "policy_sha256": sha(Path(__file__)),
            })
            require(inventory(run) == before, "Previous attempt changed during restart")
            target = run.parent / rid
            require(not target.exists(), "New attempt already exists")
            p.rename(target)
        print(json.dumps({"restart_run_dir": str(target), "previous_run_dir": str(run),
                          "classification": classification}, indent=2), flush=True)
        return c.l.execute(target, next_ident)


def incident(c, args):
    run, ident, binding, _ = checked(c, args.run_dir)
    require(args.note.strip(), "Describe defect or ambiguous error")
    paths = {}
    for raw in args.evidence:
        p = (run / raw).resolve()
        require(run in p.parents and p.is_file(), "Evidence must be inside original run")
        paths[p.relative_to(run).as_posix()] = sha(p)
    target = c.l.WORK / "incidents" / (run.name + "_" + uuid.uuid4().hex + ".json")
    target.parent.mkdir(parents=True, exist_ok=True)
    dump(target, {"schema": "cab_incident_v1", "run_id": run.name,
                  "system": ident["system"], "profile": binding["profile"],
                  "scenario": binding["scenario"], "kind": args.kind,
                  "note": args.note, "evidence": paths, "created_utc": now(),
                  "status": "OPEN_NOT_EXCLUDED", "outcome_changed": False,
                  "required_action": "Independent diagnosis; if confirmed, freeze revised protocol and rerun all affected cells before inference"})
    return {"incident": str(target), "status": "OPEN_NOT_EXCLUDED"}


def inspect(c, args):
    run, ident, binding, _ = checked(c, args.run_dir)
    v = classify(run)
    out = {"run": str(run), "classification": v,
           "fresh_restart_eligible": v in ("pre_invocation_stop", "typed_first_request_transport_exhausted"),
           "native_m2_recovery": "not applicable"}
    out["open_incidents"] = [str(p) for p in open_incidents(c, ident, binding)]
    try:
        n = chain(c, run, ident, binding)
        out["fresh_restarts_used"] = n
        out["fresh_restarts_remaining"] = max(0, MAX_FRESH_RESTARTS - n)
        out["fresh_restart_eligible"] = (out["fresh_restart_eligible"] and
                                         n < MAX_FRESH_RESTARTS and not out["open_incidents"])
    except (ValueError, OSError, KeyError) as exc:
        out["fresh_restart_eligible"] = False
        out["lineage_blocker"] = str(exc)
    if ident["system"] == "M2":
        from reviewer96.continuation import recovery_classification
        try:
            state = c.l.current_state(run)
            result = read(run / "run_result.json") if (run / "run_result.json").exists() else None
            out["native_m2_recovery"] = recovery_classification(run, ident, state, result)
        except (ValueError, OSError, KeyError) as exc:
            out["native_m2_recovery"] = str(exc)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    for name in ("inspect", "restart", "incident"):
        s = sub.add_parser(name)
        s.add_argument("--run-dir", type=Path, required=True)
        if name == "restart":
            s.add_argument("--reason", required=True)
            s.add_argument("--live", action="store_true")
            s.add_argument("--confirm-stopped", action="store_true")
            s.add_argument("--use-current-qualification", action="store_true")
        elif name == "incident":
            s.add_argument("--kind", choices=("suspected_verifier_defect", "technical_ambiguous", "other_implementation_defect"), required=True)
            s.add_argument("--note", required=True)
            s.add_argument("--evidence", action="append", default=[], help="File path relative to run; repeat as necessary")
    a = p.parse_args()
    c = native()
    f = {"inspect": inspect, "restart": restart, "incident": incident}[a.action]
    print(json.dumps(f(c, a), indent=2, default=str))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc)}), file=sys.stderr)
        raise SystemExit(2)
