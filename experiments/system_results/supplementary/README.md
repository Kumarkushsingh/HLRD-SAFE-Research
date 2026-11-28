# Supplementary Results

[Tables S4–S7](TABLES.md) report formulation outcomes, repair progression, recorded resources and solver results from the published M0 and final M1 datasets. [Tables S8–S10](M2_TABLES.md) report M2 formulation/HITL progression, code validation and final solver outcomes.

| Table | Contents | CSV data | LaTeX |
|---|---|---|---|
| S4 | M0 formulation outcomes and computational cost | [Table](tableS4.csv), [full precision](tableS4_full_precision.csv) | [TeX](tableS4.tex) |
| S5 | M1 formulation verification and repair progression | [Table](tableS5.csv), [full precision](tableS5_full_precision.csv) | [TeX](tableS5.tex) |
| S6 | M1 code-generation and repair progression | [CSV](tableS6.csv) | [TeX](tableS6.tex) |
| S7 | M1 solver outcomes and final validation | [Table](tableS7.csv), [full precision](tableS7_full_precision.csv) | [TeX](tableS7.tex) |
| S8 | M2 formulation verification and HITL progression | [CSV](tableS8.csv) | [TeX](tableS8.tex) |
| S9 | M2 code-generation and repair progression | [CSV](tableS9.csv) | [TeX](tableS9.tex) |
| S10 | M2 solver outcomes and computational cost | [Table](tableS10.csv), [full precision](tableS10_full_precision.csv) | [TeX](tableS10.tex) |

From the repository root:

```sh
python scripts/reproduce_baseline_summaries.py --with-history --output outputs/baseline-summaries
```

Place the pinned `published-evidence.zip` in `artifacts/` first. The exporter checks the 54 canonical records per system against their recorded results, reconstructs required atomic-check counts for M0 and every M1 formulation stage, verifies code-validation check counts and binds accepted M1 candidates to their saved reports and executed-code identities. It writes CSV, LaTeX, Markdown and an [audit record](AUDIT.json). No provider calls, solver runs or generated-code execution are made. These checks do not rerun historical validators, optimize models or independently adjudicate mathematical validity.

Without `--with-history`, the same command exports S4 and S7 from canonical records only and does not require the large evidence asset. Use a new output directory for each invocation.

The [verification notes](PROVENANCE.md) identify five corrections to the supplied manuscript table text. The final M1 dataset and its 51/54 validated-feasible outcomes are unchanged.

Measured numerical results in Tables S4–S10 display two decimal places, including FCVR, objective values, deviations and runtimes. Counts and IDs remain integers. S4, S5, S7 and S10 table CSVs use two decimal places for their measured result columns, so near-zero deviations appear as 0.00. Separate `_full_precision.csv` exports and all calculations retain unrounded values. LaTeX tables use the `longtable` package.

## M2 Results

```sh
python scripts/reproduce_m2_summaries.py --output outputs/m2-supplementary
```

The M2 exporter checks all 54 published records, reconstructs required atomic-check counts, verifies saved human approvals and code-validation counts, binds accepted code to execution records, and replays saved native solutions. Each displayed stage uses its final recorded verification outcome. S9 repair counts describe the final accepted path; cumulative history remains in the audit. Final FCVR is 0.00% and all 54 solutions are validated feasible. It writes CSV, LaTeX, Markdown and an [audit record](M2_AUDIT.json), using the same pinned evidence asset. No provider calls, solver runs or generated-code execution are made. Use a new output directory. Detailed source bindings are recorded in the [M2 verification notes](M2_PROVENANCE.md).
