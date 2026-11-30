# System Results and Paper Outputs

The main campaign contains 54 cases per system: 18 parameter profiles under
standard operation, hub failure and route blockage. Canonical records are in
[`results/published/`](../../results/published/README.md); the tables below are
generated views of those records and their retained evidence.

## Table Index

| Table | Contents | GitHub preview | CSV data | LaTeX |
|---|---|---|---|---|
| 8 | M2 standard-operation costs and hubs | [Preview](tables/TABLES.md) | [Full precision](tables/table8.csv) | [TeX](tables/table8.tex) |
| 9 | Relaxed-normal baseline and M2 hub-failure results | [Preview](tables/TABLES.md) | [Full precision](tables/table9.csv) | [TeX](tables/table9.tex) |
| A.14 | Relaxed-normal baseline and M2 route-blockage results | [Preview](tables/TABLES.md) | [Full precision](tables/tableA14.csv) | [TeX](tables/tableA14.tex) |
| S4 | M0 formulation outcomes and resources | [Preview](supplementary/TABLES.md) | [Display](supplementary/tableS4.csv), [full precision](supplementary/tableS4_full_precision.csv) | [TeX](supplementary/tableS4.tex) |
| S5 | M1 formulation progression | [Preview](supplementary/TABLES.md) | [Display](supplementary/tableS5.csv), [full precision](supplementary/tableS5_full_precision.csv) | [TeX](supplementary/tableS5.tex) |
| S6 | M1 code progression | [Preview](supplementary/TABLES.md) | [CSV](supplementary/tableS6.csv) | [TeX](supplementary/tableS6.tex) |
| S7 | M1 solver outcomes | [Preview](supplementary/TABLES.md) | [Display](supplementary/tableS7.csv), [full precision](supplementary/tableS7_full_precision.csv) | [TeX](supplementary/tableS7.tex) |
| S8 | M2 formulation and human review | [Preview](supplementary/M2_TABLES.md) | [CSV](supplementary/tableS8.csv) | [TeX](supplementary/tableS8.tex) |
| S9 | M2 code progression | [Preview](supplementary/M2_TABLES.md) | [CSV](supplementary/tableS9.csv) | [TeX](supplementary/tableS9.tex) |
| S10 | M2 solver outcomes and resources | [Preview](supplementary/M2_TABLES.md) | [Display](supplementary/tableS10.csv), [full precision](supplementary/tableS10_full_precision.csv) | [TeX](supplementary/tableS10.tex) |

**CSV** supports inspection and analysis, **TeX** inserts a formatted table into
the manuscript, and **Markdown** provides the GitHub preview. They are generated
together, not maintained as independent experiments. Display rounding does not
change full-precision calculations. Review-dossier TeX is separate retained
evidence and is not covered by this table-format convention.

## Native Solver Evidence

The [full-precision solver evidence CSV](../../supplementary/paper31/paired_objective/objective_quality_162_cells.csv)
links the 162 reported cells to candidate/reference incumbents, candidate best
bounds and achieved gaps, reference-certification fields and native-result hashes.
The accepted rows comprise 51 M1 and 54 M2 cases. These are the native-evidence
fields supporting Tables S7 and S10; the compact publication tables omit some of
these columns.

The [reference audit](../../supplementary/paper31/paired_objective/reference_bound_gap_flags.csv)
retains exceptions to archived reference bounds/gaps. Feasible-incumbent
comparison and optimality certification are separate claims. M0 stopped at
formulation admission in all 54 cases, so its downstream outcomes are unreached,
not measured solver failures. See [runtime accounting](../../docs/DATA_AND_PROTOCOL.md#evaluation-measures)
for the distinction between workflow command time, human waiting and native
solver time.

## Reproduce

With the pinned evidence asset present, run from the repository root using new
output directories:

```sh
python scripts/reproduce_m2_tables.py --output outputs/m2-paper-tables
python scripts/reproduce_baseline_summaries.py --with-history --output outputs/baseline-summaries
python scripts/reproduce_m2_summaries.py --output outputs/m2-supplementary
```

The first command exports Tables 8, 9 and A.14; the second S4–S7; the third
S8–S10. Without `--with-history`, the second command exports S4 and S7 from
canonical records without the large evidence asset. See the
[supplementary export scope](supplementary/README.md) and
[M2 numerical provenance](PROVENANCE.md) for checks and limitations.

The exporters verify retained identities and applicable saved-stage/primal
records. They make no provider calls, solve no new model and do not execute
archived generated code. Existing output directories are refused.

## Interpretation

Table 8 reports M2 standard-operation solutions. Tables 9 and A.14 use saved
relaxed-normal costs as disruption denominators, with frozen failed-hub and
blocked-link inputs. These baselines are separate from the 54 M2 campaign cases.
Truck, trailer and freight-train costs partition inter-hub cost. Costs retain
dataset units and the recorded solver tolerances; no new exact-optimum claim
is made. See the [protocol](../../docs/DATA_AND_PROTOCOL.md).

For other manuscript outputs, use the [paper reproduction map](../../docs/PAPER_REPRODUCTION.md)
and [figure index](../../figures/README.md).
