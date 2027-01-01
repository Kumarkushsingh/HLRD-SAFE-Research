"""Prospective CAB-only route-arc representation adapter (no mathematical repair)."""
from __future__ import annotations

import copy
import json
from functools import wraps

VERSION = "cab_route_arc_representation_v1"
SOURCE_SCOPE = ["pi in Pi", "(a,b) in route_arcs(pi)"]
TARGET_SCOPE = ["pi in Pi", "(a,b) in A(pi)"]
LABELS = {"shared_baseline_initial", "shared_baseline_repair"}


def normalize(formulation, contract):
    """Reuse the archived normalizer's proof gates; accept only one exact alias.

    No other normalizer transformations are imported into this baseline.
    The native verifier still evaluates every check, including negative cases.
    """
    from hlrd_safe.formulation.representation_normalizer import (
        normalize_public_contract_representation,
    )
    if not isinstance(formulation, dict) or not isinstance(contract, dict):
        return formulation
    constraints = formulation.get("constraints")
    if not isinstance(constraints, list):
        return formulation
    result = copy.deepcopy(formulation)
    proposed = normalize_public_contract_representation(
        copy.deepcopy(formulation), formulation_package=contract)
    candidates = proposed.get("constraints", [])
    if len(candidates) != len(constraints):
        return formulation
    events = []
    for old, new, out in zip(constraints, candidates, result["constraints"]):
        if (not isinstance(old, dict) or not isinstance(new, dict)
                or old.get("family") != "arc_wise_route_capacity"
                or old.get("indices") != SOURCE_SCOPE
                or old.get("conditions") != []
                or new.get("indices") != TARGET_SCOPE
                or {k:v for k,v in old.items() if k != "indices"}
                   != {k:v for k,v in new.items() if k != "indices"}):
            continue
        out["indices"] = list(TARGET_SCOPE)
        events.append({"policy": VERSION, "constraint_id": old["id"],
                       "before": SOURCE_SCOPE.copy(), "after": TARGET_SCOPE.copy(),
                       "mathematical_content_changed": False,
                       "authority": "archived_public_contract_normalizer"})
    if not events:
        return formulation
    metadata = result.setdefault("generation_metadata", {})
    if not isinstance(metadata, dict):
        return formulation
    previous = metadata.get("cab_representation_normalizations", [])
    if not isinstance(previous, list):
        return formulation
    metadata["cab_representation_normalizations"] = previous + events
    return result


def install():
    """Process-local adapter for freshly generated shared-contract baselines.

    The native transport saves the received raw response before this step.
    M2 already receives its formulation package through the native agent.
    """
    from hlrd_safe.experiments import baseline_agents as b
    original = b.complete_formulation_with_transport_recovery
    @wraps(original)
    def wrapped(*args, **kwargs):
        result = original(*args, **kwargs)
        if kwargs.get("transport_label") not in LABELS:
            return result
        # Native prompt consists of one JSON object plus transport instructions.
        prompt, _ = json.JSONDecoder().raw_decode(kwargs["user_prompt"].lstrip())
        contract = prompt["experiment_b_shared_contract"]
        return normalize(result, contract)
    b.complete_formulation_with_transport_recovery = wrapped
    return original
