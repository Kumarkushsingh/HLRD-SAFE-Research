# Phase 1 Final Freeze Package — author-review draft

**Status: verified draft, not a final freeze.** This consolidates the handover
from scientific reconstruction to platform development. It creates no final
release, public evidence licence, tag or merge approval.

| Record | Purpose |
|---|---|
| `manifest.json` | Pins source baseline, historical release assets, result views, rights scope and prepared citation metadata |
| `source_inventory.json` | Exact size, SHA-256 and Git blob identity of all 316 baseline files |
| `author_decisions.json` | Records approved, prepared, pending and deferred author decisions |
| `RELEASE_CHECKLIST.md` | Checks and approvals needed for a final submission release |
| `docs/EVIDENCE_RIGHTS.md` | Separates the software MIT grant from historical and third-party evidence rights |

The scientific source baseline is commit
`164017b0581ae5402a33690c0dee8a8bca344dd1`, tree
`637f9ee62fb52edda159bf86426b6db5af3b6754`. The enclosing Git commit identifies
the complete review kit. This avoids a self-referential checksum: the kit pins
its earlier scientific baseline, while Git identifies the complete kit itself.
The final target commit and tag remain unset until review is complete.

## Consolidated scientific readiness

The four recorded views remain M0 0/54, original M1 48/54, reconciled M1 51/54
and M2 54/54 (30 carried + 24 subsequent completions). All 58 author assessments
and 135 linked ablation rows are integrated. Representation-unresolved verdicts
are completed outcomes; author assessment is not independent and does not
evaluate solver feasibility. M2's additional acceptance gates prevent attributing
the M1/M2 comparison exclusively to HITL.

The latest previously reviewed commit `8eca0c5` passed the freeze-draft and
offline-package workflows. The offline package workflow completed its six
Windows/macOS/Linux-Python matrix jobs and published-case-evidence audit; the
Ubuntu 3.12 package job ran 72 tests. These checks establish offline packaging
and evidence-audit capabilities within the tested environments, not live solver,
Docker, licensing or fresh-provider qualification. Documentation and metadata
changes in the current branch are subject to a fresh CI run before final review.

Receipt reconciliation verifies 101 request/response bindings and 102 provider
attempts. The measured terminal total is 1,280,027 tokens. One failed streamed
attempt has no measured usage; the complete measured total remains unknown.
Accounted reservations of 1,567,617 tokens are not measured billing or a proven
upper bound.

The current source comparison matches 2,140/2,142 files. Only the two disclosed
generated packaging metadata files differ; all nine selected current controllers
match. Complete earlier controller-to-execution linkage for the 30 carried cases
remains unresolved. The case-54 checkpoint is intermediate. These qualifications
are retained, not silently resolved by preparing this kit.

## Software licence and evidence rights

MIT is approved for HLRD-SAFE software for which Kumar Kush Singh has the
relevant rights, with Copyright (c) 2026 Kumar Kush Singh. This approval does
not grant a blanket licence over historical archives, prompts, provider
responses, run records, generated artifacts, assessment uploads, datasets,
manuscript material or third-party components.

The evidence-rights boundary is documented in
[`docs/EVIDENCE_RIGHTS.md`](../../docs/EVIDENCE_RIGHTS.md). Separate evidence
terms are **not approved**. The repository is private, and the evidence assets
remain restricted to private review pending item-level rights checks and a
separate author decision. Hashes establish byte identity, not redistribution
permission. Existing notices and upstream terms must be preserved; Gurobi is
separately licensed and is not redistributed by the portable package.

## Citation and release metadata prepared

The current software citation identifies:

- Software title: **HLRD-SAFE Research**
- Package: `hlrd-safe-research`
- Version: **0.1.0**
- Software author: **Kumar Kush Singh**
- Citation file: `CITATION.cff`

The paper record identifies *A Multi-Agent Framework for Verified Optimization
Modeling of Intermodal Hub Location, Routing, and Route Dimensioning*, by
Kumar Kush Singh and Rony Mitra, as a manuscript in preparation. No paper DOI
has been assigned. No software DOI, final release date or final release tag has
been assigned. The existing `v0.1.0-phase1-review` is a private review
prerelease, not the final release identifier.

The author-approved author lists are recorded separately from the prepared
metadata. Final citation/release details remain pending author approval; no
DOI, publication date or final tag is invented.

## Existing review prerelease versus final source snapshot

The manifest records four assets on the existing private
`v0.1.0-phase1-review` prerelease. GitHub API size and digest metadata were
checked on 22 November 2026. This is distinct from a fresh download/CRC check;
the existing source-bundle CI provides those byte checks separately.

The original repository ZIP corresponds to `14d9461`, not the current review
branch. It must not be presented as the final source snapshot. Do not overwrite
or retag historical assets. A final release must name its exact reviewed commit
and identify a new source snapshot or explicitly use GitHub's source archive for
that commit alongside the preserved evidence assets.

## Deferred disclosures and approval boundaries

Both disclosure decisions remain exactly as deferred in
`author_decisions.json`:

- measured-usage disclosure — `DEFERRED_BY_AUTHOR`;
- historical-controller provenance qualification — `DEFERRED_BY_AUTHOR`.

Their proposed wording remains preserved for later review. This documentation
does not approve either disclosure. It also does not approve final tagging,
public evidence distribution, public publication or merging PR #1.

## Validate this draft

```sh
python scripts/verify_phase1_freeze.py --repository .
```

This verifies the pinned baseline Git bytes and reports the pending author
decisions. In a Git checkout, CRLF-only conversions are allowed solely for Git
text files and are reported explicitly. Files marked `-text`, including
evidence JSON/CSV, require exact bytes. Outside a Git checkout, byte checking
remains strict. It does not contact GitHub or redownload release assets.

The stricter command must currently fail:

```sh
python scripts/verify_phase1_freeze.py --repository . --require-final
```

That failure means the remaining rights/citation decisions and final commit/tag
approval are open; it is not a scientific result failure.

The baseline inventory is never rewritten to make a later licence appear
historical. Only explicitly bound licence/packaging, reporting and citation
metadata updates are accepted by the verifier; historical scientific source
and evidence overrides are refused.

## Author-approved primary M1 presentation

The main comparison shows three systems, with one M1 row: LLM +
Verification & Repair, 51/54. Original M1 endpoints remain in explicit audit
views and the regenerated `historical/` folder. The manifest records the
authorized reporting-only code, tests and documentation changes against the
unchanged baseline inventory. No historical result, scientific engine or
acceptance policy is changed. This does not approve the final freeze or merge.

## Reviewer README revision chain

The reviewer-entry-point revision in commit
`30544c372107cb8d1ec11d6c74c4b88ec18037c5` is recorded separately under
`documentation_revisions` in the manifest. The original 316-file source
inventory and the earlier author-approved M1 reporting replacement are unchanged.

Verification first checks the original inventory identity, then applies the
existing author-approved metadata records, then validates the README revision
against its complete predecessor identity. The new README size, SHA-256 and Git
blob identity must all match. This narrowly scoped record accepts only the root
README and the stated reviewer-documentation reason; it does not authorize
changes to scientific source, results, prompts or evidence.

The report exposes both predecessor and current SHA-256 values and the commit
that introduced the documentation. An unrecorded subsequent README edit still
fails checksum verification. Final-freeze and author-decision gates are unchanged.

## Single published M1 dataset

The manifest's `source_relocations` moves the final M1 reporting file to
`results/published/M1/M1.jsonl` and the earlier export to
`historical/M1/M1_original.jsonl`. Both remain byte-identical to the original
inventory entries. The verifier permits only these exact source/destination
pairs, checks their full original identities, checks bytes at the new locations,
and rejects duplicate old paths. The original inventory and result hashes
are unchanged; no scientific data override is authorized.

The same mechanism also binds the Phase 0 CSV layout: the earlier M1 export
moves to `historical/M1/campaign_reconciliation/M1_original_54_results.csv`,
and the final 54-case export is named
`docs/phase0/campaign_reconciliation/M1.csv`. Its three corrective
outcomes were already incorporated. The historical bundle manifest and source
inventory remain unchanged; `docs/phase0/path_relocations.json` resolves the
original bundle paths. The verifier permits only the exact recorded moves and
still checks the original bytes at each destination.
