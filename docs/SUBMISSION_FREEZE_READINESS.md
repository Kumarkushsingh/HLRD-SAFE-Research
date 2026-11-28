# Phase 1 submission-freeze readiness

This is a readiness record, not a declaration of a final submission release or
permission to merge. PR #1 remains the review branch. Historical experimental
source, primary results, old evidence shards and release assets are preserved.

## Verified packaging and scientific records

The primary comparison is M0 0/54, final M1 51/54 and M2 54/54. Earlier
M1 records remain historical provenance, not a second primary system. M2 records 30 carried cases and 24 subsequent completions; recorded
execution-release labels are not rewritten. All 58 author mathematical
assessments and 135 linked ablation rows are integrated. Three
representation-unresolved verdicts are complete outcomes. The assessments are
not independent and do not evaluate solver feasibility.

Installation, offline reproduction, exact assessment export, source/evidence
hash verification and the pinned source-bundle checks are covered by CI. This
does not qualify fresh provider, native solver or Docker execution across those
operating systems. Historical saved-solution replay is distinct from a new solve.

## Usage reconciliation

`evidence/phase1_completion/usage_audit.json` records a fresh read-only audit of
the original published study archive. All 101 request/response/receipt bindings
verify. They record 102 provider attempts. Terminal measured usage totals
1,004,802 input + 275,225 output = 1,280,027 tokens.

One receipt is incomplete:
`abl1_mh17_route_blockage_draw01/operations/human_1/calls/0001`.
A failed streamed attempt was followed by a successful attempt. The saved
terminal response reports 16,550 tokens; the receipt retains 304,140 accounted
tokens. The failed attempt's measured usage is unavailable in these records.
Its usage must not be filled with zero or estimated from stream-event counts.
Attempt counts must not be deduplicated by transport call ID: a retried call
can share an ID.

The 1,567,617 accounted tokens reconcile exactly to the stored ledger, but they
are operational reservations, not measured billing or a proven billing upper
bound. The full measured total remains unknown. Closing that gap would require
additional per-attempt provider usage records, not a rerun or a replacement of
historical measurements. Branch cumulative usage includes shared inherited
work and must not be summed as independent physical expenditure.

## Controller-source linkage

`evidence/phase1_completion/controller_audit.json` compares every captured M2
source file with the recorded current freeze: 2,140/2,142 hashes match. The two
differences remain the already disclosed generated `PKG-INFO` and `SOURCES.txt`
metadata; neither is silently repaired. All nine selected current runner,
checkpoint and 5.42.95 controller files match the freeze exactly.

The carried-prefix IDs agree with the 30 recorded earlier-release results; the
other 24 are labelled 5.42.95. This establishes current byte agreement and prefix
consistency. It does not establish which exact earlier controller bytes executed
each carried case. Complete earlier controller linkage remains unresolved.
Newer source compatibility or replay does not establish historical execution
identity. Closing the gap requires authentic earlier controller-source snapshots
and their run/authorization/freeze bindings. No new historical identity is
invented from release names alone.

## Recheck

```sh
hlrd-safe audit-research-records \
  --launcher-archive /path/to/HLRD-SAFE-paired-ablation.zip \
  --repository .
```

Use the original launcher from the verified published source bundle. The command
makes no provider call or optimizer run. `PASS_WITH_QUALIFICATIONS` means the
available records reconcile while the stated gaps remain open.

## Author decisions and final freeze

The MIT software licence and rights holder (Kumar Kush Singh), sole software
author and paper author list are approved. Before a final submission tag,
finalize evidence access/redistribution terms, the deferred usage/controller
disclosures and release-specific citation metadata. No DOI is assigned; do not
invent one. These remaining decisions require author review. Confirm the manuscript
carries the qualifications above, the intermediate case-54 checkpoint and the
M1/M2 acceptance-policy distinction. Then identify the exact reviewed commit,
final assets and their checksums in release notes. Existing pinned assets remain
historical snapshots; a final package must identify any newer source snapshot
explicitly. Merging PR #1 requires the user's approval.

The unresolved measured usage and earlier-controller linkage can be disclosed
qualifications; documenting them does not claim that they have been resolved.
The website and live laboratory remain later phases.
