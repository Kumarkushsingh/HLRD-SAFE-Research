#!/usr/bin/env python3
"""CAB-only numerical replay. Never promotes a result or calls an LLM.

The frozen model and existing extraction code are reused. Only the trusted
native solver gets fixed precision settings; generated code stays in Docker.
Run first without --live to reproduce the original validation failure.
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "outputs/cab10_reviewer/gpt62_sol_scope_v5"
PRECISION = {"FeasibilityTol": 1e-9, "IntFeasTol": 1e-9, "IntegralityFocus": 1}
ALLOWED_RESIDUALS = {"flow_entry", "flow_exit", "arc_wise_route_capacity"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def raw_quality(data, native):
    values = native["values"]
    require(isinstance(values, list) and len(values) == len(data["variables"])
            and all(type(v) in (int, float) and math.isfinite(v) for v in values),
            "Invalid primal vector")
    rows = []
    for row in data["rows"]:
        resid = math.fsum(values[i] * coef for i, coef in row["terms"]) - row["rhs"]
        rows.append(abs(resid) if row["sense"] == "=" else max(0., resid if row["sense"] == "<" else -resid))
    bounds = [max(0., v["lb"]-x, x-v["ub"]) for v,x in zip(data["variables"], values)]
    integer = [abs(x-round(x)) for v,x in zip(data["variables"], values) if v["type"] in ("B","I")]
    objective = math.fsum([data["constant"], *(v["obj"]*x for v,x in zip(data["variables"], values))])
    require(math.isclose(objective,native["attributes"]["ObjVal"],rel_tol=1e-9,abs_tol=1e-6),
            "Native objective not reproduced")
    return {"row_max":max(rows,default=0.),"bound_max":max(bounds,default=0.),
            "integrality_max":max(integer,default=0.),"rows":len(rows),"variables":len(values)}


def import_engine(engine):
    sys.path.insert(0,str(engine/"src"))
    from hlrd_safe.security import linear_handoff as linear, named_native_runner as runner, named_native_worker as worker
    from hlrd_safe.security.sandbox_worker import _decode_json_transport
    from hlrd_safe.solving.solution_validator import validate_solution_record
    return linear,runner,worker,_decode_json_transport,validate_solution_record


def inspect(run, modules):
    linear,runner,worker,decode,validator = modules
    result=linear.load_bounded(run/"run_result.json")
    require(result["status"]=="FAIL" and result["failure_classification"]=="executable_constraint_realization_error"
            and result["final_atomic_cvr_percent"]==0 and result["code_validation_status"]=="PASS"
            and result["solver_status"] in ("OPTIMAL","TIME_LIMIT","SUBOPTIMAL"),
            "Not an eligible verified-model numerical failure")
    require(result["configuration"] in ("llm_plus_verification","hlrd_safe","M1","M2"),"Only verified M1/M2 arms are eligible")
    ident=result["solver_result_identity"]
    matches=[job for job in (run/"artifacts/container_execution").glob("named_*")
             if (job/"replay_out/container_result.json").is_file()
             and sha(job/"replay_out/container_result.json")==ident["container_result_sha256"]]
    require(len(matches)==1,"Cannot uniquely locate the selected result")
    job=matches[0]
    code=job/"source_input/generated_solver.py"
    require(sha(code)==ident["promoted_executable_sha256"]==ident["container_executable_sha256"],
            "Original generated solver binding mismatch")
    data=linear.validate_model(linear.load_bounded(job/"validated_model.json"))
    native=linear.load_bounded(job/"native_result.json")
    old=linear.load_bounded(job/"replay_out/container_result.json")
    handoff=linear.load_bounded(job/"handoff_result.json")
    require(linear.digest(data)==ident["model_sha256"]==native["model_sha256"]==old["model_sha256"],
            "Original exported model binding mismatch")
    runner.verify_extracted_result(old,native)
    require(old["solution"]==handoff["solution"],"Original handoff differs from extraction")
    config=linear.validate_settings(linear.load_bounded(job/"source_input/solver_config.json"))
    context=decode(linear.load_bounded(job/"source_input/solver_context.json"))
    require(sha(job/"source_input/solver_context.json")==sha(job/"replay_input/solver_context.json"),
            "Original extraction context differs")
    report=validator(handoff,context)
    rr=report["checks"]["post_solve_residuals"]["residual_report"]
    original_rr=result["terminal_stage_evidence"]["post_solution_validation"]["evidence"]["checks"]["post_solve_residuals"]["residual_report"]
    require(report["status"]=="FAIL" and report["failed_checks"]==["post_solve_residuals"]
            and json.loads(json.dumps(rr))==original_rr and rr["tolerance"]==1e-5
            and set(rr["failed_checks"])<=ALLOWED_RESIDUALS and rr["failed_checks"],
            "Original residual failure not reproduced or has unrelated errors")
    quality=raw_quality(data,native)
    require(max(quality[k] for k in ("row_max","bound_max","integrality_max"))<=1e-5,
            "Original raw model violates numerical eligibility threshold")
    return result,job,data,native,handoff,config,context,rr,quality


def apply_precision(worker, linear, data, config):
    # Fixed trusted parameters, never user/LLM supplied. The archived worker
    # remains unchanged. Its original allowlist validates the entire base budget.
    original=worker.validate_settings
    normalized=linear.validate_settings(config)
    def fixed_settings(value):
        require(value==normalized,"Unexpected solver settings")
        return dict(linear.validate_settings(value),**PRECISION)
    worker.validate_settings=fixed_settings
    try:
        return worker.solve_data(data,normalized)
    finally:
        worker.validate_settings=original


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",required=True,type=Path)
    parser.add_argument("--live",action="store_true")
    args=parser.parse_args()
    run=args.run.expanduser().resolve()
    require(run.parent==WORK/"runs","Use a CAB scope-v5 run directory only")
    ident=json.loads((run/"reviewer96_run.json").read_text())
    require(ident["system"] in ("M1","M2"),"Invalid system")
    binding=json.loads((run/"cab_binding.json").read_text())
    require(sha(run/"cab_binding.json")==ident["cab_binding_sha256"] and
            sha(run/"run_spec.json")==ident["spec_sha256"],"Run binding changed")
    engine=WORK/"engines"/(ident["system"]+"_exact_archive")
    require(sha(engine/"reviewer96_identity.json")==binding["engine_identity_sha256"],"Engine identity differs")
    modules=import_engine(engine)
    linear,runner,worker,decode,validator=modules
    result,job,data,old_native,handoff,config,context,rr,quality=inspect(run,modules)
    print(json.dumps({"status":"PASS_OFFLINE_DIAGNOSIS","run_id":result["run_id"],
                      "old_raw_quality":quality,"old_residuals":rr["aggregate"],
                      "base_solver_config":config,"trusted_precision":PRECISION,
                      "provider_calls":0},indent=2),flush=True)
    if not args.live:
        return 0
    # The correction is a diagnostic attempt, not a replacement observation.
    # Do not edit campaign state or overwrite historical bytes.
    prior=handoff["container_execution"]
    identity=runner.inspect_container_identity(prior["image"],"docker")
    require(identity["image_id"]==prior["image_id"] and
            identity["runtime_version"]==prior["runtime_version"],"Frozen Docker identity changed")
    licence=runner.named_license(getpass.getpass("Host named Gurobi licence path (hidden, not saved): "))
    dest=WORK/"numerical_replays"/(run.name+"_"+uuid.uuid4().hex[:8])
    dest.mkdir(parents=True,exist_ok=False)
    receipt={"run_id":result["run_id"],"source_result_sha256":sha(run/"run_result.json"),
             "source_model_sha256":linear.digest(data),"source_job":job.name,
             "base_solver_config":config,"precision":PRECISION,"provider_calls":0,
             "campaign_modified":False,"status":"STARTED"}
    write(dest/"receipt.json",receipt)
    started=time.monotonic()
    old_lic=os.environ.get("GRB_LICENSE_FILE")
    try:
        os.environ["GRB_LICENSE_FILE"]=str(licence)
        native=apply_precision(worker,linear,data,config)
    finally:
        if old_lic is None:os.environ.pop("GRB_LICENSE_FILE",None)
        else:os.environ["GRB_LICENSE_FILE"]=old_lic
    write(dest/"native_result.json",native)
    require(native["model_sha256"]==receipt["source_model_sha256"],"Replay model changed")
    require(native["native_gurobi_version"]==old_native["native_gurobi_version"],"Gurobi version changed")
    require(native["attributes"]["SolCount"]>0,"No replay incumbent")
    new_quality=raw_quality(data,native)
    # Extract with exactly the archived isolated code/context and base config.
    # It reconstructs the model and compares its digest before using the primal.
    inp,out,bridge=(dest/n for n in ("replay_input","replay_out","trusted_bridge"))
    for d in (inp,out,bridge):d.mkdir()
    for name in ("generated_solver.py","solver_context.json","solver_config.json"):
        shutil.copyfile(job/"source_input"/name,inp/name)
    shutil.copyfile(job/"validated_model.json",inp/"model.json")
    shutil.copyfile(dest/"native_result.json",inp/"native_result.json")
    for name in ("linear_handoff.py","container_handoff_worker.py","worker_exception.py"):
        shutil.copyfile(engine/"src/hlrd_safe/security"/name,bridge/name)
    runner.checked_run(runner.container_command(prior["image"],"extract",inp,out,bridge),90,dest/"extract.log")
    extracted=linear.load_bounded(out/"container_result.json")
    runner.verify_extracted_result(extracted,native)
    report=validator(extracted,context)
    write(dest/"solution_validation.json",report)
    residual=report["checks"].get("post_solve_residuals",{}).get("residual_report",{})
    passed=(report["status"]=="PASS" and residual.get("status")=="PASS" and residual.get("tolerance")==1e-5
            and max(new_quality[k] for k in ("row_max","bound_max","integrality_max"))<=1e-5)
    receipt.update(status="PASS_NUMERICAL_REPLAY" if passed else "FAIL_NUMERICAL_REPLAY",
                   raw_quality=new_quality,objective_value=native["attributes"].get("ObjVal"),
                   mip_gap=native["attributes"].get("MIPGap"),solver_status=native["attributes"]["Status"],
                   solution_validation=report["status"],residuals=residual.get("aggregate"),
                   elapsed_seconds=time.monotonic()-started,output_directory=str(dest))
    write(dest/"receipt.json",receipt)
    print(json.dumps(receipt,indent=2),flush=True)
    return 0 if passed else 2


if __name__=="__main__":
    try:
        raise SystemExit(main())
    except (ValueError,KeyError,TypeError,OSError,RuntimeError) as exc:
        print(json.dumps({"status":"BLOCKED","reason":str(exc),"campaign_modified":False}),file=sys.stderr)
        raise SystemExit(2)
