# HLRD-SAFE Research

**5.42.96 Integrated Reproducibility Release — review candidate**

Research software for *A Multi-Agent Framework for Verified Optimization Modeling of Intermodal Hub Location, Routing, and Route Dimensioning*.

HLRD-SAFE supports LLM-based formulation, verification and bounded repair,
human review, code generation, isolated execution and numerical validation for
intermodal freight-network design. This repository provides M0, M1 and M2,
the retained paper evidence, and a common reviewer launcher.

| System | Validated feasible |
|---|---:|
| M0 — Standalone LLM | 0/54 |
| M1 — LLM + Verification & Repair | 51/54 |
| M2 — HLRD-SAFE | 54/54 |

These are the published campaign outcomes. New reviewer runs have separate
identities and never alter these totals. See [primary results](docs/PRIMARY_RESULTS.md)
and [system policies and provenance](docs/SYSTEMS_AND_PROVENANCE.md).
The comparison evaluates progressively stronger assurance workflows; M2 also
has additional acceptance gates, so it does not isolate the effect of human
review alone.

## Reproduce this manuscript's tables and figures

See [the paper-to-artifact map](docs/PAPER_REPRODUCTION.md) and
[the dataset/protocol guide](docs/DATA_AND_PROTOCOL.md). They identify exact
paper table/figure captions, source records, commands and reproduction coverage.
Previously supplied supporting analyses are preserved under
[supplementary/paper31](supplementary/paper31/README.md).

```sh
python scripts/reproduce_paper31.py --output paper31-support
```

This command checks saved analysis identities and arithmetic, exports stage,
paired-objective, resource, matched-builder and blockage summaries, and draws
new descriptive Figures 5–7 variants. It makes no provider or solver call and
never executes archived generated code. It does not recreate every typeset
figure, certify reference optimality or fill missing sensitivity measurements.

## Choose your reviewer workflow

| Goal | Start here | Requirements |
|---|---|---|
| Reproduce published results | [Offline reproduction](#reproduce-published-results) | Python; full replay also needs the evidence asset |
| Run a new experiment | [Fresh execution](#run-a-new-experiment) | Python 3.12, Docker, provider access and a compatible host Gurobi licence |
| Inspect a completed run | [Final reports](#inspect-results) | Saved run artifacts; Docker for PDF compilation |

The complete reviewer bundle includes `artifacts/published-evidence.zip`.
A Git checkout or source-only bundle requires that asset separately. Its expected
size and SHA-256 are in [the asset manifest](artifacts/asset.json). While the
repository remains private, download the asset with authenticated GitHub access
and place it there. No credentials belong in the repository.

## Reproduce published results

From the unpacked repository root:

~~~sh
python reviewer.py offline
~~~

This regenerates the system/scenario summaries, descriptive comparison SVG and
paired-ablation exports from retained records. It makes no provider call or solver
run and needs no API key, Docker or Gurobi. The SVG is a descriptive export,
not a reproduction of every typeset manuscript figure.

For full retained-evidence replay, with the evidence asset present:

~~~sh
python -m pip install .
hlrd-safe replay-evidence --repository .
~~~

Replay checks stored-byte integrity, result bindings and primal feasibility
against saved linear models. It does not execute archived generated Python,
rerun the historical formulation/static acceptance checks, optimize a new model
or establish global optimality. See [reproduction scope](docs/REPRODUCIBILITY.md)
and [case inspection/export](docs/CASE_EXPORT.md).

## Run a new experiment

Use Python 3.12 and start Docker. Prepare one system:

~~~sh
python reviewer.py setup --system M2
~~~

Setup installs the pinned live dependencies, restores the selected engine,
builds its worker and the PDF compiler, and runs local backend/licence checks
before any paid provider call. It prompts for a compatible **host named-user
Gurobi licence**. WLS is not configured or qualified by this launcher.

Then start one case with your own provider API key, entered privately:

~~~sh
python reviewer.py run --system M2 --profile MH1 --scenario standard --model gpt-5.6-terra --endpoint https://api.scalemax.pro/token/v1 --live
~~~

The command shows the recorded provider/model configuration. Explicit model or
endpoint overrides are supported for new experiments; the selected settings
are recorded, and fresh stochastic output need not match historical output.
Use `--system M0` or `--system M1` after running setup for that system.
A legitimate fresh outcome may be a validated solution or a recorded failure.

M2 pauses for genuine human review. Replace `RUN_DIRECTORY` with the printed
run directory and keep reading and decision entry separate:

~~~sh
python reviewer.py review --run-dir RUN_DIRECTORY --open
~~~

Read the complete dossier, then:

~~~sh
python reviewer.py decide --run-dir RUN_DIRECTORY
python reviewer.py resume --run-dir RUN_DIRECTORY --live
~~~

The questionnaire labels required fields, adds the UTC timestamp, validates
candidate/PDF bindings and saves the decision automatically. Saving does not
resume paid execution. The PDF stays in its review folder; copy it when sharing.
The viewer request uses the local application association; if it does not open,
use the printed PDF path manually.

See the [complete reviewer guide](REVIEWER_5.42.96.md) for revision, guidance-only
feedback, checkpoint recovery, credentials and troubleshooting. M1/M2 fresh
execution uses the documented prospective grounding-check overlay; archived
engines and published outcomes remain preserved.

## Inspect results

Completed fresh runs produce a separate final report from saved artifacts.
To generate or reopen a report for an existing run:

~~~sh
python reviewer.py report --run-dir RUN_DIRECTORY --open
~~~

The report includes total/access/inter-hub and vehicle costs, selected hubs and
city assignments, routes, solver status/runtime/gap, formulation and code-repair
history, and retained candidate code. CSV/JSON exports and a hash manifest
accompany the PDF. Missing measurements or sources are identified explicitly.

Report generation makes no provider call or solver run and does not change
the run outcome. See [final-report contents and accounting](docs/FINAL_RUN_REPORT.md).

## Qualification and supported scope

| Environment | Evidence available |
|---|---|
| macOS, documented Mac/Docker/host-licence configuration | Fresh M0/M1/M2 examples; M2 approval, controlled representation revision and replacement-qualification recovery |
| Windows and Linux | Offline CI passed; live execution unqualified |
| Other CPU/licence configurations | Live execution unqualified |

The controlled revision tests representation-equivalent revision, verification
and second review; it is not evidence of correcting a residual mathematical
defect. Recovery qualification covers the documented interrupted M2 invocation
and replacement-qualification continuation, not every failure class.
Automatic PDF opening remains dependent on the local viewer association.

See [execution qualification](docs/REVIEWER_EXECUTION_QUALIFICATION.md) and
[recorded local qualification](reproducibility/qualification/reported_local_runs.json).
Published evidence, fresh qualification records and local outputs are separate.

## Supporting studies and development

- [Paired ablation](docs/ABLATION_AUDIT.md): 135 branch rows and 58 completed author
  assessments. The reviewer bundle supports **evidence reproduction only**;
  [recovered source](docs/ABLATION_SOURCE_BUNDLE.md) is distributed separately.
- [Offline assurance](REVIEWER_5.42.96.md#offline-assurance-suites): 90 verifier
  fixtures (30 development / 60 held-out) and 36 firewall fixtures.
- [Source map](historical/SOURCE_MAP.md), [audit qualifications](docs/QUALIFICATIONS.md)
  and [freeze readiness](docs/SUBMISSION_FREEZE_READINESS.md) retain historical
  details, including earlier M1 records and M2 execution provenance.
- [Software citation](CITATION.cff), [MIT software licence](LICENSE) and
  [separate evidence-rights terms](docs/EVIDENCE_RIGHTS.md).

For package development, install into a fresh virtual environment to avoid
collisions with historical packages also named `hlrd_safe`:

~~~sh
python -m pip install -e .
python -m unittest discover -s tests -v
~~~

The offline Python package retains version 0.1.0; 5.42.96 identifies the integrated
source distribution. PR #1 remains draft pending closeout. The final reviewed
package is intended for `main` and a fixed release tag after approval.
No final merge, tag or publication is implied by this README.
