# Scientific qualifications carried forward from Phase 0

This page summarizes the retained audit qualifications alongside the current
three-system comparison. The [original Phase 0 note](../historical/documentation/phase0_qualifications_at_v0.1.0.md)
is preserved byte-for-byte as historical documentation; its earlier M1 endpoints
are not additional primary systems.

| System | Validated feasible |
|---|---:|
| M0 — Standalone LLM | 0/54 |
| M1 — LLM + Verification & Repair | 51/54 |
| M2 — HLRD-SAFE | 54/54 |

Earlier M1 execution records remain [historical provenance](../historical/M1/).
M2 retains 30 carried results and 24 subsequent completions with their original
execution identities.

## Qualifications

1. Two generated packaging metadata files differ from the recorded M2 source
   freeze; executable-source entries match.
2. The retained M2 checkpoint predates completion of case 54; final case-level
   artifacts were verified separately.
3. Complete earlier M2 controller-to-execution linkage remains unavailable.
4. Windows/Linux offline checks do not establish live qualification; documented
   live qualification is limited to the tested Mac configuration.
5. M2 includes additional acceptance gates, so the M1–M2 comparison does not
   isolate the effect of human review alone.

See [current qualifications](QUALIFICATIONS.md), [approved research disclosures](RESEARCH_DISCLOSURES.md)
and [system provenance](SYSTEMS_AND_PROVENANCE.md). Operational acceptance is
not independently established mathematical correctness or a new optimality proof.

The fixed [v0.1.0 release](https://github.com/Kumarkushsingh/HLRD-SAFE-Research/releases/tag/v0.1.0)
remains unchanged. This reader-facing clarification applies to the maintained
repository; it does not rewrite the historical audit or campaign records.
