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

## Validation Scope

Offline checks cover terminal answers, mirroring, invalid input, cancellation, stale/tampered responses, separate live continuation, preserved-engine PIR normalization and routing through grounding, compatibility and later human review. A new live terminal canary should use a fresh study directory after the current run finishes or pauses. Historical engines and campaign outcomes remain unchanged. Windows/Linux live execution remains unqualified.
