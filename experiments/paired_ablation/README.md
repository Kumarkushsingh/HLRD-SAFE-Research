# Paired Formulation Ablation

This study compares verification, automatic repair and human review using 27 paired initial formulations from profiles MH2, MH9 and MH17. Five branches share each initial candidate, giving 135 dependent branch evaluations. Mathematical assessment and operational acceptance are reported separately.

## Results

| Branch | Verification and intervention | Evaluations (n) | Mathematically valid, n (%) | Invalid, n | Representation unresolved, n | Accepted, n (%) |
|---|---|---:|---:|---:|---:|---:|
| A0 | Raw generation; no acceptance gate | 27 | 21 (77.8) | 3 | 3 | 27 (100.0) |
| A1 | Verification without repair | 27 | 21 (77.8) | 3 | 3 | 0 (0.0) |
| A2 | Verification with up to two automatic repairs | 27 | 27 (100.0) | 0 | 0 | 24 (88.9) |
| A2+ | Terminal A2 candidate with up to one additional automatic repair | 27 | 27 (100.0) | 0 | 0 | 25 (92.6) |
| A3 | Human review of terminal A2 history with at most one guided revision | 27 | 27 (100.0) | 0 | 0 | 27 (100.0) |

The initial assessments also identify three invalid and three representation-unresolved formulations. All 58 distinct artifact assessments are complete. A0 admission is not evidence of correctness. All terminal A2 candidates were assessed as mathematically valid; the observed human-review benefit concerned operational acceptance and representation barriers. No residual mathematical defects requiring human correction were identified in the reviewed A2 candidates. Therefore, correction of residual mathematical defects was not evaluated.

## Reproduce Results

```sh
python reviewer.py offline
hlrd-safe audit-adjudications
```

These commands reproduce retained summaries and verify assessment seals and branch links. With the full historical evidence asset available:

```sh
hlrd-safe audit-ablation --repository .
```

See [assessment evidence](../../docs/ABLATION_AUDIT.md) for exact counts, source bindings and the separate recovered source bundle.

## Interpretation and Scope

Assessments were conducted by the author, who also performed A3 review; they are not independent. The 135 branch rows share 27 initial draws and are not 135 independent observations. Solver feasibility was not evaluated. Token accounting remains incomplete; cumulative inherited branch usage must not be summed as physical expenditure.

The common reviewer package supports saved-evidence reproduction for this study. It does not provide a fresh paired-ablation execution command. [Source and provenance](../../docs/ABLATION_SOURCE_BUNDLE.md) document the separately retained implementation.
