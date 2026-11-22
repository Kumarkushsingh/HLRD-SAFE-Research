# Reproduction guide

Start with README installation in an isolated environment. Use hlrd-safe doctor
to validate embedded dataset coverage. show-results --cases emits the normalized
case records (full original JSON is retained in the evidence asset) and reporting
annotations as JSON. reproduce-results creates a new output directory and
refuses to overwrite a prior output.

For a wheel-based review, run python -m pip install . from the checkout, then
run hlrd-safe doctor and hlrd-safe reproduce-results from another directory.
The installed package includes the data needed by both commands.

The main output contains three 54-case CSVs (M0, final M1 and M2), a three-system
summary, scenario summary,
descriptive SVG, the immutable pre-assessment ablation export, the separate
adjudicated branch CSV, the completed summary, all 58 original sealed assessment
JSON files and the archive provenance. The copied ablation_status.json is the historical
pre-adjudication snapshot, not the current assessment status; the completed
summary is ablation_mathematical_assessment_summary.json. Repeating regeneration in
another new directory yields byte-identical files. No live experiments are
started and no historical outcomes are recalculated with newer policies.

The installed wheel also contains all 58 original sealed assessment JSON files
and the source-archive provenance. Run `hlrd-safe audit-adjudications` from
any working directory to verify their seals, raw-file hashes, 135 branch links
and aggregate counts without requiring the full historical evidence ZIP.
This package-only command checks the recorded source-ZIP identity and CRC
metadata; it does not reopen that original ZIP. The full `audit-ablation`
command in a source checkout additionally verifies the pinned evidence asset
and its archived assessment objects.

For full stored evidence, install the matching published-evidence.zip asset in
artifacts/. Run hlrd-safe replay-evidence --suite published; it verifies stored
bytes, binds normalized rows to their complete archived result JSON, binds
executed code/container/model digests and rechecks native rows, bounds,
integrality and objectives at tolerance 1e-5. It does not re-prove formulation
fidelity or optimality. Missing assets and digest mismatches are errors, never a
successful partial audit. Use --repository if invoking from outside a source
checkout with a wheel installation.

## Inspect and export one case

Use hlrd-safe show-results --system M2 --case-id <case-id> to inspect one
normalized case record without printing the entire 54-case view. For M1, add
--view original or --view reconciled to select the scientific reporting view.

With the repository checkout and full evidence asset available, use
hlrd-safe export-case --system M2 --case-id <case-id> --output case.zip.
Then run hlrd-safe verify-case-export --archive case.zip. The case export is a
self-contained data-only packet containing that exact archived run directory,
the normalized result, policy/source metadata, and an exact-run prompt when
available. It does not execute archived code or establish mathematical
validity/optimality. See docs/CASE_EXPORT.md.

Groups available for restoration are in evidence/manifests/catalog.json:
M0_source, M1_original_source, M1_S4_source, M2_source, each campaign,
recorded environments, and the ablation assessment. For example:

~~~bash
hlrd-safe materialize-historical --group M2_final --output restored-M2-evidence
~~~

Restoration does not rewrite absolute paths inside historical JSON. It restores
the original files into a new directory. Live use needs explicit adapters and
qualification; a new prompt would create a new experiment identity, never
replace published records.

The source-to-system entry points and original policies are documented in
historical/SOURCE_MAP.md, configs/systems/ and prompts/published/.

M1 is displayed once as LLM + Verification & Repair, using the final 51/54
dataset. The original M1 CSV is exported under `historical/` for provenance,
not as a second system in the main comparison. Explicit `--view original`
remains available for audits.
