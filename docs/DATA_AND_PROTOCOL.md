# Data and Experimental Protocol

This guide describes the recorded network, experimental settings and evaluation measures used in the paper. Exact frozen source/run artifacts are the authoritative records. Commands and output coverage are listed in [Reproducing the paper's results](PAPER_REPRODUCTION.md).

## Network and Units

The dataset instance is `mh_10`, a ten-city analytical network in Maharashtra. MH1–MH18 are parameter profiles of this same network, not eighteen independent geographical instances. Names below follow saved dataset metadata; historical names/IDs must not be silently modernized.

| Node ID | Dataset city name | Latitude | Longitude |
|---|---|---:|---:|
| 1 | Mumbai | 19.0760 | 72.8777 |
| 2 | Pune | 18.5204 | 73.8567 |
| 3 | Nagpur | 21.1458 | 79.0882 |
| 4 | Nashik | 19.9975 | 73.7898 |
| 5 | Aurangabad | 19.8762 | 75.3433 |
| 6 | Amravati | 20.9374 | 77.7796 |
| 7 | Kolhapur | 16.7049 | 74.2433 |
| 8 | Solapur | 17.6599 | 75.9064 |
| 9 | Akola | 20.7002 | 77.0082 |
| 10 | Jalgaon | 21.0077 | 75.5626 |

These coordinates were checked in the retained MH9 Route Blockage grounded context, indexed under `M2_final`. Distances are Haversine great-circle proxies in kilometres, not observed road/rail travel distances. City nodes are not surveyed freight terminals. Assignment lines are schematic rather than measured physical routes.

`W` is target total ordered-OD demand, physically interpreted as tonnes. The baseline OD matrix is proportionally scaled to W while preserving shares. Runtime schema may call the unit `native_demand_units`; this does not make W a vehicle capacity or route workload. `T_a` and `T_h` are access and inter-hub travel-time limits in hours. `p` is the exact number of selected hubs. Costs are recorded model cost units; no currency conversion is applied.

### Input Records and Route Accounting

The packaged [OD matrix](../release/5.42.96/runtime_inputs/data/raw/mh_10/demand_mh_10.csv)
has 90 ordered pairs and an unscaled total of 271.18491. The retained
`manual_baseline/HLRD_paper_aligned/network/demand.py` scales each entry as
`w_ij = W * d_ij / sum(d)`. Its SHA-256 is
`b27c40b1f936134579ee34926d25d860b755b7d28fc1923c2cfa60bd68c0b599`; the CSV matches the earlier archived input.

Vehicle parameters come from the retained
`manual_baseline/HLRD_paper_aligned/config/vehicles.py`, SHA-256
`0edffafd83cdda4b08f07ecd6a9032a15e931a321c8912609aca401b8a6f35fc`.
This is the manual-baseline configuration restored with the backend, not the
empty placeholder `configs/vehicles/vehicles.yaml`. The original file is indexed
in the M2 source group of the [evidence catalog](../evidence/manifests/catalog.json);
see the [source map](../historical/SOURCE_MAP.md) for its execution pathway.

| Vehicle | Capacity (tonnes) | Speed (km/h) | Fixed model cost | Model cost/km | Roles |
|---|---:|---:|---:|---:|---|
| Van | 1.5 | 40 | 150 | 0.80 | Access |
| Truck | 7.0 | 50 | 400 | 0.70 | Access, inter-hub |
| Trailer | 15.0 | 60 | 1200 | 0.65 | Access, inter-hub |
| Freight train | 40.0 | 75 | 2200 | 0.12 | Inter-hub |

The access-route constructors use `max(outbound, inbound)` as the capacity
envelope for collection followed by distribution. Distance is summed along the
listed directed path once; travel time is distance/speed plus 0.75 h per path
leg, and cost is fixed plus distance-dependent cost. Relaxed access multiplies
cost by the required vehicle count. The constructors do not double distance or
explicitly schedule a complete collection–delivery round trip. These are static
instance inputs; no daily or annual planning period is specified in these files.
Retaining their exact values does not itself establish empirical calibration.

## Experimental Profiles

Profiles combine W in {100,125,150}, p in {3,4}, and time-limit pairs {(8,10),(7,11),(6,12)}. The table below follows the paper's profile order; frozen plan/control records remain authoritative.

| Profile | W | T_a | T_h | p |
|---|---:|---:|---:|---:|
| MH1 | 100 | 8 | 10 | 3 |
| MH2 | 100 | 8 | 10 | 4 |
| MH3 | 100 | 7 | 11 | 3 |
| MH4 | 100 | 7 | 11 | 4 |
| MH5 | 100 | 6 | 12 | 3 |
| MH6 | 100 | 6 | 12 | 4 |
| MH7 | 125 | 8 | 10 | 3 |
| MH8 | 125 | 8 | 10 | 4 |
| MH9 | 125 | 7 | 11 | 3 |
| MH10 | 125 | 7 | 11 | 4 |
| MH11 | 125 | 6 | 12 | 3 |
| MH12 | 125 | 6 | 12 | 4 |
| MH13 | 150 | 8 | 10 | 3 |
| MH14 | 150 | 8 | 10 | 4 |
| MH15 | 150 | 7 | 11 | 3 |
| MH16 | 150 | 7 | 11 | 4 |
| MH17 | 150 | 6 | 12 | 3 |
| MH18 | 150 | 6 | 12 | 4 |

The full campaign contains 18 profiles × 3 scenarios × 3 systems × 1 repetition = 162 planned records, 54 per system and 18 per system–scenario group. MH1 was used for development/qualification and was also included in the subsequent campaigns for all systems. The full campaign is not wholly previously unseen held-out evidence. Separate earlier development runs and supporting studies are not added to the denominator.

## Operational Scenarios

| Configuration | Access policy | Removed eligibility/routes | Demand and role |
|---|---|---|---|
| Standard | Strict one-vehicle access | No disruption; routes still obey time/compatibility filters | All OD demand retained; main compared scenario |
| Relaxed-normal | Relaxed multi-vehicle access | No disruption | Separate baseline for failed-hub selection and disruption costs |
| Hub failure | Relaxed multi-vehicle access | Failed node loses candidate-hub role and incompatible routes are filtered | City's demand remains; main compared scenario |
| Route blockage | Relaxed multi-vehicle access | Routes traversing the frozen undirected connection in either direction are removed | All OD demand retained; main compared scenario |

Exactly-p hub selection, route eligibility, vehicle compatibility and demand grounding remain enforced. Route pools are grounded independently per scenario. These are alternative network-design conditions, not a dynamic repair/restoration process. The reference selection procedure must remain outside generation/repair prompts.

**Failed-hub selection:** choose the opened hub serving the greatest number of assigned cities under the relaxed-normal reference, including hub self-assignment; break ties by lowest node ID. This is assigned-city count, not throughput.

**Blocked-link selection:** preserve the archived complete-route service-exposure procedure. MH1 scored canonical undirected connections; MH2–MH18 scored directed arcs first, then applied the winning connection's closure in both directions. Full recorded route aggregate is credited to each scored arc/connection on the route. Ties follow the frozen ordering described in Section 3.3. These selection aggregates are distinct from the relaxed-normal objectives used as disruption-cost denominators. Reproduction uses the archived targets and ranking records.

The frozen case specifications and manifests identify the failed hub, blocked connection, route counts, node controls and grounded context hashes. They are identical across M0/M1/M2 for each compared profile–scenario context.

## Compared Systems and Repair Budgets

| System | Automatic formulation repairs | Human-guided formulation repairs | Code repairs | Human approval |
|---|---:|---:|---:|---|
| M0 — Standalone LLM | 0 | 0 | 0 | Not required |
| M1 — LLM + Verification & Repair | 2 | 0 | 3 | Not required |
| M2 — HLRD-SAFE | 2 | 1 | 3 | Required at the applicable review boundary |

Budgets are maxima, not an instruction to consume all attempts. Transport retries continue the same logical attempt and do not add scientific repetitions. Keep recorded transport budgets separate from scientific repair counts. M2 applies additional acceptance gates beyond M1; the system comparison does not isolate HITL alone or equalize computation.

M0 made one unrepaired formulation attempt per cell under the common public
contract. All 54 candidates stopped at formulation admission, before code
generation or solver execution. Its 0/54 validated-feasible yield does not measure
solver infeasibility or establish that every rejected formulation is mathematically
invalid. The baseline adapter recorded semantic and structural diagnostics for
complete candidates, including the three with semantic failures; both checks had
to pass for progression.

The analysis reports one final outcome per planned cell. Earlier or superseded
executions remain in provenance and are not extra statistical repetitions.

The public M1 dataset is `results/published/M1/M1.jsonl`, 54 records with 51 successes. It includes the three separately preserved corrective executions for MH12 Standard, MH16 Route Blockage and MH18 Standard. Earlier endpoints remain under `historical/M1/`; they are not a second headline system. Preserve actual run/source IDs and correction lineage.

Published M2 has 54 successes: 30 carried-forward results and 24 subsequent completions. Each case retains its recorded execution release. Historical engine identities are described in `historical/SOURCE_MAP.md`; source groups are indexed by `evidence/manifests/catalog.json`. The current reviewer interface restores versioned prospective M1/M2 recognition overlays. Fresh reviewer qualification is separate from historical campaign evidence.

## Model and Solver Settings

The paper records model `gpt-5.6-terra`, medium reasoning effort and provider endpoint `https://api.scalemax.pro/token/v1`. No temperature was specified by the client. Actual request metadata are retained; fresh responses are not assumed deterministic. New provider/model settings create new configurations and need capability checks.

Published plan prompts are under `prompts/published/`; Appendix B gives M2 system/user templates and output contracts. Complete provider input depends on the preserved schema, grounded facts, verified formulation, repair feedback and corresponding source builder. The user prompt alone is not the full experimental input. A proposed custom-request platform path is not part of the current frozen-profile reviewer interface.

Candidate solver configuration is TimeLimit=600 seconds, MIPGap=0.01 and Threads=4. Reference certification may use stronger settings. Report candidate incumbent, bound and achieved gap where recorded. `OPTIMAL` is subject to configured tolerances; a nonzero achieved MIP gap does not mean the result contradicts that status. The matched HiGHS comparison in Table 13 has different provenance and settings: four threads, 120 seconds and 1% gap.

The current isolated reviewer pathway is qualified on the documented Mac/Docker/named-host-licence configuration. Windows/Linux offline CI is not live solver qualification. Keep historical dependency identities separate from the newer reviewer dependency environment. API keys and licence files must not be distributed in source, evidence or reports.

## Network Design Results

[Tables 8, 9 and A.14](../experiments/system_results/README.md) are generated from the 54 published M2 candidate solutions. Standard-operation costs are partitioned using unrounded native primal values and grounded coefficients. Disruption increases compare M2 incumbents with saved relaxed-normal objectives; baseline hubs and frozen disruption inputs are retained separately. Candidate objectives must not be replaced by the reference incumbents used in objective-deviation analysis.

## Evaluation Measures

**VFMR (%):** 100 × validated-feasible outcomes / all planned main-campaign records in supported reference-feasible contexts. Success requires the intended formulation/implementation, legitimate solver outcome, independently validated primal and applicable workflow requirements. Failed/pending/unattempted records do not disappear from the denominator.

**FCVR (%), Eq. (35):** 100 × (failed required atomic checks + non-evaluable required atomic checks) / all required checks in the frozen scenario-specific profile. Count each required check once. Record initial/intermediate/terminal stages separately; the headline plot uses macro-averaged terminal per-record values. If no formulation check result exists, FCVR is N/A. A representation failure does not by itself establish mathematical incorrectness. The supporting exporter currently uses saved terminal percentage fields; full atomic-count reconstruction is a stated reproduction limitation.

**Absolute reference-objective deviation (%), Eq. (36):** 100 × abs(candidate objective − frozen reference incumbent) / abs(reference incumbent), for validated comparable cases with a nonzero reference. Compute from unrounded values. If the reference is zero, report absolute objective units and percentage N/A. M0 objective deviation is N/A. Report mean, sample SD and n/N; SD is N/A for n<2. This differs from the solver's incumbent-to-bound MIP gap.

For paired M1/M2 analysis, require the same profile/scenario, eligible validated outcomes, same nonzero reference incumbent and byte-identical grounded inputs. There are 51 shared eligible pairs in the paper. Flagged reference-bound inconsistencies and Appendix A.1 sensitivity exclusions remain recorded alongside the frozen reference objectives. Numerical validation is PASS/FAIL; SCVR is not a separate headline metric.

Resource summaries distinguish workflow runtime, native solver runtime and
provider requests/retries. M2 runtime sums active command segments across pauses,
excluding time between human-review commands and explicitly measured
licence-capacity waits. It includes command orchestration and container overhead.
Active reviewer time is not recorded and must not be set to zero. Native solver
`Runtime` is a separate, overlapping clock; these measurements are not an additive
latency decomposition. Unknown or interrupted usage remains missing, not zero.

The [native solver evidence table](../supplementary/paper31/paired_objective/objective_quality_162_cells.csv)
provides candidate incumbent, best bound, achieved MIP gap, reference certification
fields and result hashes. Its accepted rows cover 51 M1 and 54 M2 cases. Native
incumbent-to-bound gap is distinct from deviation against a frozen reference
incumbent; reference-certificate exceptions remain flagged in that table.

## Supporting Experiments

- **Paired formulation ablation:** 27 paired sets, 135 dependent branch rows, 58 distinct completed author assessments. A0/A1 initial verdicts: 21 valid, 3 invalid, 3 representation-unresolved. A2/A2+/A3 terminal formulations: all 27 assessed valid. Acceptance: 24/27, 25/27, 27/27 respectively. A3 had 24 approval-only reviews and 3 representation-only revisions. Author review/adjudication is not independent; solver feasibility was not evaluated. Current package support is evidence reproduction, not fresh study execution.
- **Verifier:** 90 offline fixtures; development MH1=30, designated evaluation MH2/MH17=60. [Fixture lineage and recorded review](../experiments/assurance/README.md#fixture-provenance) establish preserved identities and labels; the split is not proof that fixtures were unseen throughout checker development. Agreement with fixture labels is not universal mathematical validity.
- **Firewall:** 36 offline fixtures over three preapproval channels; 18 contaminated and 18 matched clean. Transmission is assessed with a transport stub.
- **Sensitivity:** separate MH3 demand-variation study, not additional main-campaign cases.
- **Matched builders:** separate deterministic/generated matrix comparison and 20 measured HiGHS trials; not a rerun of the historical Gurobi campaign.

## Data Access

The full historical evidence pack is `artifacts/published-evidence.zip`, SHA-256 `1caea50a7a80efc763057517c2657dcc8f3ffcb0c3c2a80c742f6c8735711869`. Its content-addressed objects are resolved using `evidence/manifests/groups/*.json`; the ZIP does not expose every historical pathname directly. Byte verification, retrospective replay and fresh experiments are distinct workflows. Original review dossiers, immutable decisions and code hashes must remain intact.

The [MIT software licence](../LICENSE) and [evidence-rights record](EVIDENCE_RIGHTS.md) describe separate scopes. Evidence access terms and citation metadata are approved; the repository is public. Final freeze, merge and v0.1.0 publication were authorized on 29 November 2026; the release manifest records the exact source commit and verified bundles.


## Supporting Analysis

The byte-preserved paired-objective, two route-blockage audits and matched-builder
records now reside under `supplementary/paper31/`, with member hashes and a
read-only reproduction command. The later blockage audit explicitly identifies
unverified original scoring-solution provenance and positive scoring routes
inconsistent with some reported relaxed-normal hub sets. The frozen disruption targets are confirmed inputs; their scoring-flow provenance
is separately qualified. See [reproduction coverage and limitations](PAPER_REPRODUCTION.md#reproduction-coverage-and-limitations).

## Numerical Presentation

Tables 8–9 and A.14 and result-figure annotations use one decimal place; supplementary Tables S4–S10 use two decimal places. Counts and IDs remain integers; calculations, source exports and exact solver settings retain their necessary precision. See [Numerical Presentation](NUMERICAL_PRESENTATION.md).
