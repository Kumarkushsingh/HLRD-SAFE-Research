# Verification and Firewall Evaluation

These offline studies evaluate mathematical-formulation checks and preapproval outbound filtering. They are separate from the main M0/M1/M2 campaign.

## Mathematical Verifier Benchmark

The benchmark contains 90 fixtures: 30 development fixtures and 60 designated held-out fixtures. Recorded classification agrees with fixture labels on all 90: 54 defective formulations are rejected, while 27 alternative representations and nine valid controls are accepted.

Agreement applies to these fixtures; it is not a universal mathematical-validity guarantee. The development/held-out split remains part of the evaluation.

## Equation Firewall Evaluation

The firewall suite contains 36 fixtures across three preapproval outbound channels: 18 contaminated fixtures and 18 matched clean fixtures. All contaminated fixtures are blocked and all clean fixtures pass. Transmission is evaluated using a local transport stub, rather than live provider calls.

## Run the Checks

With the required evidence asset available, prepare the M2 assurance dependencies:

```sh
python reviewer.py setup --system M2 --offline
python reviewer.py assurance
```

No Docker, solver licence or API key is required. The command uses the preserved evaluators, retains fixture identities and split definitions, and reports outcomes against the saved expectations. Fixture manifests are stored in this directory; exact input hashes are retained in the repository's input-provenance records.

[Experimental protocol](../../docs/DATA_AND_PROTOCOL.md) · [Paper reproduction](../../docs/PAPER_REPRODUCTION.md)
