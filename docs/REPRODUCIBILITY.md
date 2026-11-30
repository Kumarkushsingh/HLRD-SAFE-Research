# Reproduction Guide

Regenerate the published summaries, check the archived evidence or restore a
historical source group. For installation and live execution, see the
[reviewer guide](REVIEWER_GUIDE.md). The [paper reproduction map](PAPER_REPRODUCTION.md)
lists commands by table and figure.

## Regenerate published summaries

After installing the package in an isolated environment, run from any directory:

```sh
hlrd-safe doctor
hlrd-safe reproduce-results --output reproduced-results
```

Use a new output directory. Repeated regeneration produces byte-identical
outputs from the data packaged in the wheel, with no live execution or
reevaluation under newer policies.

- Three 54-case CSVs for M0, final M1 (51/54 validated feasible) and M2, plus
  system and scenario summaries and a descriptive SVG. The earlier M1 CSV is
  under `historical/` for audits and remains accessible through `--view original`.
- The immutable pre-assessment ablation export, the adjudicated branch CSV,
  `ablation_mathematical_assessment_summary.json`, and 58 original sealed
  assessments with source-archive provenance. The copied `ablation_status.json`
  records the historical pre-adjudication status.

## Audit the sealed assessments

Run `hlrd-safe audit-adjudications` from any directory. It verifies assessment
seals, raw-file hashes, 135 branch links, aggregate counts, and recorded
source-ZIP identity and CRC metadata using the wheel. To check the archived
assessment objects themselves, run `hlrd-safe audit-ablation` in a source
checkout with the pinned evidence asset.

## Replay published evidence

Place the matching `published-evidence.zip` in the checkout's `artifacts/`
directory. The complete reviewer bundle includes it. From a source-only checkout,
fetch and verify it with `python reviewer.py fetch-evidence`.

```sh
hlrd-safe replay-evidence --suite published
```

Replay binds normalized rows to their full archived results, verifies executed
code, container and model digests, and checks native rows, bounds, integrality
and objectives at tolerance `1e-5`. Missing assets or digest mismatches fail
the check. The scope is saved numerical feasibility and evidence integrity.
See the [paper coverage notes](PAPER_REPRODUCTION.md#reproduction-coverage-and-limitations)
for the formulation-fidelity and optimality limits. Use `--repository` to
point to the checkout when running from elsewhere.

## Inspect and export one case

Use `hlrd-safe show-results --system M2 --case-id <case-id>` to inspect a
normalized record. The [case export guide](CASE_EXPORT.md) provides the export
and verification commands for a self-contained packet with the exact archived
run, normalized result, policy and source metadata, and any available exact-run
prompt.

## Restore historical files

`evidence/manifests/catalog.json` lists restorable source, campaign, recorded
environment and ablation assessment groups. For example:

```sh
hlrd-safe materialize-historical --group M2_final --output restored-M2-evidence
```

Restoration writes the original files into a new directory and preserves absolute
paths recorded in historical JSON. Live use requires the appropriate adapter
and qualification. See the [historical source map](../historical/SOURCE_MAP.md),
`configs/systems/` and `prompts/published/` for entry points and original policies.
