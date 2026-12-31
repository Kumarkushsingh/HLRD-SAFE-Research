"""CAB-only identity binding and native offline audit for unmodified engine files."""
from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
from dataclasses import replace
from functools import wraps
from collections import defaultdict

from prepare import require, read, sha, digest, SYSTEMS

HERE = Path(__file__).resolve().parent

def install_dataset_binding(engine, inputs):
    """Bind only a dataset identifier before the original certificate is built.

    This process-local wrapper changes no engine file, mathematical object,
    demand, route, threshold, contract, validator or solver setting.
    """
    sys.path.insert(0, str(engine))
    sys.path.insert(0, str(engine / "src"))
    from hlrd_safe.grounding import manual_hlrd_adapter as m
    import inspect
    original = m.build_verified_instance_context_from_manual_hlrd
    sig = inspect.signature(original)
    @wraps(original)
    def bind(*args, **kwargs):
        values = sig.bind(*args, **kwargs)
        values.apply_defaults()
        for field, item in inputs.items():
            path = Path(values.arguments[field + "_path"]).resolve()
            require(path == Path(item["path"]).resolve() and sha(path) == item["sha256"],
                    f"CAB grounding input mismatch: {field}")
        require(Path(values.arguments["manual_root"]).resolve() ==
                (engine / "manual_baseline/HLRD_paper_aligned").resolve(),
                "Unexpected manual route/vehicle code")
        result = original(*args, **kwargs)
        require(result.get("instance_id") == "mh_10", "Unexpected archived dataset label")
        result["instance_id"] = "cab_10"
        return result
    m.build_verified_instance_context_from_manual_hlrd = bind
    # The verified builder imports the manual function by name. Bind before import.
    from hlrd_safe.grounding import verified_instance_context as v
    require(v.build_verified_instance_context_from_manual_hlrd is bind,
            "Dataset wrapper installed too late")
    import scripts.run_three_configuration_case as case
    return case

def number(x):
    return round(float(x), 8) if x is not None else None

def access_sig(path, hub, vehicle, cost, time, capacity, count):
    return (tuple(path), hub, vehicle, number(cost), number(time), number(capacity), count)

def hub_sig(path, vehicles, time, distance):
    return (tuple(path), tuple(sorted(vehicles)), number(time), number(distance))

def signature(nodes, demand, vehicles, access, hub):
    # Stable numeric signatures, independent of route IDs and enumeration order.
    return {"nodes": sorted(nodes), "demand": sorted((str(k), number(v)) for k,v in demand.items()),
            "vehicles": vehicles, "access": sorted(access), "hub": sorted(hub)}

def reference_snapshot(cab, schedule, destination):
    """Separate process: use the user's existing CAB deterministic reference code."""
    sys.path.insert(0, str(cab))
    from cab_protocol import ground
    profiles = {}
    for cell in schedule:
        if cell["system"] != "M0":
            continue
        p, s = cell["profile"], cell["scenario"]
        d = ground(p, s, cell["failed_hub"], cell["blocked_arcs"][0] if cell["blocked_arcs"] else None)
        ar, hr = d["access_routes"], d["hub_routes"]
        sig = signature(d["nodes"], {f"{i},{j}": v for (i,j),v in d["demand_dict"].items()},
                        d["vehicle_params_dict"],
                        [access_sig(a["route"],a["hub"],a["vehicle"],a["cost"],a["travel_time"],
                                    a["required_capacity"],a["vehicle_count"]) for a in ar],
                        [hub_sig(h["path"],h["vehicles"],h["time"],h["distance"]) for h in hr])
        path = cab / "outputs/cab_reference" / f"{p}_{s}.json"
        profiles[f"{p}:{s}"] = {"signature": sig, "reference_sha256": sha(path),
                                "hub_path_by_index": [h["path"] for h in hr],
                                "reference": read(path)}
    destination.write_text(json.dumps(profiles, allow_nan=False))

def reference_solution(ref, ctx, expected):
    """Map only original primal labels to native route IDs; never change values."""
    a = {tuple(r["nodes"]): r["id"] for r in ctx["routes"]["access_routes"]}
    h = {tuple(r["nodes"]): r["id"] for r in ctx["routes"]["hub_routes"]}
    require(len(a) == len(ctx["routes"]["access_routes"]) and len(h) == len(ctx["routes"]["hub_routes"]),
            "Ambiguous native route path")
    for key in ("positive_od_hub_flows", "positive_hub_flows"):
        require(isinstance(ref[key], list), "Missing original primal export")
    return {
        "status": ref["status"], "solver_status": ref["status"],
        "objective_value": ref["objective"],
        "objective_breakdown": {"access_route_selection_cost":ref["access_cost"],
                                "hub_route_vehicle_cost":ref["hub_cost"]},
        "selected_hubs": ref["hubs"],
        "selected_access_routes": [a[tuple(r["route"])] for r in ref["selected_access"]],
        "vehicle_counts": {f"{r['vehicle']},{h[tuple(r['path'])]}":r["count"] for r in ref["selected_hub_vehicles"]},
        "y_nonzero": {",".join(str(v) for v in (i,j,k,l)): value
                      for i,j,k,l,value in ref["positive_od_hub_flows"]},
        "f_nonzero": {f"{k},{l},{h[tuple(expected['hub_path_by_index'][pi])]}":value
                      for pi,k,l,value in ref["positive_hub_flows"]},
    }

def equality_witness(solution):
    """Translate inequality (8)'s surplus f into an equality-feasible witness.

    CAB exact IPHLRD uses sum(f) >= sum(y); HLRD-SAFE requires equality.
    Reduce only nonnegative surplus for each hub pair. This cannot increase
    any arc load or objective; the source reference, targets, y, hubs and
    vehicle counts are untouched. Never correct a shortfall.
    """
    witness = copy.deepcopy(solution)
    required = defaultdict(float)
    for key, value in solution["y_nonzero"].items():
        _, _, k, l = key.split(",")
        if k != l:
            required[k,l] += value
    grouped = defaultdict(list)
    for key, value in solution["f_nonzero"].items():
        k,l,_ = key.split(",")
        require(value >= 0 and k != l, "Invalid original reference flow")
        grouped[k,l].append(key)
    removed = 0.0
    for pair in sorted(set(required) | set(grouped)):
        keys = sorted(grouped[pair])
        total = sum(solution["f_nonzero"][k] for k in keys)
        surplus = total - required[pair]
        require(surplus >= -1e-5, f"Reference has flow shortfall: {pair}")
        for key in keys:
            reduction = min(max(0.0, surplus), witness["f_nonzero"][key])
            witness["f_nonzero"][key] -= reduction
            surplus -= reduction
            removed += reduction
    return witness, removed


def exposure_sensitivity(cab, bundle):
    """One deterministic surplus-trim witness for relaxed-normal exposure.

    This is diagnostic only: neither the source flows nor frozen targets change.
    """
    comparisons=[]
    for profile, data in bundle["profiles"].items():
        p=cab/"outputs/cab_reference"/f"{profile}_relaxed_normal.json"
        require(sha(p)==bundle["reference_hashes"][p.name], "Relaxed reference changed")
        row=read(p)
        raw={"y_nonzero":{f"{i},{j},{k},{l}":v for i,j,k,l,v in row["positive_od_hub_flows"]},
             "f_nonzero":{f"{k},{l},{pi:08d}":v for pi,k,l,v in row["positive_hub_flows"]}}
        witness, removed=equality_witness(raw)
        totals=defaultdict(float)
        for key,value in witness["f_nonzero"].items():
            totals[int(key.split(",")[2])]+=value
        paths={r["route_id"]:r["path"] for r in row["disruption_targets"]["route_aggregates"]}
        score=defaultdict(float)
        for pi,total in sorted(totals.items()):
            if total>1e-7:
                path=paths[pi]
                for pair in zip(path,path[1:]):
                    score[pair]+=total
        require(bool(score), "No positive witness exposure")
        winner=sorted(min(score,key=lambda a:(-score[a],a)))
        comparisons.append({"profile":profile,"frozen_link":data["blocked_edge"],
                            "one_equality_witness_link":winner,
                            "changed":winner!=data["blocked_edge"],"surplus_flow_removed":removed})
    return comparisons


def native_audit(engine, staged, system, snapshot, destination):
    bundle = read(staged / "private_reference_registry.json")
    rows = read(staged / "draft_specs.json")
    inputs = input_binding(staged, bundle)
    case = install_dataset_binding(engine, inputs)
    expected = read(snapshot)
    results = []
    for entry in rows:
        s = entry["draft"]
        if s["configuration"] != SYSTEMS[system][1]:
            continue
        profile, scenario = s["instance"]["instance_id"], s["scenario"]
        key = f"{profile}:{scenario}"
        exp = expected[key]
        require(exp["reference_sha256"] == bundle["reference_hashes"][f"{profile}_{scenario}.json"],
                "Reference snapshot changed")
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "spec.json"; spec.write_text(json.dumps(s))
            run = case.load_run_spec(spec)
        case.experiment_information_artifact(run)  # actual shared-contract check
        pir, ctx = case.build_context(run, run.primary_access_policy)
        require(ctx["instance_id"] == "cab_10" and ctx["dataset_id"] == "cab_10" and
                ctx["grounding_certificate"]["instance_id"] == "cab_10" and
                ctx["grounding_certificate"]["status"] == "PASS", f"Native identity/certificate mismatch: {key}")
        sig = signature(ctx["sets"]["N"], ctx["parameters"]["w"], ctx["parameters"]["vehicles"],
                        [access_sig(a["nodes"],a["hub"],a["vehicle"],a["cost"],a["travel_time"],
                                    a["required_capacity"],a["vehicle_multiplier"] or 1)
                         for a in ctx["routes"]["access_routes"]],
                        [hub_sig(h["nodes"],h["feasible_vehicles"],h["travel_time"],h["distance"])
                         for h in ctx["routes"]["hub_routes"]])
        # json normalizes tuples into arrays.
        sig = json.loads(json.dumps(sig))
        require(sig == exp["signature"], f"{system} {key}: reference pool/data differs: " +
                ", ".join(k for k in sig if sig[k] != exp["signature"][k]))
        solver = case.build_solver_context(ctx)
        manifest = case.build_manifest_record(solver)
        ref = exp["reference"]
        require(len(ctx["routes"]["access_routes"]) == ref["access_pool"] and
                len(ctx["routes"]["hub_routes"]) == ref["hub_pool"], "Reference route counts differ")
        solution = reference_solution(ref, ctx, exp)
        ac = sum(solver["c_rho"][rho] for rho in solution["selected_access_routes"])
        hc = sum(solver["c_v_pi"][tuple(key.split(","))] * value
                 for key,value in solution["vehicle_counts"].items())
        tolerance = 1e-5 * max(1.0, abs(ref["objective"]))
        require(abs(ac-ref["access_cost"]) <= tolerance and abs(hc-ref["hub_cost"]) <= tolerance
                and abs(ac+hc-ref["objective"]) <= tolerance, "Native objective coefficients differ")
        witness = solution
        report = case.validate_solution_record({"solution": solution}, solver)
        original_status = report["status"]
        removed = 0.0
        if original_status != "PASS":
            residual = report["checks"]["post_solve_residuals"]["residual_report"]
            require(report["failed_checks"] == ["post_solve_residuals"] and
                    residual["failed_checks"] == ["hub_route_flow_assignment"],
                    f"{system} {key}: unexpected native reference rejection: {report['failed_checks']}")
            witness, removed = equality_witness(solution)
            report = case.validate_solution_record({"solution": witness}, solver)
        require(report["status"] == "PASS", f"{system} {key}: native reference witness rejected: " +
                str(report["failed_checks"]))
        if scenario != "standard":
            oracle = make_oracle(profile, scenario, exp["reference_sha256"],
                                 manifest["manifest_sha256"], bundle["reference_manifest_sha256"])
            with tempfile.TemporaryDirectory() as tmp:
                f = Path(tmp) / "oracle.json"; f.write_text(json.dumps(oracle))
                os.environ["HLRD_SAFE_PRIVATE_DISRUPTION_ORACLE"] = str(f)
                try:
                    case.load_private_disruption_oracle(replace(run, evidence_mode="live_api"))
                finally:
                    os.environ.pop("HLRD_SAFE_PRIVATE_DISRUPTION_ORACLE", None)
        results.append({"profile":profile,"scenario":scenario,"status":"PASS",
                        "access_pool":ref["access_pool"],"hub_pool":ref["hub_pool"],
                        "grounding_signature_sha256":digest(sig),
                        "benchmark_manifest_sha256":manifest["manifest_sha256"],
                        "native_reference_validation":"PASS",
                        "original_primal_validation":original_status,
                        "surplus_flow_removed":removed,
                        "reference_objective_recomputed":ac+hc,
                        "mapped_original_primal_sha256":digest(solution),
                        "equality_witness_sha256":digest(witness),
                        "reference_sha256":exp["reference_sha256"],
                        "draft_sha256":digest(s)})
    require(len(results) == 54, f"{system} expected 54 audited cells")
    destination.write_text(json.dumps(results, indent=2))

def input_binding(staged, bundle):
    return {key: {"path":str((staged / "inputs" / name).resolve()),
                  "sha256":bundle["input_hashes"]["data/"+name]}
            for key,name in (("city_info","city_info_cab_10.csv"),("demand","demand_cab_10.csv"))}

def make_oracle(profile, scenario, reference_sha, benchmark_sha, campaign_sha):
    # Native recovery-policy oracle shape; no objective, primal, equations or
    # chosen hubs. Distinct external reference provenance, not an MH registry.
    require(scenario in ("hub_failure","route_blockage"), "Unexpected oracle scenario")
    return {"oracle_version":"hlrd_safe_private_profile_oracle_v2",
            "instance_id":profile,"scenario":scenario,"access_policy":"recovery",
            "resolution_mode":"relaxed_multi_vehicle_reoptimization",
            "benchmark_manifest_sha256":benchmark_sha,
            "reference_campaign_sha256":campaign_sha,
            "not_exposed_to_llm":True, "cab_reference_record_sha256":reference_sha}

def execute_bound(engine, run_dir):
    """Fresh process only; original native main with CAB identity and oracle."""
    require(Path(os.environ["HLRD_SAFE_EXPERIMENT_RUN_DIR"]).resolve() == run_dir and
            Path(os.environ["HLRD_SAFE_EXPERIMENT_RUN_SPEC"]).resolve() == run_dir/"run_spec.json",
            "Native invocation paths differ")
    binding = read(run_dir / "cab_binding.json")
    ident = read(run_dir / "reviewer96_run.json")
    require(ident["cab_binding_sha256"] == sha(run_dir / "cab_binding.json"), "CAB binding changed")
    require(ident["spec_sha256"] == sha(run_dir / "run_spec.json"), "Run spec changed")
    require(binding["worker_sha256"] == sha(Path(__file__)), "CAB wrapper changed")
    require(binding["engine_identity_sha256"] == sha(engine / "reviewer96_identity.json"), "Engine changed")
    for name, item in binding["inputs"].items():
        require(sha(Path(item["path"])) == item["sha256"], f"Input changed: {name}")
    case = install_dataset_binding(engine, binding["inputs"])
    run = case.load_run_spec(run_dir / "run_spec.json")
    require(run.evidence_mode == "live_api" and run.instance.instance_id == binding["profile"]
            and run.scenario == binding["scenario"], "Frozen CAB run identity mismatch")
    case.experiment_information_artifact(run)
    _, ctx = case.build_context(run, run.primary_access_policy)
    manifest = case.build_manifest_record(case.build_solver_context(ctx))
    require(manifest["manifest_sha256"] == binding["benchmark_manifest_sha256"],
            "Native CAB benchmark identity differs from offline audit")
    os.environ.pop("HLRD_SAFE_PRIVATE_DISRUPTION_ORACLE", None)
    if run.scenario != "standard":
        oracle = run_dir / ".private/disruption_oracle.json"
        require(sha(oracle) == binding["oracle_sha256"], "CAB private oracle changed")
        os.environ["HLRD_SAFE_PRIVATE_DISRUPTION_ORACLE"] = str(oracle)
        case.load_private_disruption_oracle(run)
    # No substituted agent, verifier, source or solver. Original runner owns
    # the whole workflow, including every HITL/clarification/recovery boundary.
    case.main()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="action", required=True)
    r = sub.add_parser("reference")
    r.add_argument("--cab", type=Path, required=True)
    r.add_argument("--stage", type=Path, required=True)
    r.add_argument("--output", type=Path, required=True)
    n = sub.add_parser("audit")
    n.add_argument("--engine", type=Path, required=True)
    n.add_argument("--stage", type=Path, required=True)
    n.add_argument("--system", choices=SYSTEMS, required=True)
    n.add_argument("--snapshot", type=Path, required=True)
    n.add_argument("--output", type=Path, required=True)
    e = sub.add_parser("execute")
    e.add_argument("--engine", type=Path, required=True)
    e.add_argument("--run-dir", type=Path, required=True)
    a = ap.parse_args()
    if a.action == "reference":
        reference_snapshot(a.cab.resolve(), read(a.stage / "schedule.json"), a.output)
    elif a.action == "audit":
        native_audit(a.engine.resolve(), a.stage.resolve(), a.system, a.snapshot, a.output)
    else:
        execute_bound(a.engine.resolve(), a.run_dir.resolve())

if __name__ == "__main__":
    main()
