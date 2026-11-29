# Published protocol imports

Actual campaign plans (including prompts, budgets, model and solver settings)
are preserved in `prompts/published/` and their exact byte identities are retained
in the content-addressed evidence catalogue. The normalized policy registry in
`configs/systems/` is read from those campaign plans, not generic example configs.
The historical source inventories identify separate implementations. The offline
CLI does not start live experiments. Fresh M0/M1/M2 execution uses `reviewer.py`
through the [Reviewer Guide](../../../docs/REVIEWER_GUIDE.md), with its documented
provider, solver and platform requirements.
