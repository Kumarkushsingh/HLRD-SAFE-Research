# HLRD-SAFE five-branch paired formulation ablation

This is an isolated supporting-study launcher for the uploaded **5.42.95 source**.
It imports Stage 1 agents, normalizers, checkers and rendering from your existing
5.42.95 project. It does not install over that project, write its outputs, run
code generation, invoke Gurobi, or require a Gurobi licence.

## First commands on your Mac (offline only)

Save `HLRD-SAFE-paired-ablation-runner.zip` in Downloads, then:

```bash
unzip -n "$HOME/Downloads/HLRD-SAFE-paired-ablation-runner.zip" -d "$HOME/Documents" &&
cd "$HOME/Documents/HLRD-SAFE-paired-ablation" &&
python3 QUALIFY.py --repo "$HOME/Documents/HLRD-SAFE-5.42.95-sum-domain-corrective-release" &&
bash ABLATION.sh prepare --token-ceiling 2100000 &&
bash ABLATION.sh status
```

The 2,100,000-token ceiling reflects your last stated remaining budget. Check
that this is still the budget you want BEFORE `prepare`; substitute a lower
ceiling if needed. It is a study guard, not a promise all branches will fit.
Requests reserve a conservative prompt-byte/output/retry allowance. Missing
provider usage and uncertain delivery charges retain that allowance instead of
being recorded as zero. The ceiling may therefore pause execution before the
provider balance is exhausted. Preparation needs all nine source states in the
completed M2 campaign. If it blocks, retain its error; do not recreate or reset
M2.

Qualification blocks networking and runs the included offline tests against
the actual engine. It checks that your sources match the uploaded sources.
A prepared study binds engine and runner hashes. Later source changes block
new calls. The shipped qualification report is evidence from the implementation
workspace; run qualification locally before preparing your Mac study.

## Start the actual study

After qualification and preparation both pass:

```bash
bash ABLATION.sh resume --live
```

This asks for the provider API key if it is not already set. It generates all
27 initial slots in the frozen shuffled order (with a fresh planning step per
draw), evaluates A0/A1/A2, completes A2+, and stops at the first A3 review.
Planning refinement and transport recovery are separately journalled overhead;
they do not replenish the two automatic formulation repair allowances.

Repeat `resume --live` to continue from saved work. Complete responses are
replayed after interruptions, rather than resubmitted. A delivery with uncertain
outcome stops; it is not silently retried. Malformed/unavailable candidate output
is retained as NOT_EVALUABLE, with unavailable CVR, rather than a favourable
replacement draw. Unavailable endpoints can be rejected in A3 but not approved.

## Human review

The output identifies the dossier, binding and decision-template paths. Open
the dossier and inspect the grounded scenario, initial formulation and full A2
repair history. Do not inspect A2+ results before the A3 decision. A2+ results
are excluded from the dossier. Fill a COPY of the decision template with your
actual decision, name, role, attestation and review duration in seconds. Keep
all five candidate/history hash fields unchanged.

Decisions:
- `APPROVED`: the automatic acceptance gates must also pass; use intervention
  type `approval_only`.
- `NEEDS_REVISION`: supply structured `issues`, `required_revisions`, and type
  `mathematical_revision` or `representation_only_revision`. This requests one
  bounded repair through the existing agent. It does not authorise manual edits
  to the candidate or a software/checker fix.
- `REJECTED`: use type `reviewer_rejection`. Rejection is a legitimate endpoint.

Example issue structure (replace the contents with the actual reviewed defect):

```json
{
  "issue_id": "review_issue_1",
  "category": "S2",
  "severity": "major",
  "affected_elements": ["ACTUAL_REQUIREMENT_ID"],
  "observed_interpretation": "Describe the observed interpretation.",
  "intended_interpretation": "Describe the intended problem meaning.",
  "required_change": "State the requested correction without copying private reference equations."
}
```

Record the completed decision file:

```bash
bash ABLATION.sh decide --candidate CANDIDATE_ID --decision-file /absolute/path/to/completed_decision.json
bash ABLATION.sh resume --live
```

If a human repair was requested, the launcher creates a **final** review binding
and template. Review the repaired candidate and approve if eligible or reject;
a second human repair is forbidden. Reviewer decisions are never generated or
approved automatically. Branch A3 is always based on A2, never A2+.

## Mathematical adjudication and export

After all 27 A3 reviews are complete:

```bash
bash ABLATION.sh assessment-pack
```

Give the resulting `assessment_pack` folder to the mathematical assessor, not
an export containing branch labels or system verdicts. It contains formulations,
grounded problem information and an 11-item assessment checklist. Exact shared
artifacts are deduplicated. Assign VALID, INVALID, REPRESENTATION_UNRESOLVED or
NOT_EVALUABLE with reasons; retain the artifact hash. Declare whether the
assessor is independent of the A3 reviewer. If you perform both roles, declare
`independent_of_A3_reviewer: false`; do not claim independent adjudication.

```bash
bash ABLATION.sh adjudicate --decision-file /absolute/path/to/completed_assessment.json
bash ABLATION.sh export
```

Exports contain branch rows, paired rescue/regression comparisons and separate
usage accounting. Until adjudication, mathematical validity remains pending;
a gate pass is not substituted for mathematical ground truth. Branch cumulative
costs inherit shared initial/A2 work and must not be summed as physical spending.
Use the global ledger for study expenditure. Unknown usage/runtime remains
unknown. Human revision type in branch rows is the reviewer's classification;
it is not inferred mathematical proof.

## Delivery interruption recovery

Inspect the saved error, request and receipt first. If a response already exists,
resume replays it; the launcher forbids a replacement call. If delivery failed
or is uncertain and you deliberately choose another delivery attempt of the
same request:

```bash
bash ABLATION.sh retry-delivery --delivery /absolute/study/path/to/calls/0001/delivery.json --reason "Your actual recovery reason"
bash ABLATION.sh resume --live
```

Prior receipts and uncertain charges are retained. This command does not reset
semantic repair budgets, clear rejected candidates or bypass the token ceiling.
Do not use it to obtain a better answer after a saved response. Checker defects
require a separate correction/qualification decision and consistent replay of
saved artifacts; do not edit frozen sources or study evidence in place.

## Interpretation

There are **27 initial draws and 135 dependent evaluations**, not 135 independent
experiments. Primary comparison: A3 versus A2+. Report A0-to-A1 blocking,
A1-to-A2 correction and A2-to-A2+ extra-attempt effects separately. On gate-passing
A2 endpoints, A2+ carries forward while A3 can detect overlooked defects: report
that as oversight benefit. Separate mathematical repairs, representation repairs
and engineering interventions. No positive HITL effect is assumed.

The package contains no provider credentials, licence files or original campaign
outputs. The full final scientific protocol is included as `protocol.md`.
