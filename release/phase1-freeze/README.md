# Submission Freeze

The author approved the final freeze, merge and publication of **v0.1.0** on
29 November 2026. [The approval register](author_decisions.json) preserves the
prior approvals and records this separate release authorization.

The [release page](https://github.com/Kumarkushsingh/HLRD-SAFE-Research/releases/tag/v0.1.0)
provides source and complete bundles, checksum sidecars and `RELEASE_MANIFEST.json`.
The detached manifest binds the exact merged commit, tree, every source file and
both ZIP checksums. The tracked manifest uses `refs/tags/v0.1.0` as its final
target to avoid embedding a commit's own hash inside itself.

## Preserved Records

The original 316-file scientific baseline inventory remains unchanged. Explicit
hash-linked metadata/documentation revisions and byte-preserving relocations
are applied by the verifier. The reviewed implementation is
`5bdac02359a65884ba22bd87e7841c377d241a44`; subsequent changes are restricted to
release administration, documentation and its tests. Historical scientific
engines, outcomes, approvals and evidence are unchanged.

Primary outcomes remain M0 0/54, M1 51/54 and M2 54/54. Original M1 endpoints
and M2 continuation history remain provenance. The 58 author assessments are
not independent mathematical adjudications and do not evaluate ablation solver
feasibility. Missing historical measurements or execution identities are not
inferred from current replay.

## Verification

```sh
python scripts/verify_phase1_freeze.py --repository .
# In a checkout of the final release, after fetching its tag:
python scripts/verify_phase1_freeze.py --repository . --require-final
```

Normal verification checks baseline bytes and approved metadata. The final gate
also requires the release tag to resolve to the checked-out commit. Neither
command publishes, merges, contacts a provider or runs a solver. Git text-file
CRLF conversions are reported; evidence marked `-text` requires exact bytes.

The release workflow checks portable installation, saved-solution replay,
rendering and source/complete ZIP identities before publication. See the
[release checklist](RELEASE_CHECKLIST.md). Offline checks do not establish fresh
live qualification beyond the documented Mac configuration.

## Terms, Citation and Qualifications

MIT applies to author-owned software, not every evidence object. See
[evidence rights](../../docs/EVIDENCE_RIGHTS.md) and
[research disclosures](../../docs/RESEARCH_DISCLOSURES.md) for the approved
access terms, incomplete measured usage and historical-controller linkage.
Separate third-party terms remain applicable; Gurobi is not redistributed.

The software citation is HLRD-SAFE Research, Kumar Kush Singh, version 0.1.0.
The paper by Kumar Kush Singh and Rony Mitra remains in preparation, without an
assigned DOI. Existing review prerelease assets remain historical; they are not
overwritten or relabelled as the final source snapshot.
