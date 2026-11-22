# Case-level evidence export

Phase 1 provides a reviewer-facing way to inspect and carry one published case
without extracting the complete historical archive.

## Inspect one case

~~~bash
hlrd-safe show-results --system M2 --case-id rep1_m2_0001_mh1_standard_rep01
~~~

For M1, choose the reporting view explicitly:

~~~bash
hlrd-safe show-results --system M1 --view original --case-id <case-id>
hlrd-safe show-results --system M1 --view reconciled --case-id <case-id>
~~~

## Export and verify one case

The repository checkout and the matching artifacts/published-evidence.zip
must be available. Use a new output path; existing files are never overwritten.

~~~bash
hlrd-safe export-case \
  --system M2 \
  --case-id rep1_m2_0001_mh1_standard_rep01 \
  --output case-evidence.zip

hlrd-safe verify-case-export --archive case-evidence.zip
~~~

The ZIP contains the normalized result record, exact archived run directory,
system policy descriptor, source map, and the recorded first-user-request prompt
when an exact run_id match exists. The case manifest separates the policy
source-group label from the actual archive groups containing the selected run;
this matters because M1 reconciled can select either an original M1 execution
or one of the separately recorded S4 corrective executions. M1 original and reconciled are separate
views. A missing prompt is declared; the exporter never borrows a prompt from
another run that merely shares the logical case ID.

The export is data-only. It does not execute archived code, contact a provider,
run an optimizer, or independently adjudicate mathematical validity or
optimality. verify-case-export checks the export inventory, CRCs, file sizes
and SHA-256 digests. It does not replace the full replay-evidence check against
the complete published evidence package.
