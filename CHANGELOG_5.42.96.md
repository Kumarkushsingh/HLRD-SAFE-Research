# 5.42.96 — Integrated Reproducibility Release (qualification candidate)

- Added portable source-distribution reviewer entry point with explicit offline,
  setup, run, review, resume, status, evidence-fetch and assurance commands.
- Preserved distinct M0 / original-online M1 / current M2 source restoration.
- Added exact runtime input and offline fixture provenance from the 5.42.74 archive.
- Added current Gurobi 14 construction-worker setup while retaining the named
  host solver and all historical environment identities.
- Added isolated Docker PDF compilation of the previously tested complete dossier.
- Added per-candidate decision binding and fresh-run output isolation.
- Left all Phase 1 tracked source/evidence bytes, approvals and frozen inventories unchanged.
- No new provider or licensed solver execution was performed during development.
- End-to-end live and platform qualification remains required before final release.

## Active qualification continuation correction

- Persist replacement qualification bindings for subsequent review resumes,
  feedback submissions and recoveries, without rewriting original run identities.
- Retain a hash-linked promotion history and reject missing/altered active
  bindings instead of silently falling back to a retired worker.
- Add recover → review pause → resume regression coverage with isolated
  external collaborators; real live qualification remains separate.
