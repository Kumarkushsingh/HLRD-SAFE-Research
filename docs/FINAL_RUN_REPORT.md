# Final Run Report - r7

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
  code_index.csv: full-precision machine-readable results.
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

## Installation into an existing r6 release

Extract HLRD_SAFE_r7_Final_Report_Update, then run its installer:

```sh
python3.12 /path/to/HLRD_SAFE_r7_Final_Report_Update/INSTALL_FINAL_REPORT_54296.py --target /path/to/HLRD-SAFE-5.42.96
```

Only the integration launcher, report module and this documentation are installed.
Existing files are checked and backed up; unexpected local modifications stop
installation. Engines, setup qualifications, decisions and results are untouched.
No setup rerun or new paid experiment is needed. The existing PDF image includes
the reporting dependencies; Docker CI exercises real report compilation.
