# System Comparison

We compare three systems on the same 18 profiles and three operational scenarios, giving 54 cases per system.

| System | Validated feasible | Rate |
|---|---:|---:|
| M0 — Standalone LLM | 0/54 | 0.0% |
| M1 — LLM + Verification & Repair | 51/54 | 94.4% |
| M2 — HLRD-SAFE | 54/54 | 100.0% |

M1 is presented once, using the final [M1 dataset](../results/published/M1/M1.jsonl). Earlier records and execution lineage are retained in [system provenance](SYSTEMS_AND_PROVENANCE.md) and [historical M1 records](../historical/M1/).

## Reproduce the Comparison

```sh
python reviewer.py offline
```

The output includes system and scenario summaries and case-level exports. To inspect one system:

```sh
hlrd-safe show-results --system M1
```

For table/figure-specific commands, see [Paper Reproduction](PAPER_REPRODUCTION.md).

## Interpretation

Validated feasibility combines the applicable formulation, implementation, solver and numerical-validation requirements. M2 applies additional acceptance gates beyond M1, so the main comparison does not isolate the contribution of human review alone. The [Paired Formulation Ablation](../experiments/paired_ablation/README.md) examines intervention pathways separately.

Fresh reviewer experiments and supporting studies have their own run identities and are excluded from these main-campaign totals.
