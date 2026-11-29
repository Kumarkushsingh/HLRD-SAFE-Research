# HLRD-SAFE objective quality and paired analysis

The workbook-ready CSVs reproduce deviations from unrounded native Gurobi incumbents and the frozen reference registry. The candidate archive is the Phase 1 review evidence release. The reporting view is the pinned 162-cell provenance ledger, with M1's three S4 substitutions and M2's preserved continuation. Each validated case's benchmark manifest was matched to the corresponding registry entry. No new optimisation or provider calls were made.

- objective_quality_162_cells.csv includes each candidate's native incumbent, best bound, achieved gap, solver status and configured gap when a candidate was solved. It includes the reference incumbent, stored bound, stored achieved gap and certification labels, with audit flags. Empty candidate numeric fields mark unobserved quantities. M0 has zero eligible deviations, so its summary is N/A.
- matched_pairs_51.csv records both validated candidates against the shared reference for each eligible pair. The three M2-only cases were MH8 Standard, MH3 Hub Failure and MH8 Hub Failure.
- paired_summary.csv includes scenario mean and sample SD, mean and median of the paired changes, counts of material differences, and the 44-pair sensitivity analysis. The tolerance for descriptive agreement is 0.0001 percentage points. All calculations retain unrounded values.
- reference_bound_gap_flags.csv records the seven internally inconsistent reference entries. The archived certification labels are reproduced as recorded. Six bounds exceed the reference incumbent in a minimisation, and the seventh lies below the incumbent while the recorded gap is zero. The archived certifier overlays fresh source entries on reference templates, and the reference-entry writer omits bound and achieved-gap fields. The metadata may therefore reflect different runs. No unambiguous original native reference entry was available to replace these fields. The archived values are retained as evidence and flagged. The supplementary 44-pair view excludes those seven entries as a sensitivity analysis.
- manuscript_insertions.tex gives insertions for §§5.2, 5.3, 6.1 and 6.7. It keeps the original objective summaries and adds a paired table. The location of the supplementary certification note is marked.

All 105 validated campaign candidates had a saved incumbent, bound, and achieved gap. All recorded configurations use a 1% gap setting. The maximum achieved gap was 0.95931% for M1 and 0.99797% for M2. The bounds were taken from the exact native-result artifact linked to each accepted execution.

MH8 Standard is outside the shared eligible sample. Its validated M2 incumbent (16847.42140989207) is 0.00110449627 objective units below the registered reference incumbent and bound. The signed difference remains visible in the data, and the absolute percentage difference is retained in the original M2 descriptive view. Its registry result is internally consistent, so the discrepancy is distinct from the seven internally inconsistent route-blockage entries.

The matched HiGHS builder and worked-example evidence is separate. The builder comparison uses MH9 Standard and MH11 Standard under a shared recorder and backend. The planner example covers MH9 Route Blockage in the archived Gurobi campaign. Neither is pooled with this paired campaign objective analysis.

## Evidence

- [Pinned reporting ledger](https://github.com/Singhkrkush/HLRD-SAFE-Research/tree/d4aa9820c2edecde42f65d0bdfaef8a8729d47cd/supplementary/campaign-provenance/v1.0.0)
- [Phase 1 evidence review release](https://github.com/Singhkrkush/HLRD-SAFE-Research/releases/tag/v0.1.0-phase1-review)
- Frozen registry: bundled_inputs/5.42.74/authoritative/certified_confirmatory_reference_registry.json, SHA-256 cfecde225bd81ef8d8f1d92c4f37665e37159d3659d22967278654351c291e9b
- [Gurobi status codes](https://docs.gurobi.com/projects/optimizer/en/current/reference/numericcodes/statuscodes.html) and [MIPGap parameter](https://docs.gurobi.com/projects/optimizer/en/current/reference/parameters.html#parameter:MIPGap)
