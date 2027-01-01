import json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from cab_scope_v5_policy import clarify_draft, OLD, NEW, _repaired_evidence, _is_escalation, install_accounting

class PolicyTests(unittest.TestCase):
    def test_standard_unchanged(self):
        d={"scenario":"standard","prompt":"strict"}
        self.assertIs(clarify_draft(d),d)
    def test_disrupted_both_only_prompt(self):
        for scenario in ("hub_failure","route_blockage"):
            d={"scenario":scenario,"primary_access_policy":"recovery","recovery_allowed":False,
               "prompt":"preserved "+OLD,"budget":2}
            n=clarify_draft(d)
            self.assertEqual(n,dict(d,prompt="preserved "+NEW))
            with self.assertRaises(ValueError):clarify_draft(dict(d,recovery_allowed=True))
    def test_repair_and_escalation(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp); art=run/"artifacts"; art.mkdir()
            def put(name,value): (art/name).write_text(json.dumps(value))
            for name in ("10_semantic_after_repair_1.json","11_structural_after_repair_1.json"):
                put(name,{"status":"PASS"})
            put("09_repaired_formulation_1.json",{})
            put("12_metrics_after_repair_1.json",{"semantic_status":"PASS","structural_status":"PASS",
                "official_atomic_cvr":0.0,"atomic_coverage_complete":True})
            put("12_metrics_after_repair_2.json",{"official_atomic_cvr":100}) # incomplete
            old={"semantic_status":"PASS","structural_status":"FAIL","cvr":4.84,
                 "formulation_repairs":1,"codegen_active_failed_check_ids":[]}
            case=SimpleNamespace(_recover_failure_cvr=lambda **k:(k["metrics"]["official_atomic_cvr"],True,"native"),
                _failed_formulation_atomic_check_ids=lambda r:[],
                recover_partial_verification_evidence=lambda r:dict(old),
                _classify_case_executor_failure=lambda r:"invalid_code")
            self.assertEqual(_repaired_evidence(case,run,old)["cvr"],0)
            self.assertEqual(_repaired_evidence(case,run,dict(old,state_path="authoritative"))["cvr"],4.84)
            candidate=art/"codegen/initial";candidate.mkdir(parents=True)
            (candidate/"generated_solver.py").write_text("")
            manifest={"status":"GROUNDING_ESCALATION_REQUIRED","artifacts_generated":False,
                      "validation_status":"NOT_RUN","reason":"conflict","required_action":"clarify"}
            (candidate/"codegen_manifest.json").write_text(json.dumps(manifest))
            install_accounting(case); r=case.recover_partial_verification_evidence(run)
            self.assertEqual(r["cvr"],0)
            r["error"]="CodingAgentError: generated_solver_py must be a non-empty string."
            self.assertEqual(case._classify_case_executor_failure(r),"grounding_escalation_required")
            r["error"]="other error"
            self.assertEqual(case._classify_case_executor_failure(r),"invalid_code")
            (candidate/"generated_solver.py").write_text("bad")
            self.assertFalse(_is_escalation(run))

if __name__=="__main__":unittest.main()
