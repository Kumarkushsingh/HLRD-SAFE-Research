# Primary results and historical audit records

The primary comparison displays M0, M1 — LLM + Verification & Repair (51/54),
and M2. M1 uses the final reconciled dataset. The original M1 records remain
archived for audit and are not displayed as another primary system. Each
archived view has 54 logical case rows. These are
normalized exports of actual run-result JSON, not synthesized aggregate rows.
Each row retains its original result-entry path and exact raw-result SHA-256.
Complete original run records remain in the separate evidence asset.

For the final M1 dataset, `case_id` is the original logical case; `run_id` identifies the
actual corrective execution where applicable. M2 keeps recorded per-case release
labels, whose evidence class is a recorded execution path. Normalized fields do
not silently replace or modify their raw archive sources.

The ablation is separate from the primary experiments. The original
pre-assessment branches.csv remains unchanged; adjudicated_branches.csv links
all 135 branch rows to 58 sealed author assessments by formulation hash.
Dispositions are 52 VALID, 3 INVALID and 3 REPRESENTATION_UNRESOLVED. These are
completed author assessments, not independent review; solver feasibility was
not evaluated. See docs/ABLATION_AUDIT.md and docs/QUALIFICATIONS.md.
