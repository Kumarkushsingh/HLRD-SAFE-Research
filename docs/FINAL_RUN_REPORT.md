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
