# Research provenance disclosures

Approved by the author on 29 November 2026. These statements describe the retained historical evidence; they are not totals or provenance claims for every subsequent live qualification or supporting study.

## Paired-ablation measured usage

This qualification concerns the separate paired formulation ablation using the archived 5.42.95 sum-domain corrective source, not the main 54-case M2 campaign's token totals. The study manifest records that source path and its file hashes.

Measured terminal usage is 1,280,027 tokens across 101 requests and 102 provider attempts. One failed streamed attempt has no measured usage in the preserved records; complete measured usage remains unknown. The 1,567,617 accounted tokens are operational reservations, not measured billing or a proven billing upper bound.

The affected logical call is `abl1_mh17_route_blockage_draw01`, operation `human_1`, call `0001`. Its delivery receipt records a failed response-stream attempt classified as `provider_model_temporarily_unavailable`, followed by a successful retry. The successful terminal response records 16,550 tokens; usage for the failed attempt is unavailable. Naming 5.42.95 identifies the study's source; it does not establish that a later corrective release recovered the missing measurement. See the [receipt audit](../evidence/phase1_completion/usage_audit.json) and [paired-ablation audit](ABLATION_AUDIT.md#usage-limitation).

## Historical controller linkage

M2 preserves 30 carried results and 24 subsequent completions with recorded execution-release labels. Current controller bytes match the recorded current freeze; complete earlier controller-to-execution linkage for the carried cases remains unresolved. Current replay or source compatibility is not proof of historical execution identity.

The 30 carried completions are recorded across several corrective releases, not one:

| Recorded execution release | Campaign case numbers | Carried completions |
|---|---|---:|
| 5.42.85 | 1–13 | 13 |
| 5.42.86 | 14–15 | 2 |
| 5.42.87 | 16–20 | 5 |
| 5.42.90 | 21 | 1 |
| 5.42.91 | 22–25 | 4 |
| 5.42.92 | 26 | 1 |
| 5.42.93 | 27–28 | 2 |
| 5.42.94 | 29–30 | 2 |
| **Total carried** | **1–30** | **30** |

The subsequent 24 completions (cases 31–54) are recorded under 5.42.95. These are recorded execution-path labels, not proof of the exact controller bytes used at every historical stage. They must not be relabelled as 54 executions under 5.42.95. Case identities and recorded releases are in the [canonical M2 dataset](../results/published/M2/M2.jsonl); the [controller audit](../evidence/phase1_completion/controller_audit.json) and [historical source/evidence audit](phase0/final_report/PHASE_0_SCIENTIFIC_SOURCE_AND_EVIDENCE_AUDIT.md#actual-execution-release-labels) retain the qualification.

Approval permits reporting these qualifications. It does not supply missing measurements, establish missing execution identities or change the published campaign outcomes.

The decision record is [author_decisions.json](../release/phase1-freeze/author_decisions.json). Evidence access is governed by [Evidence access and reuse terms](EVIDENCE_RIGHTS.md).
