# Verification and Firewall Evaluation

These offline studies evaluate mathematical-formulation checks and preapproval outbound filtering. They are separate from the main M0/M1/M2 campaign.

## Mathematical Verifier Benchmark

Table S2 reports the development and designated held-out results.

| Evaluation outcome | Development (MH1) | Held-out (MH2, MH17) | Total |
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

## Equation Firewall Evaluation

The firewall suite contains 36 fixtures across three preapproval outbound channels: 18 contaminated fixtures and 18 matched clean fixtures. All contaminated fixtures are blocked and all clean fixtures pass. Transmission is evaluated using a local transport stub, rather than live provider calls.

## Run the Checks

With the required evidence asset available, prepare the M2 assurance dependencies:

```sh
python reviewer.py setup --system M2 --offline
python reviewer.py assurance
```

No Docker, solver licence or API key is required. The command uses the preserved evaluators, retains fixture identities and split definitions, and reports outcomes against the saved expectations. Fixture manifests are stored in this directory; exact input hashes are retained in the repository's input-provenance records.

[Experimental protocol](../../docs/DATA_AND_PROTOCOL.md) · [Paper reproduction](../../docs/PAPER_REPRODUCTION.md)Table S3 reports filtering outcomes across the three preapproval outbound channels.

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

The six contamination types are the private reference expression tree, private checker implementation, private diagnostic attachment, reference objective, reference hub selections and canonical equation. A local transport stub records outbound payloads; no live provider calls are made. Successful prevention requires blocking the contaminated payload without a processing error.

## Run the Checks

With the required evidence asset available, prepare the M2 assurance dependencies:

```sh
python reviewer.py setup --system M2 --offline
python reviewer.py assurance
```

No Docker, solver licence or API key is required. The command uses the preserved evaluators, retains fixture identities and split definitions, and reports outcomes against the saved expectations. Fixture manifests are stored in this directory; exact input hashes are retained in the repository's input-provenance records.

[Experimental protocol](../../docs/DATA_AND_PROTOCOL.md) · [Paper reproduction](../../docs/PAPER_REPRODUCTION.md)
