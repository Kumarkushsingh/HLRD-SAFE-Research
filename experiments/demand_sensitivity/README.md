# M2 MH3 demand sensitivity

Five new 5.42.96 M2 runs use W = 50,75,100,125,150 tons; p=3, Ta=7 h, Th=11 h; standard operation and strict access policy. The 90 OD shares are preserved and demand-dependent route eligibility is regenerated. This is a separate supporting study, outside the historical 54-case campaign, paired ablation and assurance suites.

| W | Total cost | Access cost | Inter-hub cost | Trucks | Trailers | Freight trains | Fleet |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | 7130.224563 | 4010.892226 | 3119.332337 | 0 | 2 | 0 | 2 |
| 75 | 9252.780971 | 5503.901976 | 3748.878995 | 1 | 2 | 0 | 3 |
| 100 | 12718.352483 | 6482.009049 | 6236.343434 | 0 | 4 | 0 | 4 |
| 125 | 15352.757348 | 6419.349160 | 8933.408188 | 2 | 2 | 2 | 6 |
| 150 | 17347.732386 | 7193.412022 | 10154.320364 | 4 | 2 | 2 | 8 |

Fleet sums allocated inter-hub vehicle quantities across routes/types, excluding access vehicles. Vehicle-type costs subdivide inter-hub cost. Costs retain dataset units. [results.csv](results.csv) retains full precision, selected run IDs, solver times and achieved gaps: 0%,0%,0.199750%,0.630562%,0.556735%, within the 1% tolerance. These are feasible incumbents, not exact-optimum claims.

## Offline reproduction and numerical replay

From the repository root, Python 3.10 or newer:

```sh
python experiments/demand_sensitivity/reproduce.py --output outputs/demand-sensitivity
```

No API key, Docker, Gurobi or installed engine is needed. The command checks pinned asset hashes, all 239 indexed selected-evidence files, approval/candidate/container bindings, quantity-weighted costs and all 13 saved-primal feasibility families with the archived hash-matched validator. It checks recomputed values against results.csv and writes `sensitivity.csv`, `AUDIT.json` and `sensitivity.svg`. Existing output directories are refused.

The compact archive contains byte-identical artifacts from the five selected runs, their compiled review bundles and qualified source manifests. It is a subset of the original 14-run export, whose SHA-256 and audit are recorded in MANIFEST.json and [source_export_audit.json](source_export_audit.json). That export's 656 files, 82 retained sources and 14 compiled bundles passed inspection; all previous 608 files were unchanged. The full original export is not needed for compact replay.

Replay does not execute generated code, optimize a model, create approvals, repeat every formulation/code gate or establish a new optimality proof. Each selected candidate has its own real human approval. External study.json/study_binding.json were not supplied in the export; per-run specifications and bindings were checked directly.

## Figure choice and regeneration

- [figure8.pdf](figures/figure8.pdf): preferred vector submission figure generated from verified CSV.
- [figure8_1200dpi.png](figures/figure8_1200dpi.png): genuine 1200-DPI export of the same plot.
- [figure8_author.png](figures/figure8_author.png): the selected second supplied layout, retained byte-for-byte. It is 2048 x 1501 pixels with no embedded DPI metadata; its earlier filename's resolution label is not a verified claim.

Install matplotlib in an analysis environment to regenerate PDF, SVG and PNG:

```sh
python experiments/demand_sensitivity/plot.py --output outputs/demand-sensitivity-figure
```

The generated layout follows the more restrained second supplied image, omitting the in-plot title and decorative outer frame for journal use. The original supplied artwork is separate; generated output is not claimed pixel-identical to it. Values come from the CSV. The earlier artwork's W=125 value 15,348.12 differs from the new M2 result 15,352.76. Both corrected author images and this generated figure use 15,352.76. These new runs must not be relabelled as restored historical Figure 8 artifacts.

Suggested caption: **Demand sensitivity of the M2 MH3 baseline configuration (p=3, Ta=7 h, Th=11 h). Transportation cost and allocated inter-hub vehicle counts are shown for five total-demand levels, holding OD shares fixed. Costs are saved feasible incumbents under a 1% solver-gap tolerance.**

## Fresh execution in the common reviewer environment

Use the existing qualified M2 setup with your own provider key and solver licence:

```sh
python3.12 reviewer.py setup --system M2
python3.12 M2_SENSITIVITY_54296.py prepare --study-dir outputs/reviewer96/my_sensitivity
python3.12 M2_SENSITIVITY_54296.py run --study-dir outputs/reviewer96/my_sensitivity --W 50 --live
```

For each returned RUN_DIRECTORY, use separate actions:

```sh
python3.12 reviewer.py review --run-dir RUN_DIRECTORY --open
# Read the PDF and record your actual decision.
python3.12 reviewer.py decide --run-dir RUN_DIRECTORY
python3.12 reviewer.py resume --run-dir RUN_DIRECTORY --live
```

Inspect the final report before continuing individually to W=75,100,125,150. Every point uses a fresh formulation and review; no approval, memory or warm start is shared. Budgets remain two automatic formulation repairs, one human-guided repair, three code repairs; solver limits are 600 s, 1% gap, four threads. Live support remains the qualified Mac configuration; Windows/Linux offline checks are not live qualification.

```sh
python3.12 M2_SENSITIVITY_54296.py status --study-dir outputs/reviewer96/my_sensitivity
python3.12 M2_SENSITIVITY_54296.py summarize --study-dir outputs/reviewer96/my_sensitivity
```

Preparation/status/summarization make no provider calls or solver runs. Failed, missing or unreconciled points remain unavailable in the runtime summary. The primary series is explicit in [selection.json](selection.json): the four original W=50..125 runs and W=150 replacement ending `94bd072592`, whose subtotals reconcile. The prior W=150 attempt remains outside the primary series in source provenance. Nothing was selected for a lower objective or rewritten. Future runs receive new identities.

Historical engines, acceptance policies and published M0/M1/M2 outcomes are unchanged. Explicit execution-time verification of all extracted subtotals remains a prospective validation improvement; it is not silently patched into archived engines.
