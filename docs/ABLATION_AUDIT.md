# Paired-ablation assessment evidence

**Update:** The full launcher and engine export have since been uploaded and
verified. See [recovered-source audit](ABLATION_SOURCE_RECOVERY.md). The limitations
below describe the smaller assessment export by itself.

Run after installing the package and downloading the pinned published evidence
asset to `artifacts/published-evidence.zip`:

```sh
hlrd-safe audit-ablation --repository .
```

This data-only command verifies the pinned asset hash and the 119 assessment
files against the evidence catalogue. It recomputes all 58 formulation hashes,
checks 27 complete five-branch paired units, A0/A1 initial identity, recorded
initial bindings, A2+/A3 parent-digest agreement, recorded repair budgets and
summary consistency. It executes no historical code, provider call or solver.
It validates the frozen unadjudicated export, not arbitrary future study formats.

The supplied export passes these checks. Recorded operational acceptance is
A0 27/27 (ungated), A1 0/27, A2 24/27, A2+ 25/27 and A3 27/27. These are **not
mathematical-validity counts**. All 58 formulation artifacts remain unadjudicated;
the paired units are 27 initial candidates, not 135 independent observations.
Token usage is incomplete: 1,280,027 measured terminal tokens are a lower bound,
and the complete measured total remains unknown.

The A2+/A3 parent field records an endpoint/state digest. It is not the A2
formulation digest. Agreement between the two fork records can be checked, but
the assessment export lacks the parent-state bytes needed to rederive it.

## Earlier source-recovery gap (now supplied)

Available file searches returned the assessment archive, not the separate
execution runner. Development history names these original archives:

- `HLRD_paired_ablation_design.zip`
- `HLRD_54295_ablation_source.zip`
- `HLRD-SAFE-paired-ablation-runner.zip`
- `HLRD-SAFE-paired-ablation-source-guard-fix.zip`

The later recovery audit verifies the supplied launcher and active-engine
identities; this earlier assessment-only package did not contain those bytes. The assessment artifacts do not establish runner-source
identity, actual review-event bindings or engine qualification. No runner has
been reconstructed from conversation descriptions, and the historical engine
source has not been changed.

## Small launcher-source collection

From a checkout of `phase-1/research-package`, on the machine holding the
original launcher:

```sh
python3 scripts/collect_ablation_source.py \
  --source "$HOME/Documents/HLRD-SAFE-paired-ablation" \
  --output "$HOME/Documents/HLRD_ablation_launcher_source.zip"
```

Upload that small ZIP for inspection. The collector reads the known launcher
entry points, design, engine-source inventory, protocol, qualification metadata,
`paired_ablation/*.py` and Python tests. It includes per-file sizes and SHA-256,
refuses symlinks and existing destinations, and changes no source files. It does
not traverse campaign outputs, collect licence files or `.env` files, or include
the historical engine tree. It is a targeted source collection, not proof of a
complete dependency closure. The original engine-source archive may still be
needed after the launcher inventory is inspected.

Check the collected files before sharing: source/configuration text is included
verbatim. The source collection does not execute the launcher or make API calls.
