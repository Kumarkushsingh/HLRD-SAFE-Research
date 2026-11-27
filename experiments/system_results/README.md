# M2 Network Design Results

These tables report the saved solutions from the 54-case M2 campaign: 18 standard-operation, 18 hub-failure and 18 route-blockage cases. Each row is bound to its published run and executed solver result.

[Read Tables 8, 9 and A.14](tables/TABLES.md).

| Table | Contents | Full-precision data | LaTeX |
|---|---|---|---|
| 8 | Standard-operation costs, vehicle-type costs and selected hubs | [CSV](tables/table8.csv) | [TeX](tables/table8.tex) |
| 9 | Relaxed-normal baseline and M2 hub-failure reoptimisation | [CSV](tables/table9.csv) | [TeX](tables/table9.tex) |
| A.14 | Relaxed-normal baseline and M2 route-blockage reoptimisation | [CSV](tables/tableA14.csv) | [TeX](tables/tableA14.tex) |

## Reproduce the Tables

Place the pinned `published-evidence.zip` in `artifacts/`, as described in the [Reviewer Guide](../../REVIEWER_5.42.96.md). From the repository root:

```sh
python scripts/reproduce_m2_tables.py --output outputs/m2-paper-tables
```

The exporter verifies archive and artifact hashes, published-run and executed-model bindings, native variable identities and all 54 saved primal solutions. Costs use unrounded native primal values multiplied by grounded cost coefficients; rounded integer vehicle exports alone can lose precision. It writes CSV, LaTeX, readable Markdown and an [audit record](tables/AUDIT.json). Existing output directories are refused. No provider calls, solver runs or generated-code execution are made.

## Interpretation

Table 8 reports M2 candidate solutions. Reference incumbents used for objective-deviation analysis remain separate and unchanged. This corrects the manually transcribed presentation, without changing any campaign result. Relative to the previously supplied table, total/access costs change for MH9, MH11 and MH17; the disruption tables agree at their reported precision.

Disruption percentages use saved relaxed-normal costs as denominators. The baseline hubs are cross-checked against frozen hub-failure selection metadata. These baselines are separate from the 54 M2 campaign runs. Blocked links and failed hubs are read from retained scenario inputs. The original route-exposure scoring-solution provenance qualification remains documented in the [experimental protocol](../../docs/DATA_AND_PROTOCOL.md).

Costs retain dataset units. Truck, trailer and freight-train costs partition inter-hub cost; they are not additional to it. Displayed costs are rounded to one decimal and percentages to one decimal; rounding can prevent displayed cells from summing exactly. The CSVs retain full precision and run IDs. The solutions are feasible incumbents under the recorded solver settings, not new exact-optimum claims.

[Why MH6 has a 0.0% route-blockage cost increase](MH6_ROUTE_BLOCKAGE.md).
