# M2 Supplementary Verification

Tables S8–S10 are derived from the 54 canonical M2 records and their exact hash-bound run artifacts in the pinned evidence archive. Source CSVs retain full precision and run IDs; displayed values use two decimal places. The exporter neither imports nor executes generated programs.

## Verification Scope

The exporter reconstructs unique required atomic-check counts from each formulation verification report, including non-evaluable required checks in the numerator. It verifies initial/final FCVR against canonical records, repair budgets, saved final human approval, code-validation check counts, accepted candidate bytes, execution/container/model identities, and native-primal feasibility. Objective deviations are recomputed as absolute percentages. Workflow time and token totals are checked against saved run results.

Each displayed stage uses its final recorded verification outcome. Earlier observations and same-candidate re-verifications remain in the machine-readable audit, without adding repair stages or changing raw evidence. For MH11 Standard, the final human-repaired candidate has FCVR 0.00% after two automatic repairs and one human-guided repair.

## Source Comparison

All 54 supplied S8 rows and all 54 S10 rows agree with the retained records at the supplied precision. In S9, MH9 Hub Failure and MH10 Hub Failure each record three code-repair attempts, with `llm_repair_1` ultimately accepted after re-verification. Their second and third attempts remain recorded as failed. Repairs used therefore remains three; it is distinct from the ordinal of the accepted candidate. Other supplied S9 entries agree.

[M2_AUDIT.json](M2_AUDIT.json) retains source hashes, counted stages, final bindings and same-candidate re-verification records. The underlying campaign records, source archive and scientific engines remain unchanged. These checks do not constitute fresh optimization, historical validator execution or independent mathematical adjudication.
