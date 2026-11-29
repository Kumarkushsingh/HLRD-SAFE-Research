# Framework Architecture

HLRD-SAFE separates request interpretation, formulation assurance, implementation
assurance and numerical validation. M0, M1 and M2 retain distinct policies and
historically identifiable source. The common reviewer interface does not replace
their recorded engines or backdate newer checks into historical campaigns.

| Stage | Responsibility |
|---|---|
| Request and context | Extract the problem intent, request clarification when needed, ground network data and align the request with supported controls |
| Formulation | Generate a candidate, apply semantic/structural checks and deterministic rendering, and perform bounded repairs |
| Human intervention in M2 | Collect scoped repair guidance or candidate-specific approval at the applicable boundary; clarification is separate from approval |
| Implementation | Generate code for the approved specification, verify it and apply bounded code repair |
| Execution and validation | Isolate model-building execution, invoke the qualified solver backend and independently check the saved numerical solution |
| Reporting | Retain evidence and produce case reports and scenario/system summaries |

The [protocol](DATA_AND_PROTOCOL.md) defines scenarios and system-specific budgets.
Scenario controls belong to the grounded request before formulation approval.
Changed or revised formulations require fresh verification and review.

## Repository Layers

The installed package under `src/hlrd_safe/` provides offline reproduction.
`reviewer.py` delegates fresh execution and human interactions to the reviewer
adapter. Historical source, result records and content-addressed evidence retain
their own identities; [provenance](provenance/README.md) explains those boundaries.

The submission package does not require a hosted website or authenticated
laboratory. Such platform work is outside its current execution qualification.
