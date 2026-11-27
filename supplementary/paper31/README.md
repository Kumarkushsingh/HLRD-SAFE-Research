# Saved supporting analyses for manuscript PDF (31)

These are byte-preserved files from four previously supplied author analysis archives. `manifest.json` records each archive and member hash. They are separate from primary M0/M1/M2 outcomes, original evidence archives and fresh reviewer qualification. MIT software licensing is not a blanket grant for these materials; see `docs/EVIDENCE_RIGHTS.md`. Publication/distribution decisions remain pending.

| Directory | Scope |
|---|---|
| `paired_objective/` | 162-cell native/reference audit, 51 shared pairs, seven reference flags and 44-pair sensitivity |
| `route_blockage/` | Later detailed target-selection audit, 89 complete-route flow aggregates, 204 scores, 18 profiles and 56 historical record observations |
| `route_blockage_previous/` | Earlier audit retained separately, including reference context hashes and unresolved raw-artifact locators |
| `matched_builders/` | Saved MH9/MH11 trial records, comparator source, worked-example plans and branch gate audit |

Some archived READMEs refer to older table numbers (for example A.11) or the former GitHub owner. They are preserved verbatim as historical analysis documentation. Use `docs/PAPER_REPRODUCTION.md` for PDF (31)'s current numbering and scope.

```sh
python scripts/reproduce_paper31.py --output paper31-support
```

This dependency-free command verifies imported member bytes, joins saved objective rows to canonical run IDs/result hashes, rechecks objective arithmetic, recomputes saved trial medians and blockage cost ratios, and exports Tables 10–13/A.14 data and new descriptive renderings for Figures 5–7. It never imports or executes the archived comparator or generated programs and never optimizes a model. It refuses to overwrite an output directory.

The command does not re-open every pair's grounded solver input, re-run source acceptance, re-solve the matched-builder models or independently validate the saved trial primals. FCVR aggregation uses the existing terminal percentage fields, not newly reconstructed atomic-check counts. The exact original blockage scoring solution remains unresolved; positive archived scoring flows must not be relabelled as the reported relaxed-normal solution.

`matched_builders/comparator.py` is archived research source, not part of this read-only reproduction command. Its historical execution loads generated source and solves through SciPy. Do not execute it as an ordinary offline evidence check or treat these uploads as a newly qualified local execution pathway.

Remaining gaps: complete deterministic cost-component/hub-failure reference packaging for Tables 8/9; MH3 demand-sensitivity records for Figure 8; exact publication artwork; repair-by-repair supplementary exporters. No new measurements have been generated here.
