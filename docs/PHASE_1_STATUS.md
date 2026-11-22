# Phase 1 foundation scope

Implemented: isolated installable package and repository layout; preserved source
byte inventories; deduplicated historical evidence asset; distinct M0/M1/M2
policy registry; original/reconciled M1 results; M2 release labels; offline CLI;
deterministic descriptive regeneration; stored-byte verification; safe
restoration; exact case inspection; deterministic case-level evidence export
and export verification; tests; documentation; and cross-platform CI.

The four reporting views remain separate: M0 0/54, original M1 48/54,
S4-reconciled M1 51/54, and M2 54/54. Case export binds the selected view to
its exact recorded run ID and archived result entry. It includes a recorded
first-request prompt only when an exact run-ID match exists; it never guesses
from a shared logical case ID.

Not claimed complete: paper-specific typeset figure reproduction, fresh engine
execution adapters, ablation execution-source recovery, author-approved licence
and paper citation, complete historical controller provenance, hosted website
or laboratory, and cross-platform live solver qualification.

CI qualification covers the portable package only. It does not qualify native
solver execution, Docker isolation, licensed solver operation, or live adapters.

The next Phase 1 acceptance step is a clean-checkout reviewer journey:
install -> inspect one case -> regenerate published tables -> export and verify
that case. Phase 2 is the public website; live local/hosted laboratory work
remains a later, separately qualified capability.
