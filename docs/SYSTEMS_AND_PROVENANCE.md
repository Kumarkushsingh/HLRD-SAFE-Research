# Scientific systems and provenance map

This document links each published reporting view to its recorded execution path,
policy descriptor, prompts, solver settings and archived evidence. It is a
provenance guide. Fresh execution uses the separate reviewer adapters and
qualified setup described in [the reviewer guide](../REVIEWER_5.42.96.md).

## 1. Scientific systems and budgets

| System/view | Recorded configuration | Formulation repairs | HITL-guided repairs | Code repairs | HITL |
|---|---|---:|---:|---:|---|
| M0 — Standalone LLM | standalone_llm | 0 | 0 | 0 | No |
| M1 — LLM + Verification & Repair | Final M1 dataset, including three traceable corrective replacements | 2 | 0 | 3 | No |
| M2 — HLRD-SAFE | hlrd_safe_agentic | 2 | 1 | 3 | Required |

The canonical descriptors are configs/systems/M0.json, M1.json and M2.json;
the portable registry copy is src/hlrd_safe/_data/policies.json. Each records
solver settings TimeLimit=600, MIPGap=0.01, Threads=4 and OutputFlag=1. All
three descriptors currently set live_execution_enabled to false. These are
historical configuration records. Fresh reviewer execution is provided by
`reviewer.py` and its qualified adapters; these archived flags do not describe
the availability of that separate interface.

provider_transport_retries is a delivery-recovery allowance, not a scientific
formulation or code repair. Do not add it to the published repair totals.

## 2. Historical execution paths

| System | Recorded entry point and source identity | Evidence/source qualification |
|---|---|---|
| M0 | scripts/run_three_configuration_experiment.py → src/hlrd_safe/experiments/three_configuration_runner.py → scripts/run_three_configuration_case.py; configuration standalone_llm | Exact recorded 5.42.64 freeze: 2,015 files recovered |
| Original M1 | Same dispatcher and direct case runner; configuration llm_plus_verification; automatic formulation/code repairs; no HITL | Original 5.42.74 S4-corrected freeze: 2,020 matching files |
| Corrective M1 | 5.42.75 corrective plan/authorization and release_tools_5_42_74/run_corrective_campaign.py; three selected cases | Recorded 5.42.75 freeze: 2,023 matching source files; corrective run evidence retained in 5.42.76 |
| M2 continuation | M2_54295.sh → release_tools_5_42_95/m2.py → corrective campaign wrapper → three-configuration runner → agentic workflow | Baseline/export/supplement/overlay reconstructed; 2,140/2,142 installed freeze entries match, with two generated egg-info differences |

The 5.42.76 acceptance extension is not backdated as the online M1
acceptance mechanism. Retrospective checks and traceability materialization are
separate from the recorded historical repair trajectory. The M2 wrapper's
current plan/source metadata must not relabel all 30 carried successes as
5.42.95 executions.

## 3. Three published systems

| System | Canonical result file | Cases | Validated feasible |
|---|---|---:|---:|
| M0 | `results/published/M0/M0.jsonl` | 54 | 0 |
| M1 | `results/published/M1/M1.jsonl` | 54 | 51 |
| M2 | `results/published/M2/M2.jsonl` | 54 | 54 |

M1 is presented once. Earlier results remain under `historical/M1/` for
provenance. The package retains internal historical view identifiers for audit
compatibility; they are not additional primary systems. M2 retains 30 carried
results and 24 subsequent completions with their recorded execution identities.

The case IDs remain the logical comparison keys. A corrective replacement has
its own run_id, recorded result path and digest. In particular, the MH12
Standard, MH16 Route Blockage and MH18 Standard replacements are not rewritten
as if they were the original online M1 executions.

M2 has additional code-acceptance gates relative to M1. The M1–M2 aggregate
contrast therefore does not isolate the causal contribution of HITL.

## 4. Prompt provenance

The published prompt bundles are:

- prompts/published/M0_campaign_plan_prompts.json
- prompts/published/M1_original_first_plan_prompts.json
- prompts/published/M1_original_continuation_plan_prompts.json
- prompts/published/M2_final_plan_prompts.json

A case export includes a recorded first-user-request prompt only when a prompt
record has the exact same run_id as the selected result. A corrective run
without an exact prompt match is explicitly marked as such; the exporter never
borrows the prompt from an original run with the same logical case_id.

The published prompt records are part of the historical experimental identity.
A changed prompt for a future experiment must create a new protocol/run
identity; it must not replace the prompt attached to a published result.

## 5. Paired formulation ablation

The paired formulation study is separate from M0/M1/M2 main-campaign views.
Its five branches are A0, A1, A2, A2+ and A3, with 27 initial candidates and
135 dependent branch evaluations. The operational acceptance outcomes are
reported separately from mathematical adjudication. All 58 distinct formulation assessments and their 135 branch links are
integrated, including three completed representation-unresolved outcomes.
The source launcher and engine archives are recovered and hash-verified.
Assessments were performed by the author, who also performed A3 reviews;
they are not independent. Solver feasibility was not evaluated. Fresh paired-
ablation execution is not implemented in the reviewer interface.

## 6. Offline package boundary

The offline commands inspect the three published systems and historical audit
records, regenerate descriptive
tables/figures, verify archived bytes, replay the saved native primal records
within the documented scope, materialize selected evidence groups and export
one exact case. Those offline commands do not call a provider or solve a new model.
Separate reviewer commands support fresh M0/M1/M2 execution and genuine M2
review, revision, resume and recovery. Live qualification is limited to the
documented Mac setup; Windows/Linux offline CI is not live qualification.

See docs/QUALIFICATIONS.md, docs/REPRODUCIBILITY.md and
docs/PHASE_1_STATUS.md for the limits carried forward from the scientific
audit and the current implementation boundary.
