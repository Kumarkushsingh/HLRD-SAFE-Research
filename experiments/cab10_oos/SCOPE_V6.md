# CAB-only trusted numerical precision continuation

The CAB6 route-blockage diagnostic reported a valid replay of the same linear
model with all 13 independent residual families passing and no LLM calls.
Scope v6 applies the fixed native solver policy to every new M1 and M2 solve,
including repairs, while retaining the original 600 s, 1% MIP gap, four threads,
model/export rules, independent validator tolerance, prompts, and repair budgets.

Only the CAB-specific native runner is overlaid in memory. The archive worker
still validates the original solver configuration and model, then applies
FeasibilityTol=1e-9, IntFeasTol=1e-9, IntegralityFocus=1. M2 still receives
its original capacity-boundary guard. No generated code or licence enters the
host/generated-code boundary differently. A trusted precision receipt is
required and recorded in each handoff.

The 18 standard, 18 hub failure and five route-blockage PASS cases are retained
after their original campaign identities and accepted native solutions are
rechecked locally; the previous 18 standard cases have their existing retention
checks. The original failed CAB6 and its diagnostic replay are not overwritten
or included as successful primary measurements. A new complete CAB6 run is the
first pending M1 cell; there are 13 M1 cells remaining. M0 stays unchanged.
The combined comparison is a development/continuation cohort, with pre-precision
and prospective precision settings tracked in receipts; it is not a claim that
the historical cells used the revised precision policy. Report the policy and
scope, not every debugging log. All runs and diagnostics are retained.

Run from the CAB-only checkout:
```bash
python3.12 experiments/cab10_oos/cab_gpt62_continue_v6.py prepare \
 --cab ~/HLRD_CAB10_unified --output ~/cab10_oos_stage_gpt62_scope_v6
python3.12 experiments/cab10_oos/cab_gpt62_continue_v6.py preflight \
 --cab ~/HLRD_CAB10_unified --stage ~/cab10_oos_stage_gpt62_scope_v6
python3.12 experiments/cab10_oos/cab_gpt62_continue_v6.py setup --system M1
python3.12 experiments/cab10_oos/cab_gpt62_continue_v6.py campaign run \
 --stage ~/cab10_oos_stage_gpt62_scope_v6 --system M1 \
 --model gpt-6.2-sol --endpoint https://api.scalemax.pro/token/v1 \
 --accept-frozen-exposure-targets --auto-restart-infrastructure --max-new 1 --live
```
Check CAB6's new run output and trusted handoff precision receipt before dropping
`--max-new 1`. The original qualification procedure is still required separately
for M2 after M1 is complete. No live experiment is performed by preflight.

Monitor: `python3.12 experiments/cab10_oos/monitor.py --system M1`.
The default M1/M2 workspace is now scope v6. Earlier v5 can be viewed using
`--workspace gpt62_sol_scope_v5`.
