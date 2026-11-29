# Historical M1 endpoints

`M1_original.jsonl` retains the earlier 54-record export (48 validated-feasible
outcomes) without changing any bytes. Three later successful executions appear
in the single [published M1 dataset](../../results/published/M1/M1.jsonl),
which has 51/54 validated-feasible outcomes.

This directory supports provenance inspection; it is not another headline system.
The freeze manifest binds the original and current paths and the unchanged hash.
Raw run artifacts remain preserved in the evidence asset.

The earlier Phase 0 CSV is retained at
`campaign_reconciliation/M1_original_54_results.csv`. The single final Phase 0
export is [M1.csv](../../docs/phase0/campaign_reconciliation/M1.csv),
with the three corrective outcomes already incorporated. These relocations
preserve the complete original file identities; the old audit inventory is
resolved through [path relocations](../../docs/phase0/path_relocations.json).
