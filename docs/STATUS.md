# Submission Status

The repository is public and provides a submission candidate. The final release
has not been frozen, merged or published.

| Area | Current position |
|---|---|
| M0/M1/M2 outcomes | Integrated: 0/54, 51/54 and 54/54 |
| Paired ablation | 135 branch evaluations and 58 completed author assessments |
| Verifier and firewall | Offline benchmark and outbound-channel fixtures packaged |
| Paper results | Tables 8–9, A.14 and S4–S10 exporters and supporting evidence checks available |
| Demand sensitivity | Five-point supporting study and one canonical vector Figure 8 |
| Reviewer workflow | Setup, clarification, review, revision, recovery and final reports implemented |
| Live qualification | Documented Mac/Docker/host-licence configuration; Windows/Linux offline coverage only |
| Terms and citation | Evidence terms, both provenance disclosures and citation metadata approved |
| Final release | Exact commit/bundles require review; `v0.1.0` is proposed only |

The headline comparison has one M1 system and one final 54-case dataset.
Earlier endpoints and M2 continuation history remain [provenance](provenance/README.md).
Representationally unresolved ablation assessments are completed outcomes, not
missing assessments. Author adjudication is not independent and does not evaluate
ablation solver feasibility.

## Remaining Closeout

Verify CI and the source/complete bundles for the exact final candidate, inspect
their checksums, and obtain separate approval before merging, tagging or publishing.
Approval of terms and disclosures does not authorize those actions.

See the [release checklist](../release/phase1-freeze/RELEASE_CHECKLIST.md) and
[decision register](../release/phase1-freeze/author_decisions.json). Current CI
status must be read for the actual commit; this page does not declare future
commits tested.

The [paper reproduction map](PAPER_REPRODUCTION.md#reproduction-coverage-and-limitations)
retains output-specific limitations. The [provenance index](provenance/README.md)
links the approved incomplete-usage and historical-controller disclosures,
reference qualifications and live-support scope. These are not missing campaign
outcomes and do not require historical reruns.
