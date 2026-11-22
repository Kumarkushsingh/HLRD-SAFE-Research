# Blinded mathematical assessment handoff

This handoff contains the 58 distinct, hash-named formulation artifacts and
their 58 matching blank assessment templates. It is materialized from the
pinned published-evidence asset by the repository's verification workflow.
The package intentionally excludes branch labels, operational acceptance
outcomes, A2/A3 review decisions and system-level result summaries.

## Assessor instructions

1. Keep each formulation JSON unchanged. Its filename is the SHA-256 identity
   of the canonical formulation.
2. Complete only the matching *_assessment_template.json file. Preserve its
   filename and the artifact hash recorded in it.
3. Evaluate the mathematical formulation against its supplied problem context,
   not against any operational gate result or the system that generated it.
4. Use exactly one disposition:
   - VALID: the formulation correctly represents the stated mathematical
     problem within the supplied scope.
   - INVALID: at least one mathematical or semantic requirement is violated.
   - REPRESENTATION_UNRESOLVED: the available formulation/context does not
     support a defensible validity decision.
   - NOT_EVALUABLE: required evidence is missing, corrupt or insufficient.
5. Give a specific rationale. For an invalid artifact, identify the affected
   variable, domain, objective, constraint or logical relationship and explain
   the defect. Where possible, provide a concise counterexample. Do not use
   operational acceptance or CVR alone as proof of mathematical validity.
6. Record assessor name, role, date, rationale and attestation in each completed
   template. Declare whether the assessor is independent of the A3 reviewer.
   If the same person performs both roles, state that independence is false.
7. Return the completed templates without editing the original formulation
   files. Retain a copy of this entire handoff and compute checksums for the
   returned files.

## Interpretation boundary

This is a mathematical adjudication task, not a re-run of the experiment.
No model-provider calls, code generation or solver execution are required.
The 58 artifacts are distinct formulation hashes, not 58 independent initial
candidates. They belong to the 27 paired initial-candidate sets.

Until completed and independently checked as appropriate, all 58
mathematical adjudications remain pending. The recorded 24 approval-only
reviews and three representation-only revisions are not mathematical
adjudications and must not be relabelled as such.
