# Final release checklist

## Verified baseline and preserved records

- [x] Exact scientific baseline and Git tree recorded.
- [x] All 316 baseline files inventoried by byte size, SHA-256 and Git blob.
- [x] Four historical release assets recorded by size, SHA-256 and release URL.
- [x] Original repository ZIP distinguished from the newer review branch.
- [x] M0, original M1, reconciled M1 and M2 remain separate.
- [x] Completed author assessments retain raw provenance and branch bindings.
- [x] Incomplete usage, earlier controller linkage, metadata differences and
  intermediate checkpoint remain disclosed.
- [x] Offline qualification distinguished from live execution qualification.
- [x] MIT software licence and software rights holder recorded as approved.
- [x] Evidence-rights boundary documented separately from the software licence.
- [x] Paper and software author lists recorded in their distinct roles.
- [x] Existing review-prerelease assets and their recorded checksums preserved.

## Rights and citation decisions

- [x] Software licence: MIT, Copyright (c) 2026 Kumar Kush Singh.
- [x] Software rights holder: Kumar Kush Singh, as confirmed by the author.
- [ ] Evidence licence or redistribution terms: not approved; item-level rights
  review and separate author decision remain required.
- [ ] Historical and third-party rights review: verify original notices, provider
  terms, upstream licences, restricted content and institutional requirements
  before any public evidence distribution.
- [x] Software author list: Kumar Kush Singh.
- [x] Paper author list: Kumar Kush Singh and Rony Mitra.
- [x] Software title/package/version recorded as HLRD-SAFE Research /
  `hlrd-safe-research` / `0.1.0`.
- [x] Paper title and current status recorded as manuscript in preparation;
  no paper DOI has been assigned.
- [ ] Final software release tag/date and any software DOI: pending author
  confirmation and final release approval.

## Deferred disclosures — not approved

- [ ] Measured-usage disclosure: `DEFERRED_BY_AUTHOR`; proposed wording is
  preserved without approval.
- [ ] Historical-controller provenance qualification:
  `DEFERRED_BY_AUTHOR`; proposed wording is preserved without approval.

## Final execution of the release process

- [ ] Record the remaining evidence-rights and citation decisions with approved
  values; prepared metadata and draft proposals do not count as approval.
- [ ] Review the full diff and confirm historical scientific bytes are unchanged.
- [ ] Run clean installation, all package tests and qualified evidence audits
  for the exact reviewed commit. No scientific rerun is required.
- [ ] Verify live GitHub workflow results for the exact final reviewed commit.
- [ ] Build or identify the final source archive for that commit; check its size,
  SHA-256 and ZIP integrity. Do not call the earlier repository ZIP current.
- [ ] Verify all final release asset bytes and their uploaded GitHub identities.
- [ ] Confirm manuscript, supplementary material and repository qualifications agree.
- [ ] Obtain separate explicit approval before merging PR #1 into `main`.
- [ ] Publish the approved tag/release with its source/evidence manifest and notes.

Preparing this checklist performs none of its unchecked actions. Resolving absent
historical measurements is not a condition that can be satisfied by inventing
values or rerunning the experiments. Disclosed qualifications require author
review, not silent deletion. Evidence hashes establish integrity, not reuse
permission. The existing private review prerelease is not public-release approval.
