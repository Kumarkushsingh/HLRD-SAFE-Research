undefined
## Single published M1 dataset

The manifest's `source_relocations` moves the final M1 reporting file to
`results/published/M1/M1.jsonl` and the earlier export to
`historical/M1/M1_original.jsonl`. Both remain byte-identical to the original
inventory entries. The verifier permits only these exact source/destination
pairs, checks their full original identities, checks bytes at the new locations,
and rejects duplicate old paths. The original inventory and result hashes
are unchanged; no scientific data override is authorized.
