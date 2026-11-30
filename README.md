# HLRD-SAFE

Research software for *A Multi-Agent Framework for Verified Optimization Modeling of Intermodal Hub Location, Routing, and Route Dimensioning*.

HLRD-SAFE is a multi-agent framework for intermodal hub location, routing and
route dimensioning. It uses natural-language freight-planning requirements and
network data to generate mathematical formulations and solver code. The workflow
combines deterministic verification, bounded repair, human approval and
independent numerical solution validation. Validated plans report selected hubs,
routes, inter-hub vehicle allocations and transportation costs.

The repository provides the implementation, experimental results and reproduction
tools for standard operation, hub failure and route blockage.

| System | Validated feasible |
|---|---:|
| M0 — Standalone LLM | 0/54 |
| M1 — LLM + Verification & Repair | 51/54 |
| M2 — HLRD-SAFE | 54/54 |

These are the recorded campaign outcomes across 18 parameter profiles and three
scenarios. All M0 candidates stopped at formulation admission; none reached code
generation or solving, so 0/54 is not a measurement of solver infeasibility.
Fresh runs receive separate identities. M2 has additional acceptance
gates, so this comparison does not isolate human review alone.

## Start Here

| Goal | Guide |
|---|---|
| Reproduce paper tables and figures | [Paper reproduction map](docs/PAPER_REPRODUCTION.md) and [paper outputs](experiments/system_results/README.md) |
| Set up and run M0, M1 or M2 | [Reviewer guide](docs/REVIEWER_GUIDE.md) |
| Inspect or export a saved case | [Case inspection and export](docs/CASE_EXPORT.md) |
| Understand the data and experiment settings | [Data and experimental protocol](docs/DATA_AND_PROTOCOL.md) |

### Offline Reproduction

From the repository root, with Python 3.10 or newer:

```sh
python reviewer.py offline
```

This regenerates summaries from retained records without a provider key, Docker
or Gurobi. [Full evidence replay](docs/REPRODUCIBILITY.md) additionally needs the
pinned evidence asset. The complete reviewer bundle includes it; source-only
users can retrieve it with `python reviewer.py fetch-evidence`.

### Fresh Execution

With Python 3.12, Docker, provider access and a compatible host named-user Gurobi
licence, start with:

```sh
python reviewer.py setup --system M2
```

Follow the [reviewer guide](docs/REVIEWER_GUIDE.md) for one case, clarification,
human review, revision, resume and final reports. Setup checks the backend and
licence. Live runs require an explicit `--live`.

## Experiments

- [System results and paper tables](experiments/system_results/README.md)
- [Paired formulation ablation](experiments/paired_ablation/README.md)
- [Verifier benchmark and Equation Firewall](experiments/assurance/README.md)
- [Demand sensitivity analysis](experiments/demand_sensitivity/README.md)

See the [experiment index](experiments/README.md) for each study's inputs,
commands and outputs, and the [figure index](figures/README.md) for publication
artwork and plotting sources.

## Support and Reproducibility

Live examples are qualified on the documented Mac/Docker/host-licence setup.
Windows and Linux have offline CI coverage; live execution there remains
unqualified. Saved-solution replay verifies retained evidence and feasibility;
it does not rerun historical generation or establish a new global-optimality proof.

[Coverage and limitations](docs/PAPER_REPRODUCTION.md#reproduction-coverage-and-limitations),
[provenance](docs/provenance/README.md) and [submission status](docs/STATUS.md)
describe the exact scope. The approved submission release is [v0.1.0](https://github.com/Kumarkushsingh/HLRD-SAFE-Research/releases/tag/v0.1.0); its release manifest identifies the exact commit and verified bundles.

## Citation and Access

Software: **HLRD-SAFE Research**, Kumar Kush Singh, maintained version **0.1.1** (submission release in preparation).
Use [CITATION.cff](CITATION.cff) for citation metadata. The paper is a manuscript
in preparation by Kumar Kush Singh and Rony Mitra; no DOI is assigned.

The [MIT licence](LICENSE) covers author-owned software. Research evidence is
publicly accessible for inspection and reproduction under the
[separate evidence terms](docs/EVIDENCE_RIGHTS.md); applicable third-party
permissions remain in force.

[Documentation index](docs/README.md) · [Development](docs/DEVELOPMENT.md)
