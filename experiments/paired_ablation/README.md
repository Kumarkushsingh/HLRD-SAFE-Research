# Paired Formulation Ablation

This study compares verification, automatic repair and human review using 27 paired initial formulations from profiles MH2, MH9 and MH17. Five branches share each initial candidate, giving 135 dependent branch evaluations. Mathematical assessment and operational acceptance are reported separately.

## Results

| Branch | Intervention | Mathematically valid | Operationally accepted |
|---|---|---:|---:|
| A0 | Raw generation, no gate | 21/27 | 27/27 |
| A1 | Verification without repair | 21/27 | 0/27 |
| A2 | Up to two automatic repairs | 27/27 | 24/27 |
| A2+ | One additional automatic repair | 27/27 | 25/27 |
| A3 | Human review with at most one guided revision | 27/27 | 27/27 |

The initial assessments also identify three invalid and three representation-unresolved formulations. All 58 distinct artifact assessments are complete. A0 admission is not evidence of correctness. All terminal A2 candidates were assessed as mathematically valid; the observed human-review benefit concerned operational acceptance and representation barriers. Correction of residual mathematical defects was not evaluated.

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
