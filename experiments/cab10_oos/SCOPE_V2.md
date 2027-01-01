# CAB-10 GPT-6.2 Sol: candidate-hub scope clarification v2

Prospective CAB-only protocol, building on representation v1. Original
Maharashtra results, main branch, original M0 results and the rejected v1
M1 CAB1 attempt remain untouched. The v1 M1 candidate received a completed
model response that explicitly escalated a perceived formulation conflict;
do not relabel it as provider failure or replace its historical outcome.

## Clarification

The existing code-generation and code-repair prompts already require
verified candidate hubs H, exactly p open hubs over H, and explicit zero
assignments/openings outside H. The new public explanation distinguishes
this scenario-grounded implementation from a change to the approved
symbolic mathematics: H=N in standard operation, so the sums are equal
and restrictions outside H have no instances. Where grounded scenario
restrictions fix assignments to zero outside H, summing over N or H is
equivalent on the grounded feasible set. Genuine missing data or
contradictions still require escalation. Do not assume H=N, weaken
verification, or generate new hubs, data or constraints.

A new process-local prompt hook adds only this explanation to the
existing M1/M2 coding and code-repair user prompts. The original
formulation, hashes, requirements, code validation, fidelity and
numerical gates, repair budgets, solver settings and human controls
are unchanged. Each prompt invocation records pre/post SHA-256 values
in the run's artifacts. No deterministic solver code is injected into
a live LLM candidate. The M0 zero-repair and direct-code path is not
given new coding guidance. The previous bounded route-arc representation
adapter is retained. Report the changed protocol; a comparison to
legacy M0 has this policy difference.

## Mac procedure

Use a new workspace and stage, never overwrite or resume the existing
v1 run with these instructions. No new dataset is needed.

```bash
git pull --ff-only origin experiments/cab10-oos
python3.12 experiments/cab10_oos/cab_gpt62_scope.py prepare \
  --cab ~/HLRD_CAB10_unified --output ~/cab10_oos_stage_gpt62_scope_v2
python3.12 experiments/cab10_oos/cab_gpt62_scope.py preflight \
  --cab ~/HLRD_CAB10_unified --stage ~/cab10_oos_stage_gpt62_scope_v2
python3.12 experiments/cab10_oos/cab_gpt62_scope.py setup --system M1
```

Optional offline regression before live call (qualified archive):

```bash
PYTHONPATH="$PWD/outputs/cab10_reviewer/gpt62_sol_scope_v2/engines/M1_exact_archive/src" \
  outputs/cab10_reviewer/gpt62_sol_scope_v2/venv/bin/python -m unittest discover \
  -s experiments/cab10_oos -p 'test_cab_scope_policy.py' -v
```

Fresh pilot:

```bash
python3.12 experiments/cab10_oos/cab_gpt62_scope.py campaign run \
  --stage ~/cab10_oos_stage_gpt62_scope_v2 --system M1 \
  --model gpt-6.2-sol --endpoint https://api.scalemax.pro/token/v1 \
  --accept-frozen-exposure-targets --auto-restart-infrastructure --max-new 1 --live
```

All new continuations use `cab_gpt62_scope.py`. After observing the pilot,
remove `--max-new 1` to finish M1; qualify M2 separately afterward.
Prior M0 is checked read-only before M1. No earlier CAB results are
copied into a new protocol's scientific summary.
