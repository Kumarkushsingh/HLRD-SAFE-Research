# Supporting Analyses

These are byte-preserved files from four previously supplied author analysis archives. `manifest.json` records each archive and member hash. They are separate from primary M0/M1/M2 outcomes, original evidence archives and fresh reviewer qualification. MIT software licensing is not a blanket grant for these materials; see the [approved evidence terms](../../docs/EVIDENCE_RIGHTS.md). The fixed [v0.1.0 release](https://github.com/Kumarkushsingh/HLRD-SAFE-Research/releases/tag/v0.1.0) is published; archived source records retain their original identities.

| Directory | Scope |
|---|---|
| `paired_objective/` | 162-cell native/reference audit, 51 shared pairs, seven reference flags and 44-pair sensitivity |
| `route_blockage/` | Later detailed target-selection audit, 89 complete-route flow aggregates, 204 scores, 18 profiles and 56 historical record observations |
| `route_blockage_previous/` | Earlier audit retained separately, including reference context hashes and unresolved raw-artifact locators |
| `matched_builders/` | Saved MH9/MH11 trial records, comparator source, worked-example plans and branch gate audit |

Some archived READMEs refer to older table numbers (for example A.11) or the former GitHub owner. They are preserved verbatim as historical analysis documentation. Use the [paper reproduction map](../../docs/PAPER_REPRODUCTION.md) for current numbering and scope.

```sh
python scripts/reproduce_paper31.py --output paper31-support
```

This dependency-free command verifies imported member bytes, joins saved objective rows to canonical run IDs/result hashes, rechecks objective arithmetic, recomputes saved trial medians and blockage cost ratios, and exports Tables 10–13/A.14 data and new descriptive renderings for Figures 5–7. It never imports or executes the archived comparator or generated programs and never optimizes a model. It refuses to overwrite an output directory.

The command does not re-open every pair's grounded solver input, re-run source acceptance, re-solve the matched-builder models or independently validate the saved trial primals. FCVR aggregation uses the existing terminal percentage fields, not newly reconstructed atomic-check counts. The exact original blockage scoring solution remains unresolved; positive archived scoring flows must not be relabelled as the reported relaxed-normal solution.

`matched_builders/comparator.py` is archived research source, not part of this read-only reproduction command. Its historical execution loads generated source and solves through SciPy. Do not execute it as an ordinary offline evidence check or treat these uploads as a newly qualified local execution pathway.

## Related Reproduction Paths

This command's arithmetic-only scope is distinct from the newer checks:

- [System results](../../experiments/system_results/README.md) provide Tables 8–9, A.14 and S4–S10 exporters.
- [Demand sensitivity](../../experiments/demand_sensitivity/README.md) supplies the new five-point study and vector Figure 8.
- [Paired input/reference verification](../../reproducibility/paired_identity/README.md) checks the shared M1/M2 executed inputs and frozen references.
- The [figure index](../../figures/README.md) identifies canonical publication artwork; saved-data regeneration is not necessarily identical artwork.

The [coverage and limitations](../../docs/PAPER_REPRODUCTION.md#reproduction-coverage-and-limitations)
remain authoritative for reference qualifications, original blockage scoring-flow
provenance and fresh matched-builder execution. Preserved archive members are
unchanged; this landing page does not extend the arithmetic command's scope.
