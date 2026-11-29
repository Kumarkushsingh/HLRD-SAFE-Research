# Development

Use an isolated environment: historical engines also use the `hlrd_safe` package
name and should not share an environment with the installable reproduction package.

From the repository root:

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
python scripts/verify_phase1_freeze.py --repository .
```

Tests requiring the full historical evidence asset or restored-engine dependencies
have additional prerequisites documented in the workflow files. Offline checks
make no paid provider calls or campaign solver runs. Docker PDF compilation and
live backend qualification are separate checks.

| Directory | Responsibility |
|---|---|
| `src/hlrd_safe/` | Installed reproduction and evidence-inspection package |
| `reviewer96/` | Common reviewer interface and qualified-engine adapters |
| `scripts/` | Table exporters, identity checks and study commands |
| `experiments/` | Study entry pages, inputs and derived paper outputs |
| `tests/` | Package, interface and evidence regression checks |
| `configs/`, `prompts/` | Recorded policies, environments and prompts |
| `docker/` | Isolated workers and PDF renderer |
| `outputs/` | Ignored local results and regenerated files |

`src/hlrd_safe/_data/` mirrors selected canonical records so an installed wheel
can reproduce summaries away from a checkout. Do not remove these files without
updating package construction and testing a clean wheel installation.

Generate paper tables through the [documented exporters](../experiments/system_results/README.md).
Do not edit CSV, Markdown and LaTeX result views independently. Frozen scientific
bytes and approved documentation revisions remain checked by the freeze verifier.

## After the published release

`v0.1.0` and its release ZIPs are immutable submission artifacts. Maintained
`main` can contain later documentation corrections. CI validates later snapshots and retains audit/table artifacts without
rebuilding or republishing v0.1.0.

Use the ordinary freeze verifier for preserved baseline/documentation identities.
`--require-final` additionally requires the checkout to be exactly the published
tag; it is intentionally unsuitable for a later `main` commit. A future release
requires its own authorization and version metadata.
