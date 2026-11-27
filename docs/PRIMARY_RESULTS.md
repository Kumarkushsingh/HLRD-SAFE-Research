# Primary system comparison

| System | Validated feasible |
|---|---:|
| M0 — Standalone LLM | 0/54 |
| M1 — LLM + Verification & Repair | 51/54 (94.4%) |
| M2 — HLRD-SAFE | 54/54 |

M1 appears once and uses the final reconciled dataset, including three preserved
S4 corrective executions. Earlier M1 endpoints remain archived for audit; they
are not a fourth system or a second primary M1 result.

`hlrd-safe show-results --system M1` defaults to this final dataset.
`hlrd-safe reproduce-results` generates the three-system table, scenario summary,
chart and `M1_cases.csv`. Its `historical/` directory preserves the original M1
case export. Explicit `--view original` is retained for provenance inspection.
No archived run, solver outcome, repair policy or result digest is rewritten.

M2 includes additional code-acceptance gates beyond M1, so this comparison does
not isolate the effect of HITL alone. The paired ablation remains a separate study.

## One reviewer-facing M1 file

The canonical published file is
[`results/published/M1/M1.jsonl`](../results/published/M1/M1.jsonl):
54 cases and 51 validated-feasible outcomes, including the three preserved
S4 executions. It is byte-identical to the former `M1_reconciled.jsonl`;
no records are recomputed or relabelled as original executions.

The earlier 48/54 file is preserved at
[`historical/M1/M1_original.jsonl`](../historical/M1/M1_original.jsonl).
Its bytes are unchanged. The freeze manifest records both relocations against
the unchanged original inventory, including the source hashes.

The package's internal dataset keys and explicit `--view original` option
remain compatible for audits. The default loader and reproduced `M1_cases.csv`
already use the same final 51/54 records. Internal audit data are not additional
headline systems.
