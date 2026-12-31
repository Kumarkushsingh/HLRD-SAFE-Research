# CAB-10 out-of-sample experiment (isolated branch)

**Status: native offline audit passed; Mac/Docker/licence/provider live qualification pending.**
This is an additive integration layer. Do not merge it into the paper reproduction
branch. No existing MH source, archived engine, prompt template, verifier,
repair agent, code generator, solver, release, result or approval gate has been
edited. All CAB outputs are local.

## Exact source policy

The CAB entry point restores the published `M0_source`, `M1_original_source`,
and `M2_source` source groups into `outputs/cab10_reviewer/engines/*_exact_archive`.
Each restored file is checked against the immutable archive manifest. The
CAB launcher selects these **byte-exact archived engines**, not the prospective
M1/M2 checker overlays normally added by the v0.1.1 reviewer interface.
The original reviewer setup, named-host licence qualification, Docker isolation,
human review, clarification, continuation and native case execution are reused.
Historic published cases include corrective and continuation releases; this new
campaign uses one frozen archived engine group per arm, as documented above, not
a mix of historical per-case versions.

The archived manual adapter has one hard-coded dataset label (`mh_10`).
A CAB-only process wrapper checks both input paths and hashes, delegates route
construction to the unchanged adapter, and binds the returned label to
`cab_10` **before** the unchanged native grounding certificate is built. No
numeric value, route, vehicle, checker, mathematical formulation or solver policy
is changed by this wrapper.

## 1. Prepare local inputs

Clone this branch in a new folder, or download this branch as a ZIP. Copy
`artifacts/published-evidence.zip` from the extracted v0.1.1 complete release
into the new copy's `artifacts/` directory. The original asset is SHA-256
verified. Alternatively use the original reviewer fetch-evidence command.

Use the existing local `HLRD_CAB10_unified` folder containing the 10-city
input CSVs, selection hashes, 72 saved reference solves, run manifest and frozen
disruption manifest. Do not upload them, API keys, licences or staged results
to GitHub. No new dataset selection or reference solve occurs here.

From the root of the branch on the Mac, with Python 3.12:

```bash
python3.12 experiments/cab10_oos/prepare.py \
  --cab ../HLRD_CAB10_unified \
  --output ../cab10_oos_stage \
  --with-templates
```

This verifies source hashes, the complete recorded reference source manifest,
case controls, 72 reference-qualified saved outcomes, frozen disruption targets,
162 paired cells and all 162 real archived templates. It writes a separate
private reference registry, schedule, input copies and non-executable draft
specs. It never overwrites an existing output directory, calls a provider or
runs Gurobi. Historical approvals, qualification and reference bindings are
not reused. The draft evidence mode deliberately prevents accidental live use.

## 2. Native offline preflight

If the Python environment already has the native import dependencies, this is
entirely offline. Otherwise run `cab_reviewer.py setup --system M0 --offline`
first; the existing reviewer installer creates an isolated Python 3.12 venv
and installs the release's locked dependencies (no paid provider call).

```bash
python3.12 experiments/cab10_oos/cab_reviewer.py preflight \
  --cab ../HLRD_CAB10_unified \
  --stage ../cab10_oos_stage
```

The preflight uses independent processes for the reference code and each
archived engine. For 54 cells per system it checks native shared-contract
identity, CAB-labelled grounding certificate, scaled demand, full access/hub
route signatures (path, capacity, cost, time, vehicle compatibility), solver-ready
context, benchmark manifest, reference objective coefficients, reference primal
validation, and the native private disruption-oracle loader. All three arms must
agree on each benchmark manifest. The report `native_preflight.json` binds
inputs, script hashes, exact engine byte identities and all audited cases.
If anything changes, prepare a fresh stage and preflight; never edit the report.

### Reference formulation difference (important)

The standalone exact IPHLRD reference uses **sum(f) >= sum(y)** in equation (8),
whereas the HLRD-SAFE post-solve residual validator requires equality. The
saved primal flows can therefore include surplus. The integration retains the original reference
and constructs a separate, deterministic equality witness by decreasing only
surplus nonnegative route flow per hub pair. This does not increase any
arc load, change OD allocations, access choices, hubs, vehicles or objective.
The original native validator must accept the witness and independent objective
recomputation must agree. Any other violation or flow shortfall fails closed.
Raw and witness hashes, original validation status and amount reduced are
recorded separately. This does not re-solve or claim a new exact optimality proof.

The relaxed-normal exposure diagnostic also checks *one* deterministic
surplus-trim witness. The local report lists any changed links. A change identifies sensitivity
to the reported reference-flow allocation, not a unique corrected link. The
original experimental targets are preserved, not silently reselected. Before
route-blockage live execution, the operator must explicitly accept retaining
the original frozen exposure targets. If a different target policy is chosen,
regenerate the reference disruption solves and freeze the new protocol before
any paid comparison. This is particularly important for manuscript claims.

The reference setting is the recorded 3,600 s run (1% gap tolerance).
Candidate settings remain TimeLimit=600 s, MIPGap=0.01, Threads=4, OutputFlag=1;
repair budgets remain M0 0/0/0, M1 2/0/3, M2 2/1/3.
A recorded reference `OPTIMAL` status is relative to configured tolerances;
do not treat a nonzero-gap incumbent as a proven exact optimum.

## 3. Mac-only live backend setup

With Docker Desktop running and a compatible named-user Gurobi host licence,
qualify each system using the original reviewer setup, now isolated under
`outputs/cab10_reviewer/`:

```bash
for system in M0 M1 M2; do
  python3.12 experiments/cab10_oos/cab_reviewer.py setup --system "$system" || break
done
```

The existing launcher builds and qualifies its isolated worker and asks for
the local licence. Never commit credentials or licence files. Setup and
preflight are not live framework experiments. If source, backend or licence
checks fail, stop rather than weakening any gate. The exact archived source
policy is deliberately limited to the Mac/POSIX workflow; no Windows live
qualification is claimed.

## 4. Fresh single-cell smoke tests, then campaign

Use the frozen model and provider. This is a fresh out-of-sample run, not a
replay or a historical MH run. Explicit `--live` is required; the native
reviewer performs its own backend and licence checks before requesting a key.

```bash
python3.12 experiments/cab10_oos/cab_reviewer.py run \
  --stage ../cab10_oos_stage --system M2 --profile CAB1 --scenario standard \
  --model gpt-5.6-terra --endpoint https://api.scalemax.pro/token/v1 --live
```

Repeat first for each arm and scenario, with `--system M0|M1|M2` and one of
`standard`, `hub_failure`, `route_blockage`. For route blockage, only if the
original exposure rule is accepted after reading the diagnostic, add
`--accept-frozen-exposure-targets`. No automatic target or model substitution.
The launch requires a passed native preflight for that exact stage, an unchanged
archival engine and the current reviewer backend qualification. The native
grounding/manifest and sanitized oracle are rechecked before the first paid call.
No reference objective, reference solution or reference hub set goes into the
model prompt.

At every M2 human boundary, substitute the actual CAB run directory printed
by the launcher:

```bash
python3.12 experiments/cab10_oos/cab_reviewer.py status --run-dir "$RUN"
python3.12 experiments/cab10_oos/cab_reviewer.py review --run-dir "$RUN" --open
python3.12 experiments/cab10_oos/cab_reviewer.py decide --run-dir "$RUN"
python3.12 experiments/cab10_oos/cab_reviewer.py resume --run-dir "$RUN" --live
```

Clarification, guidance and infrastructure recovery use the original
`clarify`, `feedback`, `recover` and `report` subcommands with the CAB
entry point; use their `--help` and state-specific instructions. Native text
may mention `reviewer.py`; **always use the CAB entry point instead**.
Never approve a formulation merely to complete a campaign. No automatic human
approval, silent retry, or duplicate cell: an existing cell blocks a new run.
A genuine infrastructure interruption should be inspected from its saved state.

Only after the nine smoke cells have been assessed should one run the
remaining 153 cells, via the same commands over CAB1–CAB18 and all three
systems/scenarios. There is no automatic unattended campaign or fabricated
result. Relaxed-normal is a reference and disruption denominator, not an extra
LLM evaluation (18 profiles × 3 systems × 3 scenarios = 162).

## 5. Scope of verification

The offline audit was run on the uploaded v0.1.1 complete archive and saved
CAB package. No provider call or Gurobi solve was made. Mac live licence,
Docker execution, generated model behavior and M2 human approval have not
been demonstrated in this environment. New CAB run results are not historical
paper results. Compare validated-feasible yield, repair counts, workflow
runtime and reference-incumbent deviation after real completion; distinguish
the achieved solver MIP gap from deviation from a reference incumbent.

**Do not use historical `reviewer.py run --profile MH...` for CAB.**

## 6. Experimental interruptions and implementation incidents

The archived clients already perform bounded provider-transport retries; those
are left unchanged. The original reviewer also has M2-only checkpoint recovery
for typed provider trouble, supported container-export licence expiry and
supported interrupted invocations. It snapshots evidence before continuation,
preserves repair budgets, and refuses terminal scientific failures or human
approval boundaries.

Inspect an interrupted run using the CAB-only recovery tool (no provider call):

```bash
python3.12 experiments/cab10_oos/cab_recovery.py inspect --run-dir "$RUN"
```

For a supported **M2 checkpoint**, continue using the existing command:

```bash
python3.12 experiments/cab10_oos/cab_reviewer.py recover --run-dir "$RUN" --live
```

If a renewed backend qualification is needed, first qualify the same system
normally, then use the original `recover --use-current-qualification` option.
Do not restart an M2 checkpoint or bypass a human review or guidance pause.

For any arm interrupted **before the native invocation starts**, or M0/M1
where the first provider request exhausts its native transport retries and
there is affirmative evidence that no completed model response or downstream
scientific work exists, a fresh infrastructure replacement is now supported:

```bash
python3.12 experiments/cab10_oos/cab_recovery.py restart \
  --run-dir "$RUN" --reason "Provider transport timeout; no completed response" \
  --confirm-stopped --live
```

Use `--confirm-stopped` only after confirming the previous process is no longer
running. For a rectified licence/backend issue before invocation, use
`--use-current-qualification` after requalifying the same system. The command
checks the same CAB preflight, inputs, engine, model, provider, temperature,
scenario and repair budgets. It preserves the entire original attempt, creates
an immutable lineage receipt with a file-hash inventory, and executes a new
unique run ID using the original native entry point. A maximum of **two** fresh
infrastructure restarts per cell is permitted, in addition to the archived
client's built-in retry budget. Only the most recent linked attempt can be
restarted. This is a prospective CAB policy choice, not the historical paper
retry count. Native checkpoint continuations retain their original semantics.

The restart intentionally refuses completed runs, malformed model output,
measured verifier failures, consumed repair budgets, previous successful LLM
calls, ambiguous post-invocation errors and any checkpoint. A later baseline
transport interruption cannot safely be resumed by the original baseline engine;
do not regenerate successful earlier reasoning steps silently. Record it as an
unresolved incident and determine a separately frozen recovery protocol if
needed. An empty *model* completion is not automatically a transport failure:
the native retry metadata must prove delivery failure.

Record a suspected verifier or other implementation defect separately:

```bash
python3.12 experiments/cab10_oos/cab_recovery.py incident \
  --run-dir "$RUN" --kind suspected_verifier_defect \
  --note "Describe the disputed valid expression and failed check ID" \
  --evidence run_result.json
```

The incident is stored locally as `OPEN_NOT_EXCLUDED` in
`outputs/cab10_reviewer/incidents/`; no outcome or verifier is modified. A
confirmed defect must be independently demonstrated, corrected in a separately
versioned experimental engine, regression tested, and all affected cells
rerun under that frozen revision (including prior successes as applicable).
The current exact-archive launcher intentionally will not accept edited engines.
There is no generic verifier bypass or automatic scientific-failure replacement.

For the manuscript, use one scientific outcome per scheduled cell; retain
technical attempt receipts, count interruptions/exclusions and unresolved cases
separately, and disclose the predeclared retry rule and any engine revisions.
Never choose the best result among retries. A technical replacement has a new
run directory; use that path for future status/review/report commands.
Do not rerun/report/alter a retained predecessor after replacement; its evidence
hashes are checked by subsequent restart actions. The native checkpoint recovery
keeps the original run directory and snapshots invocation evidence.

Offline tests (no API or solver calls):

```bash
python3.12 -m unittest discover -s experiments/cab10_oos -p 'test_cab_recovery.py' -v
```

These new recovery files do not modify the three original CAB integration
scripts or invalidate their existing native preflight report. Live recovery of
real provider/backend errors still needs Mac qualification and pilot validation.
