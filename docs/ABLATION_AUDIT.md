# Paired-ablation assessment evidence

## Current assessment status

**All 58 distinct formulation assessments are complete.** The three
`REPRESENTATION_UNRESOLVED` verdicts are completed assessment outcomes, not
pending reviews. The 58 unique formulation artifacts occur across 135 branch
evaluations grouped into 27 paired initial candidates; branch observations are
not independent.

Mathematical assessment and operational acceptance are separate outcomes:

| Branch | Mathematical validity | Invalid | Representation unresolved | Operational acceptance |
|---|---:|---:|---:|---:|
| A0 | 21/27 (77.8%) | 3 | 3 | 27/27 (100.0%)† |
| A1 | 21/27 (77.8%) | 3 | 3 | 0/27 (0.0%) |
| A2 | 27/27 (100.0%) | 0 | 0 | 24/27 (88.9%) |
| A2+ | 27/27 (100.0%) | 0 | 0 | 25/27 (92.6%) |
| A3 | 27/27 (100.0%) | 0 | 0 | 27/27 (100.0%) |

†A0 admits candidates without verification; admission does not establish
correctness. Percentages use all 27 candidates per branch.

Across the 27 initial formulations, mathematical assessment classified 21 as
valid, three as invalid and three as representation unresolved. Verification
blocked all initial candidates, including the 21 assessed as mathematically
valid, demonstrating that operational rejection also reflected representation
requirements. After up to two automatic repairs, all 27 terminal A2
formulations were assessed as mathematically valid, although three remained
operationally blocked. One additional automatic repair increased acceptance
from 24/27 to 25/27, whereas human review with at most one guided revision
achieved acceptance of 27/27. A3 comprised 24 approval-only reviews and three
representation-only revisions, resolving two cases that remained blocked in
A2+ and yielding a paired operational acceptance gain of 7.4 percentage
points. No residual mathematical defects requiring human correction were
identified in the reviewed A2 candidates; therefore, this study did not
evaluate HITL's ability to correct residual mathematical errors.

## Assessment independence and scope

Mathematical assessments were conducted by the author, who also performed A3
reviews. They are not independent assessments. Solver feasibility was not
evaluated in this study. The 135 branch evaluations share 27 initial draws and
must not be treated as 135 independent observations.

The earlier blinded assessment handoff documents the pre-assessment workflow
and is retained as historical provenance; it is superseded by the completed
assessment outcomes. The earlier source-recovery report's
`PENDING_58_ARTIFACTS` field is a historical snapshot of the state before
adjudication and is not the current status. The current aggregate results are
recorded in `results/published/ablation/mathematical_assessment_summary.json`
and `results/published/ablation/paired_comparisons.json`.

## Reproduction and provenance

The data-only commands remain:

```sh
hlrd-safe audit-ablation --repository .
hlrd-safe audit-ablation-source \
  --launcher-archive /path/to/HLRD-SAFE-paired-ablation.zip \
  --engine-archive /path/to/HLRD_54295_ablation_source.zip \
  --repository .
```

These checks validate archived bytes and recorded branch/assessment bindings;
they do not independently authenticate human authorship or establish
mathematical correctness beyond the supplied author assessments. Preserve the
original 535-record source audit and its hashes as a historical source-recovery
result rather than silently rewriting it.

## Usage limitation

The usage ledger remains incomplete: 1,280,027 measured terminal tokens are a
lower bound, while the conservative accounted amount is 1,567,617 against a
2,100,000 ceiling. The complete measured total remains unknown. Branch
cumulative tokens share inherited work and must not be summed as physical
expenditure.

## Earlier source recovery

The full launcher and engine export have since been uploaded and verified.
See [recovered-source audit](ABLATION_SOURCE_RECOVERY.md). The full source
bundle CI check verifies the 946 study files and 2,483 engine-export files,
without executing archived code or making provider or solver calls.


## Per-artifact evidence linkage

The completed study upload is integrated by formulation hash. The repository
and installed package both include all 58 assessment records. One rationale
in the current copies omits a process note, with the omission marked in the
record. The disposition, checklist, formulation identity and branch rows are
unchanged. The provenance manifest records the original ZIP and member path,
the original and revised digests, and the repository commit that contains the
[original sealed record](https://github.com/Singhkrkush/HLRD-SAFE-Research/blob/d4aa9820c2edecde42f65d0bdfaef8a8729d47cd/results/published/ablation/adjudications/0abd9e3e541361b586179a8fc338b669e04429ea0cc2c96b2d04fab815843165.json).
The original ZIP retains the contemporaneous record.

`adjudicated_branches.csv` preserves the completed upload's 135 rows. Each verdict
is checked against its formulation's sealed assessment. Every other field matches
the original pre-adjudication `branches.csv`; that original export remains
unchanged. Branch totals and the 52 valid / 3 invalid / 3 representation-unresolved
artifact totals are derived from these records and reconcile with Supplementary
Table S1. No individual verdict is inferred from aggregate counts.

`hlrd-safe audit-ablation --repository .` verifies both the historical assessment
export and the completed verdict-to-hash mapping. `reproduce-results` emits the
original operational CSV and the separate adjudicated CSV/assessment records.
These are recorded author assessments, not independent reassessment or evidence
of solver feasibility. All 58 assessments are complete, including the three
representation-unresolved outcomes.
