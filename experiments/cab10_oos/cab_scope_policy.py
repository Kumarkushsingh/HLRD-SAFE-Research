"""CAB-only public clarification of existing candidate-hub implementation contract."""
from __future__ import annotations

import hashlib
import json
from functools import wraps
from pathlib import Path

VERSION = "cab_candidate_hub_scope_clarification_v2"
FIELD = "cab_grounded_candidate_hub_scope_clarification"
CLARIFICATION = (
    "The existing candidate-hub enforcement rule is a verified-context implementation "
    "of the frozen model, not permission to change its mathematics. Let H denote the "
    "candidate_hubs set read from verified context. When H=N, summing over H or N is "
    "identical, and the constraints for N minus H are vacuous. When verified scenario "
    "grounding requires H to be a proper subset of N, all x[i,k] for k outside H "
    "(including x[k,k]) are fixed to zero by that existing grounding restriction; "
    "the sum over N then equals the sum over H on the grounded feasible set. "
    "Implement the existing candidate-hub enforcement and traceability requirements "
    "even when N minus H is empty; do not omit them or require H=N. "
    "This does not authorize new restrictions, objective changes, new variables, "
    "new data, additional valid inequalities, or modified formulation hashes. "
    "Do not escalate solely because the existing symbolic hub-count row sums over N "
    "while the existing grounded implementation contract uses H. "
    "Escalate genuine inconsistencies or missing verified candidate-hub data."
)


def clarify(prompt: str) -> str:
    """Append one public explanation to the native JSON without changing other fields."""
    data = json.loads(prompt)
    if not isinstance(data, dict):
        raise ValueError("Expected native code-generation prompt object")
    entry = {"version": VERSION, "explanation": CLARIFICATION}
    if FIELD in data:
        if data[FIELD] != entry:
            raise ValueError("Unexpected candidate-hub clarification")
        return prompt
    # Keep the native serialized prompt byte-for-byte except the final closing
    # brace. Preserve its whitespace, numeric spellings and large data payload.
    end = len(prompt.rstrip()) - 1
    if end < 0 or prompt[end] != "}":
        raise ValueError("Expected native JSON object terminator")
    separator = "," if data else ""
    return (prompt[:end] + separator + json.dumps(FIELD) + ":" +
            json.dumps(entry, ensure_ascii=False) + prompt[end:])


def install(run_dir: Path | None = None):
    """Patch only native bounded coding/repair user-prompt builders in this process."""
    from hlrd_safe.coding import codegen_prompt_builder as generation
    from hlrd_safe.coding import code_repair_agent as repair

    def wrap(original, stage):
        @wraps(original)
        def wrapped(*args, **kwargs):
            before = original(*args, **kwargs)
            after = clarify(before)
            if run_dir is not None:
                evidence = run_dir / "artifacts" / "cab_candidate_hub_prompt_receipts.jsonl"
                evidence.parent.mkdir(parents=True, exist_ok=True)
                record = {"policy": VERSION, "stage": stage,
                          "original_prompt_sha256": hashlib.sha256(before.encode()).hexdigest(),
                          "clarified_prompt_sha256": hashlib.sha256(after.encode()).hexdigest(),
                          "added_field": FIELD,
                          "mathematical_content_changed": False}
                with evidence.open("a", encoding="utf-8") as out:
                    out.write(json.dumps(record, sort_keys=True) + "\n")
            return after
        return wrapped

    original_generation = generation.build_codegen_user_prompt
    original_repair = repair.build_code_repair_user_prompt
    generation.build_codegen_user_prompt = wrap(original_generation, "coding_generation")
    repair.build_code_repair_user_prompt = wrap(original_repair, "coding_repair")
    return original_generation, original_repair
