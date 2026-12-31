import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cab_campaign as campaign
from prepare import dump


def scientific(outcome="invalid_formulation"):
    return dict(status="FAIL", execution_status="COMPLETED", next_action="complete",
                experimental_outcome=outcome, validated_feasible=False,
                failure_classification=outcome)


class CampaignTests(unittest.TestCase):
    def test_schedule(self):
        grid = campaign.cells("M0")
        self.assertEqual(len(grid), 54)
        self.assertEqual(len(set(grid)), 54)
        self.assertEqual(grid[0], ("M0", "CAB1", "standard"))
        self.assertEqual(grid[17], ("M0", "CAB18", "standard"))
        self.assertEqual(grid[18], ("M0", "CAB1", "hub_failure"))
        self.assertEqual(grid[-1], ("M0", "CAB18", "route_blockage"))

    def test_scientific_failure_is_finalized(self):
        self.assertEqual(campaign.result_state(scientific()), "FINALIZED")
        self.assertEqual(campaign.result_state(scientific("invalid_code")), "FINALIZED")

    def test_execution_failure_never_finalized(self):
        result = scientific()
        result.update(execution_status="FAILED")
        self.assertEqual(campaign.result_state(result), "PAUSED_UNRESOLVED")

    def test_generic_numerical_failure_fails_closed(self):
        result = scientific("solver_or_solution_failure")
        result.update(failure_classification="grounding_data_missing", solver_status="NOT_RUN")
        self.assertEqual(campaign.result_state(result), "PAUSED_UNRESOLVED")

    def test_accepted_solution_requires_validated_values(self):
        result = dict(status="PASS", execution_status="COMPLETED", next_action="complete",
                      experimental_outcome="accepted_solution", validated_feasible=True,
                      solution_validation_status="PASS", objective_value=100.0)
        self.assertEqual(campaign.result_state(result), "FINALIZED")
        result["objective_value"] = None
        self.assertEqual(campaign.result_state(result), "PAUSED_UNRESOLVED")

    def test_human_and_retry_pause(self):
        self.assertEqual(campaign.result_state({"status": "AWAITING_HITL"}), "PAUSED_HUMAN_REVIEW")
        self.assertEqual(campaign.result_state({"status": "AWAITING_RETRY"}), "PAUSED_RECOVERY")
        self.assertEqual(campaign.result_state(None), "PAUSED_NO_RESULT")

    def test_arm_order(self):
        with patch.object(campaign, "scan", return_value=[{"state": "PENDING"}]*54):
            with self.assertRaisesRegex(ValueError, "54 M0"):
                campaign.require_order(None, None, None, "M1")
            with self.assertRaisesRegex(ValueError, "54 M0"):
                campaign.require_order(None, None, None, "M2")
        with patch.object(campaign, "scan", side_effect=lambda c,s,p,arm:
                          [{"state": "FINALIZED" if arm == "M0" else "PENDING"}]*54):
            campaign.require_order(None, None, None, "M1")
            with self.assertRaisesRegex(ValueError, "54 M1"):
                campaign.require_order(None, None, None, "M2")

    def simulate(self, system="M0", existing=0, pause=None, acknowledge=True, max_new=None, auto=False, transport=None):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            work = root / "work"
            work.mkdir()
            dump(work / ("settings_" + system + ".json"), {"qualification": str(root / "q.json")})
            started = []
            retried = []
            grid = campaign.cells(system)
            states = {cell: "FINALIZED" for cell in grid[:existing]}
            def inspect(c, stage, pf, *cell):
                state = states.get(cell, "PENDING")
                return dict(system=cell[0], profile=cell[1], scenario=cell[2], state=state,
                            attempts=int(state != "PENDING") + int(cell in retried), incidents=0,
                            run_id="fake" if state != "PENDING" else None,
                            recovery_classification="typed_first_request_transport_exhausted" if state == "PAUSED_TRANSPORT" else "retain_or_inspect_native_outcome")
            def scan(c, stage, pf, arm):
                if arm != system:
                    return [{"state":"FINALIZED"}]*54
                return [inspect(c, stage, pf, *cell) for cell in grid]
            def start(a):
                cell = (a.system, a.profile, a.scenario)
                started.append(cell)
                states[cell] = ("PAUSED_HUMAN_REVIEW" if cell == pause else
                                "PAUSED_TRANSPORT" if cell == transport else "FINALIZED")
                return {"mock": True}
            def restart(c, a):
                self.assertTrue(a.confirm_stopped)
                retried.append(transport)
                states[transport] = "FINALIZED"
                return {"mock_restart": True}
            c = SimpleNamespace(l=SimpleNamespace(WORK=work, qualification_env=lambda *a: None),
                                start=start, check_stage=lambda *a: None)
            args = SimpleNamespace(live=True, max_new=max_new, stage=root, model="frozen",
                endpoint="https://test.example", system=system, accept_frozen_exposure_targets=acknowledge,
                auto_restart_infrastructure=auto)
            def summary(c, stage, arm, rows):
                return {"finalized": sum(r["state"] == "FINALIZED" for r in rows)}
            with patch.object(campaign, "stage_info", return_value=({}, ("frozen", "https://test.example"))), \
                 patch.object(campaign, "scan", side_effect=scan), \
                 patch.object(campaign, "inspect_cell", side_effect=inspect), \
                 patch.object(campaign, "write_summary", side_effect=summary), \
                 patch.object(campaign, "acquire_credentials", return_value={}), \
                 patch.object(campaign, "restore_credentials") as restored, \
                 patch.object(campaign.recovery, "restart", side_effect=restart), \
                 contextlib.redirect_stdout(io.StringIO()):
                status = campaign.run_arm(c, args)
                restored.assert_called_once()
            return grid, started, status

    def test_all_54_one_arm(self):
        grid, started, status = self.simulate()
        self.assertEqual(started, grid)
        self.assertEqual(status, 0)

    def test_resume_skips_completed(self):
        grid, started, status = self.simulate(existing=17)
        self.assertEqual(started, grid[17:])
        self.assertEqual(status, 0)

    def test_human_pause_no_later_cases(self):
        grid, started, status = self.simulate(system="M2", pause=("M2", "CAB2", "standard"))
        self.assertEqual(started, grid[:2])
        self.assertEqual(status, 2)

    def test_route_policy_guard(self):
        grid, started, status = self.simulate(acknowledge=False)
        self.assertEqual(started, grid[:36])
        self.assertEqual(status, 2)

    def test_optional_auto_restart(self):
        grid, started, status = self.simulate(transport=("M0", "CAB1", "standard"), auto=True)
        self.assertEqual(started, grid)
        self.assertEqual(status, 0)

    def test_transport_pauses_without_opt_in(self):
        grid, started, status = self.simulate(transport=("M0", "CAB1", "standard"))
        self.assertEqual(started, grid[:1])
        self.assertEqual(status, 2)

    def test_max_new_pilot(self):
        grid, started, status = self.simulate(max_new=1)
        self.assertEqual(started, grid[:1])
        self.assertEqual(status, 2)


if __name__ == "__main__":
    unittest.main()
