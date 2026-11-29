# Submission Readiness

See [Submission Status](STATUS.md) for the current package scope and
[the release checklist](../release/phase1-freeze/RELEASE_CHECKLIST.md) for exact
commit, bundle and approval requirements.

The approved [research provenance disclosures](RESEARCH_DISCLOSURES.md) retain
incomplete measured usage and earlier controller-linkage qualifications.
Their underlying read-only audit records are
[usage reconciliation](../evidence/phase1_completion/usage_audit.json) and
[controller comparison](../evidence/phase1_completion/controller_audit.json).

To recheck those records using the original launcher archive from the verified
paired-ablation source bundle:

```sh
hlrd-safe audit-research-records --launcher-archive /path/to/HLRD-SAFE-paired-ablation.zip --repository .
```

This makes no provider call or solver run. `PASS_WITH_QUALIFICATIONS` reconciles
available records while retaining the stated gaps. It does not supply missing
measurements or prove earlier execution identities.
