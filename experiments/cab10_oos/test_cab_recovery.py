import argparse
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

import cab_recovery as r
from prepare import dump, read, sha


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.root = Path(self.t.name)
        self.work = self.root / "work"
        self.run = self.work / "runs" / "cab10_m1_cab1_standard_original"
        self.run.mkdir(parents=True)

    def provider(self, **changes):
        result = {"status": "FAIL", "validated_feasible": False,
                  "failure_classification": "case_executor_exception",
                  "formulation_repairs": 0, "code_repairs": 0,
                  "final_failed_check_ids": [], "code_validation_status": "NOT_RUN",
                  "solver_status": "NOT_RUN", "solution_validation_status": "NOT_RUN",
                  "final_atomic_cvr_percent": 100.0, "atomic_cvr_coverage_complete": False,
                  "details": {"cvr_basis": "non_evaluable_formulation_penalty"}}
        result.update(changes)
        dump(self.run / "run_result.json", result)
        (self.run / "artifacts").mkdir()
        dump(self.run / "artifacts/llm_usage.json", {"calls": [{
            "outcome": "ERROR", "error_type": "APITimeoutError",
            "transport_attempts": [{"outcome": "ERROR", "retryable": True,
                "error_type": "APITimeoutError", "retry_disposition": "retry_exhausted"}]}]})

    def test_pre_invocation(self):
        self.assertEqual(r.classify(self.run), "pre_invocation_stop")
        (self.run / "invocation_x.log").touch()
        self.assertEqual(r.classify(self.run), "inspect_native_checkpoint_or_incident")

    def test_provider_exhaustion(self):
        self.provider()
        self.assertEqual(r.classify(self.run), "typed_first_request_transport_exhausted")

    def test_downstream_artifact_blocks_restart(self):
        self.provider()
        dump(self.run / "artifacts/04_initial_formulation.json", {})
        self.assertEqual(r.classify(self.run), "inspect_native_checkpoint_or_incident")

    def test_measured_cvr_not_retried(self):
        self.provider(details={"cvr_basis": "measured_checker_report"})
        self.assertEqual(r.classify(self.run), "retain_or_inspect_native_outcome")

    def test_model_failure_not_retried(self):
        self.provider(failure_classification="invalid_formulation")
        self.assertEqual(r.classify(self.run), "retain_or_inspect_native_outcome")

    def test_prior_scientific_gate_blocks_restart(self):
        self.provider(initial_semantic_status="FAIL")
        self.assertEqual(r.classify(self.run), "retain_or_inspect_native_outcome")

    def test_pass_never_retried(self):
        self.provider(status="PASS", validated_feasible=True)
        self.assertEqual(r.classify(self.run), "retain_scientific_outcome")

    def test_completed_prior_call_blocks_restart(self):
        self.provider()
        p = self.run / "artifacts/llm_usage.json"
        v = read(p)
        p.unlink()
        v["calls"].insert(0, {"outcome": "SUCCESS"})
        dump(p, v)
        self.assertEqual(r.classify(self.run), "inspect_native_checkpoint_or_incident")

    def test_untyped_error_not_retried(self):
        self.provider()
        p = self.run / "artifacts/llm_usage.json"
        v = read(p)
        p.unlink()
        v["calls"][0]["transport_attempts"][0]["retryable"] = False
        dump(p, v)
        self.assertEqual(r.classify(self.run), "inspect_native_checkpoint_or_incident")

    def test_malformed_response_not_retried(self):
        self.provider()
        p = self.run / "artifacts/llm_usage.json"
        v = read(p)
        p.unlink()
        v["calls"][0]["error_type"] = "LLMJSONDecodeError"
        dump(p, v)
        self.assertEqual(r.classify(self.run), "retain_or_inspect_native_outcome")

    def test_existing_checkpoint_not_restarted(self):
        self.provider()
        (self.run / "state").mkdir()
        self.assertEqual(r.classify(self.run), "inspect_native_checkpoint_or_incident")

    def test_fresh_restart_no_provider_calls_and_preserves_old_bytes(self):
        self.provider()
        q = self.root / "qualified.json"
        dump(q, {"local": True})
        binding = {"profile": "CAB1", "scenario": "standard"}
        spec = {"run_id": self.run.name, "experiment_id": self.run.name,
                "metadata": {"candidate_id": "candidate_" + self.run.name, "policy": "same"},
                "temperature": 0.3, "repair_budget": {"formulation_repairs": 2}}
        for name, content in (("run_spec.json", spec), ("source_spec_template.json", {}),
                              ("cab_binding.json", binding)):
            dump(self.run / name, content)
        ident = {"run_id": self.run.name, "system": "M1", "qualification": str(q),
                 "qualification_sha256": sha(q), "spec_sha256": sha(self.run / "run_spec.json")}
        dump(self.run / "reviewer96_run.json", ident)
        before = r.inventory(self.run)
        seen = []
        c = SimpleNamespace(l=SimpleNamespace(WORK=self.work,
            qualification_env=lambda *a: None,
            execute=lambda path, identity: seen.append((path, identity)) or {"mock": True}))
        args = argparse.Namespace(run_dir=self.run, live=True, confirm_stopped=True,
                                  reason="Test timeout", use_current_qualification=False)
        with patch.object(r, "checked", return_value=(self.run, ident, binding, spec)):
            answer = r.restart(c, args)
            self.assertEqual(answer, {"mock": True})
            self.assertEqual(r.inventory(self.run), before)
            self.assertEqual(len(seen), 1)
            target, new_ident = seen[0]
            new = read(target / "run_spec.json")
            self.assertEqual(new["repair_budget"], spec["repair_budget"])
            self.assertEqual(new["temperature"], spec["temperature"])
            self.assertEqual(new["metadata"]["policy"], spec["metadata"]["policy"])
            self.assertEqual(read(target / "cab_restart_receipt.json")["previous_files"], before)
            self.assertEqual(r.chain(c, target, new_ident, binding), 1)
            with self.assertRaisesRegex(ValueError, "latest attempt"):
                r.restart(c, args)
            # Modifying retained evidence must block future lineage transitions.
            (self.run / "extra.txt").write_text("changed")
            with self.assertRaisesRegex(ValueError, "Prior evidence changed"):
                r.chain(c, target, new_ident, binding)


if __name__ == "__main__":
    unittest.main()
