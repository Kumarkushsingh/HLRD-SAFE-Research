# CAB-10 out-of-sample experiment (isolated branch)

**Status: offline data/specification staging; not yet qualified for live execution.**
This is an additive integration layer. Do not merge it into the paper reproduction
branch. The original MH sources, archived engine groups, prompts, releases,
results, approval gates, verifiers, code generators, and solver settings are unchanged.

## Local inputs and staging

Use the user's existing `HLRD_CAB10_unified` folder containing the 10-city
input CSVs, selection hashes, 72 saved reference solves, run manifest and frozen
disruption manifest. No new dataset selection or reference solve occurs here.
Keep the CAB files, reference outcomes and staged outputs outside version control.
Do not publish them inadvertently.

From the root of this branch, on the Mac:

```bash
python3 experiments/cab10_oos/prepare.py \
  --cab ../HLRD_CAB10_unified \
  --output ../cab10_oos_staged
```

This verifies input hashes, the entire recorded reference source manifest, case
controls, 72 reference-qualified outcomes, the frozen failed-hub/blocked-link
targets, and 162 unique paired experiment cells. It copies the selected inputs,
writes a separate private reference registry, schedule and status.
It never overwrites an existing output directory, invokes a provider, or runs
Gurobi. The reference setting is the existing 3,600 s run (recorded gap tolerance
1%). Candidate settings remain 600 s, 1% gap, four threads, OutputFlag 1.
A reference's `OPTIMAL` status is relative to its configured tolerance;
do not call a nonzero-gap incumbent a proved exact optimum.

The schedule includes 18 profiles × standard / hub failure / route blockage ×
M0 / M1 / M2, one repetition. Relaxed-normal is a reference and disruption
denominator, not an extra LLM evaluation. The frozen target procedure uses the
most assigned hub and directed route exposure followed by bidirectional closure.
CAB1 uses the same directed exposure rule as CAB2–18; the earlier MH1 historical
exception used canonical undirected exposure. Do not change or reselect targets
after seeing LLM results.

## Archived template adaptation

The existing `reviewer.py fetch-evidence` command restores the archived
`published-evidence.zip` asset with its expected SHA-256. Alternatively extract
the complete v0.1.1 release archive and use its evidence file. Do not modify
the archived evidence or run a historical campaign.

Once the verified asset is present, prepare a *new* output directory:

```bash
python3 experiments/cab10_oos/prepare.py \
  --cab ../HLRD_CAB10_unified \
  --output ../cab10_oos_draft \
  --with-templates
```

This reads the actual M0, M1 and M2 archived experiment plans through the
existing evidence verification function, validates the original per-system
configuration, solver and repair budgets, and adapts only the profile, data
paths, prompt dataset/target text, scenario payload and instance-specific
metadata. It refuses unknown schema/prompt/policy variants rather than guessing.
The original common formulation and control contracts, model/temperature/provider
settings and repair settings are retained. References and historical execution
authorizations are not supplied to the model or carried forward. Private reference
registry data are separate from the drafts. The drafts intentionally use an invalid
live evidence mode and are explicitly not authorized for execution.

Regression test using the committed historical M2 controller-linkage evidence:

```bash
python3 experiments/cab10_oos/test_prepare.py \
  --cab ../HLRD_CAB10_unified \
  --controller-zip evidence/phase1_completion/controller_linkage/controller_linkage_evidence.zip
```

## Remaining qualification before first paid call

1. Restore/inspect all three exact archived engines; validate every actual M0/M1/M2
   template, all input path/manifest requirements and reference-oracle schema.
2. Build native CAB grounding for all 54 cells using the unchanged engines;
   verify identical controls, OD scaling, access policy, route pools, failed
   hub removal, bidirectional closure and health of native solver context.
   Compare with the locally saved CAB reference pools, not MH reference hashes.
3. Bind CAB references using the native registry/oracle contract, without exposing
   reference objectives/solutions to prompts. Validate native run-spec and
   qualification identities; do not reuse MH authorizations or reference bindings.
4. Qualify the Mac/Docker/named-host-license backend and execute fresh
   standard/hub failure/route blockage smoke tests for each system. Retain real
   M2 human approval/revision and all existing acceptance gates. No fallback to
   modified verifier or deterministic code generation.
5. Only then authorize the full campaign, keep outputs separate, and compare
   validated-feasible yield, repairs, runtime and reference-incumbent deviation
   with the published MH study. Report any bound uncertainty independently.

**Do not use the historical `reviewer.py run --profile MH...` command for CAB.**
It resolves a Maharashtra plan, not the staged CAB dataset. This branch is not
yet a live launch path; no CAB M0/M1/M2 result has been generated.
