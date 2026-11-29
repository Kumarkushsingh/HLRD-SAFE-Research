# Paper reproduction: internal closeout record

This record preserves development-specific context removed from the reviewer guides. It is an audit of documentation history, not an instruction to reviewers or an approval of a final release.

## Source versions and prior inspection record

The guides were first prepared against manuscript PDF (31), with 63 physical pages, and repository commit `3ce9a93d88ac1047e0366f67bb65154a33e554c5`. Supporting analysis was integrated by commit `8ee9efb89aaf4e0851b7c42029d33bae806bd8fd`. The enclosing commit identifies this presentation revision. Scientific evidence and analysis scripts are unchanged by it.

The original preparation text is retained below as a historical statement of work performed at that time, not a new verification claim or the current release status.

## Verification performed for this map

The supplied PDF's captions and numbering were extracted and checked against its text. Current GitHub reproduction/CLI code and system settings were read at the pinned commit. A local offline regeneration using the reviewed reproduction implementation returned M0 0/54, M1 51/54 and M2 54/54, with zero provider calls and zero solver runs. This verifies those summaries and listed command outputs, not every manuscript number. These files are prepared for the existing PR branch. No final release or merge is authorized by this guide.

Additional numerical checks: the retained cases reproduce Figure 6's scenario-specific eligible counts, mean absolute deviations and sample SD to the paper's displayed precision, and every group count and rounded runtime/token mean in Table 12. These checks do not validate all intermediate repair entries, reference-bound metadata or the missing plot/study scripts.


## Historical page-number crosswalk

These are physical page numbers in the inspected PDF (31), counted from its title page. Reviewer documentation uses caption/number rather than physical pages.

| Paper item | Physical PDF page |
|---|---:|
| Table 1. Representative frameworks in LLM-assisted optimisation and their relationship to HLRD-SAFE. | 5 |
| Table 2. Summary of operational configurations and access-capacity policies. | 11 |
| Table 3. Semantic-completeness categories and structural invariants. | 18 |
| Table 4. Human interventions in HLRD-SAFE. | 19 |
| Table 5. Implementation-assurance gates applied to generated solver code. | 21 |
| Table 6. M2 prompting stages and output contracts. | 23 |
| Table 7. Compared systems and maximum scientific repair budgets. | 24 |
| Table 8. Standard-operation cost components and selected hubs across the MH parameter profiles. | 27 |
| Table 9. Relaxed-normal baseline and hub-failure reoptimisation results across the MH parameter profiles. | 28 |
| Table 10. Campaign cases reaching or passing each workflow stage. | 29 |
| Table 11. Paired absolute reference-objective deviations on shared M1 and M2 cases. | 31 |
| Table 12. Mean per-run computational cost of M2 by HITL intervention and scenario. | 31 |
| Table 13. Matched deterministic and archived generated builders on two standard profiles. | 34 |
| Figure 1. Leading state-level shares of freight movement in India: (a) inward freight movement and (b) outward freight movement. | 2 |
| Figure 2. Operational architecture of the Hub Location, Routing, and Route Dimensioning network. | 3 |
| Figure 3. Locations of the ten modelled city nodes in Maharashtra. | 8 |
| Figure 4. HLRD-SAFE architecture integrating deterministic grounding, verified formulation generation, human approval, implementation assurance, controlled execution, and independent outcome validation. | 14 |
| Figure 5. Formulation constraint-violation rates under standard operation, hub failure, and route blockage. | 29 |
| Figure 6. Mean absolute reference-objective deviation under standard operation, hub failure, and route blockage. | 30 |
| Figure 7. Validated feasible-model rates under standard operation, hub failure, and route blockage. | 30 |
| Figure 8. Objective cost and fleet size for the MH3 baseline profile under demand variation. | 33 |
| Table A.14. Relaxed-normal baseline and route-blockage reoptimisation results across the MH parameter profiles. | 40 |
| Table S1. Mathematical validity and operational acceptance in the paired formulation ablation. | 40 |
| Table S2. Outcomes of the offline mathematical-verifier benchmark in the development and designated held-out splits. | 41 |
| Table S3. Outcomes of the Equation Firewall evaluation across the three preapproval outbound channels. | 41 |
| Table S4. Standalone LLM (M0) formulation outcomes and recorded computational cost. | 42 |
| Table S5. M1 formulation verification and repair progression. | 43 |
| Table S6. M1 code-generation and repair progression. | 45 |
| Table S7. M1 solver outcomes and final validation. | 46 |
| Table S8. M2 formulation verification and HITL progression. | 47 |
| Table S9. M2 code-generation and repair progression. | 48 |
| Table S10. M2 solver outcomes and computational cost. | 49 |

## Internal closeout tasks recorded before this presentation revision

1. Link authentic deterministic standard/relaxed-normal/disruption references and the frozen target-selection audit for Tables 8, 9 and A.14.
2. The paired-objective archive is integrated. Its recorded manifest/identity findings are retained; the new script crosschecks canonical outcomes and arithmetic but does not independently repeat every grounded-input comparison. Seven flagged references and the MH8 Standard discrepancy remain explicit.
3. The matched-builder study is integrated and saved medians are reproducible. Still link the MH3 sensitivity series/plot for Figure 8; no synthetic series is substituted.
4. Aggregation and descriptive plotting for Figures 5–7 and Tables 10/12 are implemented. Intermediate supplementary progression still needs dedicated historical exports; exact artwork remains separate.
5. Preserve editable conceptual figures/literature tables and their external source/rights details.

Do not declare the entire paper reproduced merely because `reproduce-results` returns PASS. Do not rerun historical campaigns to fill a documentation gap. If a genuine source measurement is unavailable, identify that output's limitation explicitly.

## Current reader-facing boundary

The two reviewer guides contain commands, output paths, table/figure numbers and a consolidated coverage section. The phrase “prepared for the existing PR branch” above is preserved only as historical preparation text. It is not a current statement that committed files await integration.

PR #1 was subsequently merged and v0.1.0 published on 29 November 2026. The earlier preparation statements above are retained as dated history, not current release status. See [Publication Status](../PUBLICATION_STATUS.md) and [Research Disclosures](../RESEARCH_DISCLOSURES.md) for the current position.
