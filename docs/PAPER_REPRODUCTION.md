# Paper Reproduction

This guide links the tables and figures in *A Multi-Agent Framework for Verified Optimization Modeling of Intermodal Hub Location, Routing, and Route Dimensioning* (Kumar Kush Singh and Rony Mitra) to packaged data, commands and outputs. Use table/figure numbers and captions to locate a result.

See [Data and experimental protocol](DATA_AND_PROTOCOL.md) for network inputs, units, experimental settings and metric definitions.

## Coverage key

- **Available command:** exports the named data or performs the stated check; table typesetting and publication artwork may be separate.
- **Source records available:** underlying case/history records are supplied, but the exact aggregation or plot exporter is not included.
- **Incomplete reproduction path:** some required analysis records or scripts are not packaged.
- **Editorial/manual:** a literature table or conceptual illustration based on cited sources rather than solver execution.

The commands below operate on saved data. They make no provider calls or new optimization runs.

## Reproduction Commands

Run from the repository root in an isolated Python environment:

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

## Supporting Analysis

Files extracted from four supporting-analysis archives are preserved under
`supplementary/paper31/`; the manifest records the source-archive identities and
extracted-member hashes. Run:

```sh
python scripts/reproduce_paper31.py --output paper31-support
```

It writes `table10_stage_counts.csv`, `table11_paired_objectives.csv` (including
44-pair sensitivity), `table12_resources.csv`, `table13_saved_builder_medians.csv`,
`tableA14_blockage_costs.csv`, `figures5_6_7_source.csv`, three new descriptive SVGs
and `REPRODUCTION_REPORT.json`. It validates saved-data hashes and arithmetic;
it does not re-run the archived comparator. The separate paired-identity audit
re-opens accepted execution inputs and checks frozen reference identities:

```sh
python scripts/verify_paired_inputs.py --output outputs/paired-identity
```

See [Paired Input and Reference Verification](../reproducibility/paired_identity/README.md)
for the 51-pair scope, per-run hashes and preserved reference qualifications.
This supporting script aggregates saved terminal FCVR fields. The S4–S10
exporters separately reconstruct retained required atomic-check counts; neither
route constitutes a fresh execution of the historical formulation verifier.
The new SVGs reproduce numerical summaries. The author-supplied publication PDFs for Figures 5–7 are packaged separately under `figures/`; see [Publication Figures 5–7](../figures/FIGURES_5_7.md).

## Demand sensitivity analysis (Figure 8)

The separate [demand sensitivity analysis](../experiments/demand_sensitivity/README.md)
contains the selected five runs, compact evidence archive, independent numerical
replay, full-precision CSV, vector figure. Reproduce offline:

```sh
python experiments/demand_sensitivity/reproduce.py --output outputs/demand-sensitivity
```

It needs only Python; optional publication plotting uses matplotlib. The selected
W=150 replacement has a fresh approval and consistent extracted subtotals. The
preceding attempt stays outside the main series in provenance. Published campaign
results and historical acceptance policies are unchanged.

## Candidate and Reference Solver Records

The [machine-readable native evidence](../supplementary/paper31/paired_objective/objective_quality_162_cells.csv)
contains all 162 reported cells, including 105 accepted solutions (51 M1 and
54 M2). It provides unrounded candidate incumbents, best bounds, achieved gaps,
reference labels and native-result hashes. The [exception table](../supplementary/paper31/paired_objective/reference_bound_gap_flags.csv)
retains unresolved reference-certificate arithmetic. These records complement
the compact S7/S10 tables; native gap is not reference-incumbent deviation.

S8 reports final recorded assessments of retained candidate stages, not every
intermediate checker observation. Its values and all Table 8 values remain
unchanged. The [fixture-provenance notes](../experiments/assurance/README.md#fixture-provenance)
explain the preserved verifier split, labels and review record.

## Main Tables

| Paper item and exact caption | Evidence inputs | Existing command/output | Reproduction coverage |
|---|---|---|---|
| Table 1. Representative frameworks in LLM-assisted optimisation and their relationship to HLRD-SAFE. | Manuscript bibliography and literature-review decisions | No computational command | Editorial/manual; based on the manuscript bibliography and literature assessment. |
| Table 2. Summary of operational configurations and access-capacity policies. | Section 3.3; frozen scenario specifications; grounded contexts in case artifacts | `hlrd-safe show-policies`; case export described below | Policy definitions are documented in `DATA_AND_PROTOCOL.md`; this is not a derived outcome table. |
| Table 3. Semantic-completeness categories and structural invariants. | Historical source groups; semantic/structural check reports | Restore `M2_source`; inspect check definitions | Specification backed by source/check reports; an explicit table-category-to-check-ID crosswalk is not included. |
| Table 4. Human interventions in HLRD-SAFE. | Workflow transitions, genuine decision records and repair boundaries | Published case exports; current review/resume documentation | Workflow transitions and retained decisions; [clarification](CLARIFICATION.md) is exposed for the fixed-profile M2 PIR pause through `reviewer.py clarify`. A controlled Mac clarification canary has artifact support for the questions, saved answer, final PIR/grounding, approval and saved-primal validation. The exported consumed-response binding remains specifically qualified; see the linked clarification guide. Unrestricted custom-prompt execution is outside the current reviewer interface. |
| Table 5. Implementation-assurance gates applied to generated solver code. | Historical coding/validation source and per-candidate reports | Case export; full retained-evidence replay for its narrower scope | Gate definitions are versioned; historical checks and the prospective reviewer overlay are separately identified. |
| Table 6. M2 prompting stages and output contracts. | Appendix B; `prompts/published/M2_final_plan_prompts.json`; restored M2 source prompt builders | Restore `M2_source` and export selected cases | Plan prompts are supplied; complete dynamically assembled messages also depend on source builders and retained runtime artifacts. |
| Table 7. Compared systems and maximum scientific repair budgets. | `configs/systems/M0.json`, `M1.json`, `M2.json`; archived run specifications | `hlrd-safe show-policies` | Budgets: M0 0/0/0; M1 2/0/3; M2 2/1/3 for automatic formulation/human/code repairs. Transport retries are counted separately. |
| Table 8. Standard-operation cost components and selected hubs across the MH parameter profiles. | 18 published M2 standard-operation solutions, native primal values and grounded cost coefficients | `python scripts/reproduce_m2_tables.py --output outputs/m2-paper-tables` writes `table8.csv` and `table8.tex` | [M2 network-design tables](../experiments/system_results/README.md) provide costs and selected hubs from the saved M2 standard-operation solutions. |
| Table 9. Relaxed-normal baseline and hub-failure reoptimisation results across the MH parameter profiles. | 18 published M2 hub-failure solutions, frozen failed-hub records and saved relaxed-normal costs/hubs | The same command writes `table9.csv` and `table9.tex` | Disruption percentages use unrounded M2 objectives and saved relaxed-normal denominators; baseline hub sets are cross-checked against selection metadata. Baseline solutions are not additional M2 campaign cases. |
| Table 10. Campaign cases reaching or passing each workflow stage. | All 162 canonical results and corresponding stage/lifecycle evidence | `reproduce-results` exports case CSVs; full JSON via `show-results --cases` | Supporting command: `table10_stage_counts.csv`. It distinguishes stage reach/pass counts; denominator 54 per system. Full stage evidence remains in the case records. |
| Table 11. Paired absolute reference-objective deviations on shared M1 and M2 cases. | Final M1/M2 cases, common reference IDs and byte-identical grounded inputs | Case CSVs and exact case exports provide source records | Saved analysis is in `supplementary/paper31/paired_objective/`; the supporting command exports 17/18, 16/18, 18/18 and 51/54 shared eligible pairs. Identity-check scope and reference qualifications are noted below. |
| Table 12. Mean per-run computational cost of M2 by HITL intervention and scenario. | M2 runtime/token fields, human-guided repair counts and per-run usage records | `paper31-results/M2_cases.csv`; raw results for missingness/usage detail | Supporting command: full-precision `table12_resources.csv`; groups contain 17, 18, 18 and one run respectively. Missing usage remains missing. |
| Table 13. Matched deterministic and archived generated builders on two standard profiles. | Separate matched-builder study: matrices/recorder, warm-ups, 20 trials, validation and HiGHS settings | Imported `supplementary/paper31/matched_builders/` retains comparator source and recorded trials; supporting command replays medians only | Saved-trial medians are exported. The retained comparator and HiGHS trials are a separate study from the historical Gurobi campaign; the command does not execute the comparator. |

## Figures

| Paper item and exact caption | Inputs and command route | Reproduction coverage |
|---|---|---|
| Figure 1. Leading state-level shares of freight movement in India: (a) inward freight movement and (b) outward freight movement. | External DPIIT–NCAER source cited as Munjal et al. (2025) and the authors' source-data extract | External-data graphic; exact source extract and plotting asset are not linked by this command. |
| Figure 2. Operational architecture of the Hub Location, Routing, and Route Dimensioning network. | Adapted illustration cited to Yıldız et al. (2021) | Editorial illustration with cited attribution; no optimization command. |
| Figure 3. Locations of the ten modelled city nodes in Maharashtra. | Grounded node names/coordinates; see protocol guide | Coordinates are supplied; exact plotting and geographic-boundary assets are not packaged. |
| Figure 4. HLRD-SAFE architecture integrating deterministic grounding, verified formulation generation, human approval, implementation assurance, controlled execution, and independent outcome validation. | Workflow source, gates and transition definitions | [Canonical vector PDF](../figures/figure4_framework.pdf), supplied by the author; [artwork identity](../figures/framework_manifest.json). No command is claimed to regenerate the conceptual drawing. |
| Figure 5. Formulation constraint-violation rates under standard operation, hub failure, and route blockage. | Per-record terminal `final_atomic_cvr_percent` and underlying frozen check-profile counts | [Publication PDF](../figures/figure5_formulation_constraint_violation.pdf). The supporting command exports stored terminal FCVR macro-averages and a separate descriptive SVG. The supplementary exporters reconstruct saved atomic counts; see coverage limitations for the distinction from a fresh verifier execution. |
| Figure 6. Mean absolute reference-objective deviation under standard operation, hub failure, and route blockage. | Validated comparable candidate/reference objectives in case records | [Publication PDF](../figures/figure6_reference_objective_deviation.pdf). The supporting command exports a separate descriptive SVG from unrounded objectives, with eligibility counts and M0 reported as N/A. |
| Figure 7. Validated feasible-model rates under standard operation, hub failure, and route blockage. | `scenario_summary.csv` plus planned denominators | [Publication PDF](../figures/figure7_validated_feasible_rate.pdf). The supporting command exports a separate descriptive scenario SVG. M1 counts are 17/18, 16/18 and 18/18. |
| Figure 8. Objective cost and fleet size for the MH3 baseline profile under demand variation. | Demand sensitivity analysis using HLRD-SAFE (M2), MH3 baseline, W=50,75,100,125,150; saved solutions, approvals, costs, fleet and selected run IDs under `experiments/demand_sensitivity/` | `python experiments/demand_sensitivity/reproduce.py --output outputs/demand-sensitivity` replays all 13 feasibility families and costs; `plot.py --output outputs/demand-sensitivity-figure` regenerates the vector PDF with matplotlib. Run identities and source history are recorded separately. W=125 is 15,352.8. |

## Supplementary Tables

| Paper item and exact caption | Source and command | Reproduction status |
|---|---|---|
| Table A.14. Relaxed-normal baseline and route-blockage reoptimisation results across the MH parameter profiles. | 18 published M2 route-blockage solutions, frozen closure inputs and saved relaxed-normal costs/hubs; `python scripts/reproduce_m2_tables.py --output outputs/m2-paper-tables` writes `tableA14.csv` and `tableA14.tex` | Both-direction physical closures are retained. The earlier supporting-analysis export remains a preserved reference-based analysis. Original scoring-solution provenance remains qualified; it is distinct from the cost denominators. |
| Table S1. Mathematical validity and operational acceptance in the paired formulation ablation. | `results/published/ablation/adjudicated_branches.csv`, `mathematical_assessment_summary.csv/.json`, `adjudications.jsonl`, provenance | `reproduce-results` exports the summary; `audit-adjudications` checks links/seals; `audit-ablation` checks historical evidence. Table typesetting remains manual. 58 distinct assessments cover 135 dependent branch rows; author assessments are not independent. |
| Table S2. Outcomes of the offline mathematical-verifier benchmark in the development and designated held-out splits. | `experiments/assurance/verifier_manifest.json.gz`, restored challenge evaluator | `python reviewer.py setup --system M2 --offline`, then `python reviewer.py assurance`. Replays 90 fixtures with the 30/60 split. Exact manuscript table typesetting is separate. |
| Table S3. Outcomes of the Equation Firewall evaluation across the three preapproval outbound channels. | `experiments/assurance/firewall_manifest.json.gz`, restored firewall evaluator | Same assurance command. 36 fixtures, 18 contaminated/18 clean, three channels. Transport stub, no provider transmission test. Exact manuscript table exporter absent. |
| Table S4. Standalone LLM (M0) formulation outcomes and recorded computational cost. | `results/published/M0/M0.jsonl` | `python scripts/reproduce_baseline_summaries.py --with-history --output outputs/baseline-summaries` exports [Tables S4–S7](../experiments/system_results/supplementary/README.md), checks archived result bindings and reconstructs M0/M1 atomic counts. Omitting `--with-history` exports endpoints only. |
| Table S5. M1 formulation verification and repair progression. | `results/published/M1/M1.jsonl`, exact accepted-run histories and corrective lineage | The same `--with-history` command exports all 54 rows from 117 retained M1 initial/repair metric reports, with unique required-check coverage and recomputed failed/non-evaluable counts. Corrective run identities are retained; three initial FCVR cells differ from the supplied manuscript text. |
| Table S6. M1 code-generation and repair progression. | Exact M1 initial/repair validation reports and accepted code identities | The same command exports all 54 rows from 111 retained code-validation reports and checks accepted/executed candidate bindings. Two initial stages previously shown as unavailable are recovered as FAIL (3). A PASS followed by a downstream repair is preserved. |
| Table S7. M1 solver outcomes and final validation. | `results/published/M1/M1.jsonl` | The same command exports [54 M1 rows](../experiments/system_results/supplementary/README.md), solver/validation statuses and recomputed reference-objective deviations; unreached stages retain NOT_RUN and unavailable values. Native evidence remains separately inspectable. |
| Table S8. M2 formulation verification and HITL progression. | Published M2 records, exact formulation/check histories and saved human decisions | `python scripts/reproduce_m2_summaries.py --output outputs/m2-supplementary` exports [Tables S8–S10](../experiments/system_results/supplementary/README.md). Required atomic-check counts and all 54 final approvals are verified; each stage uses its final recorded verification outcome. |
| Table S9. M2 code-generation and repair progression. | M2 candidate validation reports, pre-validation rejections and accepted code identities | The same command reconstructs failed-check counts and binds accepted code to execution evidence. S9 shows the final accepted path and its repair count; cumulative attempts remain in the audit. Accepted candidates use their final verified outcome. |
| Table S10. M2 solver outcomes and computational cost. | `results/published/M2/M2.jsonl` and saved native results | The same command exports all 54 cases, recomputes absolute reference-objective deviations and replays native feasibility. Runtime denotes recorded workflow time. |

## Worked Example and Prompts

Section 6.6's example is **MH9 Route Blockage**, not the fresh MH1 reviewer recovery run used to demonstrate final-report generation:

```sh
hlrd-safe show-results --system M2 --case-id rep1_m2_0027_mh9_route_blockage_rep01
hlrd-safe export-case --system M2 --case-id rep1_m2_0027_mh9_route_blockage_rep01 --output paper31-mh9-blockage.zip --repository .
hlrd-safe verify-case-export --archive paper31-mh9-blockage.zip
```

The example's paper values are hubs 2/5/6, total 11,730.8, access 7,211.5, inter-hub 4,519.3 and solver time 1.5 s. These reported values identify the saved example for comparison. Its exact source object paths are indexed by `evidence/manifests/groups/M2_final_*.json`. Restoring `M2_final` makes the historical group available; historical absolute paths remain unchanged.

Appendix B is the M2 prompt specification. Match builders/templates to recorded execution identities, not merely to whichever current engine is installed. `prompts/published/*_plan_prompts.json` preserves plan-level prompts; the archived source and runtime artifacts establish dynamic assembly. The retrospective current-platform report is not the original approval dossier. Algorithm 1 is an editorial workflow description backed by those same transitions and gates.

## Reproduction coverage and limitations

- **Saved summaries:** commands regenerate the main system/scenario summaries and export supporting data for Tables 10–13 and the earlier reference-based Table A.14 analysis and Figures 5–7. Some ablation outputs are copied from sealed records rather than recomputed from original study events.
- **Network-design tables:** Tables 8–9 and A.14 now have [M2 candidate-based exports](../experiments/system_results/README.md), including full-precision CSVs, LaTeX and saved-primal checks for all 54 campaign runs. Saved relaxed-normal costs/hubs supply disruption baselines. This does not supply missing raw baseline solution certificates or resolve original blockage scoring-solution provenance, including positive scoring routes inconsistent with some reported baseline hub sets. Frozen disruption targets remain unchanged.
- **Paired objectives:** the supporting command checks canonical outcomes and saved arithmetic. The paired-identity command additionally verifies all 102 accepted execution contexts, byte-identical inputs within all 51 pairs, and recomputed benchmark identities against the frozen registry. Seven flagged references, the MH8 Standard discrepancy and Appendix A.1 sensitivity exclusions remain recorded in the supplied analysis.
- **FCVR and repair progression:** The S4–S10 exporters reconstruct required atomic-check counts for M0, final M1 and M2, verify retained formulation/code stages, and export the supplementary tables. M2 additionally verifies final human approvals, accepted/executed code bindings and saved native-primal feasibility. Figure 5 still reads saved terminal percentages; those values are cross-checked by the supplementary exporters.
- **Sensitivity and artwork:** A new independently replayed five-point MH3 M2 sensitivity series is packaged in `experiments/demand_sensitivity/`, with explicit selected run IDs and a reproducible vector figure. Source history and run selection are documented in the study provenance record. The corrected artwork uses 15,352.8 at W=125, distinct from the older 15,348.1 reference value. Author-supplied publication PDFs for Figures 5–7 are now packaged byte-for-byte under `figures/`, with original filenames and hashes in `figures5_7_manifest.json`. Their embedded high-resolution images are distinct from the descriptive SVGs regenerated by the analysis command; the editable plotting sources for this supplied artwork are not included. Other external-data and conceptual figure sources remain separate.
- **Matched builders and replay:** Table 13 uses retained trials and exported medians; this command does not run the comparator. Saved-model feasibility replay does not constitute a fresh solve, a new formulation-fidelity assessment or a new proof of reference optimality.

These coverage limits concern packaged artifacts and reproduction paths. Missing measurements are left unavailable; reproduction does not replace them with new experimental results.

## Numerical Presentation

Use [one decimal place for main displayed results and two decimals for Supplementary Tables S4–S10](NUMERICAL_PRESENTATION.md); source data and exact numerical settings retain their full precision. The current table and figure exporters apply rounding only at presentation.
