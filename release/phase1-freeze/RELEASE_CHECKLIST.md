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

## Required author decisions

- [ ] Approve software licence, rights holder and evidence terms, respecting
  historical and third-party rights.
- [ ] Approve author list, software citation and paper citation/unpublished status.
- [ ] Approve exact incomplete-usage disclosure in `author_decisions.json`.
- [ ] Approve exact historical-controller qualification in that register.
- [ ] Approve final reviewed commit, proposed tag, assets and checksums.

## Final execution of the release process

- [ ] Record decisions with approved values; draft proposals do not count.
- [ ] Review the full diff and confirm historical scientific bytes are unchanged.
- [ ] Run clean installation, all package tests and qualified evidence audits.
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
review, not silent deletion.
