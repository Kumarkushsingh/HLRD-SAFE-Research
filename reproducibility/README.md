# Reproducibility Audit Records

For installation and execution, use the [Reviewer Guide](../docs/REVIEWER_GUIDE.md).
Offline commands and their output scope are maintained in the
[Reproduction Guide](../docs/REPRODUCIBILITY.md); table/figure-specific routes
are in the [Paper Reproduction Map](../docs/PAPER_REPRODUCTION.md).

This directory contains retained audit and qualification records, not another
installation path or a second canonical result dataset.

| Records | Purpose |
|---|---|
| [Stored evidence verification](phase1_verification.json) | Recorded evidence-asset verification at its stated snapshot |
| [Saved-solution replay](phase1_saved_evidence_replay.json) | Recorded numerical replay of retained solutions, not a fresh solve |
| [Paired input/reference identities](paired_identity/README.md) | 51 shared M1/M2 pairs, benchmark identities and reference qualifications |
| [Local qualification records](qualification/) | Source-bound live-example, revision, recovery, clarification and export audits |
| [Historical audit bundle](../docs/phase0/README.md) | Earlier scientific-source and evidence reconciliation |

Read each record's scope and source identity. A recorded PASS does not qualify
later source versions, every operating system or every workflow branch.
Source/evidence assets are pinned separately by [the asset manifest](../artifacts/asset.json)
and the [provenance index](../docs/provenance/README.md).
