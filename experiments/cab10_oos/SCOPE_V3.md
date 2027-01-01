# CAB-10 scope v3: explicit grounded coding authority

CAB18 standard in scope v2 passed formulation verification (CVR 0%) but
all three code repairs failed. The initial response was an explicit
formulation escalation, not a transport error. The model read candidate
hubs correctly but declined to implement the explicit zero rows required
by the native grounding contract. Its last candidate also used a hub-count
generator over dict.fromkeys(candidate_hubs), not the recognized direct
generator. No Gurobi solve was executed for that case.

## Correction
Both M1 and M2 get the same CAB-only system and user prompt authority
for code generation and repair. It explicitly binds the existing
grounding contract (candidate hub subset, exactly p hubs, zero opening
and assignment outside that subset) to the grounded executable problem.
A public domain certificate uses only the existing verified solver context,
checks node identities, failed hubs, subset membership and p, and records
the complement. It never supplies a reference solution, changes the
frozen symbolic formulation/hash, inserts solver code, changes native
validators, adds valid inequalities, or changes repair budgets. Missing
or inconsistent grounding fails closed. Both native gates still have to
pass. The agent must produce its own complete implementation.

The archived M1/M2 verification differences remain as submitted. M0's
prompt, original MH code and all legacy CAB evidence are unchanged.
Prompt receipts record the protocol, both hashes and public domain hash.

## Offline checks
The five shared regression tests passed independently under each native
archive. All 54 M1 and 54 M2 grounded CAB profiles passed the domain check
offline, including standard, hub failure and route blockage. The archived
CAB18 formulation was used to build both native coding prompt bundles;
the actual LLM and solver have NOT been rerun. Thus live convergence has
not been established. Synthetic syntax fixtures tested the native scope
and scenario checks, including rejection of missing assignment zero rows.

## Run on Mac
Scope v3 is prospective, not a recovery of CAB18 under v2. Preserve all
18 v2 outcomes and interrupted CAB1 hub-failure artifacts. Do not copy
old outcomes into the new campaign or overwrite their result files.
Because the prompting policy changes both arms, the clean v3 M1/M2
comparison requires matched v3 measurements, including the earlier
profiles. The old outcomes remain valid for their own protocol and can
be reported separately. Never selectively replace failures.

```bash
cd ~/HLRD-SAFE-CAB10
git pull --ff-only origin experiments/cab10-oos
python3.12 experiments/cab10_oos/cab_gpt62_scope_v3.py prepare \
  --cab ~/HLRD_CAB10_unified --output ~/cab10_oos_stage_gpt62_scope_v3
python3.12 experiments/cab10_oos/cab_gpt62_scope_v3.py preflight \
  --cab ~/HLRD_CAB10_unified --stage ~/cab10_oos_stage_gpt62_scope_v3
python3.12 experiments/cab10_oos/cab_gpt62_scope_v3.py setup --system M1
python3.12 experiments/cab10_oos/cab_gpt62_scope_v3.py campaign run \
  --stage ~/cab10_oos_stage_gpt62_scope_v3 --system M1 \
  --model gpt-6.2-sol --endpoint https://api.scalemax.pro/token/v1 \
  --accept-frozen-exposure-targets --auto-restart-infrastructure --max-new 1 --live
```

Monitor: `python3.12 ~/Downloads/hlrd_cab10_monitor.py --workspace gpt62_sol_scope_v3`.
After a successful pilot, remove --max-new 1 for the remainder of M1.
Qualify M2 separately when M1 has finalized all 54 cells; then run M2
with the same command and --system M2. For any v3 recovery or human
review use only cab_gpt62_scope_v3.py. For legacy v2 use only its
original launcher. M0 remains the original GPT-6.2 arm and is verified
read-only; a strict matched revised M0 is a separate sensitivity arm.
