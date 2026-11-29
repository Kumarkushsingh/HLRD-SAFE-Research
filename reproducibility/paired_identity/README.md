# Paired Input and Reference Verification

Verify the 51 shared eligible M1–M2 cases used in the paired objective comparison:

```sh
python scripts/verify_paired_inputs.py --output outputs/paired-identity
```

Place the checksum-verified `published-evidence.zip` in `artifacts/` first (see
[Reviewer Guide](../../docs/REVIEWER_GUIDE.md)). The command needs Python only;
it makes no provider calls, executes no generated program and runs no optimizer.
Choose a new output directory.

The audit selects each final M1/M2 run by its canonical result hash and original
archive entry, follows the accepted container-result/code binding, and reads the
corresponding retained execution input. It verifies 102 contexts, exact input
byte equality within all 51 pairs, and benchmark identity against the frozen
reference registry. It checks profile controls, scenario, reference objective,
and any retained benchmark manifest. The historical canonicalizer normalizes
route identifiers and rounds numerical fields to 12 decimal places; the separate
pairwise input check compares unrounded raw bytes.

`AUDIT.json` and `pairs.csv` contain per-run input, code, container and benchmark
hashes. The eligible counts are 17 standard, 16 hub-failure and 18 route-blockage
pairs. Three M1 replacement executions retain their actual run identities.
M1 runs without validated feasible outcomes are excluded from objective pairing,
not from the 54-record VFMR denominator.

All 51 pairs pass. Seven reference bound/gap metadata flags remain; excluding
those pairs retains the existing 44-pair sensitivity analysis. Input identity
is not a new reference-optimality certificate, a reconstruction of original
blockage scoring flows, or completion of historical controller provenance.
The M2-only MH8 Standard reference discrepancy remains outside these 51 pairs.

## Preserved Inputs

`reference_registry.json` is a byte-identical recovered reference registry;
its SHA-256 matches the registry identity recorded in all 102 run specifications.
`benchmark_equivalence.py` is the unchanged, pure-stdlib canonicalizer whose
bytes are independently bound by the existing historical source catalog.
[PROVENANCE.json](PROVENANCE.json) records their original locations and hashes.
Neither file changes an archived implementation or experimental outcome.
