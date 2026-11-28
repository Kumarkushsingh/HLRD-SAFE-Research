# M2 Supplementary Verification

Tables S8–S10 are derived from the 54 canonical M2 records and their exact hash-bound run artifacts in the pinned evidence archive. The separate full-precision CSV retains unrounded objectives/deviations and run IDs; displayed values use two decimal places. The exporter neither imports nor executes generated programs.

## Verification Scope

The exporter reconstructs unique required atomic-check counts from each formulation verification report, including non-evaluable required checks in the numerator. It verifies initial/final FCVR against canonical records, repair budgets, saved final human approval, code-validation check counts, accepted candidate bytes, execution/container/model identities, and native-primal feasibility. Objective deviations are recomputed as absolute percentages. Workflow time and token totals are checked against saved run results.

Each displayed stage uses its final recorded verification outcome. Earlier observations and same-candidate re-verifications remain in the machine-readable audit, without adding repair stages or changing raw evidence. For MH11 Standard, the final human-repaired candidate has FCVR 0.00% after two automatic repairs and one human-guided repair.

## Final-path Reporting

S9 presents the final accepted candidate path under the final checker. MH9 Hub Failure and MH10 Hub Failure each end at `llm_repair_1`, so their final-path count is one and Repair 2/3 columns are dashes. The exporter requires a hash-bound corrective-continuation event matching the accepted source and executed code before applying this selection. It does not infer the count solely from a candidate name.

This final-path count is distinct from cumulative historical attempts. The source results and event logs retain those attempts unchanged; the audit records both cumulative and reported final-path counts. No new code generation or counter reset is claimed. Runtime and token totals in S10 retain their recorded workflow scope.

[M2_AUDIT.json](M2_AUDIT.json) retains source hashes, counted stages, final bindings and same-candidate re-verification records. The underlying campaign records, source archive and scientific engines remain unchanged. These checks do not constitute fresh optimization, historical validator execution or independent mathematical adjudication.
