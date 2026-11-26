# HLRD-SAFE 5.42.96 Integrated Reproducibility Release — qualification candidate

This release adds a reviewer launcher to the preserved offline research package.
Historical source, evidence, prompts, repair budgets, and outcomes are retained.
The original Phase 1 README and freeze describe that immutable foundation;
this document describes the additive 5.42.96 interface.

## Reproduce published summaries — no API key, solver or Docker

From the unpacked source root, use Python 3.10 or later:

```sh
python reviewer.py offline
```

The output folder contains M0 0/54, final M1 51/54 and M2 54/54 summaries,
scenario breakdowns, the descriptive comparison SVG and all ablation exports.
The descriptive SVG is not a reproduction of every typeset manuscript figure.

For complete retained-evidence verification:

```sh
python reviewer.py fetch-evidence
python -m pip install .
hlrd-safe replay-evidence --repository .
```

The optional complete bundle already includes `artifacts/published-evidence.zip`.
The downloader verifies its size and SHA-256. While GitHub remains private,
authenticated users should download the release asset themselves and put it
there; the built-in downloader is intended for public submission access.

## Fresh example — three reviewer actions

Prerequisites: Python **3.12**, Docker running, access to the selected provider,
and a compatible **host named-user Gurobi licence**. This adapter keeps the
licensed solver on the host; generated Python runs in a network-disabled
container. WLS is not configured or advertised as qualified by this launcher.
No editor, browser extension, full Gurobi distribution or host LaTeX is required.

1. Download/unpack the release and start Docker.
2. Prepare the chosen system, entering your host licence path when prompted:

```sh
python reviewer.py setup --system M2
```

Setup creates a virtual environment, installs the recorded dependency lock,
restores that system's historical source, builds the Gurobi 14 model-construction
worker and a separate PDF compiler image, and performs the existing real
host/container qualification. Setup makes **no LLM API calls**; it does perform
small solver qualification tests. This can take several minutes and downloads
container layers and dependencies. Repeat setup with M0 or M1 when using those
systems. Each gets its own source and qualification; the Python environment is
shared and source imports occur only in separate child processes.

3. Start one explicit new example, choosing a provider endpoint/model that you
are authorized to use. The two strings below are placeholders:

```sh
python reviewer.py run --system M2 --profile MH1 --scenario standard --model YOUR_MODEL --endpoint https://YOUR_PROVIDER/v1 --live
```

The launcher asks for the licence path and API key privately. It does not save
credentials. Your endpoint and model are recorded as new-run configuration;
changing them does not claim exact historical LLM-output reproduction.
Both the host licence and worker model creation are checked before the paid call.
The historical prompt, controls and repair budgets come from the selected saved
plan. Every new run has a new identity and is excluded from published results.
M0 and M1 use the same command with their own `--system` value. M1 uses the
original online engine; the three historical corrective M1 runs remain separate
provenance and are not silently applied to fresh runs.

## M2 review and resume

A successful formulation stage pauses at `AWAITING_HITL`. Use the printed run path:

```sh
python reviewer.py review --run-dir RUN_DIRECTORY --open
```

This creates the complete compiled PDF, original dossier copies, the original
decision template, a binding manifest and an **undecided** `SUBMITTED_DECISION.json`.
The original deterministic mathematics and decision handler are retained.
PDF compilation occurs in Docker without network access or mounted credentials.
`--open` requests the OS-associated viewer; omit it on a headless machine and
open the printed PDF path manually. It never forces Chrome or VS Code.

Edit that JSON using any text editor. Preserve the formulation ID and attestation;
enter your name, role, review time and genuine APPROVED / NEEDS_REVISION / REJECTED
choice, with feedback as appropriate. Then:

```sh
python reviewer.py resume --run-dir RUN_DIRECTORY --decision-file PATH_TO_SUBMITTED_DECISION.json --live
```

Resume requires a COMPILED presentation and verifies the PDF and every immutable
review file against the manifest, in addition to the exact state/formulation
binding. It seals a copy of the submitted
decision, and invokes the original handler. A revised candidate needs a fresh
review bundle and decision. Terminal PASS/FAIL records cannot be restarted by
resume. Nonstandard pauses retain their original instructions and need inspection.

## Offline assurance suites

These use the preserved M2 verifier and pre-send firewall, not a substitute
implementation. To prepare dependencies without Docker, a licence or API key:

```sh
python reviewer.py setup --system M2 --offline
python reviewer.py assurance
```

The verifier command checks all 90 fixtures, retaining the 30/60 split. The
firewall checks all 36 fixtures and their expected outcomes. Fixture provenance
and exact hashes are in `release/5.42.96/input_provenance.json`. Mock provider
recordings in firewall fixtures are local test records, not external API calls.

## Platform and qualification limits

The wrapper uses Python paths and argument lists. The sole platform overlay in
restored working source supplies UID/GID 10001 on Windows, where getuid/getgid
are unavailable; POSIX behavior is unchanged. Original bytes stay in the evidence
asset and original/working hashes are recorded in each engine's local identity.

The prior Mac run demonstrated the 5.42.95 complete dossier plus Gurobi 14 worker.
It is **not** an end-to-end qualification of this new 5.42.96 installer.
This workspace verified the offline package, source restoration, fixtures and
adapter contracts. Docker, licensed solving and provider calls were unavailable
here. Fresh execution on Windows/macOS/Linux and amd64/arm64 remains subject to
successful local setup and end-to-end qualification. No universal-device claim
is made. Images are built locally for the installed Docker platform; no
prebuilt multi-architecture image is claimed published.

## Layout and preservation

`reviewer.py` and `reviewer96/` are the new integration layer. All new runtime
files are under `outputs/reviewer96/`. Keep that directory private and out of
version control: invocation logs and model outputs may contain user inputs.
Do not copy licence files or API keys into the repository or release bundle.
Historical results remain under `results/published/`. The offline wheel retains
its own 0.1.0 version; 5.42.96 identifies this source-distribution integration.
The release is a qualification candidate until live adapter/platform testing and
the existing submission-freeze decisions are complete.

## Paired-ablation execution scope

This candidate supports **ablation evidence reproduction only**: the 135 saved
branch rows, 58 author assessments, integrity checks and derived summaries.
It does not provide a fresh paired-ablation command. The separate recovered
source bundle remains a versioned prerelease asset; see
[ablation source bundle](docs/ABLATION_SOURCE_BUNDLE.md) for its checksums and
contents. It is not included in the complete reviewer ZIP, whose extra asset is
only published-evidence.zip. Fresh ablation restoration/execution is a remaining
integration task and must not be inferred from successful evidence audits.

## Outstanding execution blockers

The wrapper currently routes only the standard await_hitl_review decision pause.
The engine's distinct await_human_repair_feedback pause still needs a bound
feedback submission adapter and revision/review sequence tests. Terminal FAIL
records and interrupted invocations currently have no supported recovery command.
Do not clear failure flags, edit checkpoints or reset repair budgets manually.
These are execution-release blockers, alongside the live qualification matrix;
offline CI success does not remove them.
