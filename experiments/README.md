# Experiments

Run commands from the repository root. These studies have distinct denominators;
supporting studies and fresh reviewer examples are not added to campaign totals.

| Study | Inputs and results | Reproduction |
|---|---|---|
| [System comparison and paper tables](system_results/README.md) | 54 cases per system across 18 profiles and three scenarios | Canonical records, retained-stage checks and saved-solution replay |
| [Paired formulation ablation](paired_ablation/README.md) | 27 paired initial candidates, 135 dependent branch evaluations and 58 assessments | Saved-evidence reproduction; fresh study execution is not integrated |
| [Verifier and Equation Firewall](assurance/README.md) | 90 verifier fixtures and 36 firewall fixtures | Offline tests using preserved fixtures and a transport stub |
| [Demand sensitivity](demand_sensitivity/README.md) | Five demand levels with fixed MH3 baseline controls | Selected saved solutions and cost/fleet replay; fresh execution is separate |

[Supporting analyses](../supplementary/paper31/README.md) retain paired-objective,
route-blockage and matched-builder records. The [paper map](../docs/PAPER_REPRODUCTION.md)
links each manuscript output to its inputs, command and actual verification scope.
