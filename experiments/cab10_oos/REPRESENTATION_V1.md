# CAB-10 GPT-6.2 Sol: route-arc representation v1

This is a prospective **CAB-only** execution protocol. No historical engine
source, main branch file, MH result, previous CAB result, prompt, mathematical
relation, verification gate, solver configuration or repair budget is changed.
The original GPT-6.2 CAB workspace and stage remain usable through
`cab_gpt62.py`; do not delete them.

## Motivation and scope

The original CAB1 M1 standard run exhausted its two formulation repairs
because `I5_SYMBOL_ARITY` rejected the exact binder
`(a,b) in route_arcs(pi)`. The archived normalizer already recognizes the
grounded route-arc scope when supplied with the shared public contract. The
CAB adapter invokes those existing proof gates and copies **only** the exact
approved index-only change to `(a,b) in A(pi)`, with an explicit
`mathematical_content_changed: false` audit record. It does not copy other
normalizer changes, edit equations, grant extra LLM calls, bypass a validator,
or change M0 into a repair system. The raw received response is still saved
by the native transport. M2 retains its existing native package-aware
normalization. Negative controls deliberately remain unchanged.

A new immutable workspace `outputs/cab10_reviewer/gpt62_sol_repr_v1` and
separate stage bind this adapter to all new runs. Original M0 outcomes are
preserved. Before starting revised M1, the launcher revalidates all 54
original M0 cell identities and outcomes, or requires the optional revised
M0 arm to be complete if started. Revised M2 requires complete revised M1.
Original CAB1 failure and the interrupted CAB2 are not silently resumed,
overwritten or classified as successes. No old qualification is reused.

**Reporting:** legacy M0 and revised M1/M2 use different representation
policies; label them accordingly. A strictly same-policy comparison requires
a separately reported 54-case revised M0 arm, not alteration of the original
54 M0 outcomes. Initial and repaired candidates may differ on fresh runs;
do not report a replay as a new live result. Qualification and the native
solver must still pass.

## On Mac

From the CAB clone, with old experiment processes stopped:

```bash
git pull --ff-only origin experiments/cab10-oos
python3.12 experiments/cab10_oos/cab_gpt62_repr.py prepare \
  --cab ~/HLRD_CAB10_unified --output ~/cab10_oos_stage_gpt62_repr_v1
python3.12 experiments/cab10_oos/cab_gpt62_repr.py preflight \
  --cab ~/HLRD_CAB10_unified --stage ~/cab10_oos_stage_gpt62_repr_v1
python3.12 experiments/cab10_oos/cab_gpt62_repr.py setup --system M1
```

Run the offline regression with the qualified M1 venv and archive:

```bash
PYTHONPATH="$PWD/outputs/cab10_reviewer/gpt62_sol_repr_v1/engines/M1_exact_archive/src" \
  outputs/cab10_reviewer/gpt62_sol_repr_v1/venv/bin/python -m unittest discover \
  -s experiments/cab10_oos -p 'test_cab_repr_policy.py' -v
```

Then run **one** fresh M1 case initially:

```bash
python3.12 experiments/cab10_oos/cab_gpt62_repr.py campaign run \
  --stage ~/cab10_oos_stage_gpt62_repr_v1 --system M1 \
  --model gpt-6.2-sol --endpoint https://api.scalemax.pro/token/v1 \
  --accept-frozen-exposure-targets --auto-restart-infrastructure --max-new 1 --live
```

Inspect the outcome before removing `--max-new 1` and completing M1.
Only then qualify and run M2. Use **cab_gpt62_repr.py** for all new-workspace
continuations, not `reviewer.py` or `cab_gpt62.py`. M0 in the original
workspace requires no action. Do not start an optional revised M0 midway
through revised M1/M2.
