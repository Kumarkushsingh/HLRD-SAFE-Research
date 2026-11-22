# HLRD-SAFE Research

Portable offline scientific submission foundation, version 0.1.0. This is a new repository; the older Singhkrkush/HLRD-SAFE manual implementation is excluded.

| System | Validated feasible |
|---|---:|
| M0 — Standalone LLM | 0/54 |
| M1 — LLM + Verification & Repair | 51/54 |
| M2 — HLRD-SAFE | 54/54 |

The final M1 result incorporates three separately preserved S4 corrective executions. Earlier endpoints remain available only as historical audit records. M2 preserves 30 earlier successes plus 24 subsequent completions. **M2 also uses additional code-acceptance gates; the comparison does not isolate HITL alone.** The paired-ablation assessment is complete: 58 sealed author assessments are linked to 135 branch rows across 27 paired candidates. The completed dispositions are 52 VALID, 3 INVALID and 3 REPRESENTATION_UNRESOLVED. The author also performed A3 review, so these are not independent assessments; solver feasibility was not evaluated.

See [primary results](docs/PRIMARY_RESULTS.md) for the single final M1 reporting convention.

## Install and reproduce

Use a new virtual environment to avoid collision with historical packages also named hlrd_safe.

~~~bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell instead: .venv\Scripts\Activate.ps1
python -m pip install -e .
hlrd-safe doctor
hlrd-safe audit-adjudications
hlrd-safe show-results --system M1
hlrd-safe reproduce-results --output reproduced-results
python -m unittest discover -s tests -v
~~~

The commands above require no API key, Gurobi licence, Docker, historical release folder or runtime third-party dependency. Installation may fetch the declared setuptools build backend. uv.lock describes this new offline package, not the environment used for the published experiments.

## Inspect, export and verify a case

~~~bash
hlrd-safe show-results --system M2 --case-id rep1_m2_0001_mh1_standard_rep01
hlrd-safe export-case --system M2 --case-id rep1_m2_0001_mh1_standard_rep01 --output case-evidence.zip
hlrd-safe verify-case-export --archive case-evidence.zip
~~~

M1 defaults to its final reconciled result. Explicit --view original remains available on show-results and export-case for historical audits. Case exports are data-only and include the exact archived run directory, reporting record, policy/source metadata and a recorded first-request prompt only when bound to the exact run ID. They do not execute archived code or prove formulation validity or optimality. See docs/CASE_EXPORT.md.

## Verify full evidence

The portable download includes artifacts/published-evidence.zip. A Git checkout keeps this large asset outside Git history. If obtained separately, put the matching versioned asset in artifacts/; its expected SHA-256 and size are in artifacts/asset.json.

~~~bash
hlrd-safe replay-evidence --suite published
hlrd-safe materialize-historical --group M1_original_source --output restored-M1
~~~

replay-evidence checks all content-addressed bytes, result bindings, and native primal feasibility against the saved linear models. It **does not rerun the historical static acceptance or formulation-specific solution validators**, solve a model, or prove optimality. Those earlier checks and their scopes are preserved under docs/phase0/verification/. verify-evidence performs only byte/inventory checks. No archived generated Python is executed by this package.

Source inventories are in historical/. Exact files are stored once in the evidence asset, reducing repeated corrective-release copies. materialize-historical restores selected source or evidence groups into a new directory, preserving their bytes. Historical engines are not imported into the application namespace. The M0 source actually executed under 5.42.64, preserved through the selected 5.42.74 family; the directory label is not a rewritten execution identity.

## Reproduction levels

1. **Result regeneration:** CSV tables, descriptive SVG, and ablation exports from stored records.
2. **Evidence verification:** stored-byte integrity and coverage, with preserved Phase 0 replay reports.
3. **Fresh replication:** future qualified execution through historical adapters; not implemented by this offline foundation.

The generated figure is a new descriptive chart, not a claim to reproduce every typeset paper figure or layout. Result regeneration includes the immutable pre-assessment ablation export, the separate adjudicated branch CSV, all 58 original sealed assessment JSON files, and their archive provenance. The historical status.json remains a pre-adjudication snapshot; the completed mathematical_assessment_summary.json is the current assessment result. Original numeric values are retained in case-level CSVs. See docs/SYSTEMS_AND_PROVENANCE.md, docs/QUALIFICATIONS.md, historical/SOURCE_MAP.md, docs/REPRODUCIBILITY.md and docs/PHASE_1_STATUS.md.

No website or authenticated laboratory is included in Phase 1.

Paired-ablation assessment checks and the small launcher-source collection
command are documented in [Ablation audit and source recovery](docs/ABLATION_AUDIT.md).

The [recovered ablation source audit](docs/ABLATION_SOURCE_RECOVERY.md) documents
the original launcher, 434-file engine freeze and full-study provenance checks.
