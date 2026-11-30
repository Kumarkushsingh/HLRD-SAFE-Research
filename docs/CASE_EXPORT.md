# Case-level evidence export

Inspect and export the evidence for one published experiment. The export
contains the selected case and its evidence in a single ZIP.

## Inspect one case

~~~bash
hlrd-safe show-results --system M2 --case-id rep1_m2_0001_mh1_standard_rep01
~~~

For the final M1 dataset (51/54 validated feasible), use the default view:

~~~bash
hlrd-safe show-results --system M1 --case-id <case-id>
~~~

The optional `--view original` flag is reserved for historical audits. It does
not introduce another primary system or change the default published dataset.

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
the final M1 dataset uses the actual selected execution for each case, including
three corrective executions whose earlier endpoints remain historical provenance. A missing prompt is declared; the exporter never borrows a prompt from
another run that merely shares the logical case ID.

The export is data-only. It does not execute archived code, contact a provider,
run an optimizer, or independently adjudicate mathematical validity or
optimality. verify-case-export checks the export inventory, CRCs, file sizes
and SHA-256 digests. It does not replace the full replay-evidence check against
the complete published evidence package.
