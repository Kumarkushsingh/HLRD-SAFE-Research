# Reviewer execution qualification

Published campaign results, offline compatibility checks and new live examples
are three separate evidence sets. None is pooled into the paper's accuracy
counts. PR #1 is merged and v0.1.0 is published. The release does not expand
the live qualification scope recorded below.

## Problem clarification

When M2 returns `await_human_clarification`, run `python reviewer.py clarify --run-dir RUN_DIRECTORY` for the terminal questionnaire. Review the answers and SAVE, then continue separately with `clarify --live`. The structured-file route remains available for questions outside the typed control form. Clarification returns through grounding and PIR–context alignment and cannot approve a formulation or reset repair counters.

The Mac canary `reviewer96_m2_20261128T124229Z_ca5e16d6aa` has now received independent artifact inspection: original questions/pause checkpoint, saved terminal answer and receipt, final PIR controls/grounding/alignment, separate approval, matching report PDF and saved-primal validation verify. All 883 indexed files in the 16-run export pass integrity checks; all 14 successful saved primals pass replay. Inspection is complete with a specific qualification: no sealed clarification submission or invocation-binding receipt is included, so exact consumed-response identity remains unproven. The earlier structured clarification also lacks an exported saved answer. See [the artifact audit](../reproducibility/qualification/clarification_export_20261128_audit.json) and [Problem Clarification](CLARIFICATION.md). No historical rerun is required. Windows/Linux live execution remains unqualified.

## Default human-review sequence

```sh
python3.12 reviewer.py review --run-dir "$M2_RUN" --open
```

Read the compiled PDF fully. The command returns without asking for a decision.
When ready, start the questionnaire in a separate command:

```sh
python3.12 reviewer.py decide --run-dir "$M2_RUN"
```

Review the decision preview, attest and type SAVE. No engine call is made.
Only afterward, explicitly resume paid execution:

```sh
python3.12 reviewer.py resume --run-dir "$M2_RUN" --live
```

`decide --open` now only opens the dossier and returns DOSSIER_READY. If decide
has to prepare a new dossier, it also returns before asking questions. Repeat
decide without --open after reading. Completed runs stay read-only.

## Offline corrected-checker compatibility

```sh
python3.12 reviewer.py compatibility
```

This needs the evidence asset and Pydantic, either in the prepared reviewer venv
or installed from release/5.42.96/reviewer-test-requirements.txt. It needs no API
key, Docker or solver licence. It reads all 51 accepted final M1 and 54 M2
programs by their recorded code hashes. The comparison uses the bundled pre-r5
M1 original/S4 and M2 engines, then their explicit corrected overlays. It checks
only scenario_grounding_override_check. It does not execute generated Python,
re-solve models, re-certify every historical gate or change any result.

The committed case-level report is
reproducibility/qualification/r5_grounding_compatibility.json. All 105 programs
pass both versions of this check. Unsupported or failed cases would remain
visible as baseline disagreement, regression or error, never as silent skips.
The separate failed fresh repair-3 fixture demonstrates the newly recognized
read-only copy. Negative tests cover mutation, filtering, shared-value changes,
shadowing, escape and identity observation. Compatibility on these cases is not
a universal correctness claim.

## Preserve new live evidence

From the installed r5 or later folder, run:

```sh
python3.12 reviewer.py export-qualification
```

The command reads completed fresh reviewer runs, including failures, and creates
an indexed ZIP under outputs/reviewer96/qualification_exports. It retains
result/spec/source identities, available qualification reports, validation
reports, available numerical/context payloads, generated-code artifacts, review bindings/decisions, clarification bundles/submissions/receipts, available original pause checkpoints and final-report outputs. Missing clarification references and report-input binding status are inventoried. Selected files
are hashed; original files are not changed. Credentials, licence files,
environment files, invocation logs and standalone raw provider payload files are excluded.
Credential-bearing JSON fields cause export to stop rather than upload them.
The command never uploads anything or starts a provider/solver call. Review the
ZIP and provide it for independent evidence inspection. This is not a full
resume checkpoint archive; failed invocation/provider-usage evidence remains in
the original local outputs folder.

The local summary distinguishes recorded outcomes from independently replayed
artifacts. The inspected export and its replay limits are documented below.

## Live qualification procedures and status

Use dedicated fresh qualification run IDs. Preserve the complete local outputs
and do not modify saved engine state, erase histories or reset repair budgets.

### Revision and second review — controlled test completed

The controlled representation-revision sequence completed successfully in
`reviewer96_m2_20261126T170330Z_eb9d7c9388`. The retained request explicitly
alleges no mathematical defect. It reverses the capacity operands and inequality
direction equivalently. Artifact inspection verifies a new formulation/state,
recorded semantic and structural PASS bound to that revised formulation, a
second saved approval, and a validated-feasible completion. This qualifies the
revision workflow, not correction of a mathematical error. General procedure:

1. Start a fresh M2 qualification case under the recorded provider/settings.
2. Review its actual dossier. If a genuine correction is needed, select
   NEEDS_REVISION and give specific multiline feedback. Do not invent a defect
   in a valid formulation to create a favorable study outcome.
3. Save, then resume explicitly with --live. The original budget and verifier
   must govern the revision. The revised candidate must return to a new review
   with different candidate/state bindings. The previous decision must be stale.
4. Read the new dossier, record a new genuine decision, and resume separately.
5. Record the resulting status and numerical validation, including failure.

If a deliberately defective candidate is needed for a controlled route test,
use a separately identified test fixture and label the result as controlled
qualification. Do not relabel it as a naturally occurring human correction or
insert it by editing the state of a genuine run. Existing offline tests cover
synthetic routing; the completed controlled live sequence is recorded separately
from both those tests and the published campaign.

At await_human_repair_feedback, approval must remain unavailable. Use review to
read the guidance-only dossier and decide to collect guidance. The printed
feedback command, rather than approval resume, must consume the bound feedback.

### Infrastructure recovery and requalification — controlled test completed

Use a dedicated run with an observed or deliberately controlled, documented
infrastructure interruption. Retain its original checkpoint and event log.
An interrupted provider request may have consumed tokens even without a saved
response; never impute that usage as zero.

```sh
python3.12 reviewer.py recover --run-dir "$RECOVERY_RUN" --live
```

Only the documented typed provider retry, genuine checkpoint interruption and
structured container-export licence-expiry classifications are admitted. Do not
turn a scientific terminal failure into an infrastructure retry. There is no
automatic M0/M1 restart adapter.

When a newly qualified worker is required, run setup first, then explicitly:

```sh
python3.12 reviewer.py recover --run-dir "$RECOVERY_RUN" --use-current-qualification --live
```

Inspect the preserved prior attempt and the hash-linked active qualification
history. If recovery subsequently pauses at review, complete review/decide/
resume and verify that the same new qualification hash remains active. Original
run identity, previous reports, repair counts and failed-attempt evidence must
remain retained. Do not clear failure fields manually. The controlled interrupted-invocation sequence completed on the tested Mac
with a replacement qualification, new human review and validated-feasible
completion. Other error classifications and live platforms are not thereby
qualified.

## Platform scope

The reported live examples were on the user's Mac with Docker and a named host
Gurobi licence. Windows/macOS/Linux CI covers offline/interface tests. Live
Windows/Linux and additional CPU architectures are not claimed qualified.

## Artifact inspection of the 2026-11-26 local export

The separately supplied `HLRD_SAFE_Local_Qualification.zip` has SHA-256
`3b90dd83e82ee7791daf5ae9ec9c1903965a8fc9ab54047e7f4c887abcee77da`.
Its 159 indexed files pass size/hash checks, with no extra, duplicate, unsafe or
linked entries. The headline qualification summary uses the system names M0,
M1 and M2:

| System | Qualification result |
| --- | --- |
| M0 | Formulation rejected; solver not run |
| M1 | Successful run; saved solution passed independent numerical residual replay |
| M2 | Successful runs; saved solutions passed independent numerical residual replay |

The five-run audit retains earlier attempts and checker-version provenance.
They are not additional systems or headline comparison rows. All fresh
qualification records remain separate from paper campaign counts.

The audit checks run/spec identities, qualifications and source-manifest
internal digests, accepted code/map hashes, four complete dossier bundles,
and saved questionnaire receipts. Both M2 final checkpoints contain an approval
matching saved decisions. Their saved numerical solutions pass all 13 residual
families at tolerance 1e-5 (maximum residual about 3.55e-15), using the retained,
source-manifest-bound validator and decoded solver transport context. No
candidate execution or optimization is performed during this audit.
The original export omitted M1's primal payload. The separately supplied
`M1_PRIMAL_EVIDENCE.zip` restores that existing evidence without rerunning M1.
Its SHA-256 is `458d7ac98b2d329eb96e0797a57266e8dabc7866f5678cace88b6407fd76fbb2`.
The supplemental result file is byte-identical to the original inspected result,
and the container payload matches that result's recorded hash. Its saved solution
passes all 13 residual families at tolerance 1e-5, with maximum residual about
3.55e-15. The validator bytes match the M1 qualified source manifest.
See `reproducibility/qualification/m1_primal_20261126_audit.json` for the
case-level bindings and residual report. The earlier five-run audit remains an
accurate record of what the original export alone contained.

See `reproducibility/qualification/local_export_20261126_audit.json` and the
companion audit script. The script requires the exact export and trusted
retained `solution_validation_report.py`; its hash must match each M2 qualified
source manifest. Run with regular Python, not python -O (assertions are used):

```sh
python reproducibility/qualification/audit_local_export_20261126.py --archive /path/to/HLRD_SAFE_Local_Qualification.zip --validator outputs/reviewer96/engines/M2/src/hlrd_safe/validation/solution_validation_report.py --output local_export_audit.json
```

This does not independently establish global optimality or live recovery.
Sealed run-local decision files, pre-resume state snapshots, full qualified
source trees and qualification handoff artifacts are not included. Additional live platforms remain pending. Controlled replacement-qualification
recovery is documented below. Raw local archives are not committed to GitHub.

## Controlled revision export inspection

The subsequent seven-run export has SHA-256
`40e0069439526bd5e43b4e9394e10086a559fe67a980da7da816302d8dd7747b`.
All 246 indexed files and seven complete dossier bundles pass integrity checks.
Every previously indexed file from the five-run export remains byte-identical.
The controlled run retains NEEDS_REVISION followed by a fresh APPROVED decision.
The capacity AST changes from capacity >= flow to flow <= capacity by exact
operand exchange; capacity metadata, other constraints, sets, parameters,
variables, objective and domains are unchanged. One human-guided revision is
recorded. Both newly exported M2 saved solutions pass all 13 residual families,
with maximum residual about 3.55e-15 at tolerance 1e-5. No generated-code execution,
provider call or optimization occurs during this audit.

See `reproducibility/qualification/controlled_revision_20261126_audit.json`
for decision/file/candidate bindings and residual reports. Live stale-decision
submission was not attempted; changed bindings and a fresh second approval are
verified. The terminal-resume rejection is supported by the supplied terminal
output, since invocation logs are excluded from the export. Historical campaign
results remain unchanged; the subsequent controlled recovery audit is recorded
below.

## Recovery export inspection

The eight-run export has SHA-256 `a21485e9a5f0738921224d4553bed6aa65b7e82870069fecee266eccabf962a2`.
All 291 indexed files and eight complete dossier bundles pass integrity checks;
all previously exported files remain byte-identical. The recovered run is
`reviewer96_m2_20261126T181400Z_ff7aa24016`.

The hash-linked active-qualification sequence preserves the original run
identity and qualification `c7d90e0f5480cbaa9442fcc077b76de5043a610bd57b49a3fe4d1807e6e841df`,
then binds replacement `5ccc226724affad2b465b1eb75eb81e28335cf8e5f184a0f6e8b81bb2abe4059`
through binding `ee8343ceec5084279d150f86debf7d0af5c23fd15e431b3d6cc59e006058e7fc`.
The supplemental recovery receipt records interrupted_m2_invocation and
state_edited=false. Its original log records KeyboardInterrupt during streamed
PIR extraction. Snapshot inventory bindings agree for the original identity,
spec, interrupted log and checkpoint hash. The supplied inventory is the
engine-invocation snapshot after promotion; the full earlier pre-promotion
snapshot directory is not included and is not claimed fully reverified.

The new review and saved approval bind the final formulation. Execution's
internal qualification digest and worker image match the replacement report,
and the supplied final resume output retains the same active binding. The
original source-plan repair budget is preserved. The saved solution passes all
13 residual families at tolerance 1e-5 (maximum residual about 3.55e-15), using
the source-manifest-bound retained validator. No optimization or generated-code
execution occurs during this audit. See
`reproducibility/qualification/recovery_20261126_audit.json`.

This qualifies controlled interrupted-invocation recovery on the tested setup;
it does not qualify every provider-transport or licence-expiry branch. Interrupted
streaming-request usage is incomplete unless recoverable provider accounting
supports it; missing usage must not be treated as zero. Automatic viewer launch
was not confirmed; the PDF compiled and the user used manual viewer commands
before approval. Published campaign records remain unchanged. These scoped
qualification records are retained with the published v0.1.0 release; later
documentation maintenance does not extend their coverage.
