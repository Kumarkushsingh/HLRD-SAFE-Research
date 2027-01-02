"""Read-only proof of retained native accepted solutions; no LLM or solver."""
import hashlib,json,sys
from pathlib import Path

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def require(ok,msg):
    if not ok:raise ValueError(msg)

def audit(engine,work,records):
    sys.path.insert(0,str(engine/"src"))
    from hlrd_safe.security.linear_handoff import validate_model,digest,load_bounded
    from hlrd_safe.security.named_native_runner import verify_extracted_result
    from hlrd_safe.security.sandbox_worker import _decode_json_transport
    from hlrd_safe.solving.solution_validator import validate_solution_record
    out=[]
    for record in records:
        run=work/"runs"/record["run_id"]
        result=read(run/"run_result.json")
        require(sha(run/"run_result.json")==record["result_sha256"] and result["validated_feasible"] is True
                and result["solution_validation_status"]=="PASS" and result["status"]=="PASS"
                and result["configuration"]=="llm_plus_verification", "Retained result changed: "+run.name)
        ident=result["solver_result_identity"]
        matches=[j for j in (run/"artifacts/container_execution").glob("named_*")
                 if (j/"replay_out/container_result.json").is_file() and
                 sha(j/"replay_out/container_result.json")==ident["container_result_sha256"]]
        require(len(matches)==1,"Ambiguous retained native input: "+run.name)
        job=matches[0]
        generated=job/"source_input/generated_solver.py"
        require(sha(generated)==ident["promoted_executable_sha256"]==ident["container_executable_sha256"],
                "Retained executable mismatch: "+run.name)
        data=validate_model(load_bounded(job/"validated_model.json"))
        native=load_bounded(job/"native_result.json")
        extracted=load_bounded(job/"replay_out/container_result.json")
        handoff=load_bounded(job/"handoff_result.json")
        require(digest(data)==ident["model_sha256"]==native["model_sha256"]==extracted["model_sha256"] and
                handoff["solution"]==extracted["solution"],"Retained model/extraction mismatch: "+run.name)
        verify_extracted_result(extracted,native)
        require(sha(job/"source_input/solver_context.json")==sha(job/"replay_input/solver_context.json"),
                "Retained context mismatch: "+run.name)
        context=_decode_json_transport(load_bounded(job/"source_input/solver_context.json"))
        report=validate_solution_record(handoff,context)
        require(report["status"]=="PASS" and handoff["solution"]["objective_value"]==result["objective_value"],
                "Retained independent validation mismatch: "+run.name)
        names=[run/n for n in ("run_result.json","cab_binding.json","reviewer96_run.json","run_spec.json","source_spec_template.json")]
        names += [job/n for n in ("source_input/generated_solver.py","source_input/solver_context.json",
                "source_input/solver_config.json","validated_model.json","native_result.json",
                "replay_out/container_result.json","replay_input/solver_context.json","handoff_result.json")]
        out.append({"profile":record["profile"],"scenario":record["scenario"],"run_id":run.name,
                    "source_workspace":work.name,"result_sha256":record["result_sha256"],
                    "files":{str(n.relative_to(run)):sha(n) for n in names}})
    return out

if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1]),Path(sys.argv[2]),json.loads(Path(sys.argv[3]).read_text()))))
