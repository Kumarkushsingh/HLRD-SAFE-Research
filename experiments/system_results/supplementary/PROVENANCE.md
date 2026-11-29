# Supplementary Table Verification

The exporter follows the final published M1 run identity for every row. The three corrective executions retain their own initial candidates and repair histories; earlier failed attempts are not spliced into those rows.

## Corrections to the Supplied Manuscript Tables

| Table | Case | Field | Supplied display | Verified display |
|---|---|---|---|---|
| S5 | MH12 Standard | Initial FCVR (%) | 3.33 | 6.67 |
| S5 | MH16 Route Blockage | Initial FCVR (%) | 8.20 | 1.64 |
| S5 | MH18 Standard | Initial FCVR (%) | 3.33 | 1.67 |
| S6 | MH12 Standard | Initial code validation | — | FAIL (3) |
| S6 | MH18 Standard | Initial code validation | — | FAIL (3) |

All 54 rows of S4 and S7 agree with the supplied manuscript at its displayed precision. The other S5–S6 cells agree; repair totals and accepted-candidate names are unchanged. No campaign result is reclassified. The machine-readable [comparison summary](manuscript_comparison.json) records the supplied text's identity and the five differences before presentation rounding.

## Verification Scope

The retained evidence supplies 54 M0 initial check reports, 117 M1 initial/repair check reports and 111 M1 code-validation reports. Required atomic-check IDs are unique, cover their frozen scenario profile and reproduce recorded counts/rates. Code counts are failed check families, not the number of diagnostic messages. A passing code-validation report can be followed by another repair after a downstream execution failure; MH2 Hub Failure and MH11 Standard retain that history.

Accepted validation-report payloads use the historical canonical JSON seal excluding their self-referential `candidate_identity` envelope. Full report files are independently checked against archive object hashes. Accepted code bytes are matched to both provenance and terminal execution bindings. Earlier run records, generated sources and checker policies are not modified or executed.

M0/M1 endpoint records are bound to the archived results. This exporter does not itself replay native primals; the existing `hlrd-safe replay-evidence --suite published --repository .` command provides that separate data-only check. FCVR reconstruction here covers the published M0 and M1 histories, not the M2 histories. Historical controller, reference and assessment qualifications remain in their existing records.
