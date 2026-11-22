# Evidence rights and distribution scope

**Status: documented for author review; no separate evidence licence or public redistribution grant has been approved.**

This record separates the MIT licence selected for the HLRD-SAFE software from the rights and terms that may apply to historical research evidence. It is a technical provenance and release-control record, not a legal opinion or a determination of ownership for every archived item.

## 1. Governing distinction

The author approved the MIT License for HLRD-SAFE software for which Kumar Kush Singh holds the relevant rights, with this notice:

```
Copyright (c) 2026 Kumar Kush Singh
```

That approval does **not** place every file in the research repository or its evidence archives under MIT. In particular, it does not grant blanket rights over historical source archives, prompts, model/provider responses, generated code, solver records, usage receipts, assessment uploads, third-party software, datasets, or the manuscript. Existing third-party notices and applicable terms remain in force.

## 2. Evidence classes and current treatment

| Material | Current rights treatment | Release handling |
|---|---|---|
| HLRD-SAFE software package and author-owned implementation material | MIT approved for material the named rights holder is entitled to license | Retain the root `LICENSE` and copyright notice |
| Historical source archives and controller snapshots | No new blanket licence; preserve original notices and archive provenance | Do not relicense or strip notices |
| Run directories, plans, checkpoints, solver logs/results, generated programs and validation records | No separate evidence licence approved by this record | Retain in the private research repository pending item-level review |
| Prompts, model/provider responses, transport records and usage receipts | Rights and provider-contract terms have not been separately cleared here | Do not treat MIT as permission to publish or redistribute them |
| Human assessment and adjudication records | Preserved with their source-upload and formulation-hash provenance; separate distribution terms are not approved here | Keep within the private evidence package pending review |
| Third-party packages, tools and solver components | Governed by their own licences and terms | Preserve notices; do not imply that MIT replaces upstream terms |
| Research manuscript and supplementary material | Separate scholarly authorship and publication rights; not licensed by the software decision | Follow the paper's own author and publisher arrangements |

Gurobi remains separately licensed and is not redistributed by this portable package. The software licence decision does not grant a Gurobi licence or permission to redistribute Gurobi components.

## 3. Existing evidence assets

The following identities are recorded in the Phase 1 freeze manifest. Their hashes establish byte identity, not copyright ownership or permission to redistribute.

| Asset | Recorded size | SHA-256 (prefix) | Current status |
|---|---:|---|---|
| `published-evidence.zip` | 151,168,689 bytes | `1caea50a7a80efc` | Attached to the private `v0.1.0-phase1-review` prerelease |
| `HLRD_SAFE_PairedAblation_SourceBundle_v1.zip` | 17,399,412 bytes | `6b54b38038d3b3e1` | Attached to the private review prerelease |
| `HLRD_SAFE_PairedAblation_SourceBundle_v1.zip.sha256` | 111 bytes | `93fdd09242ec1e4d` | Integrity sidecar for the source bundle |
| `HLRD_SAFE_Phase1_Repository.zip` | 1,294,885 bytes | `37a6d80cf2b9155b` | Historical repository snapshot for commit `14d9461`; not the current review-branch snapshot |

The evidence catalog records 9,740 unique content-addressed objects. The inventory and replay checks support provenance and integrity within their documented scope; they are not an item-by-item legal rights clearance. The repository is currently private. The existing prerelease is therefore a private review distribution, not a public-release authorization.

## 4. Conditions before public evidence distribution

Before any evidence asset is made public or assigned separate reuse terms, complete and record the following:

1. Review the archived source and controller files for third-party code, retained notices and any additional licence obligations.
2. Review prompt/response and provider-transport material against the applicable provider terms and any contractual restrictions.
3. Confirm the rights and permitted uses for run records, generated artifacts, assessment uploads and supplementary evidence; distinguish author-created material from material supplied by other parties.
4. Inspect the full evidence payload for secrets, credentials, personal data or other restricted content and redact or exclude any such material before public distribution.
5. Confirm whether any institutional or supervisor policy applies. The current record says no specific university licence requirement has been communicated; institutional confirmation remains pending.
6. Only then decide whether evidence should remain private, be distributed under a separate terms document, or be split into public and restricted subsets. Do not infer an evidence licence from the software's MIT licence.

Until these checks and a separate author decision are complete, the safe release state is: **software MIT approved; evidence terms pending; no public evidence redistribution approved**.

## 5. Decisions intentionally unaffected

This document does not approve either deferred disclosure in `release/phase1-freeze/author_decisions.json`:

- measured-usage disclosure — remains `DEFERRED_BY_AUTHOR`;
- historical-controller provenance qualification — remains `DEFERRED_BY_AUTHOR`.

It also does not approve a final release tag, public publication, or merging PR #1. Those actions require separate author approval.
