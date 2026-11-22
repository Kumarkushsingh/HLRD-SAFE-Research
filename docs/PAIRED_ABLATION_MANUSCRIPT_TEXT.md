# Paired formulation ablation — manuscript-ready reporting

## Supplementary Table S1

**Supplementary Table S1. Mathematical validity and operational acceptance in the paired formulation ablation.**

| Branch | Intervention | Evaluations | Mathematically valid, n (%) | Invalid, n | Representation unresolved, n | Operationally accepted, n (%) |
|---|---|---:|---:|---:|---:|---:|
| A0 | Raw generation; no acceptance gate | 27 | 21 (77.8) | 3 | 3 | 27 (100.0)† |
| A1 | Verification without repair | 27 | 21 (77.8) | 3 | 3 | 0 (0.0) |
| A2 | Verification with up to two automatic repairs | 27 | 27 (100.0) | 0 | 0 | 24 (88.9) |
| A2+ | Terminal A2 candidate with up to one additional automatic repair | 27 | 27 (100.0) | 0 | 0 | 25 (92.6) |
| A3 | Human review of terminal A2 history with at most one guided revision | 27 | 27 (100.0) | 0 | 0 | 27 (100.0) |

†A0 admits candidates without verification; admission does not establish correctness. Percentages use all 27 candidates per branch. The 135 evaluations share 27 initial draws and are dependent. Mathematical assessments were conducted by the author, who also performed A3 reviews; they are not independent assessments. Solver feasibility was not evaluated in this study.

## Supplementary results paragraph

Across the 27 initial formulations, mathematical assessment classified 21 as valid, three as invalid and three as representation unresolved. Verification blocked all initial candidates, including the 21 assessed as mathematically valid, demonstrating that operational rejection also reflected representation requirements. After up to two automatic repairs, all 27 terminal A2 formulations were assessed as mathematically valid, although three remained operationally blocked. One additional automatic repair increased acceptance from 24/27 to 25/27, whereas human review with at most one guided revision achieved acceptance of 27/27. A3 comprised 24 approval-only reviews and three representation-only revisions, resolving two cases that remained blocked in A2+ and yielding a paired operational acceptance gain of 7.4 percentage points. No residual mathematical defects requiring human correction were identified in the reviewed A2 candidates; therefore, this study did not evaluate HITL’s ability to correct residual mathematical errors.

## Main-paper results paragraph

In the paired formulation ablation, automatic repair corrected the three identified mathematical defects, and all terminal A2 formulations were assessed as mathematically valid. Operational acceptance nevertheless remained at 24/27, increasing to 25/27 with one additional automatic repair and 27/27 with human review. Human-guided revisions resolved representation barriers in three candidates, including two that remained blocked in A2+ (Supplementary Table S1). No residual mathematical defects requiring human correction were identified in the reviewed A2 candidates.

## Interpretation constraints

- Treat the 135 branch evaluations as dependent observations grouped into 27 paired initial candidates.
- Report 58 distinct formulation assessments as complete. The three `REPRESENTATION_UNRESOLVED` outcomes are completed verdicts, not pending reviews.
- State that the author performed mathematical assessment and A3 review; do not describe the assessment as independent.
- Do not infer solver feasibility; it was not evaluated.
- Keep operational acceptance distinct from mathematical validity. A0's 27/27 is ungated admission, not verified correctness.
- Preserve the incomplete token-usage ledger as a separate limitation.
