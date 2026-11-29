# Final Release Checklist

## Approved on 29 November 2026

- [x] Software MIT licence and separate evidence access terms.
- [x] Measured-usage and historical-controller disclosures.
- [x] Software/paper authorship and citation metadata.
- [x] Final freeze, merge of PR #1, tag and publication of `v0.1.0`.
- [x] Preserve scientific engines, results and original evidence bytes.

[The decision register](author_decisions.json) records the explicit authorization.
No paper or software DOI is invented. Rights approval is not item-level
third-party or institutional clearance.

## Automated Publication Gates

The release workflow requires all of the following before publication:

1. Portable package tests, renderer checks and retained-evidence replay pass.
2. Only allowlisted release-administration files differ from reviewed implementation `5bdac02`.
3. Every tracked file matches both source and complete ZIPs; the complete ZIP also contains the unchanged evidence asset.
4. Detached manifest and checksum sidecars identify exact bytes and merged commit.
5. `v0.1.0` resolves to that commit; an existing different target is refused.
6. GitHub-uploaded asset sizes and SHA-256 digests match the verified local bundles.
7. Publish the draft only after all uploaded assets pass verification.

The [release page](https://github.com/Kumarkushsingh/HLRD-SAFE-Research/releases/tag/v0.1.0)
and its manifest provide the resulting publication record. Historical assets
and documented reproduction/live-support qualifications remain unchanged.
