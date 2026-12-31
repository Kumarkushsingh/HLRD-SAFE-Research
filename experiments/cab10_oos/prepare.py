#!/usr/bin/env python3
"""CAB-10 input validation and prospective plan staging; never calls an LLM/solver."""
from __future__ import annotations
import argparse
import copy
import csv
import hashlib
import json
import math
import re
import shutil
import sys
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SYSTEMS = {
    "M0": ("M0_campaign", "standalone_llm", (0, 0, 0)),
    "M1": ("M1_original_continuation", "llm_plus_verification", (2, 0, 3)),
    "M2": ("M2_final", "hlrd_safe_agentic", (2, 1, 3)),
}
SCENARIOS = ("standard", "hub_failure", "route_blockage")
PROFILES = {
    f"CAB{i}": {"W": w, "Ta": ta, "Th": th, "p": p}
    for i, (w, ta, th, p) in enumerate(
        ((w, ta, th, p) for w in (100, 125, 150)
         for ta, th in ((8, 10), (7, 11), (6, 12)) for p in (3, 4)), 1)
}
CITY = "data/city_info_cab_10.csv"
DEMAND = "data/demand_cab_10.csv"
SELECTION = "data/cab_selection.json"
REF = "outputs/cab_reference"
SOLVER = {"TimeLimit": 600, "MIPGap": 0.01, "Threads": 4, "OutputFlag": 1}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def read(path):
    return json.loads(path.read_text())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode()).hexdigest()

def dump(path, value):
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write("\n")

def csv_rows(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def validate_cab(cab):
    """Check the exact local qualified reference package, without loading Gurobi."""
    cab = cab.resolve()
    refs = cab / REF
    selection = read(cab / SELECTION)
    for path, expected in selection["hashes"].items():
        require(sha(cab / path) == expected, f"Selection input changed: {path}")
    manifest = read(refs / "run_manifest.json")
    require(manifest["dataset"] == "cab_10" and manifest["profile_grid"] == PROFILES,
            "Unexpected dataset/profile grid")
    require(manifest["VI35"] is True and manifest["VI36"] is False
            and manifest["VI37"] is False, "Reference VI policy differs")
    for key, expected in manifest["hashes"].items():
        require(sha(cab / key) == expected, f"Reference input changed: {key}")
    cities = csv_rows(cab / CITY)
    demand = csv_rows(cab / DEMAND)
    nodes = set(range(1, 11))
    require(len(cities) == 10 and {int(r["node_id"]) for r in cities} == nodes,
            "Expected exact local node IDs 1..10")
    require(len(demand) == 90 and {(int(r["origin"]), int(r["destination"])) for r in demand}
            == {(i, j) for i in nodes for j in nodes if i != j}, "Expected 90 ordered OD pairs")
    require(all(math.isfinite(float(r["demand"])) and float(r["demand"]) >= 0 for r in demand)
            and sum(float(r["demand"]) for r in demand) > 0, "Invalid OD values")
    targets = read(refs / "disruption_manifest.json")
    by_profile = {r["profile"]: r for r in targets}
    require(len(targets) == 18 and set(by_profile) == set(PROFILES), "Incomplete disruption manifest")
    records = {}
    ref_hashes = {}
    for profile, controls in PROFILES.items():
        rows = {}
        for scenario in ("standard", "relaxed_normal", "hub_failure", "route_blockage"):
            filename = f"{profile}_{scenario}.json"
            path = refs / filename
            r = read(path)
            require(r["profile"] == profile and r["scenario"] == scenario
                    and all(r[k] == v for k, v in controls.items()), f"Wrong case: {filename}")
            require(r["qualified_reference"] is True and r["native_quality_pass"] is True
                    and r["status"] == "OPTIMAL" and r["sol_count"] > 0
                    and 0 <= r["mip_gap"] <= manifest["mip_gap"] + 1e-9
                    and math.isfinite(r["objective"]) and math.isfinite(r["best_bound"])
                    and r["best_bound"] <= r["objective"] + 1e-6, f"Unqualified reference: {filename}")
            assignments = r["assignments"]
            require(len(assignments) == 10 and {i for i, k in assignments} == nodes
                    and len(r["hubs"]) == controls["p"]
                    and set(r["hubs"]) == {i for i, k in assignments if i == k}
                    and all(k in r["hubs"] for i, k in assignments), f"Invalid assignments: {filename}")
            rows[scenario] = r
            ref_hashes[filename] = sha(path)
        rn = rows["relaxed_normal"]
        target = by_profile[profile]
        require(target["reference_sha256"] == ref_hashes[f"{profile}_relaxed_normal.json"],
                f"Relaxed-normal identity changed: {profile}")
        require({k: v for k, v in target.items() if k not in ("profile", "reference_sha256")}
                == rn["disruption_targets"], f"Frozen target mismatch: {profile}")
        counts = Counter(k for i, k in rn["assignments"])
        require(target["failed_hub"] == min(rn["hubs"], key=lambda k: (-counts[k], k)),
                f"Failed hub ranking mismatch: {profile}")
        ranking = target["ranking"]
        require(bool(ranking) and ranking[0]["arc"] == target["directed_winner"]
                and sorted(target["directed_winner"]) == target["blocked_edge"]
                and ranking == sorted(ranking, key=lambda r: (-r["score"], r["arc"])),
                f"Blocked edge ranking mismatch: {profile}")
        failed, edge = target["failed_hub"], target["blocked_edge"]
        require(failed in nodes and len(edge) == 2 and set(edge) <= nodes and edge[0] != edge[1],
                f"Invalid disruption identity: {profile}")
        for scenario, r in rows.items():
            require(r["failed_hub"] == (failed if scenario == "hub_failure" else None)
                    and r["blocked_edge"] == (edge if scenario == "route_blockage" else None),
                    f"Wrong disruption: {profile} {scenario}")
            if scenario == "hub_failure":
                require(failed not in r["hubs"], "Failed hub selected")
            if scenario == "route_blockage":
                paths = [a["route"] for a in r["selected_access"]] + [
                    h["path"] for h in r["selected_hub_vehicles"]]
                require(all(sorted((a,b)) != edge for path in paths for a,b in zip(path,path[1:])),
                        "Blocked edge used by reference")
        records[profile] = {
            "controls": controls, "failed_hub": failed, "blocked_edge": edge,
            "reference": {s: {k: r[k] for k in
                            ("objective", "best_bound", "mip_gap", "status", "access_pool", "hub_pool")}
                          for s, r in rows.items()}
        }
    return {"dataset": "cab_10", "case_count": 54, "reference_count": 72,
            "input_hashes": {p: sha(cab / p) for p in (CITY, DEMAND, SELECTION)},
            "reference_manifest_sha256": sha(refs / "run_manifest.json"),
            "disruption_manifest_sha256": sha(refs / "disruption_manifest.json"),
            "reference_hashes": ref_hashes, "profiles": records,
            "reference_solver": {k: manifest[k] for k in
                                 ("gurobi_version", "time_limit", "mip_gap", "threads", "seed")},
            "candidate_solver": SOLVER}

def schedule(bundle):
    return [{"system": sys, "profile": p, "scenario": s, "repetition": 1,
             "W": v["controls"]["W"], "T_a": v["controls"]["Ta"],
             "T_h": v["controls"]["Th"], "p": v["controls"]["p"],
             "failed_hub": v["failed_hub"] if s == "hub_failure" else None,
             "blocked_arcs": [v["blocked_edge"]] if s == "route_blockage" else [],
             "access_policy": "strict" if s == "standard" else "recovery"}
            for sys in SYSTEMS for p, v in bundle["profiles"].items() for s in SCENARIOS]

def source_plans():
    """Read intact original plans, not a reconstructed M0/M1/M2 configuration."""
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT))
    from reviewer96.launcher import asset
    pack, catalog = asset()
    result = {}
    with zipfile.ZipFile(pack) as z:
        for system, (group, config, _) in SYSTEMS.items():
            row = next(r for r in catalog["groups"][group]["files"]
                       if r["path"] == "experiment_plan.json")
            raw = z.read("objects/" + row["sha256"])
            require(hashlib.sha256(raw).hexdigest() == row["sha256"], "Plan identity mismatch")
            plan = json.loads(raw)
            result[system] = (row["sha256"], [r for r in plan["runs"]
                                             if r["configuration"] == config])
    return result

# Only workflow controls are carried here. MH-specific provenance, reference
# registry, authorizations and qualification bindings must be regenerated, never reused.
PORTABLE_META = {
    "formulation_information_regime", "shared_contract_identity",
    "scenario_route_pool_independent", "paired_controls_only", "self_review_enabled",
    "reasoning_effort", "temperature_policy", "provider_transport_capabilities",
    "protocol_version", "solver_backend_contract_version", "execution_profile",
    "solver_backend", "solver_license_class", "terminal_result_provenance_contract_version",
    "terminal_outcome_classification_contract_version", "scientific_system", "system_label",
    "codegen_policy", "trusted_fallback_permitted", "deterministic_codegen_fallback_disabled",
    "replication", "automatic_codegen_backend", "disruption_access_policy",
}

def adapt(source, system, cell, bundle, input_dir):
    """Create a *draft* from a real archived run spec. No execution authority."""
    s = copy.deepcopy(source)
    profile, scenario = cell["profile"], cell["scenario"]
    old_profile = "MH" + profile[3:]
    _, configuration, budget = SYSTEMS[system]
    require(s["instance"]["instance_id"] == old_profile and s["scenario"] == scenario
            and s["configuration"] == configuration and s["repetition"] == 1, "Wrong template")
    controls = {k: cell[k] for k in ("W", "T_a", "T_h", "p")}
    require(all(s["instance"][k] == v for k, v in controls.items()), "MH/CAB controls differ")
    require(s["solver_config"] == SOLVER, "Candidate solver settings differ")
    require(tuple(s["repair_budget"][k] for k in ("formulation_repairs","hitl_repairs","code_repairs"))
            == budget, "Repair budget differs")
    require(s["primary_access_policy"] == cell["access_policy"], "Access policy differs")
    require(set(s["data_paths"]) == {"city_info", "demand", "manual_root"}, "Unexpected data schema")
    prompt = s["prompt"]
    require("Maharashtra" in prompt and old_profile in prompt, "Unknown historical prompt template")
    prompt = prompt.replace("Maharashtra", "CAB-10").replace(old_profile, profile)
    payload = s["scenario_payload"]
    if scenario == "hub_failure":
        require(len(payload["failed_hubs"]) == 1, "Unknown hub-failure template")
        old = payload["failed_hubs"][0]
        prompt, n = re.subn(rf"\bhub {old}\b", f"hub {cell['failed_hub']}", prompt)
        require(n == 1, "Unverified failed-hub prompt substitution")
        payload["failed_hubs"] = [cell["failed_hub"]]
        require(payload["recovery_policy"] == "relaxed_multi_vehicle_required", "Wrong disrupted policy")
    elif scenario == "route_blockage":
        require(payload["arc_direction"] == "undirected" and len(payload["blocked_arcs"]) == 1,
                "Wrong blocked-edge template")
        old = str(payload["blocked_arcs"])
        require(prompt.count(old) == 1, "Unverified blocked-edge prompt substitution")
        prompt = prompt.replace(old, str(cell["blocked_arcs"]))
        payload["blocked_arcs"] = cell["blocked_arcs"]
        require(payload["recovery_policy"] == "relaxed_multi_vehicle_required", "Wrong disrupted policy")
    require(not re.search(r"\bMH\d+\b|Maharashtra", prompt), "MH prompt survived")
    ref = bundle["profiles"][profile]
    s["instance"] = {"instance_id": profile, **controls, "controls": controls,
                     "normal_reference_objective": None,
                     "hub_failure_failed_hub": ref["failed_hub"],
                     "route_blockage_arcs": [ref["blocked_edge"]], "metadata": {}}
    s["prompt"] = prompt
    s["data_paths"]["city_info"] = str(input_dir / "city_info_cab_10.csv")
    s["data_paths"]["demand"] = str(input_dir / "demand_cab_10.csv")
    rid = f"cab10_draft_{system.lower()}_{profile.lower()}_{scenario}_rep01"
    s["run_id"] = rid
    s["experiment_id"] = "cab10_out_of_sample_draft"
    s["metadata"] = {k: v for k, v in s["metadata"].items() if k in PORTABLE_META}
    s["metadata"].update(candidate_id="candidate_" + rid, cohort_role="cab10_prospective",
                         plan_role="cab10_draft_not_authorized",
                         fresh_initial_formulation_required=True,
                         cross_repetition_memory_allowed=False,
                         execution_authorized=False, confirmatory_execution_authorized=False)
    # Do not let drafts masquerade as valid live execution specs.
    s["evidence_mode"] = "CAB_DRAFT_NOT_EXECUTABLE"
    return s

def prepare(cab, out, with_templates=False):
    bundle = validate_cab(cab)
    cells = schedule(bundle)
    require(len(cells) == 162 and len({(c["system"], c["profile"], c["scenario"]) for c in cells}) == 162,
            "Incomplete schedule")
    plans = source_plans() if with_templates else None
    # Build everything before any output is created.
    input_dir = out.resolve() / "inputs"
    drafts = []
    if plans:
        for c in cells:
            system = c["system"]
            plan_sha, rows = plans[system]
            found = [r for r in rows if r["instance"]["instance_id"] == "MH" + c["profile"][3:]
                     and r["scenario"] == c["scenario"]]
            require(len(found) == 1, "Expected one archived template per cell")
            drafts.append({"source_plan_sha256": plan_sha, "source_run_id": found[0]["run_id"],
                           "draft": adapt(found[0], system, c, bundle, input_dir)})
    out.mkdir(parents=True, exist_ok=False)
    input_dir.mkdir()
    for path in (CITY, DEMAND, SELECTION):
        target = input_dir / Path(path).name
        shutil.copyfile(cab / path, target)
        require(sha(target) == bundle["input_hashes"][path], "Copy hash mismatch")
    dump(out / "private_reference_registry.json", bundle)
    dump(out / "schedule.json", cells)
    if drafts:
        dump(out / "draft_specs.json", drafts)
    dump(out / "status.json", {"status": "OFFLINE_STAGED_NOT_LIVE_QUALIFIED",
                              "planned_cells": len(cells), "draft_specs": len(drafts),
                              "provider_calls": 0, "solver_runs": 0})
    return {"planned_cells": len(cells), "verified_references": 72,
            "draft_specs": len(drafts), "status": "OFFLINE_STAGED_NOT_LIVE_QUALIFIED"}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cab", required=True, type=Path, help="Existing HLRD_CAB10_unified directory")
    ap.add_argument("--output", required=True, type=Path, help="New local output directory")
    ap.add_argument("--with-templates", action="store_true", help="Requires verified published-evidence.zip")
    a = ap.parse_args()
    print(json.dumps(prepare(a.cab, a.output, a.with_templates), indent=2))

if __name__ == "__main__":
    main()
