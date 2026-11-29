# Arc-Capacity Rendering

The captured constraint explicitly declares `pi in Pi` and `(a,b) in A(pi)`,
with `a` and `b` listed separately in its outer indices. The recorded capacity
inequality is `flow_on_arc(pi,a,b) <= sum_{v in V_pi} Q_v u_v_pi`.

The earlier representation normalizer recognised the equivalent condition
`(a,b) in arcs(pi)` but missed the public `A(pi)` spelling in this position.
The renderer therefore encountered bare `a` before it could display the
explicit tuple domain. This is a representation-recognition defect, not
missing mathematical information in the captured constraint.

## Correction and Scope

Newly prepared M2 engines recognise the exact ordered tuple condition
`(a,b) in A(pi)`, including whitespace and the public Unicode membership glyph.
The existing requirement ID, family, registered helper, exact relation,
coefficient/index and outer-scope proofs remain mandatory. The normalised
presentation uses `pi in Pi` and `(a,b) in A(pi)` as outer domains. The
inequality, expression AST and objective are unchanged. Missing domains,
reversed arcs, other routes, extra predicates and altered capacity expressions
are not admitted by this correction.

The small regression fixture is the constraint extracted from the supplied
terminal transcript. Its provenance records the transcript hash and run ID.
The full paused state and installed engine identity were not supplied. Full-
formulation regression uses this exact constraint in a separate saved
formulation fixture; it is not a replay of the complete live run.

## Existing and New Runs

The corrected M2 working engine has a new source identity,
`M2_route_copy_arc_scope_v2`. Prepare and qualify it with:

```sh
python3.12 reviewer.py setup --system M2
```

Setup performs backend qualification before new paid runs. It does not change
historical campaign records, repair budgets or solver limits. Existing M0/M1
engines are unchanged. Existing M2 working engines and their qualifications
are retained; the interface uses the engine revision recorded with each run.
Runs created before that field existed continue through the prior
`M2_route_copy_v1` pathway. New source is not silently substituted into an old
qualification, and an unknown engine revision is rejected.

The captured paused run is not automatically approved, migrated or rewritten.
It can continue under its existing qualification using the normal repair-
guidance path. The specific representation-only guidance is:

> In REQ_ARC_CAPACITY, write the outer indices as `pi in Pi` and `(a,b) in A(pi)`
> and remove the now-duplicate arc-membership condition. Preserve the existing
> expression AST, inequality, summation, coefficients and all other constraints.
> Rerun semantic, structural and rendering checks. Approval remains a later step.

This uses the existing human repair workflow and retains its actual attempt
history. It is not a claim that the original live pause has already completed.

## Offline Checks

```sh
PYTHONPATH=src python -m unittest discover -s tests -p test_reviewer96_arc_scope.py -v
```

With the pinned evidence asset present, the checks reproduce the captured
failure, verify the correction, exercise substantive negative controls and
compare rendering of all 54 retained M2 formulations before and after the
change. Other tests verify that review, resume, clarification and recovery
continue to resolve an existing run's original engine. They make no provider
calls, solver runs or human approvals.
