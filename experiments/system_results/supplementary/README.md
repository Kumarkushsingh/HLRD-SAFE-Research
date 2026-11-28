# M0 and M1 Supplementary Results

[Tables S4 and S7](TABLES.md) report formulation outcomes, recorded resources and solver results from the published M0 and M1 datasets.

| Table | Contents | Full-precision data | LaTeX |
|---|---|---|---|
| S4 | M0 formulation outcomes and computational cost | [CSV](tableS4.csv) | [TeX](tableS4.tex) |
| S7 | M1 solver outcomes and final validation | [CSV](tableS7.csv) | [TeX](tableS7.tex) |

From the repository root:

```sh
python scripts/reproduce_baseline_summaries.py --output outputs/baseline-summaries
```

The exporter reads the 54 canonical records per system, checks profile–scenario coverage, recomputes M1 reference-objective deviations and writes CSV, LaTeX and Markdown. No provider calls, solver runs or generated-code execution are made. The underlying records retain their archive identities; these summary checks do not repeat native-primal or formulation verification.

Displayed results use one decimal; counts and IDs remain integers. CSV exports and calculations retain full precision. LaTeX tables use the `longtable` package.
