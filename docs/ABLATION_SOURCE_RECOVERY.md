# Recovered paired-ablation source and study provenance

The uploaded launcher, engine export, design and guard-fix archives have now
been inspected. Their original SHA-256 identities, sizes and file counts are
recorded in `evidence/ablation_recovery/report.json`. The two engine ZIP uploads
are byte-identical; they represent one source export, not two executions.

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

```sh
hlrd-safe audit-ablation-source \
  --launcher-archive /path/to/HLRD-SAFE-paired-ablation.zip \
  --engine-archive /path/to/HLRD_54295_ablation_source.zip
```

This command reads ZIP members directly, never extracts or executes archived
Python, and checks the actual endpoint and review-state bindings. It also checks
both archive SHA-256 values, sizes and entry counts against the recovery report,
then compares every one of the 946 study files and 2,483 engine-export files
against the sharded SHA-256 inventories committed in this repository. The 432
expected runtime source/configuration files are separately reconciled against
the 434-file qualification manifest, preserving the two labelled local export
omissions.

The current CI run verifies the published 119-file assessment group and restores
the 438-file engine group from the pinned asset. It does not have the two
original raw ZIPs in the repository checkout, so it does not invoke the full
archive-to-inventory command; re-run that command locally when those ZIPs are
available. The previous full-source inspection remains recorded in
evidence/ablation_recovery/report.json. The earlier
`audit-ablation` command continues to describe the smaller published assessment
export; that export alone lacks the parent-state records now supplied by the
full launcher ZIP.

The 946 study-file inventory is in `evidence/ablation_recovery/study_inventory.json`.
The CI workflow also creates a blinded assessor handoff containing the 58
formulation artifacts and 58 matching templates only. See
[assessment handoff instructions](ABLATION_ASSESSMENT_HANDOFF.md) and the
[latest Actions run](https://github.com/Singhkrkush/HLRD-SAFE-Research/actions/runs/44982610667);
the uploaded artifact is retained for 90 days.
Full raw study bodies and all original engine-export files have **not** been
added to the older release ZIP or replaced its pinned assets. The original
uploaded archives remain necessary for the full-study command above; distributing
those extra raw records as a separate versioned release asset remains a packaging
task. Launcher and active-engine restoration no longer depend on recovering
additional files from the researcher's old release folders.

## Qualifications retained

All 58 mathematical adjudications remain pending. Operational acceptance counts
are unchanged and do not establish mathematical validity. Usage remains
incomplete; 135 branch evaluations are nested within 27 paired initial candidates.
Recovering ablation source does not resolve unrelated earlier M2 controller
linkage, author approval of licensing/citation or live solver qualification.
