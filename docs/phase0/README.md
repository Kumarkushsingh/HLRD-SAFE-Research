# HLRD-SAFE Phase 0 audit bundle

Start with final_report/PHASE_0_SCIENTIFIC_SOURCE_AND_EVIDENCE_AUDIT.md and summary.json. Primary families are 5.42.74, 5.42.76 and reconstructed 5.42.95. Original 5.42.64/75/94 distributions are supporting source dependencies.

The original M1 campaign was recovered from the 5.42.74 **S4 lexical** archive, not the similarly numbered I4 archive. All input ZIPs remain unchanged.

Reports contain retrospective file hashes and explicitly identified recorded execution bindings. These are not third-party signatures or fresh optimization certificates. The last M2 checkpoint predates case 54 completion and is not resealed.

Scripts are included at the bundle root. They expect the archive paths used in the audit workspace; the original large ZIPs and extracted runtime are not included. The scripts are reproducible audit recipes given those inputs, not a standalone installation package. Run the main audit, binding replay, M1 replays, supplemental checks and recovered-M1 audit with their supplied input layout. Read the final report for additional checkpoint/source dependency checks.

No provider requests, generated-code execution or scientific solver runs occurred. No repository was accessed or modified.
