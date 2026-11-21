# Published evidence import point

The canonical Phase 0 audit bundle must be unpacked and mapped here before any published result data is committed.

Expected result views:

- M0: 54 cases; 0 validated feasible.
- M1 original: 54 cases; 48 validated feasible.
- M1 S4 reconciled: 54 case-level original view plus three separately preserved corrective executions; reconciled headline 51/54.
- M2: 54 validated feasible; provenance must distinguish 30 carried results from 24 later completions.

Do not create synthetic case-level rows from these aggregate counts. Preserve the source records and their original identifiers.

The final import should include a manifest with relative paths and SHA-256 hashes. The two generated packaging metadata differences, intermediate M2 checkpoint timing, and incomplete historical controller linkage must be documented in the provenance notes.
