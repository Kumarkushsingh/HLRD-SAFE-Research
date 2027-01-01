"""Offline shared contract checks. No LLM, solver, or campaign calls."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
from cab_scope_v3_policy import FIELD, scope_contract, clarify, install, SYSTEM_AUTHORITY

def ctx(failed=()):
    return {"N":[1,2,3], "candidate_hubs":[i for i in (1,2,3) if i not in failed],
            "p":2,"scenario":{"failed_hubs":list(failed)}}

class ScopeTests(unittest.TestCase):
    def test_standard_and_disrupted_domain_equivalence(self):
        for scenario, failed in (("standard",()),("route_blockage",()),("hub_failure",(2,))):
            c=scope_contract(ctx(failed),scenario)
            self.assertEqual(c["non_candidate_hubs"],list(failed))
            for bits in range(8):
                x={k:(bits>>(k-1))&1 for k in c["N"]}
                if all(x[k]==0 for k in c["non_candidate_hubs"]):
                    self.assertEqual(sum(x.values()),sum(x[k] for k in c["candidate_hubs"]))
    def test_invalid_grounding_fails_closed(self):
        for h in ([1,2,3], [1,1], [1,4], [], [1]):
            bad=ctx((2,));bad["candidate_hubs"]=h
            with self.assertRaises(ValueError):scope_contract(bad,"hub_failure")
        with self.assertRaises(KeyError):scope_contract({"N":[1,2]},"standard")
    def test_preserve_frozen_prompt_and_hash(self):
        c=scope_contract(ctx(),"standard")
        d={"frozen_formulation":{"constraints":[{"expression":"sum over N"}]},
           "frozen_formulation_sha256":"unchanged",
           "verified_data_interface":{"sets":{"N":[1,2,3]},"candidate_hubs":[1,2,3],"p":2}}
        raw=json.dumps(d,indent=2)
        amended=clarify(raw,c)
        a=json.loads(amended)
        self.assertEqual(a.pop(FIELD),c)
        self.assertEqual(a,d)
        self.assertEqual(clarify(amended,c),amended)
        d["verified_data_interface"]["candidate_hubs"]=[2,3]
        with self.assertRaises(ValueError):clarify(json.dumps(d),c)
    def test_both_system_and_user_prompts(self):
        from hlrd_safe.coding import codegen_prompt_builder as gen
        from hlrd_safe.coding import code_repair_agent as rep
        with tempfile.TemporaryDirectory() as td, ExitStack() as stack:
            pairs=((gen,"build_codegen_system_prompt","build_codegen_user_prompt"),
                   (rep,"build_code_repair_system_prompt","build_code_repair_user_prompt"))
            for mod,sysname,user in pairs:
                stack.enter_context(patch.object(mod,sysname,return_value="native system"))
                stack.enter_context(patch.object(mod,user,return_value='{"frozen_formulation":{}}'))
            install(Path(td),ctx((2,)),"hub_failure")
            for mod,sysname,user in pairs:
                self.assertEqual(getattr(mod,sysname)(),"native system"+SYSTEM_AUTHORITY)
                self.assertEqual(json.loads(getattr(mod,user)())[FIELD]["non_candidate_hubs"],[2])
            receipts=[json.loads(line) for line in (Path(td)/"artifacts/cab_grounding_authority_receipts.jsonl").read_text().splitlines()]
            self.assertEqual(len(receipts),4)
            self.assertTrue(all(not x["native_validation_policy_changed"] for x in receipts))
    def test_existing_native_validator_accepts_explicit_grounded_domain(self):
        from hlrd_safe.coding.codegen_validator import check_candidate_hub_eligibility_implementation, check_scenario_grounding_overrides
        # Isolated syntax fixture, NOT a candidate solver or an experiment.
        code='''def build(context, model, x, gp):
    N = context["N"]
    candidate_hubs = context["candidate_hubs"]
    if not candidate_hubs:
        raise ValueError("missing hubs")
    p = context["p"]
    route_arcs = context["route_arcs"]
    non_candidate_hubs = set(N) - set(candidate_hubs)
    model.addConstr(gp.quicksum(x[k,k] for k in candidate_hubs) == p)
    for k in non_candidate_hubs:
        model.addConstr(x[k,k] == 0)
        for i in N:
            model.addConstr(x[i,k] == 0)
    return route_arcs
'''
        mapping={"constraints":{"candidate_hub_eligibility":"candidate hubs and non-candidate opening and assignment zero"}}
        report=check_candidate_hub_eligibility_implementation(code,mapping)
        self.assertEqual(report["status"],"PASS",report)
        report=check_scenario_grounding_overrides(code)
        self.assertEqual(report["status"],"PASS",report)
        invalid=code.replace("model.addConstr(x[i,k] == 0)","pass")
        self.assertEqual(check_candidate_hub_eligibility_implementation(invalid,mapping)["status"],"FAIL")

if __name__ == "__main__": unittest.main()
