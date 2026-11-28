# Phase 1 foundation scope

Implemented: isolated installable package and repository layout; preserved source
byte inventories; deduplicated historical evidence asset; distinct M0/M1/M2
policy registry; one final M1 dataset with separate historical provenance; per-case M2 execution identities; offline CLI;
deterministic descriptive regeneration; stored-byte verification; safe
restoration; exact case inspection; deterministic case-level evidence export
and export verification; source-to-system provenance documentation; tests;
and cross-platform CI.

The primary comparison contains three systems: M0 0/54, M1 51/54 and M2
54/54. The final M1 dataset is `results/published/M1/M1.jsonl`; earlier
records and the three corrective replacements remain traceable through
historical provenance rather than a second primary M1 system. Case exports
bind exact run IDs, archived result entries and evidence groups. A first-request
prompt is included only for an exact run-ID match.

The reviewer package provides installation, offline regeneration, evidence
verification and exact case export. Fresh M0/M1/M2 adapters, M2 compiled review,
revision, recovery and final reports are implemented separately from the
historical evidence. Live qualification is limited to the documented Mac
configuration; see [reviewer execution qualification](REVIEWER_EXECUTION_QUALIFICATION.md).
Earlier successful offline CI does not establish live Windows/Linux support
or imply that the latest commit has passed CI.

The four-archive paired-ablation source bundle and SHA-256 sidecar are attached
to the existing `v0.1.0-phase1-review` prerelease. CI downloads this published
bundle, verifies the sidecar and outer ZIP, checks all four embedded archive
sizes, SHA-256 values, entry counts and CRCs, and runs the full stored-byte and
recorded-binding audit for the launcher study and engine inventory. This is a
data-only audit; it does not execute archived code or run a provider or solver.

## Paired-ablation mathematical assessment — complete

All 58 distinct formulation assessments are complete across 27 paired initial
candidates and 135 dependent branch evaluations. Three
`REPRESENTATION_UNRESOLVED` verdicts are completed assessment outcomes, not
pending reviews.

Branch-level mathematical assessment is: A0, 21 valid/3 invalid/3
representation unresolved; A1, 21/3/3; A2, 27 valid; A2+, 27 valid; and A3,
27 valid. Operational acceptance remains A0 27/27 (ungated), A1 0/27, A2
24/27, A2+ 25/27 and A3 27/27. A3 comprised 24 approval-only reviews and
three representation-only revisions. The additional A3 operational acceptance
relative to A2+ is 2/27 (7.4 percentage points).

The author conducted the mathematical assessments and A3 reviews; these are
not independent assessments. Solver feasibility was not evaluated. The
installable wheel now carries the 58 original raw JSON assessment files and
their source-archive provenance manifest alongside the sealed JSONL index.
`hlrd-safe audit-adjudications` verifies these records, raw-file hashes,
formulation links, all 135 branch rows and the aggregate counts from any
working directory, without requiring the large historical evidence ZIP.
`reproduce-results` exports the same raw assessment files and provenance
separately from the immutable pre-assessment branch CSV. The CI workflow runs
this package-only audit on every supported OS/Python matrix and no longer
publishes the superseded blank-template handoff as a current assessment
artifact. The manuscript-ready table and text are in
`docs/PAIRED_ABLATION_MANUSCRIPT_TEXT.md`. Aggregate data are in
`results/published/ablation/mathematical_assessment_summary.json`,
`results/published/ablation/mathematical_assessment_summary.csv` and
`results/published/ablation/paired_comparisons.json`.

The source-recovery report at
`evidence/ablation_recovery/report.json` and the blank assessment handoff are
retained as historical pre-adjudication artifacts; their earlier pending
status is superseded by the completed assessment summary. The source-recovery
hash inventory is not rewritten.

## Remaining Phase 1 limitations

The paired-ablation token ledger has 1,280,027 measured terminal tokens.
One failed streamed attempt has no complete measured usage; the full measured
total remains unknown. The 1,567,617 accounted tokens are operational
reservations, not measured billing or a proven billing upper bound.

MIT software licensing and the software/paper author lists are approved.
Evidence redistribution terms, the two deferred disclosures and final
citation/release identifiers remain author decisions. Historical controller
linkage for carried M2 cases and the reproduction limitations listed in
[Paper Reproduction](PAPER_REPRODUCTION.md) remain explicit qualifications.

The offline assurance suites, paired-ablation assessment audits, Tables 8–9,
A.14 and S4–S10 exports, and five-point demand-sensitivity replay are packaged.
Exact publication artwork is not fully regenerated. Live execution is qualified
only on the documented Mac configuration; Windows/Linux live execution, hosted
services and fresh paired-ablation execution are outside that qualification.
The submission commit, final bundles, merge and release tag are not approved.

## Per-artifact evidence linkage

The completed study upload is now integrated by formulation hash. All 58 original
sealed assessment JSONs are preserved verbatim under
`results/published/ablation/adjudications/`. The provenance manifest records the
uploaded ZIP identity, original member paths, raw record SHA-256 values and
sealed payload hashes. The installed package includes the same records in
`adjudications.jsonl`.

`adjudicated_branches.csv` preserves the completed upload's 135 rows. Each verdict
is checked against its formulation's sealed assessment. Every other field matches
the original pre-adjudication `branches.csv`; that original export remains
unchanged. Branch totals and the 52 valid / 3 invalid / 3 representation-unresolved
artifact totals are derived from these records and reconcile with Supplementary
Table S1. No individual verdict is inferred from aggregate counts.

`hlrd-safe audit-ablation --repository .` verifies both the historical assessment
export and the completed verdict-to-hash mapping. `reproduce-results` emits the
original operational CSV and the separate adjudicated CSV/assessment records.
These are recorded author assessments, not independent reassessment or evidence
of solver feasibility. All 58 assessments are complete, including the three
representation-unresolved outcomes.

## Completion audit and proposed freeze

See [submission-freeze readiness](SUBMISSION_FREEZE_READINESS.md) for the
receipt-level usage reconciliation, current-controller freeze comparison and
remaining author decisions. Both audits are reproducible through
`audit-research-records`. They preserve incomplete measured usage and earlier
controller linkage as explicit qualifications; no experiment is reopened.
