# Research provenance disclosures

Approved by the author on 29 November 2026. These statements describe the retained historical evidence; they are not totals or provenance claims for every subsequent live qualification or supporting study.

## Paired-ablation measured usage

This qualification concerns the separate paired formulation ablation using the archived 5.42.95 sum-domain corrective source, not the main 54-case M2 campaign's token totals. The study manifest records that source path and its file hashes.

Measured terminal usage is 1,280,027 tokens across 101 requests and 102 provider attempts. One failed streamed attempt has no measured usage in the preserved records; complete measured usage remains unknown. The 1,567,617 accounted tokens are operational reservations, not measured billing or a proven billing upper bound.

The affected logical call is `abl1_mh17_route_blockage_draw01`, operation `human_1`, call `0001`. Its delivery receipt records a failed response-stream attempt classified as `provider_model_temporarily_unavailable`, followed by a successful retry. The successful terminal response records 16,550 tokens; usage for the failed attempt is unavailable. Naming 5.42.95 identifies the study's source; it does not establish that a later corrective release recovered the missing measurement. See the [receipt audit](../evidence/phase1_completion/usage_audit.json) and [paired-ablation audit](ABLATION_AUDIT.md#usage-limitation).

## Historical controller linkage

Original source bindings have now been recovered and verified for M2 campaign cases 1–30: MH1–MH10 under Standard, Hub Failure and Route Blockage scenarios. Each original case specification is linked to its authorized plan, source manifest, source qualification and exact recorded controller bytes. The [case-level controller audit](../evidence/phase1_completion/controller_linkage/README.md) supplies the retained objects and an offline verification command.

This supersedes the earlier unresolved finding for those cases. The earlier [controller audit snapshot](../evidence/phase1_completion/controller_audit.json) remains unchanged; the new audit verifies recovered records rather than inferring source identity from current compatibility. It does not constitute independent runtime attestation or alter any published outcome.

Approval permits reporting these qualifications. It does not supply missing measurements, establish missing execution identities or change the published campaign outcomes.

The decision record is [author_decisions.json](../release/phase1-freeze/author_decisions.json). Evidence access is governed by [Evidence access and reuse terms](EVIDENCE_RIGHTS.md).
