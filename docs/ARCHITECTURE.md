# Framework Architecture

HLRD-SAFE turns a freight-planning request and network data into a mathematical
formulation and solver code. In M2, deterministic checks and candidate-specific
human approval govern which formulation goes forward. The workflow executes
verified code in a controlled environment and independently validates the
numerical solution before reporting the result.

The author-supplied [framework figure](../figures/figure4_framework.pdf) provides
the four-phase overview used in the manuscript. Its [manifest](../figures/framework_manifest.json)
records the exact uploaded PDF; the detailed responsibilities follow below.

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
adapter. M0, M1 and M2 retain distinct policies and recorded engines. Historical
source, result records and content-addressed evidence retain their identities
under the policies in force when each campaign ran. See
[provenance](provenance/README.md) for the bindings.

The submission package does not require a hosted website or authenticated
laboratory. Such platform work is outside its current execution qualification.
