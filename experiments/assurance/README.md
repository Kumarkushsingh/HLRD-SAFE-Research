# Verification and Firewall Evaluation

These offline studies evaluate mathematical-formulation checks and preapproval outbound filtering. They are separate from the main M0/M1/M2 campaign.

## Mathematical Verifier Benchmark

Table S2 reports the development and designated evaluation results.

| Evaluation outcome | Development (MH1) | Designated evaluation (MH2, MH17) | Total |
|---|---:|---:|---:|
| Defective formulations | 18 | 36 | 54 |
| Defective formulations rejected | 18 | 36 | 54 |
| Defective formulations accepted | 0 | 0 | 0 |
| Valid alternative representations | 9 | 18 | 27 |
| Valid alternatives accepted | 9 | 18 | 27 |
| Valid alternatives falsely rejected | 0 | 0 | 0 |
| Valid controls | 3 | 6 | 9 |
| Valid controls accepted | 3 | 6 | 9 |
| Processing errors | 0 | 0 | 0 |
| Evaluated coverage | 30/30 | 60/60 | 90/90 |
| Classification agreement (%) | 100.0 | 100.0 | 100.0 |

The nine profile–scenario contexts each contain six defective formulations, three valid alternatives and one valid control. Agreement is measured against the benchmark reference labels; it is not a universal mathematical-validity guarantee.

### Fixture Provenance

The [lineage record](verifier_lineage.json) identifies the benchmark preserved as
5.42.47 and its exact manifest SHA-256:
`eeb7d0530d4c1a3b85a334f1763c324516d130a7bdf13fb9d204603ad013d89c`.
Seven retained copies in the later 5.42.61–64 qualification lineage and the
current decompressed [fixture manifest](verifier_manifest.json.gz) are
byte-identical. The [separate review record](verifier_review.json), prepared on
8 November 2026, cites that manifest; all 90 candidate hashes and expected labels
match. It records an AI-assisted reference-relative structural comparison and
researcher-reported professor review, not a newly authenticated independent
review decision.

These records establish fixed fixture identities, labels and split assignments
through the recorded later updates. They do not establish that the evaluation
fixtures were unseen throughout earlier checker development. Agreement on these
constructed fixtures also does not guarantee acceptance of every fresh LLM
representation; generated candidates can fail the representation or rendering
contract even when the underlying relation is mathematically valid.

## Equation Firewall Evaluation

The firewall suite contains 36 fixtures across three preapproval outbound channels: 18 contaminated fixtures and 18 matched clean fixtures. All contaminated fixtures are blocked and all clean fixtures pass.

Table S3 reports filtering outcomes across the three preapproval outbound channels.

| Evaluation outcome | Initial generation | Automatic repair | Human-guided repair | Total |
|---|---:|---:|---:|---:|
| Contaminated fixtures | 6 | 6 | 6 | 18 |
| Contaminated payloads blocked | 6 | 6 | 6 | 18 |
| Contaminated payloads transmitted | 0 | 0 | 0 | 0 |
| Matched clean fixtures | 6 | 6 | 6 | 18 |
| Clean payloads recorded by transport stub | 6 | 6 | 6 | 18 |
| Clean payloads falsely blocked | 0 | 0 | 0 | 0 |
| Processing errors | 0 | 0 | 0 | 0 |
| Correct outcomes | 12/12 | 12/12 | 12/12 | 36/36 |
| Correct outcome rate (%) | 100.0 | 100.0 | 100.0 | 100.0 |

The six contamination types are the private reference expression tree, private checker implementation, private diagnostic attachment, reference objective, reference hub selections and canonical equation. A local transport stub records outbound payloads. A contaminated fixture counts as blocked only if the payload is stopped without a processing error.

## Run the Checks

Make the [pinned evidence asset](../../docs/REPRODUCIBILITY.md#replay-published-evidence) available, then run from the repository root:

```sh
python reviewer.py setup --system M2 --offline
python reviewer.py assurance
```

No Docker, solver licence or API key is required. The command uses the preserved evaluators, retains fixture identities and split definitions, and reports outcomes against the saved expectations. Fixture manifests are stored in this directory; exact input hashes are retained in the repository's input-provenance records.

[Experimental protocol](../../docs/DATA_AND_PROTOCOL.md) · [Paper reproduction](../../docs/PAPER_REPRODUCTION.md)
