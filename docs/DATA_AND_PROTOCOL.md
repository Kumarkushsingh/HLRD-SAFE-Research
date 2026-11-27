# Data and experimental protocol: manuscript PDF (31)

Prepared against manuscript PDF (31), 63 physical pages, and repository commit `3ce9a93d88ac1047e0366f67bb65154a33e554c5`. This consolidates recorded definitions; it does not change a campaign or approve distribution. Exact frozen source/run artifacts take precedence over abbreviated explanations below. Remaining evidence gaps are listed in `PAPER_REPRODUCTION.md`.

## Network identity and units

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

These coordinates were checked in the retained MH9 Route Blockage grounded context, indexed under `M2_final`. Distances are Haversine great-circle proxies in kilometres, not observed road/rail travel distances. City nodes are not surveyed freight terminals. Do not draw assignment lines as measured physical routes.

`W` is target total ordered-OD demand, physically interpreted as tonnes. The baseline OD matrix is proportionally scaled to W while preserving shares. Runtime schema may call the unit `native_demand_units`; this does not make W a vehicle capacity or route workload. `T_a` and `T_h` are access and inter-hub travel-time limits in hours. `p` is the exact number of selected hubs. Costs are recorded model cost units; do not assign a currency or convert units without source evidence.

## Profiles and campaign denominator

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

The full campaign contains 18 profiles × 3 scenarios × 3 systems × 1 repetition = 162 planned records, 54 per system and 18 per system–scenario group. MH1 was used for development/qualification and was also included in the subsequent campaigns for all systems. Do not describe all 54 cases as previously unseen held-out evidence. Separate earlier development runs and supporting studies are not added to the denominator.

## Scenarios and grounding

| Configuration | Access policy | Removed eligibility/routes | Demand and role |
|---|---|---|---|
| Standard | Strict one-vehicle access | No disruption; routes still obey time/compatibility filters | All OD demand retained; main compared scenario |
| Relaxed-normal | Relaxed multi-vehicle access | No disruption | Separate baseline for failed-hub selection and disruption costs |
| Hub failure | Relaxed multi-vehicle access | Failed node loses candidate-hub role and incompatible routes are filtered | City's demand remains; main compared scenario |
| Route blockage | Relaxed multi-vehicle access | Routes traversing the frozen undirected connection in either direction are removed | All OD demand retained; main compared scenario |

Exactly-p hub selection, route eligibility, vehicle compatibility and demand grounding remain enforced. Route pools are grounded independently per scenario. These are alternative network-design conditions, not a dynamic repair/restoration process. The reference selection procedure must remain outside generation/repair prompts.

**Failed-hub selection:** choose the opened hub serving the greatest number of assigned cities under the relaxed-normal reference, including hub self-assignment; break ties by lowest node ID. This is assigned-city count, not throughput.

**Blocked-link selection:** preserve the archived complete-route service-exposure procedure. MH1 scored canonical undirected connections; MH2–MH18 scored directed arcs first, then applied the winning connection's closure in both directions. Full recorded route aggregate is credited to each scored arc/connection on the route. Ties follow the frozen ordering described in Section 3.3. These selection aggregates are distinct from the relaxed-normal objectives used as disruption-cost denominators. Do not re-rank using a newly solved network.

The exact failed hub, blocked connection, route counts, node controls, and grounded context hashes must be read from frozen case specifications and manifests. They are identical across M0/M1/M2 for each compared profile–scenario context.

## Systems, repair budgets and provenance

| System | Automatic formulation repairs | Human-guided formulation repairs | Code repairs | Human approval |
|---|---:|---:|---:|---|
| M0 — Standalone LLM | 0 | 0 | 0 | Not required |
| M1 — LLM + Verification & Repair | 2 | 0 | 3 | Not required |
| M2 — HLRD-SAFE | 2 | 1 | 3 | Required at the applicable review boundary |

Budgets are maxima, not an instruction to consume all attempts. Transport retries continue the same logical attempt and do not add scientific repetitions. Keep recorded transport budgets separate from scientific repair counts. M2 applies additional acceptance gates beyond M1; the system comparison does not isolate HITL alone or equalize computation.

The public M1 dataset is `results/published/M1/M1.jsonl`, 54 records with 51 successes. It includes the three separately preserved corrective executions for MH12 Standard, MH16 Route Blockage and MH18 Standard. Earlier endpoints remain under `historical/M1/`; they are not a second headline system. Preserve actual run/source IDs and correction lineage.

Published M2 has 54 successes: 30 carried-forward results and 24 subsequent completions. Do not label all 54 as new 5.42.95 executions. Historical engine identities are described in `historical/SOURCE_MAP.md`; source groups are indexed by `evidence/manifests/catalog.json`. The current reviewer interface restores versioned prospective M1/M2 recognition overlays. Fresh reviewer qualification is separate from historical campaign evidence.

## Prompts, model, solver and execution

The paper records model `gpt-5.6-terra`, medium reasoning effort and provider endpoint `https://api.scalemax.pro/token/v1`. No temperature was specified by the client. Keep the actual request metadata rather than assuming provider defaults are deterministic. New provider/model settings create new configurations and need capability checks.

Published plan prompts are under `prompts/published/`; Appendix B gives M2 system/user templates and output contracts. Complete provider input depends on the preserved schema, grounded facts, verified formulation, repair feedback and corresponding source builder. Do not treat the user prompt alone as the full experimental input. A proposed custom-request platform path is not part of the current frozen-profile reviewer interface.

Candidate solver configuration is TimeLimit=600 seconds, MIPGap=0.01 and Threads=4. Reference certification may use stronger settings. Report candidate incumbent, bound and achieved gap where recorded. `OPTIMAL` is subject to configured tolerances; a nonzero achieved MIP gap does not mean the result contradicts that status. The matched HiGHS comparison in Table 13 has different provenance and settings: four threads, 120 seconds and 1% gap.

The current isolated reviewer pathway is qualified on the documented Mac/Docker/named-host-licence configuration. Windows/Linux offline CI is not live solver qualification. Keep historical dependency identities separate from the newer reviewer dependency environment. API keys and licence files must not be distributed in source, evidence or reports.

## Metrics: follow PDF (31), not superseded chat wording

**VFMR (%):** 100 × validated-feasible outcomes / all planned main-campaign records in supported reference-feasible contexts. Success requires the intended formulation/implementation, legitimate solver outcome, independently validated primal and applicable workflow requirements. Failed/pending/unattempted records do not disappear from the denominator.

**FCVR (%), Eq. (35):** 100 × (failed required atomic checks + non-evaluable required atomic checks) / all required checks in the frozen scenario-specific profile. Count each required check once. Record initial/intermediate/terminal stages separately; the headline plot uses macro-averaged terminal per-record values. If no formulation check result exists, FCVR is N/A. A representation failure does not by itself establish mathematical incorrectness. Before adding a paper exporter, reconcile this formula to historical check counts; do not silently reinterpret saved percentage fields.

**Absolute reference-objective deviation (%), Eq. (36):** 100 × abs(candidate objective − frozen reference incumbent) / abs(reference incumbent), for validated comparable cases with a nonzero reference. Compute from unrounded values. If the reference is zero, report absolute objective units and percentage N/A. M0 objective deviation is N/A. Report mean, sample SD and n/N; SD is N/A for n<2. Do not confuse this quantity with solver incumbent-to-bound MIP gap.

For paired M1/M2 analysis, require the same profile/scenario, eligible validated outcomes, same nonzero reference incumbent and byte-identical grounded inputs. There are 51 shared eligible pairs in the paper. Preserve the flagged reference-bound inconsistencies and Appendix A.1 sensitivity exclusions rather than silently modifying frozen reference objectives. Numerical validation is PASS/FAIL; SCVR is not a separate headline metric in this PDF.

Resource summaries distinguish workflow runtime, native solver runtime, reviewer time when recorded, provider requests/retries and token fields. Unknown or interrupted usage remains missing, not zero. Document rounding only at presentation time.

## Supporting studies

- **Paired formulation ablation:** 27 paired sets, 135 dependent branch rows, 58 distinct completed author assessments. A0/A1 initial verdicts: 21 valid, 3 invalid, 3 representation-unresolved. A2/A2+/A3 terminal formulations: all 27 assessed valid. Acceptance: 24/27, 25/27, 27/27 respectively. A3 had 24 approval-only reviews and 3 representation-only revisions. Author review/adjudication is not independent; solver feasibility was not evaluated. Current package support is evidence reproduction, not fresh study execution.
- **Verifier:** 90 offline fixtures; development MH1=30, designated held-out MH2/MH17=60. Agreement with fixture labels is not universal mathematical validity.
- **Firewall:** 36 offline fixtures over three preapproval channels; 18 contaminated and 18 matched clean. Transmission is assessed with a transport stub.
- **Sensitivity:** separate MH3 demand-variation study, not additional main-campaign cases.
- **Matched builders:** separate deterministic/generated matrix comparison and 20 measured HiGHS trials; not a rerun of the historical Gurobi campaign.

## Evidence and distribution

The full historical evidence pack is `artifacts/published-evidence.zip`, SHA-256 `1caea50a7a80efc763057517c2657dcc8f3ffcb0c3c2a80c742f6c8735711869`. Its content-addressed objects are resolved using `evidence/manifests/groups/*.json`; the ZIP does not expose every historical pathname directly. Byte verification, retrospective replay and fresh experiments are distinct workflows. Original review dossiers, immutable decisions and code hashes must remain intact.

Software MIT licence/copyright does not automatically license all evidence, external datasets, manuscript illustrations, provider material or third-party content. Resolve distribution terms and the final release identity before inserting a public availability statement. No DOI should be invented. Keep the current draft-release and author-decision status explicit.


## Integrated supporting-analysis scope

The byte-preserved paired-objective, two route-blockage audits and matched-builder
records now reside under `supplementary/paper31/`, with member hashes and a
read-only reproduction command. The later blockage audit explicitly identifies
unverified original scoring-solution provenance and positive scoring routes
inconsistent with some reported relaxed-normal hub sets. Preserve that caveat:
the frozen disruption targets are confirmed inputs, not proof that their
scoring flows came from the later reported relaxed-normal solutions.
