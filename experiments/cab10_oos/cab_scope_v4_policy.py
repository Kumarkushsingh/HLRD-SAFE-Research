"""CAB-only executable representation clarification; never modifies generated code."""
from __future__ import annotations
import hashlib
import json
from functools import wraps
from cab_scope_v3_policy import install as install_v3, scope_contract

FIELD = "cab_full_node_flow_representation"
AUTHORITY = """
CAB hub-failure executable representation (generation AND repair):
Use the same full-node, zero-extended encoding as the archived HLRD execution
contract. A symbolic reference to an excluded hub denotes zero, not additional
allowed freight or capacity. Preserve the frozen formulation hash and all
eligible-hub constraints; the executable extension is mathematically equivalent.
Instantiate x over N x N and nonnegative y over D x N x N, including diagonal
hub pairs. Enforce x[k,k]=0 and x[i,k]=0 for all excluded hubs k and all i in N.
For every OD pair and every k in N, impose the full marginal
sum_l_in_N y[i,j,k,l] = w[i,j]*x[i,k]; for every l in N impose
sum_k_in_N y[i,j,k,l] = w[i,j]*x[j,l]. Nonnegativity forces excluded y entries
to zero, including diagonal entries. Do not omit those zero marginals or add
explicitly unconstrained y entries.
For every distinct ordered k,l in N, use the direct unfiltered equality
gp.quicksum(f[k,l,pi] for pi in Pi_kl.get((k,l), [])) ==
gp.quicksum(y[i,j,k,l] for i,j in D).
No candidate-hub filters in this OD sum, no skipping empty Pi_kl pairs; diagonal
hub pairs remain excluded only from inter-hub route flow. Keep f restricted to
the verified route incidence, and preserve access, vehicle, arc, cost, bounds,
and all other grounded constraints. This is zero-extension of the already
approved eligible-hub representation, not a new mathematical decision.
Do not escalate merely because the symbolic formulation uses eligible hub
columns or zero-by-convention variables; escalate actual inconsistency.
"""

def install(run_dir, context, scenario):
    install_v3(run_dir, context, scenario)
    if scenario != "hub_failure":
        return
    domain = scope_contract(context, scenario)
    contract = {"version":"cab_mh_full_node_zero_extension_v4",
                "grounding":domain, "representation":AUTHORITY.strip(),
                "frozen_formulation_changed":False, "native_gates_changed":False}
    from hlrd_safe.coding import codegen_prompt_builder as gen, code_repair_agent as rep
    def wrapper(fn, stage, role):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            before = fn(*args, **kwargs)
            if role == "system":
                after = before + "\n" + AUTHORITY
            else:
                payload = json.loads(before)
                if not isinstance(payload,dict) or FIELD in payload:
                    raise ValueError("Unexpected coding prompt representation")
                end = len(before.rstrip()) - 1
                if before[end] != "}":
                    raise ValueError("Expected JSON coding prompt")
                after = before[:end] + ("," if payload else "") + json.dumps(FIELD) + ":" + json.dumps(contract) + before[end:]
            if run_dir is not None:
                path = run_dir/"artifacts"/"cab_full_node_prompt_receipts.jsonl"
                path.parent.mkdir(parents=True,exist_ok=True)
                with path.open("a",encoding="utf-8") as f:
                    f.write(json.dumps({"stage":stage,"role":role,
                        "before_sha256":hashlib.sha256(before.encode()).hexdigest(),
                        "after_sha256":hashlib.sha256(after.encode()).hexdigest(),
                        "native_gates_changed":False})+"\n")
            return after
        return wrapped
    for mod, stage, sy, us in ((gen,"generation","build_codegen_system_prompt","build_codegen_user_prompt"),
                               (rep,"repair","build_code_repair_system_prompt","build_code_repair_user_prompt")):
        for name,role in ((sy,"system"),(us,"user")):
            setattr(mod,name,wrapper(getattr(mod,name),stage,role))
