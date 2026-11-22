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
