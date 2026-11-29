# Post-merge repository audit

Audit date: 29 November 2026. Input: the 528 tracked files in published commit
`c975a30cdab0ba87a07b34ee3b8967dbc88976d9` (v0.1.0).

[File-by-file inventory](postmerge_file_audit.csv) · [Machine-readable summary](postmerge_audit.json)

## Scope and findings

Every input file was matched to its Git blob before editing, classified by role,
and screened for format/reference issues. Python syntax, JSON, compressed JSON,
TOML, YAML and CSV structure were checked; retained ZIP CRCs and PDF signatures
were checked. All relative Markdown file links resolve. The input contains 97
Python files, 252 JSON files, 78 Markdown documents, 48 CSVs and the remaining
configuration, archive, artwork and text files listed in the inventory.
No format, syntax, ZIP-integrity or relative-link errors were found. These are
static and data-integrity checks, not proof of every code path, mathematical
validity or visual correctness of every PDF.

Active documentation and release routing were reviewed for consistency with the
merged/public/released state. The audit identified and corrected:

- A retained Phase 0 reader page showed two M1 endpoints as parallel views.
  It now shows M0 0/54, final M1 51/54 and M2 54/54. Its exact prior bytes are
  [preserved historically](../../historical/documentation/phase0_qualifications_at_v0.1.0.md).
- The software-licence guide still described private access, deferred disclosures
  and an unpublished release. It now links the approved terms and published tag.
- Case-export instructions presented historical M1 view selection as the normal
  starting point. The default is now the final M1 dataset; optional history stays
  available and correctly labelled.
- Qualification, supporting-analysis and historical-closeout pages contained
  unlabeled pre-merge/pre-release statements. Current and historical status are
  now distinguished.
- CI would try to rebuild/publish v0.1.0 after later main updates. A read-only
  remote-tag check now skips those release-only steps when the published tag
  points to an earlier commit. Normal tests, evidence checks and audit/table
  artifacts remain enabled. Remote lookup errors fail closed; no existing tag,
  asset, builder approval check or publisher guard is overwritten or weakened.

The CSV release_git_blob identifies the published input; its size/SHA-256 columns
describe the audited maintenance copy. CORRECTED rows record expected differences.
The inventory uses CHECKED, CORRECTED and PRESERVED_HISTORICAL to distinguish
maintained fixes from historical inputs. Historical source maps, earlier M1
records, frozen plans, provider receipts and assessment seals retain their
original evidence identities. Installed-package mirrors remain intentional.
New maintenance tooling is separately covered by its release-target regressions.

## Release boundary and verification

The v0.1.0 tag, release ZIPs and detached release manifest remain unchanged.
These are post-release documentation/CI maintenance changes on main, not a new
experiment or a replacement scientific result. Baseline source inventories are
not rewritten: documentation corrections are appended as explicit hash-linked
revisions with predecessor identities. Ordinary freeze verification continues
to enforce those identities. Its --require-final option is reserved for an exact
checkout of the published tag.

Local verification passed 250 package tests with the evidence asset present,
with no skips, and freeze verification passed for all 316 baseline files.
Remote CI results must be read for the enclosing correction commit.
This report does not claim that a later commit has already passed CI. No provider
calls, generated-code execution or new optimization are performed by this audit.
