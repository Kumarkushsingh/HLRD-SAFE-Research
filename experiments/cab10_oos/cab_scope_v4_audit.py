"""Read-only independent audit of CAB18 on the qualified v3 host; no model execution."""
import json, math, hashlib, sys
from pathlib import Path

def audit(run, engine, profile="CAB18"):
    sys.path.insert(0,str(engine/"src"))
    from hlrd_safe.coding.codegen_validator import validate_generated_code
    from hlrd_safe.coding.candidate_provenance import validate_bound_candidate
    from hlrd_safe.coding.code_fidelity_validator import validate_formulation_to_code_fidelity
    from hlrd_safe.approved.freeze_formulation import stable_json_sha256
    from hlrd_safe.solving.solution_validator import validate_solution_record
    from hlrd_safe.solving.solver_context import build_solver_context, make_json_safe
    r=lambda path:json.loads((run/path).read_text())
    sha=lambda path:hashlib.sha256((run/path).read_bytes()).hexdigest()
    result=r("run_result.json"); spec=r("run_spec.json"); art=Path("artifacts")
    def require(ok,message):
        if not ok:raise ValueError(message)
    require(result["run_id"]==run.name and result["instance_id"]==profile and result["scenario"]=="standard" and result["status"]=="PASS" and result["validated_feasible"] is True and result["solver_executed"] is True and result["final_semantic_status"]==result["final_structural_status"]=="PASS" and result["final_atomic_cvr_percent"]==0 and result["solution_validation_status"]=="PASS" and result["measured_live_evidence"] is True and spec["model_name"]=="gpt-6.2-sol","CAB18 result identity or scientific gates differ")
    ordinal=result["formulation_repairs"]
    form=r(art/(f"09_repaired_formulation_{ordinal}.json" if ordinal else "04_initial_formulation.json"))
    n=result["code_repairs"]; label=f"repair_{n}" if n else "initial"
    cp=art/"codegen"/label/"generated_solver.py"
    code=(run/cp).read_text(); mapping=r(cp.parent/"variable_constraint_map.json"); manifest=r(cp.parent/"codegen_manifest.json")
    report=r(art/f"14_code_validation_{label}.json")
    require(sha(cp)==result["generated_solver_sha256"]==result["post_validation_candidate_sha256"],"Accepted code bytes differ")
    require(validate_bound_candidate(report,generated_code=code,variable_constraint_map=mapping,expected_source=result["accepted_codegen_source"],expected_repair_ordinal=n)["status"]=="PASS","Candidate provenance failed")
    require(validate_generated_code(code,mapping)["status"]=="PASS","Native static recheck failed")
    require(validate_formulation_to_code_fidelity(form,code,mapping,manifest,stable_json_sha256(form))["status"]=="PASS","Native fidelity recheck failed")
    ctx=r(art/"strict_solver_ready_context.json"); rebuilt=build_solver_context(r(art/"02_strict_context.json"))
    require(make_json_safe(rebuilt)==ctx and set(ctx["candidate_hubs"])==set(ctx["N"])==set(range(1,11)),"Standard grounding is not unchanged H=N")
    execution=r(art/f"15_strict_solver_result_{label}.json"); cb=execution["container_result_binding"]
    def relative(path):
        # Native artifacts use absolute Mac paths; resolve within selected run.
        p=Path(str(path).split("/"+run.name+"/",1)[1]); require(not p.is_absolute() and ".." not in p.parts and (run/p).resolve().is_relative_to(run.resolve()),"Invalid artifact link"); return p
    cpath=relative(cb["path"]); src=relative(cb["generated_solver_path"]); container=r(cpath)
    require(sha(cpath)==result["container_result_sha256"]==cb["sha256"] and sha(src)==sha(cp)==cb["promoted_executable_sha256"]==cb["generated_solver_sha256"] and container["status"]=="PASS" and container["model_sha256"]==cb["model_sha256"] and cb["executable_identity_match"] and cb["model_identity_match"],"Container identity differs")
    base=cpath.parent.parent; model=r(base/"replay_input/model.json"); require(model==r(base/"validated_model.json") and hashlib.sha256(json.dumps(model,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()==container["model_sha256"],"Model identity differs")
    val=validate_solution_record(container,rebuilt)
    require(val["status"]=="PASS" and val["checks"]["post_solve_residuals"]["status"]=="PASS" and execution["solution_validation"]["status"]=="PASS","Native numerical residual recheck failed")
    obj=result["objective_value"]; require(all(math.isclose(obj,v,rel_tol=1e-9,abs_tol=1e-6) for v in (container["solution"]["objective_value"],execution["solution"]["objective_value"],sum(container["solution"]["objective_breakdown"].values()))),"Objective inconsistency")
    paths=[Path("run_result.json"),Path("run_spec.json"),Path("cab_binding.json"),Path("reviewer96_run.json"),cp,cp.parent/"variable_constraint_map.json",cp.parent/"codegen_manifest.json",art/f"14_code_validation_{label}.json",art/"strict_solver_ready_context.json",art/"02_strict_context.json",art/f"15_strict_solver_result_{label}.json",cpath,src,base/"replay_input/model.json",base/"validated_model.json",art/(f"09_repaired_formulation_{ordinal}.json" if ordinal else "04_initial_formulation.json")]
    return {"profile":profile,"scenario":"standard","run_id":run.name,"result_sha256":sha("run_result.json"),"code_sha256":sha(cp),"files":{str(p):sha(p) for p in paths}}

if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())))
