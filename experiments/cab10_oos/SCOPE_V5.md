# Consolidated CAB-10 compatibility correction

Only CAB experimental entry points are added. The historical engines, MH results,
dataset, solver, controls, reference values and prior CAB artifacts are unchanged.
GPT-6.2 Sol and its strict structured output, medium reasoning, and endpoint are
unchanged from the existing CAB campaign.

## Exact differences and audit

- v5 policy / source overrides: reuse M1 S4 corrected semantic checker from
  frozen 5.42.75 evidence, authenticated by exact SHA-256; the archived original
  differs by seven added lines. No S4 bypass. Reuse existing repository
  reviewer96 route-copy static proof and matching code-repair hint for M1/M2,
  plus the existing M2 exact A(pi) representation alias. No new proof rule.
  These run solely in CAB worker memory; the archived engine files are never
  overwritten. Existing v1 representation and v3/v4 mathematical scope
  clarifications remain exactly as before.
- v5 draft adaptation: only the erroneous strict-first sentence is replaced in
  each disrupted prompt, consistent with the existing recovery policy and
  recovery_allowed=False. All standard prompts remain unchanged. Apart from
  fresh staged data paths, 108 prompts are the only difference across 162 drafts.
- v5 exception accounting: after exception, prefer actual complete numbered
  repair evidence when neither orchestration state nor final report exists.
  Do not fabricate metrics; do not use incomplete reports. Recognize explicit
  grounding escalation with the matching blank-code error as unresolved, not
  a contained formulation/code failure. Other native classifications unchanged.
- v5 continuation: retain 18 standard cells only if previous immutable receipts,
  current evidence identities, benchmark grounding and revised static checker
  pass. CAB18 was locally accepted on the Mac; the new checker must be replayed
  there before continuing. No old completed cell is copied or rewritten.
- Monitor: reads the v5 retention receipt and original hashed artifacts; shows
  each case once in the ordinary table (no method changes or live actions).

Local verification: all 162 native reference witnesses passed; all native
preflight fields apart from the expected draft hash are unchanged relative to
the earlier preflight. Raw primal validation remains 0/162 as in the existing
preflight; this is a reference-witness audit, not a new optimization solve.
All 51 accepted archived MH M1 and 54 accepted archived MH M2 solver candidates
pass revised static checks, as do 17 uploaded accepted CAB candidates.
Existing route-copy tests: 12/12; CAB representation/scope/policy tests: 20/20.
Real latest CAB1 failure replay: CVR 4.84% -> 0.00% recovered, final semantic and
structural PASS, explicit grounding escalation, no solver run. Positive and
negative S4 examples checked. No paid calls or new Gurobi solve in the audit.

The M0 legacy arm remains unchanged. Report the comparison as legacy M0 versus
revised M1/M2; do not claim M0 used all later corrections. Retaining accepted
M1 cases does not prove a fresh LLM call under new prompts would return the
same candidate. Preserve protocol identifiers and receipts for reproducibility.

## Mac steps

From the existing HLRD-SAFE-CAB10 clone:

```bash
git pull --ff-only origin experiments/cab10-oos
python3.12 experiments/cab10_oos/cab_gpt62_continue_v5.py prepare --cab ~/HLRD_CAB10_unified --output ~/cab10_oos_stage_gpt62_scope_v5
python3.12 experiments/cab10_oos/cab_gpt62_continue_v5.py preflight --cab ~/HLRD_CAB10_unified --stage ~/cab10_oos_stage_gpt62_scope_v5
python3.12 experiments/cab10_oos/cab_gpt62_continue_v5.py setup --system M1
python3.12 experiments/cab10_oos/cab_gpt62_continue_v5.py campaign run --stage ~/cab10_oos_stage_gpt62_scope_v5 --system M1 --model gpt-6.2-sol --endpoint https://api.scalemax.pro/token/v1 --accept-frozen-exposure-targets --auto-restart-infrastructure --max-new 1 --live
```

After the one-cell run, inspect the result before starting the remaining 35.
Remove --max-new 1 only when ready. Qualify M2 separately after all M1 cases
are finalized; use the same v5 entry point. Do not delete legacy artifacts.

Monitor in a separate terminal:
```bash
python3.12 experiments/cab10_oos/monitor.py --system M1
```
