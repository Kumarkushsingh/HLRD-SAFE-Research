# Final Run Reports

A final report presents a completed experiment's outcome, network decisions, costs, solver details and repair history. Reports are generated from saved artifacts, without provider calls or optimization.

## Open a Report

```sh
python reviewer.py report --run-dir RUN_DIRECTORY --open
```

Each request creates a new output directory. PDF compilation uses the isolated Docker compiler prepared during setup. An optional `--pdf-engine local` uses an installed pdflatex compiler. If the viewer does not open, use the printed PDF path; omit `--open` on a headless machine.

## Report Contents

| Section | Contents |
|---|---|
| Experiment | Prompt, profile, scenario, parameters and units |
| Outcome | PASS/FAIL, verification and numerical-validation results |
| Network decisions | Selected hubs, city assignments, access routes and inter-hub vehicle allocations |
| Costs | Total, access, inter-hub and vehicle-type components, with reconciliation |
| Solver | Recorded status, limits, runtime, incumbent, bound and achieved gap |
| Formulation and code | Initial checks, repair attempts, human decisions and accepted/executed code identity |
| Appendices | Retained generated code, feedback, reports and provenance |

## Files

- `FINAL_RUN_REPORT.pdf`: readable report.
- `FINAL_RUN_REPORT.json`: collected records and full retained code.
- CSV exports: summary, assignments, access routes, vehicle allocations, code index, attempt summary and solver details.
- `REPORT_MANIFEST.json`: input/output hashes, renderer identity and compilation status.
- TeX/text and compiler logs: presentation source and diagnostics.

## Cost and Fleet Interpretation

Access cost is reconstructed from selected access-route coefficients. Inter-hub cost is reconstructed from allocated vehicle quantities multiplied by their grounded route costs. Truck, trailer and freight-train costs form the inter-hub subtotal and are not added twice. Fleet counts exclude access vehicles.

Components are checked against the saved objective and available breakdown. A mismatch is reported as FAIL; missing data are unavailable rather than zero. Dataset cost units are retained without an assumed currency conversion. City assignments are derived from saved route membership and hub endpoints; conflicts remain unresolved rather than being invented.

## Solver and Verification Scope

Workflow time and native solver time are reported separately. Achieved MIP gaps are shown alongside configured tolerances; they are distinct from reference-objective deviations. Recorded OPTIMAL status is subject to solver tolerances and is not a new exact-optimum proof.

A report cannot supply missing source files or measurements. Report generation does not rerun numerical validation or execute generated code. A reporting/compilation failure leaves the saved scientific outcome unchanged. The original formulation-review dossier and approvals remain separate.

[Evidence and interface history](provenance/REVIEWER_INTERFACE_HISTORY.md)

## Numerical Presentation

Human-readable result tables use one decimal place for costs, percentages and measured times. Counts and IDs remain integers. Solver settings and numerical tolerances retain the precision needed to state their exact values. CSV/JSON exports and verbatim evidence retain full precision; only presentation is rounded. See the [presentation convention](NUMERICAL_PRESENTATION.md).
