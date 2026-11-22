# Phase 1 foundation scope

Implemented: isolated installable package and repository layout; preserved source
byte inventories; deduplicated historical evidence asset; distinct M0/M1/M2
policy registry; original/reconciled M1 results; M2 release labels; offline CLI;
deterministic descriptive regeneration; stored-byte verification; safe
restoration; exact case inspection; deterministic case-level evidence export
and export verification; source-to-system provenance documentation; tests;
and cross-platform CI.

The four reporting views remain separate: M0 0/54, original M1 48/54,
S4-reconciled M1 51/54, and M2 54/54. Case export binds the selected view to
its exact recorded run ID, archived result entry and actual archive evidence
groups. It includes a recorded first-request prompt only when an exact run-ID
match exists; it never guesses from a shared logical case ID.

The first reviewer journey now passes in CI: clean package installation,
offline result regeneration, inspection of a published case, download and
SHA-256 verification of the pinned evidence asset, and export/verification of
the same MH12 Standard case in both original and S4-reconciled M1 views. The
two exports resolve to different run IDs and result digests; only the original
run has an exact recorded prompt in the published prompt bundles.

Not claimed complete: paper-specific typeset figure reproduction, fresh engine
execution adapters, full ablation raw-study release-asset distribution, author-approved licence
and paper citation, complete historical controller provenance, hosted website
or laboratory, and cross-platform live solver qualification.

CI qualification covers the portable package only. It does not qualify native
solver execution, Docker isolation, licensed solver operation, or live adapters.
The pinned private prerelease assets are uploaded and their GitHub SHA-256
digests match the recorded local checksums.

Phase 1 closure still requires the remaining source/provenance decisions and
author approval of licensing and citation metadata. Phase 2 is the public
research website; local and hosted live laboratories remain later, separately
qualified capabilities.

Paired-ablation assessment integrity and recorded-pairing checks are implemented
through `audit-ablation` (see [scope and source recovery](ABLATION_AUDIT.md)).
They preserve the 58 pending mathematical adjudications and incomplete usage
ledger. The subsequently uploaded execution runner and engine export have now been
verified; see [source recovery](ABLATION_SOURCE_RECOVERY.md). The 434-file active
engine is restorable from existing evidence objects, and the launcher is
preserved verbatim. Full raw-study asset distribution remains separate.
