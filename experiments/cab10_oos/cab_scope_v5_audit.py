"""Recheck retained code against the exact prospective validator, read-only."""
import hashlib, json, sys
from pathlib import Path
from cab_scope_v5_policy import install_sources, require

def audit(engine, root, entries):
    hook = install_sources(engine, "M1")
    sys.path.insert(0,str(engine/"src"))
    from hlrd_safe.coding.codegen_validator import validate_generated_code
    require(len(entries)==18 and {e["profile"] for e in entries}=={f"CAB{i}" for i in range(1,19)},
            "Incomplete retained cases")
    for e in entries:
        run=root/e["source_workspace"]/"runs"/e["run_id"]
        result=json.loads((run/"run_result.json").read_text())
        label=f'repair_{result["code_repairs"]}' if result["code_repairs"] else "initial"
        candidate=run/"artifacts/codegen"/label
        code=(candidate/"generated_solver.py").read_bytes()
        require(hashlib.sha256(code).hexdigest()==e["code_sha256"],"Retained code changed")
        mapping=json.loads((candidate/"variable_constraint_map.json").read_text())
        report=validate_generated_code(code.decode(),mapping)
        require(report["status"]=="PASS", f'{e["profile"]}: revised static validation failed')
    return {"status":"PASS","rechecked":18,"validation_only":True}

if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1]),Path(sys.argv[2]),json.loads(Path(sys.argv[3]).read_text())["runs"])))
