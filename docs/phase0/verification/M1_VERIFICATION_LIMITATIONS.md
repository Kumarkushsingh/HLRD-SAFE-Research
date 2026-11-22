# Historical acceptance limitation

Fresh offline reproduction using the saved MH11 Hub Failure program confirms that 5.42.76 accepts both (1) capacity multiplied by two immediately before its constraint and (2) the constraint placed under if False. The unchanged program passes. The same altered strings are rejected by the 5.42.95 acceptance implementation.

All 51 retained final M1 candidates pass both replayed acceptance paths after deterministic traceability materialization, with their executable ASTs unchanged. This does not imply that required markers were present originally, that the retrospective gate suite ran online during original M1, or that the original MH11 implementation had either deliberate defect.

See M1_saved_candidates_and_controls_54276.json and M1_saved_candidates_and_controls_54295.json. No generated Python was imported or executed, and no solver was run. Preserve this distinction in the submission documentation.
