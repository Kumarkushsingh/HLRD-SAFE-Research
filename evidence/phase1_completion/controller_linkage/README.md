# M2 Case-Level Controller Bindings

Original retained records now link M2 campaign cases **1–30** (MH1–MH10 under all
three scenarios) to the exact recorded main-runner and campaign-controller bytes.
This supersedes the earlier unresolved finding for these cases in
[`controller_audit.json`](../controller_audit.json), which remains unchanged as a
historical audit snapshot. Published outcomes and historical source bytes are
unchanged.

## Verify

From the repository root, using Python 3.10 or newer:

```sh
python scripts/verify_controller_linkage.py
```

No evidence download, external dependency, provider credential or solver is
required. To save a fresh case-level result to a new output file:

```sh
python scripts/verify_controller_linkage.py --output outputs/controller-linkage.json
```

## Verified coverage

| Check | Cases |
|---|---:|
| Original case specification linked to its authorized plan | 30/30 |
| Authorization linked to the source manifest and source qualification | 30/30 |
| Source-manifest file hash and recomputed source-tree identity match | 30/30 |
| Main-runner bytes match both the manifest and qualified source hash | 30/30 |
| Both campaign-control files match the authorized qualification hashes | 30/30 |
| All three controller files also appear directly in the source manifest | 10/30 |

For the other 20 cases, the source manifest binds the main runner; the
hash-linked, authorized source-qualification record additionally binds the two
campaign-control files. The verifier explicitly checks both routes instead of
assuming all historical manifests covered the same file set.

The proof archive contains **75 byte-identical objects**: original specifications,
authorized plans, authorizations, source manifests, source-qualification records
and controller sources. It was recovered from nested historical evidence packages
and project-data objects. Eight source archives were independently checked
against their supplied SHA-256 sidecars; their identities remain inside the proof.
The record paths and embedded version labels are preserved as original evidence.

`verification.json` is the recorded result. `controller_linkage_evidence.zip` is
the compact, checksum-pinned proof. The verifier reads these as data, checks the
exact inventory, hashes and case relationships, and never executes archived code.
Tampered source bytes, a different case's authorization, omitted cases and
unexpected archive members are rejected.

## Interpretation

This establishes the **retained-record source-binding chain** for the 30 cases.
It is not independent runtime attestation, proof of human identity, a fresh solver
run or a new mathematical validation. The previous limitation was incomplete
recovery/integration of these bindings; the original manifests and controller
objects were present inside nested evidence packages. No missing record was
invented or inferred from an archive's name alone.
