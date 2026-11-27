# HLRD-SAFE route-blockage selection audit

## Finding

The frozen experiment ranked **complete-route service exposure**. For each positive route aggregate, the selector adds that amount to every consecutive arc of the complete route. Equation (5b) instead assigns each ordered hub-pair flow only to the arcs of its grounded subpath. The audit reconstructs the archived exposure scores and compares the directed and undirected rankings. An exact subpath-tonnage reconstruction still requires the original ordered hub-pair primal flows and route context used by the selection run.

The frozen plan uses an undirected ranking for MH1 and a directed ranking for MH2–MH18. Selection ranks by decreasing score and then lexicographically by the ranked arc key. Ten profiles had exact top-score ties. Every sampled final campaign context applies the winning link as an undirected closure. The closure excludes routes traversing the link in either direction, as documented by the grounding code.

No alternate link fallback is implemented by the ranking routine. It skips nonpositive and unmatched route records and raises an error if no qualifying arc remains. Its input helper can seed missing route totals from selected-route records, using their flow or value or a default weight of 1. The frozen summaries do not show which input fields populated the route totals. Positive frozen scores all reconcile to their listed route aggregates. The campaigns consumed preselected targets and did not rerank them.

## Reconciliation

All 18 frozen winners were reproduced from the recorded route aggregates and arc memberships. Table A.11 agrees with the certified registry on the frozen link, relaxed-normal and disrupted hub sets, and cost increase to the table's displayed precision for all 18 profiles. Across 56 archived context records, all 54 unique M0–M2 profile–scenario cells used the corresponding frozen link with undirected closure. The extra contexts are the MH16 S4 corrective record and two source context versions for the same MH6 M1 run ID counted as one campaign cell.

Applying the manuscript's undirected ranking to the archived exposure scores would change six physical links.

| Profile | Historical closure | Undirected exposure winner |
|---|---|---|
| MH7 | 6–10 | 4–10 |
| MH9 | 6–9 | 2–9 |
| MH10 | 6–9 | 2–9 |
| MH11 | 6–10 | 2–10 |
| MH15 | 6–9 | 2–9 |
| MH18 | 6–10 | 1–10 |

The six alternatives are a sensitivity analysis using the archived route scores. They do not represent an exact link-tonnage ranking. Adopting the manuscript's rule would require six new disrupted references and changes to 18 M0–M2 route-blockage cells. The exact reference IDs and run IDs are marked in the CSVs. The evidence establishes a reporting discrepancy and confirms which inputs were executed. The study's intended selection policy determines whether scientific corrections should follow.

## MH3 and MH16

| Profile | Registered relaxed-normal hubs | 6→5 score | 5→6 score | Combined exposure | Contributors to 6→5 |
|---|---|---:|---:|---:|---|
| MH3 | 2, 6, 9 | 39.923610 | 36.110266 | 76.033877 | pi_0250 (6→5→9), pi_0336 (9→6→5) |
| MH16 | 2, 6, 9, 10 | 52.975389 | 51.298278 | 104.273667 | pi_0250 (6→5→9), pi_0251 (6→5→10), pi_0336 (9→6→5) |

This explains the arithmetic and confirms that M0, M1 and M2 received the 5–6 closure. It leaves open why the source route-flow records include node 5. Equation (5c) and the archived realizability validator require every node in a used hub route to be open. The same discrepancy occurs in some scored routes for MH4, MH6, MH10, MH12 and MH18. These are provenance flags on records used for selection. The affected source flows need to be linked to their own original hub set, model, and grounded route definitions.

The archives searched contain summary rankings, registry entries and disrupted run contexts. The 5.42.45 registry identifies expected relaxed-normal solution and context files by hash for 17 profiles. A size-and-hash search across the reviewed archives found zero of the 51 indexed solution and context files. Those files describe the 5.42.45 reference solves and should be checked against the original selector inputs before treating either source as the origin of the frozen route aggregates. The runtime selector also supports multiple flow input fields and a selected-route fallback, so the precise origin of each frozen route total cannot be inferred from the summaries.

## Manuscript wording supported by the audit

Keep Eq. (5b) as the definition used for route-specific arc capacity. In §3.3, describe Eqs. (15)–(17) as a separate scoring procedure. Introduce `F_π` as the recorded aggregate flow for complete route π. Describe the archive's ranking rule as follows.

> A complete route's aggregate flow contributes to the exposure score of each arc along its full node sequence. For MH2–MH18, the scores are computed over directed arcs, and the arc with maximum exposure is selected. MH1 uses undirected endpoint pairs at the scoring stage. Exact ties are resolved lexicographically on the ranked arc key. The selected endpoints define an undirected closure in every profile. All admissible access and inter-hub routes using that connection in either direction are excluded.

For MH2–MH18, replace the score in Eq. (16) with the sum of `F_π` over complete routes whose directed arc set contains (a,b). For MH1, canonicalize the arc endpoints before taking that sum. In Eq. (17), take the lexicographically first maximizing key in the respective ranking domain, then canonicalize the winning endpoints to define the closure. Avoid asserting that all ranking inputs came from the exact relaxed-normal solution reported in Table A.11 until that link is verified. The existing table values describe the archived closures and certified reference outcomes. No manuscript, historical artifact or campaign record was edited. No reruns were started.

## Files

- `profiles.csv` lists all 18 reference pairs, frozen winners, alternative undirected winners, exposure scores, ties, and Table A.11 checks.
- `arc_scores.csv` lists every scored arc under the historical rule and the reconstructed undirected rule.
- `route_flow_aggregates.csv` lists the frozen complete-route aggregates and the ranked arcs receiving each amount. Directed node sequences are reconstructed from the score-table memberships. The MH1 summary stores canonical undirected arcs.
- `campaign_bindings.csv` records the observed closure and grounded-context digest for every matched archived context.
- `reference_artifact_inventory.csv` gives the 5.42.45 registry's expected solution and context paths, byte lengths and hashes.

## Source anchors

- `HLRD-SAFE-5.42.74-i4-arc-domain-feedback-corrective-release.zip`, SHA-256 `dc5b8330df179524d8075325766b747b3f4551cb48d03f867fe1e3187403581c`.
- `bundled_inputs/5.42.74/authoritative/source_plan_18_profiles.json`, SHA-256 `427eaac6aa45c42c6c9c9de93ecc3a15b7b49f515f986d42dcdb02a67e166c79`.
- `bundled_inputs/5.42.74/authoritative/certified_confirmatory_reference_registry.json`, SHA-256 `cfecde225bd81ef8d8f1d92c4f37665e37159d3659d22967278654351c291e9b`.
- `src/hlrd_safe/experiments/disruption_reference.py`, SHA-256 `433ee546f4114efa35170e6d13d6d7dd3a4aa2794c89233e6d01e4ed32d1a3f5`. M0, original M1, S4 and M2 source manifests identify the same selector bytes. Also inspected `scripts/derive_route_blockage_from_reference.py`, `scripts/freeze_disruptions_from_reference.py`, and the realizability check in `src/hlrd_safe/validation/solution_validation_report.py`.
- `published-evidence (1).zip`, SHA-256 `1caea50a7a80efc763057517c2657dcc8f3ffcb0c3c2a80c742f6c8735711869`. Contexts were read using the Phase 1 evidence manifests and their content hashes were checked.
- `outputs(4).zip`, member `outputs/reference_campaign_5_42_45/certified_confirmatory_reference_registry.json`, for expected solution and context hashes.
- `Elsevier_Article__elsarticle__Template_Final (21)(2).pdf`, equations and Table A.11.
