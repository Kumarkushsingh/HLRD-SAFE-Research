# Paired-ablation source distribution bundle

## Release asset preparation

A versioned distribution bundle was assembled from the four recovered source
archives. The original archive bytes are preserved inside the bundle under
`archives/`; no source archive was unpacked and recompressed in place.

Bundle filename: `HLRD_SAFE_PairedAblation_SourceBundle_v1.zip`

- Size: 17,399,412 bytes
- SHA-256: `6b54b38038d3b3e1e25dec5fd7562a712a95f02dbbf8afc7f23343d3273433a9`
- Bundle ZIP CRC check: PASS

## Included source archives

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
It is not a new experiment run, a solver replay, or a mathematical adjudication.
The 58 distinct formulation artifacts remain pending mathematical adjudication.
The recorded operational approvals and representation revisions are not
substitutes for those adjudications.

The bundle and sidecar checksum were generated and verified in the working
environment. **The GitHub Release asset upload remains pending**; this
repository commit records the exact package identity and upload checklist,
not a completed release upload.

After attaching the ZIP to the intended GitHub Release, verify the downloaded
asset against the SHA-256 above (or the accompanying `.sha256` sidecar) and
record the final release asset URL in the release notes.


## Existing prerelease assets rechecked

The two assets already attached to release `v0.1.0-phase1-review` were
also rechecked against the repository's published asset manifest using the
matching local source copies:

| Existing release asset | Size (bytes) | SHA-256 | ZIP CRC |
|---|---:|---|---|
| `HLRD_SAFE_Phase1_Repository.zip` | 1,294,885 | `37a6d80cf2b9155be4a81ba384073c299b235d247558286d4424a52173a050e2` | PASS |
| `published-evidence.zip` | 151,168,689 | `1caea50a7a80efc763057517c2657dcc8f3ffcb0c3c2a80c742f6c8735711869` | PASS |

Both sizes and SHA-256 values match `artifacts/asset.json`; both local ZIP
copies pass CRC validation. The live GitHub release currently lists these two
assets. The new paired-ablation source bundle is not yet attached.
