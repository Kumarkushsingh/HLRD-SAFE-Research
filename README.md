# HLRD-SAFE Research

A source-preserving research repository for the HLRD-SAFE study. The repository is being assembled in phases, beginning with an offline, reproducible Python package and a canonical evidence registry.

## Scientific systems

The published systems must remain distinct. Historical implementations and protocols are not to be silently replaced by the newest implementation.

| Evidence view | Recorded validated-feasible outcomes | Treatment |
|---|---:|---|
| M0 — Standalone LLM | 0/54 | Historical baseline; no verification or repair |
| M1 — Original | 48/54 | Original historical campaign |
| M1 — S4 reconciled | 51/54 | Original M1 plus three separately preserved corrective executions |
| M2 — HLRD-SAFE | 54/54 | Completed campaign; provenance distinguishes 30 carried results from 24 later completions |

These are audit-reported outcomes. The underlying case-level records and their provenance must be imported from the audited source archives before the repository can be treated as a complete evidence release.

## Scientific preservation rules

- Preserve original prompts, profiles, datasets, model settings, budgets, source identities and execution records.
- Keep M1 original and M1 S4-reconciled result views separate.
- Preserve M2 carried-result and later-completion provenance.
- Keep historical code as immutable archived bytes; do not rewrite it merely to fit the new package.
- Do not let M2 verification or repair policies leak into M0 or M1.
- Distinguish historical reproduction, offline replay, corrective continuation and fresh live experiments.
- Do not interpret operational acceptance as independent proof of mathematical validity.
- Do not attribute every M1–M2 difference solely to HITL: M2 also has additional acceptance gates.

## Phase 0 audit qualifications

The Phase 0 audit records three outstanding qualifications:

1. Two generated packaging metadata files differ from the recorded 5.42.95 source freeze; executable-source entries match.
2. The retained M2 checkpoint predates completion of case 54; final artifacts were verified separately.
3. Full historical M2 controller-source linkage and cross-platform live qualification remain incomplete.

These qualifications must remain visible in documentation and release notes.

## Phase 1 scope

The first deliverable is an installable Python package that can inspect the published evidence, verify integrity, and regenerate publication tables/figures offline. It must not require an LLM provider, Docker, or Gurobi merely to regenerate already-published results.

No fresh experiment is required for offline reproduction.

## Repository status

This repository is the new research repository. The pre-existing HLRD-SAFE repository is intentionally kept separate and is not modified by this project.

The audited source archives and evidence bundle have not yet been imported into this repository. Until that import and its checksum checks are complete, this repository is a bootstrap scaffold, not a complete reproduction release.

## Planned layout

```text
src/hlrd_safe/       Python package and CLI
configs/             Frozen published protocol metadata
historical/          Immutable historical source archives (added after verified import)
results/published/   Canonical case-level evidence and manifests
reproducibility/     Offline regeneration entry points
tests/               Package and evidence-integrity tests
docs/                Scientific provenance and qualification notes
```

## Development

The package targets Python 3.11 or newer. See `pyproject.toml` for installation and CLI entry points.

## License

A license has not yet been selected. Until one is added, no license to reuse or redistribute this repository's contents should be inferred.
