# Reviewer Guide

Use the common interface to reproduce published results, inspect saved artifacts or run M0, M1 and M2. Start with offline reproduction; fresh execution is an explicit action.

## Reproduce Published Results

From the repository root, with Python 3.10 or newer:

```sh
python reviewer.py offline
```

Outputs include the M0, M1 and M2 summaries, scenario breakdowns, descriptive charts and paired-ablation exports. No API key, Docker or Gurobi is required. See [Paper Reproduction](PAPER_REPRODUCTION.md) for individual tables and figures.

For full retained-evidence replay, place the checksum-verified `published-evidence.zip` in `artifacts/`, then:

```sh
python -m pip install .
hlrd-safe replay-evidence --repository .
```

The complete bundle includes the asset. From a source-only checkout, run
`python reviewer.py fetch-evidence` to retrieve and verify it. See the
[reproduction guide](REPRODUCIBILITY.md#replay-published-evidence) for the scope
of saved-model replay.

## Set Up an Experiment

Fresh execution requires Python 3.12, Docker running, provider access and a compatible host named-user Gurobi licence. The licensed solver runs on the host; generated model-building code is isolated in a network-disabled container. WLS is not configured or qualified by this launcher.

```sh
python reviewer.py setup --system M2
```

Setup creates an isolated Python environment, installs pinned dependencies, restores the chosen system and prepares the worker and PDF compiler. It performs small solver/licence qualification tests but no provider calls. Repeat setup for M0 or M1 before using that system. No host LaTeX installation or editor extension is required.

For the narrowly scoped capacity-domain recognition correction and existing-run
compatibility, see [Arc-Capacity Rendering](ARC_CAPACITY_RENDERING.md). New M2
source requires fresh setup; existing runs keep their original engine binding.

The prospective M2 rendering overlay also recognises a plain reference to the
variable declarations when their domains and index order match the public
contract. It canonicalises this reference to the metadata declaration used in
the archived MH12 Hub Failure formulation. For an invalid variable-domain
declaration, the review dossier now identifies that item and explains the
representation-only correction for an otherwise valid declaration. Other
renderer checks and the human repair budget still apply.

Fresh M2 runs use a new engine identity and require the setup command above.
Saved runs retain their recorded engine and qualification.

## Run One Case

```sh
python reviewer.py run --system M2 --profile MH1 --scenario standard --model gpt-5.6-terra --endpoint https://api.scalemax.pro/token/v1 --live
```

Enter the licence path and API key when prompted. The launcher records the
provider and model settings, profile, scenario and budgets without saving those
credentials. Each fresh run receives a separate identity and may produce a
different outcome. Use `--system M0` or `--system M1` after setting up that system.

For a demand sweep, see [Demand Sensitivity Analysis](../experiments/demand_sensitivity/README.md).

## Answer a Clarification

At `await_human_clarification`, use the terminal questionnaire:

```sh
python reviewer.py clarify --run-dir RUN_DIRECTORY
```

Read the actual question, enter the requested information, check the preview and
SAVE. Saving does not approve a formulation or resume execution. Continue with:

```sh
python reviewer.py clarify --run-dir RUN_DIRECTORY --live
```

The engine returns through grounding and alignment. A later formulation still
requires separate verification and approval. See [Problem Clarification](CLARIFICATION.md)
for supported question types and the structured-file interface.

## Review and Resume

M2 pauses at `AWAITING_HITL` when a formulation is ready for human review. Open the complete dossier:

```sh
python reviewer.py review --run-dir RUN_DIRECTORY --open
```

Read the formulation, then start the questionnaire:

```sh
python reviewer.py decide --run-dir RUN_DIRECTORY
```

Required fields are labelled. Choose APPROVED, NEEDS_REVISION or REJECTED without a default; provide a reason for revision/rejection, attest to your review and confirm saving. The interface adds a UTC timestamp and binds the decision to the displayed candidate. Saving makes no provider call and does not resume execution. Cancellation submits nothing. Completed runs open in read-only inspection mode.

Resume separately:

```sh
python reviewer.py resume --run-dir RUN_DIRECTORY --live
```

Resume requires a compiled presentation and matching state, formulation, PDF and immutable-file hashes. A revised candidate needs re-verification and a fresh review. Keep original dossier files in place; copy them if sharing. If PDF compilation fails, correct the presentation environment and repeat `review`; failed attempts are preserved. `--open` requests the OS viewer; use the printed path if it does not open.

For scripted decision submission, retain the original template fields and pass the completed JSON explicitly:

```sh
python reviewer.py resume --run-dir RUN_DIRECTORY --decision-file PATH_TO_DECISION.json --live
```

### Repair Guidance

A distinct `await_human_repair_feedback` pause accepts guidance only. Run `review` to read the guidance dossier, then `decide` to record scoped feedback. SAVE records guidance only; continue separately with:

```sh
python reviewer.py feedback --run-dir RUN_DIRECTORY --live
```

Guidance cannot approve a failing formulation or contain an approval decision. It remains candidate-bound; the engine preserves repair budgets and verifies the revised candidate before another review.

## Inspect Final Results

Completed runs attempt to create a separate final report. To generate or reopen it:

```sh
python reviewer.py report --run-dir RUN_DIRECTORY --open
```

The PDF includes costs, hubs, city assignments, routes, solver details and repair/code history. CSV/JSON exports accompany it. Reporting uses saved artifacts and makes no provider call or solver run. See [Final Run Reports](FINAL_RUN_REPORT.md).

## Assurance Checks

Prepare the preserved verifier and firewall without Docker, a solver licence or API key:

```sh
python reviewer.py setup --system M2 --offline
python reviewer.py assurance
```

The command evaluates local fixtures against saved expectations. See
[Verification and Firewall Evaluation](../experiments/assurance/README.md)
for fixture counts, splits and results.

## Recover an Interrupted Run

For a supported M2 checkpoint:

```sh
python reviewer.py recover --run-dir RUN_DIRECTORY --live
```

Recovery admits classified provider-transport retries, interrupted invocations with retained state/lifecycle evidence and structured container-export licence-expiry failures. It refuses completed runs, terminal scientific failures, missing checkpoints and unclassified errors. Automatic M0/M1 restart is not supported.

Before continuing, it validates the checkpoint and identities and preserves the previous attempt, result, logs and partial usage. Errors, repair counters and histories are not cleared. Interrupted usage remains incomplete rather than zero.

If a new setup qualification is required, request it explicitly:

```sh
python reviewer.py recover --run-dir RUN_DIRECTORY --use-current-qualification --live
```

The replacement qualification is retained in a separate hash-linked active binding for later review/resume and recovery. The original run identity remains unchanged. Changed/missing active records block continuation.

## Supported Platforms

| Environment | Qualification |
|---|---|
| Documented Mac, Docker and host named-user licence | Fresh examples; M2 approval, representation-equivalent revision/second review, interrupted-run recovery with replacement qualification and PDF retry |
| Windows and Linux | Offline CI passed; live execution unqualified |
| Other CPU/licence combinations | Live execution unqualified |

M0's recorded formulation rejection does not qualify its downstream solver path. Controlled revision demonstrates an equivalent representation change, not repair of a residual mathematical defect. Recovery evidence does not cover every failure class. Each installation must pass setup checks; viewer opening depends on the local application association.

## Evidence and Provenance

New runtime files are under `outputs/reviewer96/`; keep private inputs, credentials and licence files out of shared artifacts. Published results remain separate. The current M1/M2 interface uses documented prospective recognition overlays; archived source and published outcomes retain their own identities.

[Paired Formulation Ablation](../experiments/paired_ablation/README.md) supports saved-evidence reproduction. Fresh paired-ablation execution is not integrated. Historical bundle identities, interface changes, compatibility replay and prior qualification records are retained in [interface history](provenance/REVIEWER_INTERFACE_HISTORY.md) and [execution qualification](REVIEWER_EXECUTION_QUALIFICATION.md).


## Where Files Go

| Location | Contents |
|---|---|
| `outputs/reviewer96/runs/` | Fresh run specifications, saved states, results and retained artifacts |
| `outputs/reviewer96/reviews/` | Candidate-bound dossiers, decisions, feedback and clarification responses |
| `outputs/reviewer96/reports/` | Final PDF/JSON/CSV reports and their manifests |
| `outputs/reviewer96/qualification_exports/` | Explicitly requested portable qualification exports |
| `results/published/` | Canonical paper records; fresh runs are not added here automatically |

Run commands from the repository root even though this guide is in `docs/`.
Old incremental installers are [archived separately](../historical/interface_updates/README.md).
New installations use the complete package and the setup command above.
