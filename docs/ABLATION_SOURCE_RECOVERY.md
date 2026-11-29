# Recovered paired-ablation source and study provenance

The uploaded launcher, engine export, design and guard-fix archives have been
inspected and are distributed together in the versioned
[paired-ablation source bundle](ABLATION_SOURCE_BUNDLE.md) attached to the
existing `v0.1.0-phase1-review` prerelease.

## Verified scope

- All ZIP CRC checks passed. All 2,483 engine-export file identities are recorded;
  1,957 Python files passed syntax checks.
- The launcher design equals the separate design archive. All four guard-fix
  files are byte-identical to the full launcher snapshot.
- All 119 assessment/export files match the assessment evidence in the existing
  published evidence asset byte for byte.
- The 535 sealed study records pass canonical SHA-256 checks. All 135 endpoints,
  54 A2 fork-parent bindings and the recorded human-review bindings verify.
- The stored decisions contain 24 approval-only cases and three representation
  revisions. This verifies recorded bindings, not independent human authorship.
- All 61 original launcher tests passed freshly with networking blocked and
  mock provider responses. No live provider request, code-generation campaign or
  optimizer run was started. This is local offline qualification, not new live
  or cross-platform engine qualification.

## Source reconstruction boundary

`expected_engine_source.json` contains 432 runtime source/configuration hashes;
all match the uploaded engine ZIP. Historical qualification and the sealed study
manifest agree on 434 hashes, including two locally enrolled export omissions:

- `src/hlrd_safe/evidence/__init__.py`
- `src/hlrd_safe/evidence/sprint5_package.py`

Those two files are still absent from the uploaded engine ZIP. Their bytes were
recovered from the separately preserved M2 source and match the hashes already
recorded in the historical ablation qualification. They are explicitly labelled
as separate recovery, never as files originally present in that ZIP.

Every one of the 434 active-engine file bodies, plus four original fixture files
needed by the launcher tests, already exists in the pinned published evidence
asset. A new `ablation_engine` catalogue group references these existing objects;
the asset and all older evidence-group shards remain unchanged. The launcher
source/configuration/tests are preserved verbatim under
`historical/ablation/launcher/`, outside the installed scientific package.

```sh
hlrd-safe materialize-historical --group ablation_engine \
  --repository . --output restored-ablation-engine
```

This restores 438 files without executing them. It restores the active frozen
engine and minimal test support, not all 2,483 files from the original export.
The complete uploaded export inventory is preserved separately.

## Recheck the full uploaded study

The CI workflow downloads the published four-archive bundle, verifies the
sidecar and outer bundle digest, then checks all four embedded archives against
the committed recovery report (byte size, SHA-256, entry count and ZIP CRC).
It extracts only the launcher and engine ZIPs as opaque files into the runner's
temporary directory. It then runs:

```sh
hlrd-safe audit-ablation-source \
  --launcher-archive /path/to/HLRD-SAFE-paired-ablation.zip \
  --engine-archive /path/to/HLRD_54295_ablation_source.zip \
  --repository .
```

The command reads ZIP members directly, never extracts or executes archived
Python, and compares every one of the 946 study files and 2,483 engine-export
files against the sharded SHA-256 inventories committed in this repository.
It verifies the 535 sealed study records, all 135 branch endpoints, 54 A2 fork
parent-state bindings, 24 recorded approval-only cases and three representation
revisions. The 432 expected runtime source/configuration files are separately
reconciled against the 434-file qualification manifest, preserving the two
labelled local export omissions.

This full archive-to-inventory check now runs in CI from the published release
asset; it is not limited to the smaller 119-file assessment export or the
438-file engine restoration group. The older published evidence ZIP and its
pinned object shards remain unchanged.

The 946 study-file inventory is in
`evidence/ablation_recovery/study_inventory.json`. The original blinded
assessment handoff containing 58 formulation artifacts and 58 matching blank
templates is retained as historical provenance, but is no longer emitted as a
CI artifact because all 58 assessments have since been completed. See
[assessment handoff instructions](ABLATION_ASSESSMENT_HANDOFF.md) for the
historical procedure and [current assessment results](ABLATION_AUDIT.md).

## Qualifications retained

All 58 mathematical assessments are complete and imported separately from the
original blank handoff. The three representation-unresolved verdicts are
completed outcomes. Assessments were conducted by the author, who also performed
A3 review; they are not independent. Solver feasibility was not evaluated.
Operational acceptance is not mathematical validity. Usage remains incomplete; 135 branch evaluations are nested within 27 paired initial
candidates. Recorded review bindings do not independently authenticate human
authorship. Recovering and distributing the ablation source does not resolve
unrelated earlier M2 controller linkage, author approval of licensing/citation
or live solver qualification.
