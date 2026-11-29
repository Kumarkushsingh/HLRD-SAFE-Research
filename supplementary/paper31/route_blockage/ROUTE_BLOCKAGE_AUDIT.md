# HLRD-SAFE route-blockage selection audit

## Finding

The frozen physical links in Table A.11 match the certified route-blockage registry and the campaign groundings for all 18 profiles. The archived rankings reproduce those links from 89 route-level flow totals. The manuscript's explanation of their selection requires correction. The archive ranked complete-route service exposure on directed arcs for MH2–MH18 and on undirected physical links for MH1. Execution closed the chosen physical link in both directions for all 18 profiles.

The certified registry's documented construction explains the baseline provenance discrepancy. The 5.42.46–5.42.48 Table 8 rebinding code retained the standard and blockage entries from the 5.42.45 scaffold while taking the reported relaxed-normal baselines and hub-failure entries from the Table 8 registry. It retained the scaffold baseline identifiers as labels. The surviving completion contract records this as a rebinding without reference recomputation. For seven profiles, positive-flow routes in the archived scoring evidence include a node closed in the reported relaxed-normal solution. Therefore, those archived route flows cannot be the reported baseline flows under Eq. (5c). The exact original scoring solution and its original file identity remain unverified.

## Selection and replay

1. The reference campaign builds a separate relaxed multi-vehicle, undisrupted reference through the standard scenario with the recovery access policy. The freeze script consumes a saved solution and solver context. The selector extracts and aggregates flow by complete route ID, walks consecutive node pairs, adds the entire route total to each traversed arc, and sorts by descending score and ascending endpoint tuple. Undirected scoring canonicalises the pair before aggregating. Only positive flows on recognised routes contribute.
2. The extraction helper can use the selected-route list to fill absent flow entries. A bare route ID or missing flow/value can supply a unit weight. There is no alternate target when the selector has no positively scored grounded link. It raises an error. Each archived profile has positive scoring evidence. The frozen final plan uses the preselected link and disables run-time reference-based target selection. The raw extraction fields would be needed to establish the exact input branch used originally.
3. The audit regenerated route paths using the archived manual adapter, network inputs and profile controls. I replayed the released selector using the saved route-level totals and the recorded scoring direction. All historical winners, scored arcs, scores and contributing route IDs reconciled. Scores were checked at relative tolerance 1e-12. Historical top ties were evaluated against the exact stored scores.
4. The final plan, reference registry and Table A.11 agree on the 18 physical links. The table's relaxed-normal hubs, reoptimised hubs and cost increases also reconcile to the registry at the reported precision.
5. The 56 saved campaign records represent 55 distinct run IDs. The original M1 MH6 run ID appears in two historical snapshots, and the targeted M1 S4 MH16 execution has its own ID. Every saved blockage grounding used the frozen physical link in both directions. Its retained access and hub route paths were checked for both traversals. The same checks passed for all 36 available solver-ready contexts. The M0 records establish grounded scenario inputs independently of solver execution.

## What Eqs. (5b), (15)–(17) measure

Equation (15) forms the complete route total F. The selector credits F to every consecutive arc of that route. **Complete-route service exposure** is the appropriate name for this score. Equation (5b) instead counts each hub-pair flow only on the arcs of its grounded subpath. Summing those subpath loads across routes gives actual inter-hub link tonnage, with the two directions combined if an undirected score is desired. A flow from 6 to 9 served on complete route 5→6→9 can contribute to the exposure of 5–6 while using only subpath 6→9.

Applying the manuscript's current combined-direction exposure rule to the same archived flow totals changes the winning physical link in six profiles:

| Profile | Frozen physical link | Combined-direction exposure winner |
|---|---|---|
| MH7 | 6–10 | 4–10 |
| MH9 | 6–9 | 2–9 |
| MH10 | 6–9 | 2–9 |
| MH11 | 6–10 | 2–10 |
| MH15 | 6–9 | 2–9 |
| MH18 | 6–10 | 1–10 |

This counterfactual uses the archived scoring flows. It does not recover subpath tonnage or recommend replacement inputs under a new baseline.

## MH3 and MH16

| Profile | Reported relaxed-normal hubs | Directed winner | Winner exposure | Reverse exposure | Frozen closure | Reported cost increase |
|---|---|---|---:|---:|---|---:|
| MH3 | 2, 6, 9 | 6→5 | 39.923610 | 36.110266 | {5, 6}, both directions | 0.00% |
| MH16 | 2, 6, 9, 10 | 6→5 | 52.975389 | 51.298278 | {5, 6}, both directions | 0.00% |

For MH3 the directed winner gets contributions from pi_0250 (6→5→9) and pi_0336 (9→6→5). MH16 adds pi_0251 (6→5→10). The three stated paths use node 5. Under Eq. (5c), a closed hub on a complete route precludes vehicle deployment on that route. Equation (5b) then precludes positive flow on any of its subpaths. Thus, in the reported relaxed-normal solution for either profile, actual inter-hub tonnage on 5–6 must be zero under the documented model. The positive archived scores cannot have been computed from those reported solutions. This finding explains why the frozen links can be valid scenario inputs for the recorded campaign while failing the paper's claim that they were selected using the reported comparison baseline. A zero cost increase is consistent with blocking a link unused by that baseline, although the audit does not use the zero increase as proof of the mismatch.

Other profiles whose archived positive scoring routes include closed nodes are MH4 (3), MH6 (9), MH10 (5), MH12 (9) and MH18 (1). For those profiles the audit establishes a discrepancy in the route-flow evidence. It does not establish that their selected physical link would lose a ranking recomputed on the reported baseline.

## Manuscript edits if the paper retains the historical scenarios

| Location | Change |
|---|---|
| §3.3, sentence immediately before Eq. (15) | Replace “The blocked connection is selected from the relaxed-normal solution” with “The blocked physical connections were fixed before the system comparisons using archived complete-route service exposure scores. The relaxed-normal solutions listed in Table A.11 provide the cost denominators.” |
| Eq. (15) | Keep the complete-route aggregation. Define its input as the archived selection flow, with a selection-specific superscript such as “sel” in place of “RN”. |
| Eqs. (16)–(17) and explanation | Define the scored keys as consecutive ordered arcs for MH2–MH18 and canonical unordered endpoint pairs for MH1. For a key g, define S(g) as the sum of F^sel over complete routes containing g under that convention. Rank by descending S(g), then ascending endpoint tuple. Report the selected key as the canonical physical link and apply Eq. (14) in both directions. Call S “complete-route service exposure” throughout. Preserve Eq. (5b) for arc capacity. |
| §3.3 and Table A.11 note | Add “The table reports the frozen physical closures and the certified relaxed-normal comparison baselines. The reference registry retained the original blockage scenarios when the relaxed-normal comparison baselines were rebound to the Table 8 registry. In MH3 and MH16 the frozen 5–6 link is incident to a hub closed in the reported relaxed-normal solution.” Keep the frozen target, hubs and observed cost increase in the table. |
| §5.2, scenario selection sentence | Replace the common-origin assertion for hub failure and blockage with “Failed hubs follow the reported relaxed-normal assignment policy. Blocked links follow the frozen route-blockage inputs and scoring conventions documented in §3.3.” |

If the study instead requires selection from the **same** reported relaxed-normal solution using actual link tonnage, retrieve the archived hub-pair flow files, recompute the scores and freeze a replacement manifest before re-execution. At minimum MH3 and MH16 cannot remain positive-exposure targets under that policy. For each changed profile, scope the correction to its route-blockage reference and the respective M0, M1 and M2 route-blockage cells. For MH16 retain the original and S4-corrective lineage. The six combined-direction counterfactuals help locate the discrepancy with the current equations, but the corrected subpath-tonnage target list requires the raw baselines. The audit used saved evidence and deterministic replay of route generation and scoring. It started no solver or campaign runs.

## Files and source anchors

- `profiles.csv` gives the 18 frozen links, certified baselines and objectives, top ties, combined-direction exposure winners, and visited nodes incompatible with the reported open hubs.
- `archived_selection_route_flows.csv` gives the 89 preserved complete-route flow totals with recovered node paths. The totals describe archived selection evidence.
- `link_scores.csv` gives the complete ranked arc/link tables for historical scoring and the combined-direction exposure counterfactual. Positive scored keys are included.
- `campaign_blockage_records.csv` maps the historical records to exact run IDs, grounding hashes and, where available, solver-ready context hashes.
- `raw_baseline_artifact_locator.csv` gives expected paths and available expected hashes for the missing raw relaxed-normal `solution.json` and `solver_context.json` pairs. These files contain the required hub-pair flows and subpath mappings. The registry provides expected hashes for both files for MH2–MH18 and the context hash for MH1. The exact earlier scoring solution likewise needs a provenance binding if it is a separate artifact.
- Release source anchors are `scripts/run_reference_campaign.py`, `scripts/freeze_disruptions_from_reference.py`, `src/hlrd_safe/experiments/disruption_reference.py`, `src/hlrd_safe/experiments/three_configuration_runner.py`, `src/hlrd_safe/grounding/manual_hlrd_adapter.py`, `src/hlrd_safe/coding/verified_hlrd_compiler.py`, and `release_tools_5_42_46/reuse_table8_references.py` with its 5.42.47–5.42.48 counterparts.
- Plan and registry are `bundled_inputs/5.42.74/authoritative/source_plan_18_profiles.json` (SHA-256 `427eaac6aa45c42c6c9c9de93ecc3a15b7b49f515f986d42dcdb02a67e166c79`) and `certified_confirmatory_reference_registry.json` (SHA-256 `cfecde225bd81ef8d8f1d92c4f37665e37159d3659d22967278654351c291e9b`). Execution evidence is indexed by `HLRD_SAFE_Phase1_Review.zip` and stored by hash in `published-evidence.zip`. Manuscript checked was `Elsevier_Article__elsarticle__Template_Final (21).pdf`.
