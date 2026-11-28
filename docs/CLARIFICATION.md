# Problem Clarification

M2 can pause at `await_human_clarification` when its PIR is incomplete, conflicting or unsupported, deterministic grounding needs clarification, or PIR–context compatibility fails. A clarification resolves the request interpretation; it does not approve a formulation.

## Read the Questions

For the run directory printed by the launcher:

```sh
python reviewer.py clarify --run-dir RUN_DIRECTORY
```

This command makes no provider calls or solver runs. It prints the actual questions, missing information and conflicts, and prepares a run-bound review folder. `review` and `decide` at this pause also route to the clarification presentation without offering approval.

Read `ORIGINAL_CLARIFICATION_DOSSIER.md`, `REQUEST.json`, `CURRENT_PIR.json` and `COMPATIBILITY_REPORT.json`. In `SUBMITTED_CLARIFICATION.json`:

- Fill `respondent_name` and `respondent_role`.
- Correct the prefilled `clarified_pir`, including consistent controls and units in all affected fields.
- Explicitly resolve its missing information, questions, conflicts and unsupported elements; supply `status: "complete"` only when appropriate.
- Add explanatory `comments` where helpful. Do not add approval or formulation-decision fields.

This interface uses the original engine's structured PIR response contract. It does not interpret unrestricted free-text answers. The fixed profile, dataset, disruption targets and permissions remain binding. A different experiment requires a fresh run.

## Submit and Continue

The preparation output prints the exact command and response path:

```sh
python reviewer.py clarify --run-dir RUN_DIRECTORY \
  --clarification-file PATH/TO/SUBMITTED_CLARIFICATION.json --live
```

Before requesting execution credentials, the wrapper checks the saved state/specification/result bindings, immutable presentation files, respondent fields and complete PIR using the preserved engine's normalizer/schema. It checks controls and scenario against the run specification. Invalid or stale submissions stop before provider or solver execution.

The response is sealed with its hash and submission time, then passed to the original runner through its human-input slot. That runner validates the clarified PIR, clears downstream grounding/formulation/approval state and returns to deterministic grounding and PIR–context alignment. Unresolved compatibility returns to clarification. A generated formulation still needs semantic, structural and rendering checks and a separate real human approval. Repair counters and previous evidence remain retained.

`resume` remains restricted to formulation-review decisions; `recover` cannot bypass clarification. Preparation alone never resumes paid execution.

## Validation Scope

Offline tests cover run/state binding, immutable-file checks, forbidden approval fields, fixed controls/targets, original-engine PIR normalization, the saved runner's clarification branch, and router boundaries through grounding, compatibility and later human review. They do not qualify a new live provider/solver clarification canary. Existing Mac execution/revision/recovery qualifications remain separate; historical campaigns and engines are unchanged.
