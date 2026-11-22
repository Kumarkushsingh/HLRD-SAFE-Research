# HLRD-SAFE Phase 0 Scientific Source and Evidence Audit

Date: 22 November 2026. Audit mode: read-only historical source/evidence inspection and offline data/AST replay. Primary release families: 5.42.74, 5.42.76 and reconstructed 5.42.95. The existing manual-baseline GitHub repository was not accessed or modified.

## 1. Audit decision

The case-level outcomes are reproduced from actual records: M0 0/54 validated feasible; original M1 48/54; S4-reconciled M1 51/54; M2 54/54. The M1 reconciled view is supported by separately identifiable original failures and three successful corrective executions, not a new 54-case execution.

The audit now includes the full original M1 campaign folders, rather than only the replay subsets found earlier. All 48 original accepted M1 solutions and the three corrective solutions passed saved-solution validation with matching executed-code and container-result bindings. All 54 M2 accepted programs passed static/fidelity/semantic-IR replay, all 54 native capacity certificates were rechecked, and all 54 returned solutions passed validation again. No generated solver program was executed, no provider request was made, and no scientific optimization was run.

Core scientific evidence is supported. An unconditional provenance/portability freeze is **not** claimed: the final M2 checkpoint is a pre-completion review checkpoint, two generated packaging files differ from the installed 5.42.95 freeze, and complete historical M2 controller-source linkage is stronger for some records than others. Those distinctions and the remaining qualifications are explicit below.

## 2. Archive identity and the crucial 5.42.74 distinction

The initially attached `HLRD-SAFE-5.42.74-i4-arc-domain-feedback-corrective-release(3).zip` contains the complete M0 campaign but only partial early M1 attempts. Its archive bytes differ from the originally distributed I4 ZIP checksum. ZIP integrity passes; a different outer ZIP is not, by itself, evidence of altered experimental results.

The recovered `HLRD-SAFE-5.42.74-S4-lexical-corrective-release(1).zip` contains the full original M1 campaigns, including both final campaign roots and earlier interrupted snapshots. This resolves the earlier missing original M1 record/log issue. These two 5.42.74 variants must not be treated as interchangeable packages merely because they share a numeric version.

The 5.42.76 acceptance ZIP matches its recorded historical SHA-256 exactly. The 5.42.95 continuation installer passes ZIP integrity and all 18 overlay-file hashes. Its project index, all three data-part hashes and 295 supplied objects verify, and the recovered 5.42.94 baseline matches the installer-pinned ZIP hash. A separate trusted outer-ZIP checksum for this continuation installer was not located.

Archive checksums, sizes, entry counts, duplicate/path checks and CRC outcomes are recorded under `archives/`. Calculated present-day archive hashes identify the inspected bytes; they are not third-party signatures.

Historical dependencies 5.42.64, 5.42.75 and 5.42.94 were used only to recover and verify the source underlying the selected release families. They do not introduce additional scientific campaigns into the comparison.

## 3. Source reconstruction and inventory reconciliation

| Source inventory | Newly checked result | Interpretation |
|---|---:|---|
| M0 recorded 5.42.64 source freeze | 2,015/2,015 match | Exact source recovered from its original release dependency |
| Original M1 S4-corrected 5.42.74 source freeze | 2,020/2,020 match | Full original source accompanies the recovered M1 campaign |
| Three corrective M1 runs' 5.42.75 source freeze | 2,023/2,023 match | Corrective source dependency recovered; results preserved in 5.42.76 |
| Installed 5.42.95 recorded source freeze | 2,140/2,142 match | Remaining differences are generated egg-info metadata |
| Expanded 5.42.95 runtime-layout reconstruction | 19,922 files; no unresolved references | Includes data, tests, fixtures and legacy material, not 19,922 distinct scientific source files |

The 5.42.95 reconstruction uses the pinned 5.42.94 baseline, project index/data additions, exact packaging supplement and overlay. The missing `portable_prefix_54294.py` is recovered with its expected hash. No missing module was invented from conversation prose.

The two installed-source differences are `src/hlrd_safe.egg-info/PKG-INFO` and `src/hlrd_safe.egg-info/SOURCES.txt`. The captured baseline metadata predates editable installation of 5.42.95. Their hashes do not match the installed freeze, and the audit does not silently regenerate them or declare a 2,142/2,142 full-tree match. No executable-source difference is present in that comparison.

Earlier selected reconstruction totals of 1,611 files and 1,459 Python syntax checks describe a narrower source/configuration selection. They must not be substituted for the recorded 2,142-file installed freeze or the expanded runtime-layout inventory. Reconstruction, syntax checks, static replay and licensed execution qualification remain different claims.

## 4. M0: 54 cases

The experiment plan and actual run IDs match: 54 expected, 54 recorded, no missing or unplanned case. Every result is FAIL, classified `invalid_formulation`; every initial formulation matches its recorded hash. Formulation/evaluation artifacts are present. Code generation was skipped according to the recorded stage outcome; absent solver artifacts are not counted as lost executions.

There are no validated solutions, so an objective-gap aggregate is unavailable, not zero. This audit checks the recorded failure evidence and source identity. It does not reinterpret historical M0 using a newer M2 repair policy.

## 5. M1: original and reconciled evidence

The full campaign roots in the recovered S4 lexical 5.42.74 archive are:

- `outputs/rep1_m1_s4_corrected_campaign_20261110T091941Z/`: 18 result records.
- `outputs/rep1_m1_s4_continuation_retry_20261110T142312Z/`: 37 result records.

Case 18 appears twice: its earlier interruption records FAIL and its continuation records PASS. Retaining the predecessor while selecting the continuation yields 54 unique final cases: 48 PASS and 6 FAIL. All 54 original run-spec source-manifest references match the supplied manifest hashes. The relevant original source freeze itself matches all 2,020 files in the accompanying source.

For all 54 cases, required formulation artifacts and full run records are present. All 48 accepted cases have generated code, solver logs, native results and solution-validation evidence. All 48 executed-code/container/model bindings and saved-solution replays pass. Stages not reached by the six rejected formulations are classified NOT_GENERATED. The retained normalized candidate/response artifacts do not establish that every underlying HTTP delivery/stream was captured; that narrower capture-policy question remains separate from result evidence coverage.

| Original failed case | Corrective run | Newly checked outcome |
|---|---|---|
| MH12 Standard | `s4c54275_rep1_m1_0034_mh12_standard_rep01` | PASS; code/container bindings match; solution replay PASS |
| MH16 Route Blockage | `s4c54275_rep1_m1_0048_mh16_route_blockage_rep01` | PASS; code/container bindings match; solution replay PASS |
| MH18 Standard | `s4c54275_rep1_m1_0052_mh18_standard_rep01` | PASS; code/container bindings match; solution replay PASS |

These replace three failed endpoints only in the explicitly labelled reconciled reporting view, producing 51 PASS and 3 FAIL. The original outcomes and repair histories remain unchanged. The audit supports presenting 51/54 as a reconciled primary view, provided the original 48/54 and replacement methodology remain accessible.

### Historical checker limitation reproduced

Using the saved MH11 Hub Failure candidate as code text, the audit tested an unchanged program, a capacity multiplied by two immediately before the constraint, and a capacity constraint guarded by `if False`.

| Offline acceptance implementation | Unchanged | Doubled capacity | Disabled constraint |
|---|---|---|---|
| 5.42.76 | PASS | PASS | PASS |
| 5.42.95 | PASS | FAIL | FAIL |

All 51 retained final M1 candidates pass the replayed 5.42.76 and 5.42.95 acceptance paths **after deterministic traceability materialization**. The executable AST remains unchanged. This does not mean the original files contained every marker, or that those additional gates governed historical M1 repairs online. The historical baseline acceptance path must remain identifiable in the repository. The counterexamples demonstrate a checker weakness, not a defect in the archived original MH11 solution.

## 6. M2: all 54 run directories

| Newly performed check | Result |
|---|---:|
| Unique final run records | 54/54 |
| Recorded code validation, solver OPTIMAL and solution validation | 54/54 |
| Executed code and container-result byte hashes | 54/54 match |
| Approved formulation and approval canonical hash bindings | 54/54 match |
| Code manifest binds approved formulation | 54/54 |
| Retained native-model digest bindings | 54/54 match |
| Saved accepted-code static/fidelity/semantic-IR replay | 54/54 PASS |
| Grounded capacity authority rederived from the saved typed solver context | 54/54 match |
| Native capacity-row data replay | 54/54 PASS |
| Saved solution validation replay | 54/54 PASS |
| Independent native linear-row, bound, integrality and objective residual checks | 54/54 PASS |

Approved-formulation/approval hashes use the source's canonical JSON convention, while executed-code/container hashes use file bytes. The audit follows these distinct conventions. Typed solver contexts are decoded through the retained transport codec. No generated Python is imported or executed.

Each case records reviewer name, role, timestamp and approval. These are verified artifact bindings, not independent proof of the reviewer's real-world identity. The code-generation bundle contains the approved hash, and the accepted code manifest references that same formulation. There is one recorded human-guided formulation repair, at MH11 Standard.

### Actual execution-release labels

The original execution-artifact paths preserved in each result identify:

| Release | Cases |
|---|---:|
| 5.42.85 | 13 |
| 5.42.86 | 2 |
| 5.42.87 | 5 |
| 5.42.90 | 1 |
| 5.42.91 | 4 |
| 5.42.92 | 1 |
| 5.42.93 | 2 |
| 5.42.94 | 2 |
| 5.42.95 | 24 |
| Total | 54 |

These labels corroborate the 30 carried successes and 24 later completions. Their provenance class is RECORDED_EXECUTION_PATH. Do not substitute the rewritten current bound-plan metadata as proof that all carried cases executed under 5.42.95. Exact controller-source-freeze closure for every earlier execution version remains a separate item; executed-program and numerical-result identities are checked directly.

### Final checkpoint boundary

The retained checkpoint is sequence 25, boundary AWAITING_HITL, for case 54. Its file digest, payload digest and protected-manifest digest verify. All 7,022 referenced protected files exist, but 12 current files differ from that earlier checkpoint after final execution. These include the final summary/queue/provenance/CSV and case 54's evolving execution/state artifacts.

Therefore, it must not be described as a sealed completed-campaign checkpoint. The final result artifacts pass the separate checks above. The audit preserves the old checkpoint and records a new retrospective inventory; it does not reseal or alter historical evidence. This is an archive-finalization/provenance exception, not evidence that 12 scientific results failed.

## 7. Native handoff scope

The fresh tests inspect stored exported models, identities, grounded capacity authorities and native result values. All 54 M2 native models satisfy the saved capacity authority, and those authorities agree with the supplied typed contexts. Native primal values satisfy the stored linear models and declared bounds/integrality within the audit tolerance.

This is substantial offline handoff evidence, but not a fresh Docker/Gurobi reconstruction or licensed optimizer run. The present audit environment has no Gurobi installation or Docker qualification. Do not mark Windows/macOS/Linux live backends newly qualified from these checks.

## 8. Dependencies and packaging findings

The inspected pyprojects declare Python `>=3.10`, but no install dependencies or optional dependency groups. `requirements.txt` is largely unpinned. These historical files must be preserved, while Phase 1 provides explicit dependency groups for the new package.

The saved 5.42.95 execution lock records Gurobi 12.0.2, OpenAI SDK 2.13.0, Pydantic 2.12.5, NumPy 1.26.4, pandas 2.3.3, jsonschema 4.23.0 and other pinned packages. By contrast, the root `requirements-experiment.lock.txt` contains different versions, including Gurobi 13.0.3 and OpenAI SDK 3.6.0. That root lock must not be presented as the environment that generated the published M2 results.

The execution-specific lock, backend/image qualification and provider settings are authoritative for that archived environment. No new synthetic lock was invented. Full portable installation, complete historical offline-suite execution and architecture qualification remain pending.

## 9. Paired ablation

The supplied assessment export has 58 distinct formulation artifacts with matching hashes and 135 branch rows referencing supplied artifacts. Operational counts remain A0 27/27 ungated, A1 0/27, A2 24/27, A2+ 25/27 and A3 27/27. A3 has 24 approval-only reviews and three representation-only revisions.

Formal mathematical adjudication is still pending, and the assessment ZIP is not the separate execution runner or the complete provider-call ledger. The supporting study remains distinct from the main M0/M1/M2 campaigns. No adjudication was fabricated by this source audit.

## 10. Completion register

| Item | Current assessment |
|---|---|
| U01 archive integrity/identity | CRC passes; trusted 5.42.76 and pinned reconstruction dependencies verify; outer-ZIP identity exceptions retained |
| U02 source/entry points | Sources inventoried; exact M0 and original/corrective M1 dependencies recovered; expanded M2 runtime has no missing references |
| U03 M0 reconciliation | PASS for 54 IDs, recorded candidate hashes and outcomes |
| U04 original M1 coverage | Required stage artifacts accounted for across 54 cases; raw HTTP-delivery capture policy not independently established |
| U05 S4 lineage | PASS: three explicit replacements, with code/container bindings and saved-solution replay |
| U06 historical limitations | Reproduced in the original checker and rejected by the later checker |
| U07 M2 reconstruction | Runtime dependency references resolved; 2 generated metadata differences remain against installed freeze; full installation qualification pending |
| U08 M2 evidence | PASS for the 54 stored result/code/model/capacity/solution checks performed |
| U09 M2 review binding | PASS for the 54 canonical approval/formulation/codegen bindings; reviewer identity remains recorded metadata |
| U10 dependency audit | Inventory complete for inspected declarations and execution lock; packaging conflicts documented |
| U11 source-to-result provenance | Strong original M0/M1 and numerical/candidate bindings; earlier M2 controller-source closure and final checkpoint completion remain qualified exceptions |
| U12 portability | Not performed; later qualification phase |

## 11. Actions for the submission repository

Preserve the exact 2,015-file M0 source, original 2,020-file M1 source and 2,023-file S4 corrective source as separately identified historical dependencies. Preserve the 5.42.76 checker limitation and the original/reconciled result views. Use a versioned 5.42.95 adapter without claiming it generated every carried result.

Use an explicit, newly audited archive inventory for preservation, labelled RETROSPECTIVE_HASH. Retain the earlier M2 review checkpoint unchanged and explain its boundary. Resolve the generated-metadata differences and select execution-appropriate dependency locks in the new packaging branch. Include the separate ablation runner and its dependencies when recovered.

No new experiment or wholesale rerun is justified by the findings recorded here. Source-preserving packaging and offline reproduction can be prepared from this evidence. A submission tag should not claim complete historical provenance or cross-platform qualification until the stated exceptions have been addressed or expressly disclosed.

## 12. Bundle contents and reproducibility

The bundle includes CSV reconciliations, file/source manifests, archive identities, M1 corrective lineage, M2 per-case provenance, approval bindings, static and numerical replays, dependency inventories and the audit scripts. Large input archives and the expanded runtime are intentionally not embedded in this compact report bundle; their hashes and required workspace paths are recorded.

Re-execution of these audit scripts requires the identified input archives at the recorded paths and a compatible Python environment. This is an audit recipe, not the final self-contained submission package. Historical archives were read-only inputs. No GitHub repository was created or modified.
