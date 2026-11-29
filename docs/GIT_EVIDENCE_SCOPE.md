# Git evidence scope

Git contains readable file/hash inventories and normalized result records. Full raw bytes are in the separately pinned evidence asset. Large original compressed audit inventories and complete compressed plans remain in the Phase 0 bundle or raw evidence asset, not in Git history.

The 19,766 logical inventory rows were schema-checked: each file entry contains a relative path, a SHA-256 digest, a byte count and, where applicable, its expected frozen digest/match flag. No source body, licence credential or API key is embedded in these file inventories.
