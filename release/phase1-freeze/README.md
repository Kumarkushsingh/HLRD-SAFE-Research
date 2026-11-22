# Phase 1 Final Freeze Package — author-review draft

**Status: verified draft, not a final freeze.** This consolidates the handover
from scientific reconstruction to platform development. It creates no release,
tag, licence grant or merge approval.

| Record | Purpose |
|---|---|
| `manifest.json` | Pins source baseline, historical release assets, result views and qualifications |
| `source_inventory.json` | Exact size, SHA-256 and Git blob identity of all 316 baseline files |
| `author_decisions.json` | Five outstanding author decisions, including proposed disclosure wording |
| `RELEASE_CHECKLIST.md` | Checks and approvals needed for a final submission release |

The scientific source baseline is commit
`164017b0581ae5402a33690c0dee8a8bca344dd1`, tree
`637f9ee62fb52edda159bf86426b6db5af3b6754`. The enclosing Git commit identifies
this additive freeze kit. This avoids a self-referential checksum: the kit pins
its earlier scientific baseline, while Git identifies the complete kit itself.
The final target commit and tag remain unset until review is complete.

## Consolidated readiness

The four recorded views remain M0 0/54, original M1 48/54, reconciled M1 51/54
and M2 54/54 (30 carried + 24 subsequent completions). All 58 author assessments
and 135 linked ablation rows are integrated. Representation-unresolved verdicts
are completed outcomes; author assessment is not independent and does not
evaluate solver feasibility. M2's additional acceptance gates prevent attributing
the M1/M2 comparison exclusively to HITL.

The baseline passes 61 package tests and both seven-job workflows, including
published-evidence, completed-assessment and source-bundle checks. This establishes
offline packaging capabilities across the tested environments, not live solver,
Docker, licensing or fresh-provider qualification. The freeze kit adds its own
read-only validation and tests; their CI outcome belongs to the enclosing commit.

Receipt reconciliation verifies 101 request/response bindings and 102 provider
attempts. The measured terminal total is 1,280,027 tokens. One failed streamed
attempt has no measured usage; the complete total remains unknown. Accounted
reservations of 1,567,617 tokens are not measured billing or a proven upper bound.

The current source comparison matches 2,140/2,142 files. Only the two disclosed
generated packaging metadata files differ; all nine selected current controllers
match. Complete earlier controller-to-execution linkage for the 30 carried cases
remains unresolved. The case-54 checkpoint is intermediate. These qualifications
are retained, not silently resolved by preparing this kit.

## Existing release versus final source snapshot

The manifest records four assets on the existing private
`v0.1.0-phase1-review` prerelease. GitHub API size and digest metadata were checked
on 22 November 2026. This is distinct from a fresh download/CRC check; the
existing source-bundle CI provides those byte checks separately.

The original repository ZIP corresponds to `14d9461`, not the current review
branch. It must not be presented as the final source snapshot. Do not overwrite
or retag historical assets. A final release must name its exact reviewed commit
and identify a new source snapshot or explicitly use GitHub's source archive for
that commit alongside the preserved evidence assets.

## Validate this draft

```sh
python scripts/verify_phase1_freeze.py --repository .
```

This verifies the pinned baseline Git bytes and reports the five pending author decisions.
In a Git checkout, CRLF-only conversions are allowed solely for Git text files
and are reported explicitly. Files marked `-text`, including evidence JSON/CSV,
require exact bytes. Outside a Git checkout, byte checking remains strict.
It does not contact GitHub or redownload release assets. The stricter command
must currently fail:

```sh
python scripts/verify_phase1_freeze.py --repository . --require-final
```

That failure means author decisions and final commit/tag approval remain open;
it is not a scientific result failure. The author selected MIT for the software, with Copyright (c) 2026 Kumar Kush
Singh. The manifest records `LICENSE` and package licence metadata as explicit
author-approved updates against the unchanged baseline inventory. `CITATION.cff`
remains provisional, and separate evidence terms remain pending. No author list
or evidence licence is invented.

After author decisions, review the complete commit and assets, rerun the
qualified checks and obtain explicit merge approval. The public website and
local/hosted laboratories remain later phases.

The baseline inventory is never rewritten to make a later licence appear
historical. Only explicitly bound licence/packaging and primary-reporting changes are
accepted by the verifier; historical scientific source and evidence overrides
are refused.

## Author-approved primary M1 presentation

The main comparison now shows three systems, with one M1 row: LLM +
Verification & Repair, 51/54. Original M1 endpoints remain in explicit audit
views and the regenerated `historical/` folder. The manifest records the
authorized reporting-only code, tests and documentation changes against the
unchanged baseline inventory. No historical result, scientific engine or
acceptance policy is changed. This does not approve the final freeze or merge.
