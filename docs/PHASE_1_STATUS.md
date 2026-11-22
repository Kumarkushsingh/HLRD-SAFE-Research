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

The four-archive paired-ablation source bundle and SHA-256 sidecar are now
attached to the existing `v0.1.0-phase1-review` prerelease. The live Release API
confirms both assets, and GitHub's computed ZIP digest matches the pinned bundle
digest. The bundle includes the original launcher, engine export, design and
guard-fix archives. CI now downloads this published bundle, verifies the
sidecar and outer ZIP, verifies all four embedded archive sizes, SHA-256 values,
entry counts and CRCs, and runs the full stored-byte and recorded-binding audit
for the launcher study and engine inventory. This is a data-only audit; it
does not execute archived code or run a provider or solver.

Not claimed complete: paper-specific typeset figure reproduction, fresh engine
execution adapters, 58 mathematical adjudications, complete token-usage ledger,
author-approved licence and paper citation, complete historical controller
provenance, hosted website or laboratory, and cross-platform live solver
qualification.

CI qualification covers the portable package and the pinned, data-only archive
audit. It does not qualify native solver execution, Docker isolation, licensed
solver operation, or live adapters.

Phase 1 closure still requires the remaining source/provenance decisions and
author approval of licensing and citation metadata. Phase 2 is the public
research website; local and hosted live laboratories remain later, separately
qualified capabilities.

Paired-ablation assessment integrity and recorded-pairing checks are implemented
through `audit-ablation` and `audit-ablation-source` (see [scope and source
recovery](ABLATION_AUDIT.md)). All 58 formulation artifacts remain pending
mathematical adjudication, and the usage ledger remains incomplete. The 434-file
active engine is restorable from existing evidence objects; the original
launcher and engine export are also distributed in the versioned release bundle.
