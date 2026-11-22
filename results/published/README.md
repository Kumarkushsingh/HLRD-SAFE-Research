# Canonical reporting views

M0, M1 original, M1 S4-reconciled and M2 each have 54 logical case rows. These are
normalized exports of actual run-result JSON, not synthesized aggregate rows.
Each row retains its original result-entry path and exact raw-result SHA-256.
Complete original run records remain in the separate evidence asset.

For reconciled M1, `case_id` is the original logical case; `run_id` identifies the
actual corrective execution where applicable. M2 keeps recorded per-case release
labels, whose evidence class is a recorded execution path. Normalized fields do
not silently replace or modify their raw archive sources.

The ablation is an assessment export with pending mathematical adjudication and
is not pooled with the primary experiments. See docs/QUALIFICATIONS.md.
