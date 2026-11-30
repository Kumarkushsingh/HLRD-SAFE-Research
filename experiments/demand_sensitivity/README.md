# Demand Sensitivity Analysis

This experiment uses HLRD-SAFE (M2) with the MH3 baseline profile to examine how total demand affects transportation cost and inter-hub vehicle allocation. Demand varies across W = 50, 75, 100, 125 and 150 tonnes, with p = 3, Ta = 7 hours and Th = 11 hours held fixed. Standard operation and the strict access policy are used. OD shares are preserved across the 90 ordered pairs, and route eligibility is regenerated for each demand level. Each selected point has its own formulation, human approval and generated Python/Gurobi implementation. These five supporting runs are separate from the historical 54-case M2 campaign and the matched HiGHS builder comparison.

## Results

| W | Total cost | Access cost | Inter-hub cost | Trucks | Trailers | Freight trains | Fleet |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | 7130.2 | 4010.9 | 3119.3 | 0 | 2 | 0 | 2 |
| 75 | 9252.8 | 5503.9 | 3748.9 | 1 | 2 | 0 | 3 |
| 100 | 12718.4 | 6482.0 | 6236.3 | 0 | 4 | 0 | 4 |
| 125 | 15352.8 | 6419.3 | 8933.4 | 2 | 2 | 2 | 6 |
| 150 | 17347.7 | 7193.4 | 10154.3 | 4 | 2 | 2 | 8 |

Fleet counts are allocated inter-hub vehicles summed across routes and types; access vehicles are excluded. Vehicle-type costs form the inter-hub subtotal. Costs are expressed in model cost units. The full-precision [results.csv](results.csv) includes hubs, solver times, achieved gaps and run identifiers.

All five selected solutions pass numerical feasibility replay and cost reconciliation. Displayed solver gaps are 0.0%, 0.0%, 0.2%, 0.6% and 0.6%, within the configured 1% tolerance. The CSV retains unrounded values.

## Reproduce the results

From the repository root, with Python 3.10 or newer:

```sh
python experiments/demand_sensitivity/reproduce.py --output outputs/demand-sensitivity
```

This command verifies the saved evidence, checks approvals and candidate identities, recomputes cost components and replays all 13 numerical feasibility families. It writes `sensitivity.csv` and `AUDIT.json`. No API key, Docker or Gurobi is required. Use a new output directory for each invocation.

## Figure 8

[Figure 8 — vector PDF](figures/figure8.pdf) is the single figure supplied for this experiment. The right-hand axis is **Allocated inter-hub vehicles**.

Install matplotlib in an analysis environment and regenerate the PDF from the CSV:

```sh
python experiments/demand_sensitivity/plot.py --output outputs/demand-sensitivity-figure
```

**Caption:** Demand sensitivity of the M2 MH3 baseline configuration (p=3, Ta=7 h, Th=11 h). Transportation cost and allocated inter-hub vehicle counts are shown for five total-demand levels in tonnes, holding OD shares fixed. Costs are in model cost units and are feasible incumbents under a 1% solver-gap tolerance.

## Run the experiment

Prepare the M2 environment using your provider API key, Docker and solver licence:

```sh
python reviewer.py setup --system M2
python scripts/demand_sensitivity.py prepare --study-dir outputs/my_sensitivity
python scripts/demand_sensitivity.py run --study-dir outputs/my_sensitivity --W 50 --live
```

For each returned run directory, open and read the formulation dossier before recording a decision. Resume execution as a separate action:

```sh
python reviewer.py review --run-dir RUN_DIRECTORY --open
python reviewer.py decide --run-dir RUN_DIRECTORY
python reviewer.py resume --run-dir RUN_DIRECTORY --live
```

Inspect the final report, then repeat individually for W = 75, 100, 125 and 150. Each point receives a fresh formulation and human review. The limits are two automatic formulation repairs, one human-guided repair, three code repairs, 600 solver seconds, 1% MIP gap and four threads.

```sh
python scripts/demand_sensitivity.py status --study-dir outputs/my_sensitivity
python scripts/demand_sensitivity.py summarize --study-dir outputs/my_sensitivity
```

Preparation and summarization use local files. See the [reviewer guide](../../docs/REVIEWER_GUIDE.md#supported-platforms) for live and offline platform coverage.

[Experimental settings](protocol.json) · [Selected run identities](selection.json) · [Evidence and provenance](PROVENANCE.md)
