# Paired-ablation source distribution bundle

## Release asset

The versioned source bundle has been attached to the existing
`v0.1.0-phase1-review` GitHub prerelease.

- ZIP: [HLRD_SAFE_PairedAblation_SourceBundle_v1.zip](https://github.com/Singhkrkush/HLRD-SAFE-Research/releases/download/v0.1.0-phase1-review/HLRD_SAFE_PairedAblation_SourceBundle_v1.zip)
- Checksum sidecar: [HLRD_SAFE_PairedAblation_SourceBundle_v1.zip.sha256](https://github.com/Singhkrkush/HLRD-SAFE-Research/releases/download/v0.1.0-phase1-review/HLRD_SAFE_PairedAblation_SourceBundle_v1.zip.sha256)
- Bundle size: 17,399,412 bytes
- Bundle SHA-256: `6b54b38038d3b3e1e25dec5fd7562a712a95f02dbbf8afc7f23343d3273433a9`
- GitHub Release API asset digest: `sha256:6b54b38038d3b3e1e25dec5fd7562a712a95f02dbbf8afc7f23343d3273433a9`
- ZIP asset ID: `777919065`; sidecar asset ID: `777919836`

The release API confirms that both named assets are attached to the intended
prerelease. The GitHub-computed SHA-256 digest for the ZIP exactly matches the
bundle digest above. The uploader reports that the sidecar's recorded checksum
also matches the ZIP. The sidecar itself is a separate 111-byte release asset.

## Included source archives

The bundle preserves the four distinct original source archives as byte
payloads under `archives/`; the original archives were not unpacked and
recompressed in place.

| Archive | Size (bytes) | File entries | SHA-256 |
|---|---:|---:|---|
| `HLRD-SAFE-paired-ablation.zip` | 11,896,062 | 2,444 | `9f573f8d6907a81717f9542ee7d5910779c1e5faf78b72383d6e0159b497bd59` |
| `HLRD_54295_ablation_source.zip` | 7,535,260 | 2,483 | `3ef00bb5087860e6d041e1637bef89fa6d8304c3ad4d918b5731566ecd76ad48` |
| `HLRD_paired_ablation_design.zip` | 10,067 | 4 | `12235bf77361b09b5d942f46d68f6a1bd76898d5c8e239bde7876b9c8dfb81b5` |
| `HLRD-SAFE-paired-ablation-source-guard-fix.zip` | 12,123 | 4 | `50b53555a46d92b998f149f89255e72398cd329c55a08d511627a2dd75fbaa55` |

The 2,444 launcher-archive entries include macOS metadata entries; the archive
contains 962 non-metadata payload files. The 2,483 engine-export entries are
all payload files. All four source archives passed SHA-256, byte-size, entry
count and ZIP CRC checks against the recovery report.

A second upload named `HLRD_54295_ablation_source(1).zip` was byte-identical
to the canonical engine archive (same SHA-256 and size), so the duplicate is
not stored twice in the bundle.

## Scope and limitations

The bundle is a distribution package for recovered source and study records.
It is not a new experiment run or solver replay. The 58 formulation assessments
were completed and imported separately into the Phase 1 repository, with sealed
records, raw-file hashes and formulation-bound branch verdicts. The three
representation-unresolved dispositions are completed outcomes. The author also
performed A3 review, and solver feasibility was not evaluated. See
[the current paired-ablation assessment audit](ABLATION_AUDIT.md).

## Existing prerelease assets

The two earlier assets on `v0.1.0-phase1-review` were also rechecked against
the published asset manifest using their matching local source copies:

| Existing release asset | Size (bytes) | SHA-256 | ZIP CRC |
|---|---:|---|---|
| `HLRD_SAFE_Phase1_Repository.zip` | 1,294,885 | `37a6d80cf2b9155be4a81ba384073c299b235d247558286d4424a52173a050e2` | PASS |
| `published-evidence.zip` | 151,168,689 | `1caea50a7a80efc763057517c2657dcc8f3ffcb0c3c2a80c742f6c8735711869` | PASS |

Both sizes and SHA-256 values match `artifacts/asset.json`; both local ZIP
copies pass CRC validation. The live release now lists these two assets and
the newly uploaded source bundle plus checksum sidecar.
