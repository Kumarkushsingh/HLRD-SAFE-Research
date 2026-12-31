"""Offline regression checks against the user's CAB package and real M2 archive."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import zipfile
from prepare import adapt, validate_cab, schedule, SYSTEMS, SCENARIOS

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cab", required=True, type=Path)
    p.add_argument("--controller-zip", required=True, type=Path)
    a = p.parse_args()
    b = validate_cab(a.cab)
    cells = schedule(b)
    assert len(cells) == 162
    for profile in b["profiles"]:
        for scenario in SCENARIOS:
            group = [{k: v for k, v in c.items() if k != "system"}
                     for c in cells if c["profile"] == profile and c["scenario"] == scenario]
            assert len(group) == len(SYSTEMS) and group[0] == group[1] == group[2]
    with zipfile.ZipFile(a.controller_zip) as z:
        bindings = json.loads(z.read("bindings.json"))
        # Inspect the actual authorized plan for the first retained controller case.
        plan_sha = bindings["cases"][0]["authorized_plan_sha256"]
        data = z.read("objects/" + plan_sha)
        assert hashlib.sha256(data).hexdigest() == plan_sha
        rows = {(r["instance"]["instance_id"], r["scenario"]): r
                for r in json.loads(data)["runs"]}
    tested = 0
    for cell in cells:
        if cell["system"] != "M2":
            continue
        src = rows["MH" + cell["profile"][3:], cell["scenario"]]
        before = copy.deepcopy(src)
        draft = adapt(src, "M2", cell, b, Path("/tmp/cab-inputs"))
        assert src == before
        for key in ("repair_budget", "solver_config", "shared_contract_identity",
                    "control_parameter_contract", "self_review_policy_version",
                    "model_name", "temperature", "provider_base_url",
                    "configuration", "recovery_allowed"):
            assert draft[key] == src[key], key
        assert draft["scenario_payload"]["failed_hubs"] == (
            [cell["failed_hub"]] if cell["failed_hub"] is not None else [])
        assert draft["scenario_payload"]["blocked_arcs"] == cell["blocked_arcs"]
        assert draft["instance"]["normal_reference_objective"] is None
        assert draft["metadata"]["execution_authorized"] is False
        assert draft["evidence_mode"] == "CAB_DRAFT_NOT_EXECUTABLE"
        assert "Maharashtra" not in draft["prompt"]
        assert "private_disruption_oracle_path" not in draft["metadata"]
        bad = copy.deepcopy(src)
        bad["solver_config"]["TimeLimit"] = 999
        try:
            adapt(bad, "M2", cell, b, Path("/tmp/cab-inputs"))
        except ValueError:
            pass
        else:
            raise AssertionError("Changed solver controls accepted")
        tested += 1
    assert tested == 54
    print("PASS: 72 qualified CAB references; 162 paired cells; 54 archived M2 template adaptations; changed solver settings rejected.")
    print("Scope: offline data/spec staging only, not live qualification or M0/M1 template execution.")

if __name__ == "__main__":
    main()
