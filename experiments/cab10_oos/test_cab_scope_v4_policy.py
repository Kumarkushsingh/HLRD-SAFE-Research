import unittest, json, tempfile
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
from cab_scope_v4_policy import install, FIELD, AUTHORITY

class Policy(unittest.TestCase):
    def test_scenario_scoped_generation_and_repairs(self):
        from hlrd_safe.coding import codegen_prompt_builder as gen, code_repair_agent as rep
        from cab_scope_v3_policy import FIELD as v3field
        for scenario in ("standard","hub_failure","route_blockage"):
            ctx={"N":[1,2,3],"candidate_hubs":[2,3] if scenario=="hub_failure" else [1,2,3],"p":2,
                 "scenario":{"failed_hubs":[1] if scenario=="hub_failure" else []}}
            with tempfile.TemporaryDirectory() as td, ExitStack() as st:
                pairs=((gen,"build_codegen_system_prompt","build_codegen_user_prompt"),
                       (rep,"build_code_repair_system_prompt","build_code_repair_user_prompt"))
                for module, sy, us in pairs:
                    st.enter_context(patch.object(module,sy,return_value="native"))
                    st.enter_context(patch.object(module,us,return_value='{"frozen_formulation_sha256":"same"}'))
                install(Path(td),ctx,scenario)
                for module, sy,us in pairs:
                    self.assertEqual(AUTHORITY in getattr(module,sy)(),scenario=="hub_failure")
                    payload=json.loads(getattr(module,us)())
                    self.assertIn(v3field,payload)
                    self.assertEqual(payload["frozen_formulation_sha256"],"same")
                    self.assertEqual(FIELD in payload,scenario=="hub_failure")
    def test_full_pair_native_gate(self):
        from hlrd_safe.coding.codegen_validator import check_complete_hub_pair_scope_implementation as check
        code='''def build():
    for k in N:
        for l in N:
            if k != l:
                constraints["hub_route_flow_assignment"].append(model.addConstr(gp.quicksum(f[k,l,pi] for pi in Pi_kl.get((k,l),[])) == gp.quicksum(y[i,j,k,l] for i,j in D)))
'''
        self.assertEqual(check(code)["status"],"PASS")
        self.assertEqual(check(code.replace("if k != l:","if k != l and Pi_kl.get((k,l),[]):"))["status"],"FAIL")
        self.assertEqual(check(code.replace("for i,j in D)","for i,j in D if k in candidate_hubs and l in candidate_hubs)"))["status"],"FAIL")

if __name__=="__main__":unittest.main()
