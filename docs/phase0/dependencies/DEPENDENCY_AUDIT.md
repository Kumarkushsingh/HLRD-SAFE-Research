# Dependency audit

Original pyprojects are preserved alongside this file. They declare Python >=3.10 without install dependencies. The retained requirements.txt files are mostly unpinned. Consequently an editable install alone does not establish portable dependency closure.

Use the captured execution-specific lock in environment-manifest.json to identify the published M2 environment: it pins gurobipy 12.0.2, openai 2.13.0 and pydantic 2.12.5, among other dependencies. The reconstructed root requirements-experiment.lock.txt instead pins gurobipy 13.0.3, openai 3.6.0 and other newer versions. This conflict is a packaging issue to resolve explicitly in Phase 1; do not silently attribute the root lock to the historical experiment.

Core/offline, provider, solver, isolated-worker and development dependencies should become separately tested groups in the new package. No new lock file is supplied as if qualified. Docker/native licensing and live provider access were not exercised. This audit used trusted source validators on stored data and ASTs without executing generated solver programs.
