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


## Release-bundle CI qualification

The published source-bundle verification is implemented and passed on commit
`478e3b498e60987169b5e1d44205204ecb8ed113`. Both the push workflow
[44987857860](https://github.com/Singhkrkush/HLRD-SAFE-Research/actions/runs/44987857860)
and pull-request workflow
[44987861597](https://github.com/Singhkrkush/HLRD-SAFE-Research/actions/runs/44987861597)
completed successfully with all seven jobs passing. The portable package matrix
covers Ubuntu/Python 3.10–3.13, Windows/Python 3.12 and macOS/Python 3.12;
the suite contains 44 tests.

The published-evidence job downloaded the pinned release bundle and checksum
sidecar, verified the sidecar and outer ZIP, and checked all four embedded
source archives against the committed recovery report (byte sizes, SHA-256,
entry counts and CRC). It then passed the full read-only archive-to-inventory
audit:

- 535 sealed study records and 135 branch endpoints verified;
- 54 A2 fork-parent states rederived from stored state;
- 24 recorded approval-only cases and three representation-revision cases;
- all 946 study files and 2,483 engine-export files matched the committed
  sharded SHA-256 inventories;
- all four source archives passed the metadata and CRC checks;
- the 438-file active historical engine/test-support restoration passed.

The same job materialized and uploaded a blinded assessment handoff containing
58 distinct formulation artifacts, 58 matching blank templates and a README
(117 files total). Artifact:
[14740606882](https://github.com/Singhkrkush/HLRD-SAFE-Research/actions/runs/44987861597/artifacts/14740606882).

This is a successful offline stored-byte and recorded-binding qualification.
It did not execute historical source, make provider calls or run a solver.
Mathematical adjudication of all 58 formulations remains pending; recorded
operational approvals do not establish mathematical validity.
