# Blinded mathematical assessment handoff

> **Historical handoff — superseded.** The 58 formulation assessments have
> since been completed. The three `REPRESENTATION_UNRESOLVED` outcomes are
> completed verdicts, not pending reviews. See
> [current paired-ablation assessment results](ABLATION_AUDIT.md) and
> [manuscript-ready Table S1 and text](PAIRED_ABLATION_MANUSCRIPT_TEXT.md).
> This file is retained to document the original blinded assessment procedure.

This handoff contains the 58 distinct, hash-named formulation artifacts and
their 58 matching blank assessment templates. It is materialized from the
pinned published-evidence asset by the repository's verification workflow.
The package intentionally excludes branch labels, operational acceptance
outcomes, A2/A3 review decisions and system-level result summaries.

## Original assessor instructions

1. Keep each formulation JSON unchanged. Its filename is the SHA-256 identity
   of the canonical formulation.
2. Complete only the matching *_assessment_template.json file. Preserve its
   filename and the artifact hash recorded in it.
3. Evaluate the mathematical formulation against its supplied problem context,
   not against any operational gate result or the system that generated it.
4. Use exactly one disposition: VALID, INVALID, REPRESENTATION_UNRESOLVED or
   NOT_EVALUABLE.
5. Give a specific rationale. Do not use operational acceptance or CVR alone
   as proof of mathematical validity.
6. Record assessor name, role, date, rationale and attestation. Declare
   independence from the A3 reviewer. The completed assessment campaign was
   author-conducted and not independent of A3 review.
7. Return completed templates without editing original formulation files and
   retain checksums for returned files.

## Interpretation boundary

This was a mathematical adjudication task, not a re-run of the experiment.
No model-provider calls, code generation or solver execution were required.
The 58 artifacts are distinct formulation hashes, not 58 independent initial
candidates; they belong to 27 paired initial-candidate sets.
