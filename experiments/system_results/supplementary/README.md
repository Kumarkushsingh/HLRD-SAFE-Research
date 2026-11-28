# M0 and M1 Supplementary Results

[Tables S4–S7](TABLES.md) report formulation outcomes, repair progression, recorded resources and solver results from the published M0 and final M1 datasets.

| Table | Contents | Full-precision data | LaTeX |
|---|---|---|---|
| S4 | M0 formulation outcomes and computational cost | [CSV](tableS4.csv) | [TeX](tableS4.tex) |
| S5 | M1 formulation verification and repair progression | [CSV](tableS5.csv) | [TeX](tableS5.tex) |
| S6 | M1 code-generation and repair progression | [CSV](tableS6.csv) | [TeX](tableS6.tex) |
| S7 | M1 solver outcomes and final validation | [CSV](tableS7.csv) | [TeX](tableS7.tex) |

From the repository root:

```sh
python scripts/reproduce_baseline_summaries.py --with-history --output outputs/baseline-summaries
```

Place the pinned `published-evidence.zip` in `artifacts/` first. The exporter checks the 54 canonical records per system against their recorded results, reconstructs required atomic-check counts for M0 and every M1 formulation stage, verifies code-validation check counts and binds accepted M1 candidates to their saved reports and executed-code identities. It writes CSV, LaTeX, Markdown and an [audit record](AUDIT.json). No provider calls, solver runs or generated-code execution are made. These checks do not rerun historical validators, optimize models or independently adjudicate mathematical validity.

Without `--with-history`, the same command exports S4 and S7 from canonical records only and does not require the large evidence asset. Use a new output directory for each invocation.

The [verification notes](PROVENANCE.md) identify five corrections to the supplied manuscript table text. The final M1 dataset and its 51/54 validated-feasible outcomes are unchanged.

Displayed results use one decimal; counts and IDs remain integers. CSV exports and calculations retain full precision. LaTeX tables use the `longtable` package.
