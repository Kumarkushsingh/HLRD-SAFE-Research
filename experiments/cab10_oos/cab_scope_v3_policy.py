"""CAB-only explicit executable-grounding authority; no verifier bypass or solver injection."""
from __future__ import annotations
import hashlib
import json
from functools import wraps
from pathlib import Path

VERSION = "cab_candidate_hub_grounding_authority_v3"
FIELD = "cab_grounded_hub_domain_contract"
SYSTEM_AUTHORITY = (
    "\n\nCAB executable-grounding authority (applies to generation and repair): "
    "The frozen symbolic formulation AND the verified instance domain jointly "
    "specify the grounded executable problem. The existing public grounding "
    "implementation contract is authoritative for candidate-hub domain restrictions "
    "only. Implement those restrictions as explicit zero constraints even if the "
    "frozen symbolic constraint list lacks a separate eligibility row. These rows "
    "encode the already-grounded eligibility domain, not new valid inequalities, "
    "new assumptions, or a change to the frozen symbolic formulation or its hash. "
    "The CAB grounded hub-domain contract in the user object records that authority. "
    "Do not escalate merely because the symbolic hub-count uses N or a separate "
    "eligibility row is absent. Do escalate actual contradictions, absent grounding, "
    "or other undefined mathematics; never assume H=N or change any other constraint."
)

def scope_contract(context: dict, scenario: str) -> dict:
    """Certify only public solver context; do not use reference solutions or infer H."""
    n, h, p = context["N"], context["candidate_hubs"], context["p"]
    if any(not isinstance(v, (list, tuple)) or not v or
           any(type(x) is not int for x in v) or len(set(v)) != len(v)
           for v in (n, h)):
        raise ValueError("Invalid or duplicate grounded node identifiers")
    if not set(h) <= set(n) or type(p) is not int or not 1 <= p <= len(h):
        raise ValueError("Inconsistent grounded candidate-hub domain or hub count")
    raw_scenario = context["scenario"]
    if not isinstance(raw_scenario, dict):
        raise ValueError("Missing verified scenario")
    failed = raw_scenario.get("failed_hubs")
    if not isinstance(failed, (list, tuple)) or any(type(x) is not int for x in failed):
        raise ValueError("Missing or invalid verified failed-hub list")
    if scenario not in ("standard", "hub_failure", "route_blockage"):
        raise ValueError("Unknown CAB scenario")
    if not set(failed) <= set(n) or set(failed) & set(h):
        raise ValueError("Failed hub remains eligible or is unknown")
    if scenario == "hub_failure":
        if len(failed) != 1 or set(h) != set(n) - set(failed):
            raise ValueError("Hub-failure scope does not match frozen single-hub exclusion")
    elif failed or set(h) != set(n):
        raise ValueError("Unexpected candidate-hub exclusion for this CAB scenario")
    return {
        "version": VERSION, "source": "verified_solver_context",
        "scenario": scenario, "N": list(n), "candidate_hubs": list(h),
        "p": p, "failed_hubs": list(failed),
        "non_candidate_hubs": sorted(set(n) - set(h)),
        "symbolic_formulation_hash_unchanged": True,
        "authority": "existing_public_grounding_implementation_contract",
        "grounded_domain": "x[i,k]=0 for i in N and k in N minus candidate_hubs; includes x[k,k]=0",
        "hub_count": "sum of x[k,k] over candidate_hubs equals p",
        "equivalence": "sum over N equals sum over candidate_hubs on the grounded domain; when the complement is empty the zero rows are vacuous",
        "implementation_requirements": [
            "Read N, candidate_hubs and p from verified context; do not hard-code the listed values or default to all nodes.",
            "Construct non_candidate_hubs = set(N) - set(candidate_hubs) explicitly.",
            "Use a direct generator over candidate_hubs for the hub-count sum, not a wrapper such as dict.fromkeys(candidate_hubs).",
            "Emit explicit executable x[k,k] == 0 and x[i,k] == 0 rows for k in non_candidate_hubs and i in N, even when the loop has zero iterations.",
            "Record candidate_hub_eligibility in variable_constraint_map.constraints, describing the selection and both zero rows as verified-domain enforcement.",
            "Retain every frozen formulation identity, all other mathematics, hash, route data, bounds and solver interface. No new decision variables, objective changes, or unapproved restrictions.",
            "Never require candidate_hubs == N at runtime; enforce the verified domain and fail closed on missing or inconsistent data."
        ],
        "escalation_rule": "Escalate genuine inconsistent grounding or undefined mathematics, not the absence of a separate symbolic eligibility row or the N versus H hub-count notation.",
    }

def clarify(prompt: str, contract: dict) -> str:
    data = json.loads(prompt)
    if not isinstance(data, dict):
        raise ValueError("Expected native coding prompt JSON object")
    # Confirm that a supplied public interface agrees with the bound context.
    if "verified_data_interface" in data:
        interface = data["verified_data_interface"]
        for key in ("N", "candidate_hubs"):
            values = interface.get(key, (interface.get("sets") or {}).get(key))
            if not isinstance(values, (list, tuple)) or len(values) != len(contract[key]) or set(values) != set(contract[key]):
                raise ValueError("Coding prompt differs from bound grounded " + key)
        if interface.get("p") != contract["p"]:
            raise ValueError("Coding prompt differs from bound p")
    if FIELD in data:
        if data[FIELD] != contract:
            raise ValueError("Conflicting CAB grounding authority")
        return prompt
    end = len(prompt.rstrip()) - 1
    if end < 0 or prompt[end] != "}":
        raise ValueError("Expected JSON object terminator")
    return prompt[:end] + ("," if data else "") + json.dumps(FIELD) + ":" + json.dumps(contract, ensure_ascii=False) + prompt[end:]

def install(run_dir: Path | None, context: dict, scenario: str):
    """Wrap both stages at system and user level, in the isolated CAB process."""
    from hlrd_safe.coding import codegen_prompt_builder as generation
    from hlrd_safe.coding import code_repair_agent as repair
    contract = scope_contract(context, scenario)

    def wrap(original, stage, role):
        @wraps(original)
        def wrapped(*args, **kwargs):
            before = original(*args, **kwargs)
            after = (before + SYSTEM_AUTHORITY if role == "system"
                     else clarify(before, contract))
            if run_dir is not None:
                path = run_dir / "artifacts" / "cab_grounding_authority_receipts.jsonl"
                path.parent.mkdir(parents=True, exist_ok=True)
                record = {
                    "policy": VERSION, "stage": stage, "role": role,
                    "original_prompt_sha256": hashlib.sha256(before.encode()).hexdigest(),
                    "clarified_prompt_sha256": hashlib.sha256(after.encode()).hexdigest(),
                    "domain_contract_sha256": hashlib.sha256(json.dumps(contract, sort_keys=True).encode()).hexdigest(),
                    "symbolic_formulation_changed": False,
                    "native_validation_policy_changed": False,
                }
                with path.open("a", encoding="utf-8") as out:
                    out.write(json.dumps(record, sort_keys=True) + "\n")
            return after
        return wrapped
    for module, stage, system, user in (
        (generation, "coding_generation", "build_codegen_system_prompt", "build_codegen_user_prompt"),
        (repair, "coding_repair", "build_code_repair_system_prompt", "build_code_repair_user_prompt"),
    ):
        for role, name in (("system", system), ("user", user)):
            setattr(module, name, wrap(getattr(module, name), stage, role))
