#!/usr/bin/env python3
"""One CAB arm at a time; the archived single-case execution path is unchanged."""
from __future__ import annotations
import argparse
import csv
import fcntl
import getpass
import json
import math
import os
import sys
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace

from prepare import SYSTEMS, PROFILES, SCENARIOS, read, sha, dump, require, digest
import cab_recovery as recovery

ORDER = tuple(SYSTEMS)
FINAL_OUTCOMES = {"accepted_solution", "invalid_formulation", "invalid_code",
                  "expected_strict_infeasible", "solver_or_solution_failure"}
# The native generic outcome can also encompass implementation problems.
# Require an unambiguous solver/solution result before counting the last category.
NUMERICAL_FAILURES = {"unexplained_model_infeasibility", "solution_validation_failure",
                      "generated_solution_output_validation_error", "invalid_solution",
                      "time_limit_no_incumbent", "no_feasible_solution", "solver_or_solution_failure"}
NUMERICAL_STATUSES = {"INFEASIBLE", "TIME_LIMIT", "TIME_LIMIT_NO_INCUMBENT",
                      "UNBOUNDED", "INF_OR_UNBD"}


def cells(system):
    return [(system, profile, scenario) for scenario in SCENARIOS for profile in PROFILES]


def result_state(result):
    if result is None:
        return "PAUSED_NO_RESULT"
    if result.get("status") == "AWAITING_HITL" or result.get("next_action") in (
            "await_hitl_review", "await_human_repair_feedback", "await_human_clarification"):
        return "PAUSED_HUMAN_REVIEW"
    if result.get("status") == "AWAITING_RETRY" or result.get("execution_status") == "AWAITING_RETRY":
        return "PAUSED_RECOVERY"
    if (result.get("execution_status") != "COMPLETED" or
            result.get("status") not in ("PASS", "FAIL") or
            result.get("next_action") != "complete" or
            result.get("experimental_outcome") not in FINAL_OUTCOMES):
        return "PAUSED_UNRESOLVED"
    outcome = result["experimental_outcome"]
    feasible = result.get("validated_feasible")
    if outcome == "accepted_solution":
        if (result["status"] != "PASS" or feasible is not True or
            result.get("solution_validation_status") != "PASS" or
            not isinstance(result.get("objective_value"), (int, float)) or
            not math.isfinite(result["objective_value"])):
            return "PAUSED_UNRESOLVED"
    elif feasible is not False:
        return "PAUSED_UNRESOLVED"
    elif outcome == "solver_or_solution_failure":
        if (result.get("failure_classification") not in NUMERICAL_FAILURES or
                result.get("solver_status") not in NUMERICAL_STATUSES and
                result.get("solution_validation_status") != "FAIL"):
            return "PAUSED_UNRESOLVED"
    elif outcome == "invalid_formulation":
        if result["status"] != "FAIL" or result.get("failure_classification") not in (
                "invalid_formulation", "invalid_pir"):
            return "PAUSED_UNRESOLVED"
    elif outcome == "invalid_code":
        if result["status"] != "FAIL" or result.get("failure_classification") != "invalid_code":
            return "PAUSED_UNRESOLVED"
    return "FINALIZED"


def stage_info(c, stage):
    pf = read(stage / "native_preflight.json")
    require(pf["status"] == "PASS_NATIVE_OFFLINE" and pf["planned_cells"] == 162 and
            pf["source_policy"] == "exact_archived_engine_bytes" and
            pf["integration_hashes"] == c.integration_hashes() and
            pf["stage_hashes"] == c.stage_hashes(stage), "Preflight or staged files changed")
    schedule = read(stage / "schedule.json")
    require(len(schedule) == 162 and { (x["system"], x["profile"], x["scenario"]) for x in schedule }
            == set(sum((cells(s) for s in ORDER), [])), "Campaign schedule differs")
    drafts = read(stage / "draft_specs.json")
    require(len(drafts) == 162, "Missing frozen drafts")
    model_endpoint = {(x["draft"]["model_name"], x["draft"]["provider_base_url"]) for x in drafts}
    require(len(model_endpoint) == 1, "Frozen model/provider differs across cells")
    return pf, tuple(next(iter(model_endpoint)))


def inspect_cell(c, stage, pf, system, profile, scenario):
    i = {"system": system}
    b = {"profile": profile, "scenario": scenario}
    prefix = recovery.cell_prefix(i, b)
    paths = sorted((c.l.WORK / "runs").glob(prefix + "*"))
    incidents = recovery.open_incidents(c, i, b)
    row = dict(system=system, profile=profile, scenario=scenario,
               attempts=len(paths), run_id=None, state="PENDING", incidents=len(incidents))
    if not paths:
        return row
    try:
        parents = {read(p / "cab_restart_receipt.json")["previous_run_id"] for p in paths
                   if (p / "cab_restart_receipt.json").is_file()}
        leaves = [p for p in paths if p.name not in parents]
        require(len(leaves) == 1, "Ambiguous replacement lineage")
        run, ident = c.l.checked_run(leaves[0])
        binding = read(run / "cab_binding.json")
        spec = read(run / "run_spec.json")
        require(ident["system"] == system and binding["profile"] == profile and
                binding["scenario"] == scenario and Path(binding["stage"]).resolve() == stage and
                ident["cab_binding_sha256"] == sha(run / "cab_binding.json") and
                binding["preflight_sha256"] == sha(stage / "native_preflight.json") and
                binding["worker_sha256"] == c.sha(c.WORKER) and
                binding["engine_identity_sha256"] == pf["engine_identity_sha256"][system],
                "Run identity or stage differs")
        audit = next(x for x in pf["systems"][system] if x["profile"] == profile and x["scenario"] == scenario)
        require(binding["benchmark_manifest_sha256"] == audit["benchmark_manifest_sha256"],
                "Run benchmark differs")
        source = read(run / "source_spec_template.json")
        require(digest(source["draft"]) == audit["draft_sha256"], "Run draft differs")
        # Validate all immutable scientific settings, allowing only native ID/path binding.
        expected = json.loads(json.dumps(source["draft"]))
        expected.update(run_id=run.name, experiment_id=run.name, evidence_mode="live_api")
        expected["metadata"].update(candidate_id="candidate_" + run.name, plan_role="cab10_prospective",
                                    cohort_role="cab10_oos", execution_authorized=False,
                                    confirmatory_execution_authorized=False)
        expected["data_paths"]["manual_root"] = str(c.l.engine(system) / "manual_baseline/HLRD_paper_aligned")
        require(spec == expected, "Run spec differs from audited scientific controls")
        require(scenario != "route_blockage" or binding["frozen_exposure_targets_accepted"] is True,
                "Frozen blockage target was not accepted")
        for old in paths:
            _, old_ident = c.l.checked_run(old)
            require(old_ident["system"] == system, "Replacement arm differs")
        recovery.chain(c, run, ident, binding)
        row["run_id"] = run.name
        # Check open incident before finalizing even a result that passed natively.
        result_path = run / "run_result.json"
        result = read(result_path) if result_path.is_file() else None
        if result:
            require(result.get("run_id") == run.name and result.get("instance_id") == profile and
                    result.get("configuration") == SYSTEMS[system][1] and result.get("scenario") == scenario and
                    result.get("evidence_mode") == "live_api" and result.get("measured_live_evidence") is True,
                    "Not a fresh live result for this cell")
            row["result_sha256"] = sha(result_path)
            for key in ("status", "execution_status", "experimental_outcome", "failure_classification",
                        "next_action", "validated_feasible", "objective_value", "initial_atomic_cvr_percent",
                        "final_atomic_cvr_percent", "formulation_repairs", "code_repairs",
                        "hitl_rejections", "human_guided_formulation_repairs", "solver_status",
                        "solution_validation_status", "runtime_seconds", "input_tokens", "output_tokens", "total_tokens"):
                row[key] = result.get(key)
        row["state"] = "PAUSED_INCIDENT" if incidents else result_state(result)
        row["recovery_classification"] = recovery.classify(run)
        return row
    except (ValueError, OSError, KeyError, StopIteration, TypeError) as exc:
        row.update(state="PAUSED_INTEGRITY", reason=str(exc))
        return row


def scan(c, stage, pf, system):
    return [inspect_cell(c, stage, pf, *cell) for cell in cells(system)]


def atomic_json(path, payload):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, prefix=".tmp_", delete=False, encoding="utf-8") as f:
        json.dump(payload, f, indent=2, allow_nan=False)
        f.write("\n")
        tmp = Path(f.name)
    tmp.replace(path)


def write_summary(c, stage, system, rows):
    target = c.l.WORK / "campaigns" / system
    target.mkdir(parents=True, exist_ok=True)
    references = read(stage / "private_reference_registry.json")["profiles"]
    output = []
    for row in rows:
        r = dict(row)
        ref = references[r["profile"]]["reference"][r["scenario"]]
        r["reference_incumbent"] = ref["objective"]
        r["reference_best_bound"] = ref["best_bound"]
        r["reference_mip_gap"] = ref["mip_gap"]
        if r["state"] == "FINALIZED" and r.get("validated_feasible") is True:
            r["absolute_reference_incumbent_deviation_percent"] = (
                abs(r["objective_value"] - ref["objective"]) / abs(ref["objective"]) * 100
                if ref["objective"] else None)
        output.append(r)
    finalized = sum(r["state"] == "FINALIZED" for r in output)
    payload = {"system": system, "stage": str(stage), "planned": 54, "finalized": finalized,
               "validated_feasible": sum(r["state"] == "FINALIZED" and r.get("validated_feasible") is True for r in output),
               "scientific_non_feasible": sum(r["state"] == "FINALIZED" and r.get("validated_feasible") is False for r in output),
               "technical_or_review_pending": sum(r["state"].startswith("PAUSED") for r in output),
               "fresh_replacement_attempts": sum(max(0, r["attempts"] - 1) for r in output),
               "cells": output}
    atomic_json(target / "progress.json", payload)
    fields = list(dict.fromkeys(k for r in output for k in r))
    with tempfile.NamedTemporaryFile(mode="w", dir=target, prefix=".tmp_", delete=False, newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(output)
        tmp = Path(f.name)
    tmp.replace(target / "results.csv")
    return {k: v for k, v in payload.items() if k != "cells"} | {"summary": str(target / "results.csv")}


def require_order(c, stage, pf, system):
    for prior in ORDER[:ORDER.index(system)]:
        rows = scan(c, stage, pf, prior)
        require(all(r["state"] == "FINALIZED" for r in rows),
                f"Complete all 54 {prior} cells before starting {system}")


def acquire_credentials(c):
    # Prompt once per campaign invocation, never save credentials or print values.
    old = {key: os.environ.get(key) for key in ("HLRD_SAFE_NAMED_LICENSE_FILE", "OPENAI_API_KEY")}
    licence = c.l.licence()
    key = old["OPENAI_API_KEY"] or getpass.getpass("Provider API key (hidden, not saved): ").strip()
    require(key, "API key required")
    os.environ.update(HLRD_SAFE_NAMED_LICENSE_FILE=str(licence), OPENAI_API_KEY=key)
    return old


def restore_credentials(old):
    for key, value in (old or {}).items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def run_arm(c, args):
    require(args.live, "Explicit --live required")
    require(args.max_new is None or args.max_new > 0, "--max-new must be positive")
    stage = args.stage.resolve()
    pf, model_provider = stage_info(c, stage)
    require((args.model, args.endpoint) == model_provider, "Use frozen model and provider")
    c.check_stage(stage, args.system)
    work = c.l.WORK
    work.mkdir(parents=True, exist_ok=True)
    with (work / "cab_campaign.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require_order(c, stage, pf, args.system)
        q = Path(read(work / ("settings_" + args.system + ".json"))["qualification"])
        c.l.qualification_env(args.system, q)
        rows = scan(c, stage, pf, args.system)
        credentials = None
        started = 0
        try:
            for index, row in enumerate(rows):
                if row["state"] == "FINALIZED":
                    continue
                system, profile, scenario = row["system"], row["profile"], row["scenario"]
                if row["state"] != "PENDING":
                    print(json.dumps({"status": "PAUSED", "cell": row,
                                      "instruction": "Inspect/recover/review using existing CAB commands, then rerun campaign."}), flush=True)
                    break
                if args.max_new is not None and started >= args.max_new:
                    break
                if scenario == "route_blockage" and not args.accept_frozen_exposure_targets:
                    print(json.dumps({"status": "PAUSED_TARGET_POLICY", "instruction":
                        "Review preflight exposure sensitivity; explicitly accept original frozen targets before route blockage."}), flush=True)
                    break
                if credentials is None:
                    credentials = acquire_credentials(c)
                print(f"{system}: starting {profile} {scenario} ({index+1}/54)", flush=True)
                started += 1
                try:
                    result = c.start(SimpleNamespace(stage=stage, system=system, profile=profile,
                        scenario=scenario, model=args.model, endpoint=args.endpoint, live=True,
                        accept_frozen_exposure_targets=args.accept_frozen_exposure_targets))
                    print(json.dumps(result, default=str).replace("python reviewer.py", "python3.12 experiments/cab10_oos/cab_reviewer.py"), flush=True)
                    rows[index] = inspect_cell(c, stage, pf, system, profile, scenario)
                    # Optional bounded fresh restart only for confirmed first-request transport
                    # failure in THIS invocation. No automatic restart after an unknown stop,
                    # prior successful response, or human/checkpoint boundary.
                    while (args.auto_restart_infrastructure and
                           rows[index].get("recovery_classification") == "typed_first_request_transport_exhausted" and
                           rows[index]["state"] != "FINALIZED" and
                           rows[index]["attempts"] <= recovery.MAX_FRESH_RESTARTS and
                           not rows[index]["incidents"]):
                        run = work / "runs" / rows[index]["run_id"]
                        retry = SimpleNamespace(run_dir=run, live=True, confirm_stopped=True,
                            reason="Campaign: native first-request transport exhausted without completed proposal",
                            use_current_qualification=False)
                        result = recovery.restart(c, retry)
                        print(json.dumps(result, default=str).replace("python reviewer.py", "python3.12 experiments/cab10_oos/cab_reviewer.py"), flush=True)
                        rows[index] = inspect_cell(c, stage, pf, system, profile, scenario)
                except (ValueError, OSError, KeyError, RuntimeError, subprocess.SubprocessError) as exc:
                    # A native process error is never a measured scientific failure.
                    print(json.dumps({"status": "PAUSED_EXECUTION_ERROR", "error_type": type(exc).__name__,
                                      "instruction": "Inspect the saved run before retrying."}), flush=True)
                    rows[index] = inspect_cell(c, stage, pf, system, profile, scenario)
                    break
                summary = write_summary(c, stage, system, rows)
                print(f"{system} finalized: {summary['finalized']}/54", flush=True)
                if rows[index]["state"] != "FINALIZED":
                    print(json.dumps({"status": "PAUSED", "cell": rows[index]}, default=str), flush=True)
                    break
        finally:
            restore_credentials(credentials)
            # Reconstruct persisted state even after Ctrl-C; never manufacture a result.
            rows = scan(c, stage, pf, args.system)
            summary = write_summary(c, stage, args.system, rows)
            print(json.dumps(summary, indent=2), flush=True)
        return 0 if summary["finalized"] == 54 else 2


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for name in ("status", "run"):
        a = subs.add_parser(name)
        a.add_argument("--stage", type=Path, required=True)
        a.add_argument("--system", choices=ORDER, required=True)
        if name == "run":
            a.add_argument("--model", required=True)
            a.add_argument("--endpoint", required=True)
            a.add_argument("--live", action="store_true")
            a.add_argument("--accept-frozen-exposure-targets", action="store_true")
            a.add_argument("--auto-restart-infrastructure", action="store_true")
            a.add_argument("--max-new", type=int)
    a = p.parse_args()
    c = recovery.native()
    if a.action == "run":
        return run_arm(c, a)
    stage = a.stage.resolve()
    pf, _ = stage_info(c, stage)
    rows = scan(c, stage, pf, a.system)
    print(json.dumps(write_summary(c, stage, a.system, rows), indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
        print(json.dumps({"status": "PAUSED", "reason": str(exc)}), file=sys.stderr)
        raise SystemExit(2)
