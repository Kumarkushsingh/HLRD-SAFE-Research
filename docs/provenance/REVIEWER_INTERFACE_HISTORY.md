# Reviewer Interface History

This record preserves earlier installation, qualification and reporting notes. Current instructions are in the [Reviewer Guide](../../REVIEWER_5.42.96.md) and [Final Run Reports](../FINAL_RUN_REPORT.md).

# HLRD-SAFE 5.42.96 Integrated Reproducibility Release — qualification candidate

This release adds a reviewer launcher to the preserved offline research package.
Historical source, evidence, prompts, repair budgets, and outcomes are retained.
The historical Phase 1 freeze records that foundation; the root README provides
the current reviewer entry points and this guide describes the 5.42.96 interface.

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
are authorized to use. The example uses the recorded provider/model; explicit overrides identify a new configuration:

```sh
python reviewer.py run --system M2 --profile MH1 --scenario standard --model gpt-5.6-terra --endpoint https://api.scalemax.pro/token/v1 --live
```

The launcher asks for the licence path and API key privately. It does not save
credentials. Your endpoint and model are recorded as new-run configuration;
changing them does not claim exact historical LLM-output reproduction.
Both the host licence and worker model creation are checked before the paid call.
The historical prompt, controls and repair budgets come from the selected saved
plan. Every new run has a new identity and is excluded from published results.
M0 and M1 use the same command with their own `--system` value. Fresh M1/M2
execution restores the archived engine with the versioned prospective grounding
check described below. The three historical corrective M1 runs remain separate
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

### Recommended: terminal questionnaire

First run the review command above and read the PDF fully. Then, in a separate
command, start the questionnaire:

```sh
python reviewer.py decide --run-dir RUN_DIRECTORY
```

After saving, resume separately:

```sh
python reviewer.py resume --run-dir RUN_DIRECTORY --live
```

The default sequence is **review → read PDF → decide → resume**.
`decide --open` now opens the dossier and returns without asking questions.
If decide has to prepare a new dossier, it likewise returns DOSSIER_READY; read
it and run decide again without --open. Presentation never immediately starts
the questionnaire.

The questionnaire finds a paused M2 run and its current compiled dossier
automatically; when several runs are paused it asks which one to review.
If the dossier has not yet been compiled it calls the existing renderer first.
No dossier or JSON path needs to be pasted. The PDF stays in its bound review
folder; copy it rather than move it when sharing.

Required fields are explicitly labelled: reviewer name, role, a decision with no
default, and an explicit attestation. Comments are optional for approval.
Revision, rejection and guidance require specific multiline changes or a reason.
Finish multiline input with a line containing only a period. Type `:cancel` at
any prompt, or press Ctrl+C, to cancel without saving a new decision.

The questionnaire displays the completed record and asks for the exact word
`SAVE`. It supplies the UTC review timestamp automatically, revalidates the
candidate and presentation, and saves a new decision JSON beside the dossier.
Original templates and compiled artifacts remain unchanged. A bound local
receipt remembers the saved file. Saving never calls the provider or resumes
the engine. It prints the separate resume or feedback command; these commands
can omit `--decision-file` or `--feedback-file` when using the saved receipt.
Explicit JSON paths remain supported for scripted use.

For `await_human_repair_feedback`, the same questionnaire collects guidance only:
no approval option is offered. Terminal/completed runs open in read-only
inspection mode and cannot create a new decision.

To inspect a particular completed run without altering its recorded review:

```sh
python reviewer.py decide --run-dir RUN_DIRECTORY --open
```

To update an existing r3 folder without replacing outputs, extract the newer
source bundle elsewhere and run its `INSTALL_TERMINAL_REVIEW_54296.py` with
`--target` pointing to the existing release folder. It replaces only the three
integration-interface files and backs up the prior versions; no setup rerun is
needed.

### Alternative: explicit JSON submission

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
resume. For the distinct `await_human_repair_feedback` pause, `review` creates a
GUIDANCE_ONLY bundle containing the original feedback dossier/template, failing
formulation and checker reports. Fill SUBMITTED_FEEDBACK.json with specific
guidance and your reviewer identity, then run:

```sh
python reviewer.py feedback --run-dir RUN_DIRECTORY --feedback-file PATH_TO_SUBMITTED_FEEDBACK.json --live
```

Feedback cannot contain an expert_decision or approve a failing formulation.
It is bound to the exact state, candidate, repair history and retained files,
then passed through the original engine's human-input slot. The engine retains
the bounded repair policy and sends a revised candidate back through verification
and a new review. The controlled representation-equivalent revision, verification
and second-review sequence completed on the documented Mac configuration; see
[execution qualification](docs/REVIEWER_EXECUTION_QUALIFICATION.md). This does not
qualify correction of a residual mathematical defect or every feedback route.

If PDF compilation fails, rerun `review` after fixing the compiler environment.
Each request gets a new presentation directory; failed previews remain preserved.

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

The 5.42.96 local qualification records document fresh M0/M1/M2 examples and M2
approval, controlled representation revision/second review, and interrupted-run
recovery with replacement-qualification continuation on the tested Mac with
Docker and a named host Gurobi licence. Offline CI passes on Windows, macOS and
Linux; Windows/Linux live execution and additional CPU/licence configurations
remain unqualified. Each new installation must pass local setup checks.
The automatic viewer request did not visibly open the recovery dossier; manual
opening worked. No universal-device claim is made. Images are built locally for
the installed Docker platform; no prebuilt multi-architecture image is claimed
published. See [execution qualification](docs/REVIEWER_EXECUTION_QUALIFICATION.md).

## Layout and preservation

`reviewer.py` and `reviewer96/` are the new integration layer. All new runtime
files are under `outputs/reviewer96/`. Keep that directory private and out of
version control: invocation logs and model outputs may contain user inputs.
Do not copy licence files or API keys into the repository or release bundle.
Historical results remain under `results/published/`. The offline wheel retains
its own 0.1.0 version; 5.42.96 identifies this source-distribution integration.
The release remains a review candidate until the existing submission-freeze
decisions are complete. Live support is limited to the documented tested
configuration; untested platforms remain explicitly unqualified.

## Paired-ablation execution scope

This candidate supports **ablation evidence reproduction only**: the 135 saved
branch rows, 58 author assessments, integrity checks and derived summaries.
It does not provide a fresh paired-ablation command. The separate recovered
source bundle remains a versioned prerelease asset; see
[ablation source bundle](docs/ABLATION_SOURCE_BUNDLE.md) for its checksums and
contents. It is not included in the complete reviewer ZIP, whose extra asset is
only published-evidence.zip. Fresh ablation restoration/execution is a remaining
integration task and must not be inferred from successful evidence audits.

## Conservative checkpoint recovery

```sh
python reviewer.py recover --run-dir RUN_DIRECTORY --live
```

Recovery currently supports M2 only. It admits typed provider-transport retry
states, interrupted invocations with a saved state and lifecycle evidence, and
container export licence expiry supported by the latest structured worker log.
Completed results, terminal scientific failures and unclassified errors are
refused. Baseline M0/M1 runs have no automatic restart adapter.

Before invoking the preserved engine, the wrapper checks the saved run/spec and
candidate/code identities, deserializes the checkpoint with the original state
schema and copies the full previous attempt, including any FAIL result, partial
usage and logs, into a separate immutable snapshot. It does not clear errors,
edit checkpoint fields or reset repair histories. The original orchestrator
closes interrupted transitions and validates its lifecycle before retrying.

If setup produced a newly qualified worker, add
`--use-current-qualification` explicitly. After the engine validates that report,
recovery promotes it to the run's separate `active_qualification.json` binding.
Each promotion appends a hash-linked record under `qualification_bindings/`,
including the previous/new report hashes and the unchanged original run identity
hash. The original `reviewer96_run.json` is never rewritten.

Every later invocation, including approval resume, repair feedback and another
recovery, resolves this active binding. A later change to global setup settings
does not silently change it. Missing/changed active reports or inconsistent
pointer/history records block continuation rather than falling back to the
original worker. Qualification publication uses a local lock and atomic file
replacement; an interrupted partial publication fails closed for inspection.
Original, active and invocation qualification hashes remain auditable in the
promotion chain and recovery receipts.
No state means no supported checkpoint recovery. An interrupted provider request
may have consumed tokens even if no result was saved; retained usage remains
incomplete rather than being treated as zero.

## Remaining execution-release qualification

The documented Mac qualification includes M0/M1/M2 examples, M2 approval,
representation-equivalent revision with second review, interrupted-invocation
recovery with persistent replacement qualification, and PDF retry after the
compiler dependency fix. M0's formulation rejection is a recorded scientific
outcome, not a solver-path qualification. These checks do not qualify every
guidance-only pause, transport failure, licence type or operating system.
Offline tests cover binding, routing, fail-closed classification and evidence
retention. Windows/Linux live execution remains unqualified. The paired-ablation
pathway remains evidence reproduction only. Keep PR #1 draft until closeout
review and the required author decisions are complete.


## Prospective route-arc copy correction — r5

M1 and M2 now restore into separate `M1_route_copy_v1` and
`M2_route_copy_v1` working directories. Archived source and previous working
engines, qualifications, successful outcomes and failed attempts remain intact.
M0 is unchanged. Run `setup --system M1` and `setup --system M2` again before
new runs; their new reports bind the corrected source. Old qualifications do
not silently authorize the new checker. Use the prior release to continue a
pre-existing paused run under its original engine; this update does not migrate
such runs or rewrite their acceptance evidence.

The added validation-only AST proof recognizes a shallow `dict` copy of the
exact verified `route_arcs` mapping, either directly or through a single-return
helper and a leaf mandatory getter. It requires unshadowed builtins/helpers,
read-only source/copy aliases and shared values, no mutable escape, and no
observation of the copy's distinct outer identity. Unsupported, filtered,
modified, defaulted or side-effecting forms remain rejected. Solver parameter
setters are admitted only on a locally constructed, imported Gurobi model's
`Params` object. Executable generated code and grounded data are never changed
by this proof. Both engines receive the same bounded proof and clearer repair
feedback; the repair budgets and formulation equations are unchanged.

The regression fixture is the failed fresh M1 repair-3 candidate, SHA-256
`09a8831b19d0dc12251307dcf7a18d698aaf2749550d2d1202705cf466afbcc9`.
It fails the archived grounding check and passes the corrected check for both
engines without changing its bytes. This focused replay does not certify the
complete implementation or solver outcome. The existing terminal failed M1
run remains failed, and published M1/M2 campaign results remain unchanged.
Fresh r5 executions are new qualification/experiment records, not historical
replays with an identical acceptance policy.

For an existing r4 folder, extract the small r5 update elsewhere and run its
`INSTALL_GROUNDED_COPY_54296.py --target /path/to/existing/release`. It updates
only four integration-interface files and retains backups. Run setup for each
corrected system afterward; do not delete the existing outputs folder.

To run the evidence-backed checker tests locally, first install the small
development dependency set with
`python -m pip install -r release/5.42.96/reviewer-test-requirements.txt`.
These tests need Pydantic to import the retained engines; offline published
summary reproduction remains dependency-free.

The additional retained sparse-copy suite runs 77 self-contained safety cases.
Its separate historical full-workflow case depends on unbundled
`release_tools_5_42_76/85` and is explicitly deselected, not counted as passing.
The new regression independently replays the uploaded repair-3 grounding check
against both archived and corrected engines.


## Qualification evidence and compatibility follow-up

See [execution qualification](docs/REVIEWER_EXECUTION_QUALIFICATION.md) for the
105-program corrected-grounding-check replay, local evidence export, the
artifact-verified live qualification summary, completed controlled revision/recovery
sequences and remaining platform/failure-class limits.
Run `python reviewer.py export-qualification` to create an allowlisted archive
of new completed reviewer runs. It does not modify published results, upload
files, or start provider/solver calls.


## Inspected local execution qualification

The case-level audits in `reproducibility/qualification/` now verify successful
M1 numerical replay, M2 approval, controlled equivalent-representation revision
and second review, and controlled interruption recovery with replacement-
qualification continuation through review and completion on the tested Mac.
See [qualification details](docs/REVIEWER_EXECUTION_QUALIFICATION.md) for exact
hashes, evidence limits and platform scope. These fresh records do not change
published results. Other failure branches and live platforms are not implied
qualified. The automatic PDF-viewer request did not visibly open the recovery
dossier for the user; opening the compiled file manually was required.


## Final Run Report - r7

Completed fresh PASS and FAIL runs now automatically attempt a detailed report,
without additional provider calls or solver execution. Terminal output includes
the numerical summary and report path. A rendering failure does not change the
scientific outcome. For existing completed runs:

```sh
python reviewer.py report --run-dir RUN_DIRECTORY --open
```

See [final report documentation](docs/FINAL_RUN_REPORT.md) for cost reconciliation,
hub/city assignments, solver details, code/repair appendices, full JSON/CSV exports,
missing-evidence rules and installation into an existing r6 folder. The original
formulation-review dossier and all decisions/results remain unchanged. The
narrow installer is INSTALL_FINAL_REPORT_54296.py; no setup rerun is needed.


## Focused final-report refinements - r8

The report now includes a front attempt-summary table and attempt_summary.csv:
recorded failed/targeted checks, repair progress, rejection/acceptance, candidate
hashes and retained-source availability. The solver table labels workflow and
native solver runtimes separately and shows achieved/configured MIP gaps in
percent, while preserving raw recorded fractions and full appendices.

The qualification exporter retains saved repair-candidate/materialized source,
associated maps/manifests and progress records, plus existing primal payloads.
Missing source references remain explicit; no source is regenerated and no
experiment is rerun. Use INSTALL_REPORT_REFINEMENTS_54296.py for existing r6/r7
folders, then regenerate reports and export-qualification from existing runs.
See [report details](docs/FINAL_RUN_REPORT.md). Historical outcomes stay unchanged.


---

# Final Run Report - r8

Completed fresh M0/M1/M2 runs now get an automatic final-report attempt after
PASS or FAIL. The scientific result is saved first; a report/PDF failure never
changes that outcome or repeats execution. Terminal output includes numerical
summary, export directory and PDF status. There are no additional provider
calls or solver runs. No editor extension is needed.

For an existing completed run, generate a new report without rerunning it:

```sh
python3.12 reviewer.py report --run-dir RUN_DIRECTORY --open
```

The default compiler is the existing network-disabled Docker PDF image prepared
by setup. An explicitly selected `--pdf-engine local` can use a separately
installed pdflatex; local compilation is optional. The OS default viewer is
requested, never a particular editor/browser. Viewer launch does not attest
review or create a decision. Headless users can omit --open and retrieve the PDF.

Each request creates a new directory under outputs/reviewer96/reports. It contains:

- FINAL_RUN_REPORT.pdf: request/profile, outcome and failure, validation, selected
  hubs and cities served, access routes, inter-hub vehicle allocation, cost
  reconciliation, recorded solver settings/runtime/bound/gap, repair history,
  human decisions and provenance. Appendices show full retained code, with
  accepted/executed hashes distinguished from other candidates, failed checks
  and repair feedback. Duplicate code is indexed but printed once. Repeated
  passing details and large nested lists/maps are summarized explicitly.
- FINAL_RUN_REPORT.json: complete collected records, including full retained code,
  raw selected validation/repair reports and input hashes. It complements the PDF;
  no LLM summarizes or regenerates mathematical/programming content.
- summary.csv, assignments.csv, access_routes.csv, vehicle_allocations.csv and
  code_index.csv, attempt_summary.csv and solver_details.csv: full-precision machine-readable results.
- REPORT_MANIFEST.json: input/output hashes, renderer identity, compilation status
  and confirmation that original run inputs were unchanged.
- TeX/text sources and compile.log for presentation troubleshooting.

## Cost and assignment interpretation

Access cost is recomputed from selected access-route coefficients. Inter-hub cost
is recomputed from allocated compatible vehicles times their grounded route cost.
Truck/trailer/rail (freight_train) costs partition that inter-hub subtotal; they
are not added to it a second time. Other vehicle IDs retain their own totals.
The recomputed components are compared with the saved objective and available
objective breakdown. Mismatch is FAIL; missing coefficients/payloads are N/A,
not zero. Units follow the recorded dataset; no currency conversion is assumed.

City assignments are derived from selected access-route membership and their
hub-specific route pools, with selected hubs serving themselves. Conflicts are
shown as unresolved. Names are taken from saved grounded node metadata; when
names are absent, dataset IDs remain visible. No road/rail geometry is invented.

Recorded solver OPTIMAL is reported with configured tolerances, incumbent/bound
and achieved gap where available. Report generation does not independently
certify a globally exact optimum, rerun numerical validation or solve a model.
Missing historical payloads/candidate files remain explicitly unavailable.
Reports can only display artifacts actually retained in the run.

The approved formulation dossier and decisions stay unchanged. Reports are stored
separately, make no new approval and do not enter published campaign counts.
Keep local outputs private when prompts or generated programs contain private
research inputs. Credential-shaped JSON fields are redacted in displayed
records; environment files and raw invocation logs are not collected.

## Installation into an existing r6 or r7 release

Extract HLRD_SAFE_r8_Report_Refinements_Update, then run its installer:

```sh
python3.12 /path/to/HLRD_SAFE_r8_Report_Refinements_Update/INSTALL_REPORT_REFINEMENTS_54296.py --target /path/to/HLRD-SAFE-5.42.96
```

Only the integration launcher, report module, qualification exporter and this documentation are installed.
Existing files are checked and backed up; unexpected local modifications stop
installation. Engines, setup qualifications, decisions and results are untouched.
No setup rerun or new paid experiment is needed. The existing PDF image includes
the reporting dependencies; Docker CI exercises real report compilation.

## Focused r8 refinements

An attempt-summary table near the front reports initial verification/generation,
recorded formulation/code repairs, targeted failed checks, recorded repair
progress, acceptance/rejection and candidate/accepted code SHA-256 identities.
The table does not infer unrecorded source changes. Source availability is
separate from a recorded hash. Complete histories and raw appendices remain.

Solver labels distinguish recorded workflow runtime (seconds) from native solver
runtime (seconds). Relative solver gap fractions are converted to percentages
for the readable comparison: for example 0.009985458 becomes 0.9985 percent,
against a configured 0.01 fraction = 1 percent. Raw fractions remain available
and solver gap is distinct from reference-objective deviation.

Future export-qualification archives now retain saved candidate and materialized
*_generated_solver.py files, associated candidate maps/manifests, repair records,
progress/diff records and existing container_result.json primal payloads.
References to available run-local source files are included even when a naming
variant is used. Each run's candidate_source_inventory lists exact available
paths/hashes and missing referenced source paths. No candidate is regenerated,
no run is reclassified, and earlier exports are not rewritten. If original
candidate files still exist locally, export them again after this update. If
they are absent, the missing status remains explicit; do not rerun an experiment
to fill historical evidence gaps.

## Verified expanded export and PDF page references - r8.1

The inspected r8 export (SHA-256
62a80e99187b3b4fd648782d3a55614c4bcba19e040bd404dfd723d0b03841d1)
contains 360 indexed files and 44 retained source files across eight runs, with
zero missing referenced sources. The six candidate/materialized files omitted
by the earlier exporter and their associated maps match the pre-existing repair
identities. Existing result/state/context files remain unchanged. This verifies
retention and hash bindings; rejected candidates are not newly accepted or run.
See reproducibility/qualification/report_export_r8_20261127_audit.json.

PDF compilation now uses three passes. A contents section can grow after the
first pass; the extra pass stabilizes its displayed page numbers. The supplied
r8 PDF is preserved unchanged; the fix applies to newly generated reports.
The installer accepts existing r6/r7/r8 source versions and retains backups.
Only reporting needs regenerating; no experiment or qualification rerun is
required, and the now-complete evidence need not be exported again for this fix.
