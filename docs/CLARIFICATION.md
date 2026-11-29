# Problem Clarification

M2 pauses when a request needs clarification before formulation approval. Clarification supplies problem information; approval remains a separate later step.

## Answer in the Terminal

```sh
python3.12 reviewer.py clarify --run-dir RUN_DIRECTORY
```

The questionnaire shows the actual questions and missing information, asks for your name and role, and collects typed answers. For example:

```text
Question: What is the required hub count p?
Respondent name — required: KUMAR KUSH SINGH
Role — required: STUDENT RESEARCHER
Required hub count p (integer) — required: 3
Comments — optional
...
CLARIFICATION PREVIEW
...
Type SAVE to confirm; any other answer cancels: SAVE
```

Answers are checked against the fixed experiment specification and the preserved engine's PIR schema. The preview shows the supplied controls and comments. `SAVE` writes a run-bound response and UTC receipt; it makes no provider call or solver run. `:cancel`, end of input or interruption stops without saving a response. `decide` at a clarification pause opens the same questionnaire. `review` remains read-only.

The terminal form supports questions about hub count, total OD demand and access/inter-hub time limits, including their mirrored PIR values. It never supplies a hidden default. An answer that changes the fixed profile requires a fresh run. Unknown questions and unsupported elements remain unresolved; the form does not guess an interpretation or clear them. The structured-file interface remains available for other schema-supported clarifications.

## Continue

After saving, run the separately printed command:

```sh
python3.12 reviewer.py clarify --run-dir RUN_DIRECTORY --live
```

This uses the latest saved terminal response with its verified receipt. Altered responses, stale run bindings or changed immutable dossier files block continuation. For a manually prepared bound response, the existing explicit interface also remains available:

```sh
python3.12 reviewer.py clarify --run-dir RUN_DIRECTORY \
  --clarification-file PATH/TO/SUBMITTED_CLARIFICATION.json --live
```

Before execution, the wrapper validates identity, state/specification/result bindings, immutable presentation files, respondent fields, the complete PIR and the fixed controls, scenario, targets and permissions. It seals the response and passes it to the original runner's human-input slot. That runner returns through grounding and PIR–context alignment. A later formulation still requires verification and separate human approval. Clarification never resets repair budgets or grants approval.

## Controlled Clarification Example

The [qualification helper](../scripts/qualification/clarification_example.py) deliberately omits the hub count from its public request. This is a separate workflow test, not a campaign case or a measurement of naturally occurring clarification frequency.

After the normal M2 setup, prepare the example from the repository root:

```sh
python3.12 scripts/qualification/clarification_example.py prepare --study-dir outputs/clarification-example --model gpt-5.6-terra --endpoint https://api.scalemax.pro/token/v1
```

Preparation makes no provider calls or solver runs. Start paid execution only when intended:

```sh
python3.12 scripts/qualification/clarification_example.py run --study-dir outputs/clarification-example --live
```

Continue using the printed run directory and the clarification/review/resume commands above. Existing studies keep their identities and saved bindings; do not prepare over an existing study directory.

## Validation Scope

Offline checks cover terminal answers, mirroring, invalid input, cancellation, stale/tampered responses, separate live continuation, preserved-engine PIR normalization and routing through grounding, compatibility and later human review.

The Mac terminal-questionnaire canary `reviewer96_m2_20261128T124229Z_ca5e16d6aa`, using `route_copy_arc_scope_v2`, is now supported by independently inspected exported artifacts. The export checksum is `e5827a45e1334ba34da4722f4939c911c634f43857d076fa179db83abc2b6958`; all 883 indexed files across 16 runs verify. For this canary, the original clarification pause/questions, saved terminal answer p=3 and UTC receipt, completed PIR controls and grounded p=3, alignment PASS, separate human approval, matching final PDF and 13-family saved-primal replay verify. The run records one automatic formulation repair, no human-guided formulation repair and one code repair. This is a controlled incomplete-request test outside the published campaign; it does not measure naturally occurring clarification frequency.

Archive inspection is complete **with a submission-provenance qualification**: neither clarification run includes a run-local sealed input and submission-binding receipt. The earlier structured clarification also has no exported saved answer. A saved terminal answer and agreement with the final PIR do not independently prove the exact response consumed by the invocation. These absent records are not reconstructed or declared verified. See the [artifact audit](../reproducibility/qualification/clarification_export_20261128_audit.json) and [canary evidence status](../reproducibility/qualification/clarification_terminal_canary_reported.json). No experiment rerun is needed.

Historical engines and campaign outcomes are unchanged. Windows/Linux live execution remains unqualified.

## Retain Clarification Evidence

```sh
python3.12 reviewer.py export-qualification
```

For completed runs, the export now includes original clarification questions/PIR/template/dossier, saved terminal responses and receipts, sealed submitted responses and binding records. When retained pre-invocation snapshots are available, it copies the original clarification pause state, run specification and pause result. This checkpoint subset is for transition inspection; it is not a full recovery archive. Missing referenced records are listed explicitly in each run's `clarification_inventory`; no evidence is reconstructed.

Final reports are included with their manifests and existing PDF, JSON, CSV and LaTeX outputs, preserving exact bytes and hashes. `final_report_inventory` distinguishes report inputs matching the current run from historical or unavailable input bindings. Report compilation logs, environment files, invocation logs and unrelated files are not selected. Export makes no provider calls or solver runs and does not submit an approval or modify the run.
