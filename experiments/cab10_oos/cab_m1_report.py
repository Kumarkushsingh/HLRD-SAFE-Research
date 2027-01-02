#!/usr/bin/env python3
"""M1-specific report: reuse the native report design, read saved evidence only."""
from __future__ import annotations
import argparse
import hashlib
import json
import subprocess
import uuid
from pathlib import Path

HERE=Path(__file__).resolve().parent

def require(ok,msg):
    if not ok:raise ValueError(msg)

def build_data(run,base):
    data,reader=base.collect(run)
    result=reader.json(run/"run_result.json")
    require(data["system"]=="M1" and result["configuration"]=="llm_plus_verification"
            and result["status"]=="PASS" and result["validated_feasible"] is True
            and result["code_validation_status"]=="PASS" and result["solution_validation_status"]=="PASS",
            "An accepted, completed M1 run is required")
    art=run/"artifacts"
    n=result["formulation_repairs"]
    require(type(n) is int and n>=0,"Recorded formulation repair count unavailable")
    def stages(i):
        sem=art/("05_initial_semantic_report.json" if i==0 else f"10_semantic_after_repair_{i}.json")
        struct=art/("06_initial_structural_report.json" if i==0 else f"11_structural_after_repair_{i}.json")
        metrics=art/("07_initial_verification_metrics.json" if i==0 else f"12_metrics_after_repair_{i}.json")
        form=art/("04_initial_formulation.json" if i==0 else f"09_repaired_formulation_{i}.json")
        s,t,m=map(reader.json,(sem,struct,metrics))
        raw=reader.bytes(form)
        ids=sorted(set(base.failed_ids(s)+base.failed_ids(t)+
            [str(x) for x in t.get("failed_invariants",[]) if isinstance(x,str)]))
        return {"formulation_path":str(form.relative_to(run)),
                "formulation_sha256":hashlib.sha256(raw).hexdigest(),
                "semantic_status":s["status"],"structural_status":t["status"],
                "atomic_cvr_percent":m.get("official_atomic_cvr"),
                "failed_check_ids":ids,
                "verification_artifacts":[str(p.relative_to(run)) for p in (sem,struct,metrics)]},raw
    epochs=[stages(i) for i in range(n+1)]
    final,form_bytes=epochs[-1]
    require(final["semantic_status"]==final["structural_status"]=="PASS",
            "Final formulation verification did not pass")
    formulation=json.loads(form_bytes)
    require(isinstance(formulation,dict) and "objective" in formulation and isinstance(formulation.get("constraints"),list),
            "Unexpected accepted formulation schema")
    require(base.private_fields(formulation)==formulation,"Credential-shaped field in formulation; raw export refused")
    require(data["final_formulation"]==base.private_fields(formulation),
            "Generic report and explicit final formulation disagree")
    data["modeling_configuration"]="M1 — LLM generation with automated verification and repair"
    data["final_formulation"]=formulation
    data["human_review"]={"mode":"Automated M1; human-in-the-loop formulation approval is not part of this configuration.",
                          "recorded_human_guided_repairs":result.get("human_guided_formulation_repairs"),
                          "recorded_human_decisions":data["human_review"]}
    data["repair_history"]["formulation"]=[
        {"iteration":i,"source":"retained M1 formulation and verification artifacts",
         "verification_before_repair":dict(epochs[i-1][0],failed_checks=epochs[i-1][0]["failed_check_ids"]),
         "verification_after_repair":epochs[i][0]}
        for i in range(1,n+1)]
    # Capture the actual executed source by hash, not by the last filename.
    expected=result["generated_solver_sha256"]
    codes=[c for c in data["code_candidates"] if c["role"]=="EXECUTED_ACCEPTED_CANDIDATE" and c["sha256"]==expected]
    canonical=[c for c in codes if c["path"].startswith("artifacts/codegen/") and c["path"].endswith("/generated_solver.py")]
    require(canonical,"Cannot identify accepted generated solver")
    # Multiple retained copies can share the identical accepted hash.
    selected=sorted(canonical,key=lambda c:c["path"])[-1]
    solver_bytes=reader.bytes(run/selected["path"])
    require(hashlib.sha256(solver_bytes).hexdigest()==expected,"Accepted source hash mismatch")
    identity=result["solver_result_identity"]
    require(identity["promoted_executable_sha256"]==identity["container_executable_sha256"]==expected,
            "Executed code identity differs")
    jobs=[j for j in (art/"container_execution").glob("named_*")
          if (j/"replay_out/container_result.json").is_file() and
          hashlib.sha256(reader.bytes(j/"replay_out/container_result.json")).hexdigest()==identity["container_result_sha256"]]
    require(len(jobs)==1,"Ambiguous executed native result")
    native=reader.json(jobs[0]/"native_result.json")
    config=reader.json(jobs[0]/"source_input/solver_config.json")
    require(native["model_sha256"]==identity["model_sha256"],"Native model identity differs")
    data["solver"]["trusted_base_settings"]=config
    precision=native.get("cab_trusted_solver_precision")
    data["solver"]["trusted_precision_settings"]=precision if precision is not None else "Not recorded in this run"
    data["validation"].update(initial_atomic_cvr_percent=result.get("initial_atomic_cvr_percent"),
                              final_atomic_cvr_percent=result.get("final_atomic_cvr_percent"))
    data["solver"]["reference_objective"]=result.get("reference_objective")
    reference,objective=result.get("reference_objective"),result.get("objective_value")
    data["solver"]["absolute_reference_incumbent_deviation_percent"]=(
        abs(objective-reference)/abs(reference)*100 if base.number(reference) and reference and base.number(objective) else None)
    for i,record in enumerate(data["repair_history"]["code"],1):
        if not isinstance(record,dict):continue
        trigger=record.get("failure_classification") or {}
        static=art/f"14_code_validation_repair_{i}.json"
        candidate=art/"codegen"/f"repair_{i}"/"generated_solver.py"
        if static.is_file() and candidate.is_file():
            report=reader.json(static)
            digest=hashlib.sha256(reader.bytes(candidate)).hexdigest()
            record["candidate_identity"]={"generated_solver_sha256":digest}
            record["repair_progress"]={"targeted_failed_checks":trigger.get("evidence") or [],
                "remaining_targeted_checks":report.get("failed_checks",[])}
            record["saved_static_validation_status"]=report.get("status")
    data["attempt_summary"]=base.attempt_summary(result,data["repair_history"],data["retained_reports"],data["code_candidates"])
    for row in data["attempt_summary"]:
        if row["attempt"]=="Formulation initial":
            row["failed_checks"]=epochs[0][0]["failed_check_ids"]
    data["provenance"]["accepted_formulation"]={**final,"export_file":"ACCEPTED_FORMULATION.json"}
    data["provenance"]["accepted_solver"]={"source_path":selected["path"],"sha256":expected,"export_file":"ACCEPTED_SOLVER.py"}
    data["provenance"]["input_files"]=dict(reader.inventory)
    reader.verify()
    return data,reader,form_bytes,solver_bytes

def render(run,base,output,*,pdf_engine="docker",open_view=False):
    data,reader,form,code=build_data(run,base)
    output.mkdir(parents=True,exist_ok=False)
    summary=base.render_sources(data,output)
    (output/"ACCEPTED_FORMULATION.json").write_bytes(form)
    (output/"ACCEPTED_SOLVER.py").write_bytes(code)
    texfile=output/"FINAL_RUN_REPORT.tex"
    tex=texfile.read_text()
    old="HLRD-SAFE Final Run Report"
    require(tex.count(old)==1,"Unexpected report title")
    tex=tex.replace(old,"M1 Final Run Report",1)
    tex=tex.replace(r"\section{Human decisions and questionnaire receipts}",r"\section{Automation and review mode}")
    tex=tex.replace(r"\textbf{Outcome: }",base.tex("LLM generation with automated verification and repair (M1)")+r"\par"+r"\textbf{Outcome: }",1)
    texfile.write_text(tex)
    (output/"README.md").write_text("# M1 Final Run Report\n\n"+data["scope"]+
        "\n\nFINAL_RUN_REPORT.pdf follows the original report design. ACCEPTED_FORMULATION.json and ACCEPTED_SOLVER.py are exact saved source bytes, with hashes in FINAL_RUN_REPORT.json. No human approval gate is part of M1.\n")
    try:compiled=base.compile_pdf(output,pdf_engine)
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        compiled={"status":"UNAVAILABLE","reason":str(exc)}
    reader.verify()
    results={"status":"M1_REPORT_CREATED","run_id":run.name,"system":"M1","run_status":data["status"],
             "output_dir":str(output),"pdf":str(output/"FINAL_RUN_REPORT.pdf") if compiled["status"]=="COMPILED" else None,
             "compilation":compiled,"cost_reconciliation":(data["decisions"] or {}).get("cost_reconciliation",{}).get("status"),
             "provider_calls":0,"solver_runs":0,"original_run_modified":False,"summary":summary,
             "accepted_formulation":str(output/"ACCEPTED_FORMULATION.json"),"accepted_solver":str(output/"ACCEPTED_SOLVER.py"),
             "input_files":dict(reader.inventory),"outputs":{p.name:base.l.sha(p) for p in output.iterdir() if p.is_file()}}
    base.l.write_new(output/"REPORT_MANIFEST.json",results)
    if open_view and results["pdf"]:
        from reviewer96.questionnaire import open_pdf
        open_pdf(Path(results["pdf"]))
    return {k:v for k,v in results.items() if k not in ("input_files","outputs")}

def main():
    import cab_gpt62_scope_v6 as v6
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir",type=Path,required=True)
    parser.add_argument("--pdf-engine",choices=("docker","local"),default="docker")
    parser.add_argument("--open",action="store_true")
    args=parser.parse_args()
    with v6.isolated() as c:
        from reviewer96 import final_report as base
        run,ident=c.l.checked_run(args.run_dir)
        require(ident["system"]=="M1","Only M1 is supported")
        out=c.l.WORK/"reports"/(run.name+"_M1_"+uuid.uuid4().hex[:8])
        print(json.dumps(render(run,base,out,pdf_engine=args.pdf_engine,open_view=args.open),indent=2))
    return 0

if __name__=="__main__":
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,TypeError,RuntimeError,subprocess.SubprocessError) as exc:
        print(json.dumps({"status":"BLOCKED","reason":str(exc)}))
        raise SystemExit(2)
