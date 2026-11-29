# Reproduction guide

Installation and live execution are documented once in the
[reviewer guide](REVIEWER_GUIDE.md). This page covers the installed package's
offline outputs and evidence checks. The [paper map](PAPER_REPRODUCTION.md)
identifies table/figure-specific commands.

After installing the package in an isolated environment:

```sh
hlrd-safe doctor
hlrd-safe reproduce-results --output reproduced-results
```

These commands can run away from the source checkout because the wheel carries
the required summary data. Regeneration refuses an existing output directory.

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
normalized case record without printing the entire 54-case view. M1 defaults to
the final published dataset. `--view original` is an optional historical-audit
selection, not another primary system.

With the repository checkout and full evidence asset available, use
hlrd-safe export-case --system M2 --case-id <case-id> --output case.zip.
Then run hlrd-safe verify-case-export --archive case.zip. The case export is a
self-contained data-only packet containing that exact archived run directory,
the normalized result, policy/source metadata, and an exact-run prompt when
available. It does not execute archived code or establish mathematical
validity/optimality. See [Case inspection and export](CASE_EXPORT.md).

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
