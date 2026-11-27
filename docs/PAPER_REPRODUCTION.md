# Paper-to-artifact reproduction map: manuscript PDF (31)

Prepared 27 November 2026. This map distinguishes implemented saved-data exports from outputs still lacking a complete reproduction path. Reviewed repository commit: `3ce9a93d88ac1047e0366f67bb65154a33e554c5`. This document must be checked again if manuscript numbering or source changes before the final release.

Manuscript: *A Multi-Agent Framework for Verified Optimization Modeling of Intermodal Hub Location, Routing, and Route Dimensioning*, Kumar Kush Singh and Rony Mitra. The supplied PDF has 63 physical pages. Page numbers below are physical PDF pages, beginning with the title page as page 1. Some tables continue after the cited starting page.

## Reproduction levels

- **Existing command:** current code exports the named data or performs the stated check. This does not mean it typesets the manuscript table or figure.
- **Derived output needed:** underlying case/history records are identified, but the exact table aggregation or plot exporter is not implemented in the reviewed package.
- **Supplemental artifact needed:** the reviewed repository does not yet identify the exact analysis dataset/script needed to reproduce that output. This is a packaging gap, not evidence that the original analysis never existed.
- **Editorial/manual:** a literature table or conceptual illustration, with references and editable source to preserve rather than an optimization rerun.

No command below starts an LLM experiment unless explicitly labelled as a fresh execution. No new experiment is needed to create this mapping.

## Existing commands and exact outputs

Run from the reviewed source checkout, using an isolated Python environment:

```sh
python -m pip install .
hlrd-safe doctor --repository .
hlrd-safe reproduce-results --output paper31-results
```

Choose a new output directory for each invocation; reproduction refuses to overwrite an existing one. The current reproduction function writes:

- `system_summary.csv`, `scenario_summary.csv`;
- `M0_cases.csv`, `M1_cases.csv`, `M2_cases.csv`;
- `validated_feasible.svg`, a descriptive system-level chart, not manuscript Figures 5–7;
- `historical/M1_original_cases.csv`, retained provenance, not a fourth system;
- `ablation_branches.csv`, `ablation_adjudicated_branches.csv`, `ablation_paired_comparisons.json`, `ablation_mathematical_assessment_summary.csv` and `.json`;
- `ablation_adjudications.jsonl`, `ablation_adjudication_provenance.json`, all 58 original assessment JSON files under `ablation_adjudications/`, and the historical `ablation_status.json`.

The copied historical ablation status file is not the current completed-assessment status. The completed mathematical summary and linked assessments govern that interpretation. Reproduction copies some ablation outputs; it does not independently recalculate every field from the original study records.

For full byte verification and saved-model feasibility replay, place the checksum-verified evidence asset at `artifacts/published-evidence.zip`:

```sh
hlrd-safe verify-evidence --repository .
hlrd-safe replay-evidence --suite published --repository .
hlrd-safe audit-adjudications
hlrd-safe audit-ablation --repository .
```

These commands print JSON reports. Saved-model replay checks retained rows, bounds, integrality and objectives; it does not execute archived generated Python, re-prove the intended formulation, optimize a new model or establish exact optimality.

## Integrated supporting-analysis command

Four previously supplied analysis archives are now preserved byte-for-byte under
`supplementary/paper31/`, with archive/member hashes in its manifest. Run:

```sh
python scripts/reproduce_paper31.py --output paper31-support
```

It writes `table10_stage_counts.csv`, `table11_paired_objectives.csv` (including
44-pair sensitivity), `table12_resources.csv`, `table13_saved_builder_medians.csv`,
`tableA14_blockage_costs.csv`, `figures5_6_7_source.csv`, three new descriptive SVGs
and `REPRODUCTION_REPORT.json`. It validates saved-data hashes and arithmetic;
it does not re-open all paired solver contexts or re-run the archived comparator.
FCVR uses saved terminal fields, not newly audited atomic-check counts.
The new SVGs reproduce numerical summaries, not publication artwork.

## Main tables

| Paper item and exact caption | PDF page | Evidence inputs | Existing command/output | Remaining work and verification scope |
|---|---:|---|---|---|
| Table 1. Representative frameworks in LLM-assisted optimisation and their relationship to HLRD-SAFE. | 5 | Manuscript bibliography and literature-review decisions | No computational command | Editorial/manual. Retain editable table source and source citations; repository similarities do not reproduce this literature judgement. |
| Table 2. Summary of operational configurations and access-capacity policies. | 11 | Section 3.3; frozen scenario specifications; grounded contexts in case artifacts | `hlrd-safe show-policies`; case export described below | Editorial policy table. Consolidate strict versus relaxed access and preserved-demand rules in `DATA_AND_PROTOCOL.md`; do not derive this table from PASS counts. |
| Table 3. Semantic-completeness categories and structural invariants. | 18 | Historical source groups; semantic/structural check reports | Restore `M2_source`; inspect check definitions | Editorial specification backed by source. Provide an explicit ID-to-check crosswalk; assurance-suite success is not universal mathematical correctness. |
| Table 4. Human interventions in HLRD-SAFE. | 19 | Workflow transitions, genuine decision records and repair boundaries | Published case exports; current review/resume documentation | Editorial transition table. Clarification support in the engine does not imply a current custom-prompt reviewer command. |
| Table 5. Implementation-assurance gates applied to generated solver code. | 21 | Historical coding/validation source and per-candidate reports | Case export; full retained-evidence replay for its narrower scope | Editorial gate specification. Distinguish the historical gate used per system from the prospective r5 recognition overlay. |
| Table 6. M2 prompting stages and output contracts. | 23 | Appendix B; `prompts/published/M2_final_plan_prompts.json`; restored M2 source prompt builders | Restore `M2_source` and export selected cases | Prompt/contract source mapping needed. Public plan prompts alone are not the complete dynamically assembled provider messages. |
| Table 7. Compared systems and maximum scientific repair budgets. | 24 | `configs/systems/M0.json`, `M1.json`, `M2.json`; archived run specifications | `hlrd-safe show-policies` | Budgets: M0 0/0/0; M1 2/0/3; M2 2/1/3 for automatic formulation/human/code repairs. Preserve transport retries separately. |
| Table 8. Standard-operation cost components and selected hubs across the MH parameter profiles. | 27 | Deterministic standard-reference solutions and their grounded cost coefficients, all 18 profiles | Current case/report paths can inspect candidates, but there is no dedicated reference-table exporter | Supplemental reference-cost manifest/export needed. Do not substitute M2 candidate objectives: MH9's archived candidate is about 15,352.76 while the reference is about 15,348.12. Vehicle costs partition inter-hub cost. |
| Table 9. Relaxed-normal baseline and hub-failure reoptimisation results across the MH parameter profiles. | 28 | 18 relaxed-normal solutions, failed-hub selection records and hub-failure reference solutions | No exact table command identified | Supplemental scenario/reference analysis mapping needed, followed by a saved-record aggregation. Use relaxed-normal cost as denominator. |
| Table 10. Campaign cases reaching or passing each workflow stage. | 29 | All 162 canonical results and corresponding stage/lifecycle evidence | `reproduce-results` exports case CSVs; full JSON via `show-results --cases` | The supporting command now writes `table10_stage_counts.csv`. Case CSVs omit some stage flags. Distinguish not reached from evaluated FAIL; all denominators are 54. |
| Table 11. Paired absolute reference-objective deviations on shared M1 and M2 cases. | 31 | Final M1/M2 cases, common reference IDs and byte-identical grounded inputs | Case CSVs and exact case exports provide source records | Imported `supplementary/paper31/paired_objective/` and the supporting command now provide the saved analysis. Require equality of reference and grounded-input identities, then report 17/18, 16/18, 18/18 and 51/54. Joining by profile alone is insufficient. |
| Table 12. Mean per-run computational cost of M2 by HITL intervention and scenario. | 31 | M2 runtime/token fields, human-guided repair counts and per-run usage records | `paper31-results/M2_cases.csv`; raw results for missingness/usage detail | The supporting command now writes full-precision `table12_resources.csv`. Groups are 17 standard approvals, 18 hub-failure approvals, 18 blockage approvals and one guided standard case. Do not impute missing usage as zero. |
| Table 13. Matched deterministic and archived generated builders on two standard profiles. | 34 | Separate matched-builder study: matrices/recorder, warm-ups, 20 trials, validation and HiGHS settings | Imported `supplementary/paper31/matched_builders/` retains comparator source and recorded trials; supporting command replays medians only | Saved-trial summary export is now available. A fresh comparator run is a distinct execution pathway, not performed here. Do not derive HiGHS timings or gaps from historical Gurobi campaign runtimes. Repackage authentic saved trials; do not invent replacement measurements. |

## Figures

| Paper item and exact caption | PDF page | Inputs and command route | Current scope / remaining work |
|---|---:|---|---|
| Figure 1. Leading state-level shares of freight movement in India: (a) inward freight movement and (b) outward freight movement. | 2 | External DPIIT–NCAER source cited as Munjal et al. (2025) and the authors' source-data extract | Editorial/external-data graphic. Preserve source table, extraction/calculation and plotting asset; not an HLRD solver output. |
| Figure 2. Operational architecture of the Hub Location, Routing, and Route Dimensioning network. | 3 | Adapted illustration cited to Yıldız et al. (2021) | Preserve editable illustration and attribution/rights. No optimization command. |
| Figure 3. Locations of the ten modelled city nodes in Maharashtra. | 8 | Grounded node names/coordinates; see protocol guide | Coordinate-backed drawing. Exact plotting/boundary asset is not linked in the current package; disclose boundary source if used. |
| Figure 4. HLRD-SAFE architecture integrating deterministic grounding, verified formulation generation, human approval, implementation assurance, controlled execution, and independent outcome validation. | 14 | Workflow source, gates and transition definitions | Preserve editable diagram and ensure it describes the paper system, not unimplemented platform features. |
| Figure 5. Formulation constraint-violation rates under standard operation, hub failure, and route blockage. | 29 | Per-record terminal `final_atomic_cvr_percent` and underlying frozen check-profile counts | The supporting command now exports recorded scenario macro-averages and a new descriptive SVG. Verify PDF Eq. (35)'s failed-plus-non-evaluable definition against retained counts before claiming exact metric reproduction. |
| Figure 6. Mean absolute reference-objective deviation under standard operation, hub failure, and route blockage. | 30 | Validated comparable candidate/reference objectives in case records | The supporting command now exports a new descriptive SVG. Compute absolute deviations from unrounded objectives; M0 is N/A, not a zero bar. Report system-specific eligible n/N. |
| Figure 7. Validated feasible-model rates under standard operation, hub failure, and route blockage. | 30 | `scenario_summary.csv` plus planned denominators | The supporting command exports a new scenario-level SVG; exact manuscript artwork remains separate. M1 standard/hub/blockage counts 17/18, 16/18, 18/18. |
| Figure 8. Objective cost and fleet size for the MH3 baseline profile under demand variation. | 33 | Separate MH3 demand-sensitivity series and saved solutions, including W=50 | Supplemental sensitivity artifact/plot source needed. The 18-profile main campaign is not this full series; do not interpolate the missing demand points. |

## Supplementary tables

| Paper item and exact caption | PDF page | Source and command | Reproduction status |
|---|---:|---|---|
| Table A.14. Relaxed-normal baseline and route-blockage reoptimisation results across the MH parameter profiles. | 40 | Frozen blockage ranking/target records, relaxed-normal references and disrupted reference solutions | `supplementary/paper31/route_blockage/` provides saved profile costs and ranking evidence; the supporting command writes `tableA14_blockage_costs.csv`. Raw original reference-solution identity remains qualified. Ranking and cost-denominator sources are different. |
| Table S1. Mathematical validity and operational acceptance in the paired formulation ablation. | 40 | `results/published/ablation/adjudicated_branches.csv`, `mathematical_assessment_summary.csv/.json`, `adjudications.jsonl`, provenance | `reproduce-results` exports the summary; `audit-adjudications` checks links/seals; `audit-ablation` checks historical evidence. Table typesetting remains manual. 58 distinct assessments cover 135 dependent branch rows; author assessments are not independent. |
| Table S2. Outcomes of the offline mathematical-verifier benchmark in the development and designated held-out splits. | 41 | `experiments/assurance/verifier_manifest.json.gz`, restored challenge evaluator | `python reviewer.py setup --system M2 --offline`, then `python reviewer.py assurance`. Current-suite replay; inspect emitted 30/60 split counts, not just headline 90/90. Exact manuscript table exporter absent. |
| Table S3. Outcomes of the Equation Firewall evaluation across the three preapproval outbound channels. | 41 | `experiments/assurance/firewall_manifest.json.gz`, restored firewall evaluator | Same assurance command. 36 fixtures, 18 contaminated/18 clean, three channels. Transport stub, no provider transmission test. Exact manuscript table exporter absent. |
| Table S4. Standalone LLM (M0) formulation outcomes and recorded computational cost. | 42 | `results/published/M0/M0.jsonl` and original results | Case CSV provides endpoint/runtime/tokens; `show-results --system M0 --cases` provides FCVR. Dedicated supplementary export/formatting still needed. |
| Table S5. M1 formulation verification and repair progression. | 43 | `results/published/M1/M1.jsonl`, exact accepted-run histories and corrective lineage | Full case export/history required for intermediate FCVR. Endpoint CSV alone cannot reproduce repair-by-repair progression. |
| Table S6. M1 code-generation and repair progression. | 45 | Exact M1 initial/repair validation reports and accepted code identities | Case export preserves retained histories; dedicated initial/repair check-count aggregation needed. Missing stages use a dash, not zero. |
| Table S7. M1 solver outcomes and final validation. | 46 | Final M1 case records, common references, saved native results | Most columns in `M1_cases.csv`; recompute absolute deviation, preserve eligibility and validation. Candidate bounds/gaps need full raw native evidence. |
| Table S8. M2 formulation verification and HITL progression. | 47 | M2 repair attempts, genuine decisions, rendering/check evidence and release-segment provenance | Exact case exports; dedicated historical progression exporter needed. MH11 Standard includes later recognition re-verification; do not rewrite it as an extra model repair. |
| Table S9. M2 code-generation and repair progression. | 48 | M2 candidate histories, failed checks and accepted source identities | Exact case exports; dedicated progression/check-count aggregation needed. Later reviewer r8 reports are not the paper campaign. |
| Table S10. M2 solver outcomes and computational cost. | 49 | `results/published/M2/M2.jsonl` and raw native/usage records | `M2_cases.csv` supplies headline columns; raw evidence supplies bound/gap and detailed usage. Preserve 30 carried plus 24 subsequent completions. |

## Worked example and prompt appendix

Section 6.6's example is **MH9 Route Blockage**, not the fresh MH1 reviewer recovery run used to demonstrate final-report generation:

```sh
hlrd-safe show-results --system M2 --case-id rep1_m2_0027_mh9_route_blockage_rep01
hlrd-safe export-case --system M2 --case-id rep1_m2_0027_mh9_route_blockage_rep01 --output paper31-mh9-blockage.zip --repository .
hlrd-safe verify-case-export --archive paper31-mh9-blockage.zip
```

The example's paper values are hubs 2/5/6, total 11,730.79, access 7,211.51, inter-hub 4,519.28 and solver time 1.495 s. These are manuscript targets to compare with saved evidence, not values to insert into a generated result. Its exact source object paths are indexed by `evidence/manifests/groups/M2_final_*.json`. Restoring `M2_final` makes the historical group available; historical absolute paths remain unchanged.

Appendix B is the M2 prompt specification. Match builders/templates to recorded execution identities, not merely to whichever current engine is installed. `prompts/published/*_plan_prompts.json` preserves plan-level prompts; the archived source and runtime artifacts establish dynamic assembly. The retrospective current-platform report is not the original approval dossier. Algorithm 1 is an editorial workflow description backed by those same transitions and gates.

## Paper-specific closeout gaps

1. Link authentic deterministic standard/relaxed-normal/disruption references and the frozen target-selection audit for Tables 8, 9 and A.14.
2. The paired-objective archive is integrated. Its recorded manifest/identity findings are retained; the new script crosschecks canonical outcomes and arithmetic but does not independently repeat every grounded-input comparison. Seven flagged references and the MH8 Standard discrepancy remain explicit.
3. The matched-builder study is integrated and saved medians are reproducible. Still link the MH3 sensitivity series/plot for Figure 8; no synthetic series is substituted.
4. Aggregation and descriptive plotting for Figures 5–7 and Tables 10/12 are implemented. Intermediate supplementary progression still needs dedicated historical exports; exact artwork remains separate.
5. Preserve editable conceptual figures/literature tables and their external source/rights details.

Do not declare the entire paper reproduced merely because `reproduce-results` returns PASS. Do not rerun historical campaigns to fill a documentation gap. If a genuine source measurement is unavailable, identify that output's limitation explicitly.

## Verification performed for this map

The supplied PDF's captions and numbering were extracted and checked against its text. Current GitHub reproduction/CLI code and system settings were read at the pinned commit. A local offline regeneration using the reviewed reproduction implementation returned M0 0/54, M1 51/54 and M2 54/54, with zero provider calls and zero solver runs. This verifies those summaries and listed command outputs, not every manuscript number. These files are prepared for the existing PR branch. No final release or merge is authorized by this guide.

Additional numerical checks: the retained cases reproduce Figure 6's scenario-specific eligible counts, mean absolute deviations and sample SD to the paper's displayed precision, and every group count and rounded runtime/token mean in Table 12. These checks do not validate all intermediate repair entries, reference-bound metadata or the missing plot/study scripts.
