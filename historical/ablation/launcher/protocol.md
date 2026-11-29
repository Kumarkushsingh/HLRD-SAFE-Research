# Final paired formulation ablation with A2+

Design date: 19 November 2026. Status: final study design; implementation and live execution pending. Target engine: qualified HLRD-SAFE 5.42.95. No scientific calls, solver runs or reviewer decisions have been made for this study. Runtime source hash, assessor identity and token ceiling must be populated before launch. This protocol does not alter completed M0, M1 or M2 evidence.

## Question and scope

Measure detection/blocking, automatic correction, extra automatic repair and expert review. The main expert comparison is A3 versus A2+, both branching from the same A2 endpoint with at most one additional repair. A3 versus A2 estimates review plus an extra repair opportunity. The study concerns formulation correctness and acceptance; it does not measure solver feasibility, optimality, objective gaps or generated-code quality.

Use MH2, MH9 and MH17, each under standard, hub failure and route blockage, with three fresh initial draws per cell. There are 27 initial candidates, 9 fixed cells and 135 branch evaluations (27 x 5). The original A0-A3 core remains 108 evaluations; A2+ adds 27. The JSON and CSV enumerate all candidate and branch identities. The schedule seed 54295 shuffles the initial-generation order only; it is not an LLM seed or a guarantee of statistical independence.

## Five branches

| Branch | Input | Intervention | Repair allowance |
|---|---|---|---|
| A0 | Shared initial candidate | No operational verification gate; common offline assessment later | None |
| A1 | Identical initial candidate | Automatic verification and blocking | None |
| A2 | Identical initial candidate | Automatic feedback and revalidation | Up to two automatic repairs |
| A2+ | Exact terminal A2 candidate and full history | Machine feedback only; carry forward unchanged if A2 already passes | Up to one additional automatic repair |
| A3 | Exact same terminal A2 candidate and full history | Genuine human review of every endpoint | Up to one human-guided repair |

A0 and A1 share identical equations, so mathematical validity must agree. Their difference is unsafe admission versus detected blocking. In A0, ungated means the branch would forward a returned candidate; it does not mean that the artifact has been declared valid. Unparseable responses are unavailable endpoints, not automatic successes.

A2 stops when the frozen automatic acceptance assessment passes or two repairs have been used. Freeze its terminal candidate and complete history before either continuation. Preserve any incumbent and its identity, but do not silently replace the terminal endpoint. A2+ and A3 fork independently; neither starts from the other's revised artifact. If A2 passes, A2+ retains its exact bytes without a gratuitous call. The reviewer still examines that endpoint in A3 and can identify a missed defect.

A3 review can approve an acceptable candidate, request a bounded revision or reject. A requested mathematical correction identifies affected requirement IDs, observed defect, intended meaning and requested change. Use the existing LLM repair interface, without supplying private canonical answer equations. The reviewer does not directly edit the candidate. Revalidate the revised artifact and obtain final approval when eligible. No second human repair and no replenished automatic budget are permitted. Human approval cannot override failed gates. If only representation normalization occurs, record it separately from mathematical repair.

## Frozen common conditions

Use the M2 campaign model gpt-5.6-terra, medium reasoning and provider-supported temperature behavior; freeze actual model settings and output limits from the installed engine. The same repair model, output-token cap and automatic diagnostic policy apply to the extra A2+ and A3 opportunities. A3 adds reviewer feedback; both retain permitted machine diagnostics. Prompt lengths need not be equal; record actual input and output tokens.

Freeze authoritative profile controls, grounded contexts, disruptions, public contracts, symbolic helpers, normalizer, semantic/structural checkers, traceability and rendering requirements before generation. Reuse the preselected scenario definitions; do not select more difficult disruptions after examining results. Shared deterministic normalization applies consistently across branches. Save raw and normalized versions and verify that normalization does not alter mathematical meaning.

Generate all 27 initials before exposing any repair feedback. Each initial uses a separate request with no conversation carried over from another draw; preserve any common planning/context artifacts. No initial is replaced because it is valid, difficult, malformed or inconvenient. No main-campaign candidate is counted as a fresh initial. Freeze planning, self-review, transport retry and normalization policies; account for their calls separately from formulation repair calls.

## Review and common mathematical assessment

All 27 A2 endpoints receive A3 review, including automatic passes and failures. Present the same type of dossier, problem statement, grounded context and A2 repair history in randomised order. The reviewer may see A2 diagnostics but cannot see A2+ results or later independent adjudications before deciding.

Use a frozen mathematical checklist: objective; variable domains; exactly-p selection; assignment and activation; access-route incidence; both OD balances; hub-pair allocation; route activation; arc-wise capacity; and disruption eligibility/incidence. Record schema, traceability and rendering defects separately. Missing IDs, equivalent inequalities and unsupported equivalent representations do not by themselves establish mathematical error.

Prefer an OR assessor distinct from the A3 reviewer, blinded to branch labels and gate decisions. Deduplicate identical mathematical artifacts for assessment while keeping all lineage. Resolve disagreements with recorded reasons. If the same researcher must perform review and adjudication, disclose the lack of independent assessment. Automatic gate pass alone must not be called independent mathematical proof.

Keep evaluation feedback out of repair prompts. Classify assessor outcomes as valid, mathematically invalid, representation-unresolved or not evaluable; never assign zero CVR to skipped checks or absent results.

## Outcomes and comparisons

Primary comparison: A3 versus A2+, with both evaluated over all 27 paired sets. Report the gain/loss in independently adjudicated validity, acceptance and invalid-artifact admission. Also predeclare the subgroup of automatically failed A2 endpoints for the equal additional repair opportunity comparison. For automatically passing A2 endpoints, report any human detection of missed mathematical defects as oversight benefit.

Secondary comparisons:
1. A1 versus A0: detected defects and unsafe candidates blocked, plus valid candidates incorrectly blocked.
2. A2 versus A1: mathematical rescues, remaining errors and regressions after up to two automatic repairs.
3. A2+ versus A2: benefit of one more automatic attempt.
4. A3 versus A2: combined effect of expert review and its repair allowance.

For every branch record mathematical status, automatic acceptance, operational acceptance, failed check IDs, official atomic CVR with its denominator, and schema/traceability/rendering status. Report paired invalid-to-valid rescues and valid-to-invalid regressions. Report expert rescue as r/u, where u is the number of mathematically invalid A2 endpoints; if u=0, this rate is not estimable. Review count, repair-request count and successful mathematical repair count are different measures.

Count human intervention by type: approval only; mathematical revision; representation-only revision; rejection; and checker/engineering interruption. Record whether a repair call occurred and whether mathematical content changed. Do not classify software maintenance as a HITL mathematical correction. Report a null or negative incremental HITL result if observed.

The unit of pairing is the initial draw, not the branch. Provide all 27 sets and summaries for the nine cells. Do not analyse 135 evaluations as independent observations. Use paired transition counts and paired CVR/cost changes as the primary descriptive analysis; with only three profiles and nine contexts, claims about broader generalisation or statistical independence remain limited. Any inferential procedure must be prespecified with its dependence assumptions.

## Cost and failure accounting

Store input, output and total tokens for every physical request, with cached/reasoning-token accounting documented when available. Separate machine runtime, human review time, waiting time and infrastructure downtime. Attribute common initial/A2 costs once in the study ledger; branch cumulative costs can include inherited work, but must not be summed as physical expenditure. Report incremental A2+ and A3 costs separately.

At most 27 initial + 54 A2 repair + 27 A2+ repair + 27 A3 repair candidate-producing calls = 135. Many continuations will carry forward or approve without a call. Planning, PIR work, self-review and transport recovery can add API requests; 135 is not an all-request cap or a token estimate. Set a study token ceiling before launch from actual account availability. If it is reached, pause with incomplete results preserved; do not drop difficult cases or reduce only selected branches' budgets.

Provider/credential failures and checker bugs are engineering interruptions, not mathematical failures. Preserve raw responses and retry identities; no favourable replacement draws. If a checker defect requires correction, pause, preserve the old reports, qualify the correction and consistently re-evaluate affected saved artifacts. Disclose changed execution versions and do not silently revise the frozen rules.

## Implementation and qualification

Create a dedicated supporting-study runner and output root in a separate working copy/add-on around the qualified 5.42.95 engine. Preserve the completed M2 tree, outputs, source manifest and authorisation. Adding files can change a source fingerprint, so use a separate study qualification; do not bypass historical campaign guards.

Required operations: prepare, generate-initials, evaluate-through-A2, continue-A2plus, prepare-review, record-decision, resume-A3 and export. Every saved branch records source candidate hash, context hash, parent branch hash, full reviewed history hash, model settings, feedback, reports and costs. Genuine reviewer identity/attestation is required for live A3 decisions.

Offline tests must verify the 27/135 matrix, 27 unique initial generation identities, A0/A1 byte identity, no A0/A1 repair calls, A2 budget two, common A2 fork identity, A2+ budget one, no A2+ call after pass, A3 budget one, no A3 access to A2+ results, no hidden automatic repair after human feedback, failed A2 reviewability, approval guards, representation-versus-mathematics classification, restart idempotency, append-only evidence, token ledgers and isolation from M2. Test failed, malformed and interrupted calls without making scientific requests. Mock human approvals are for offline tests only.

## Source inspection and paper references

The uploaded 5.42.74 source supplies the existing paired-plan definition (`experiments/protocol_5420.py::build_ablation_plan`), repair interface (`agents/formulation_agent.py::run_formulation_repair_agent`), budget handling (`orchestration/hlrd_safe_orchestrator.py`), human-triggered representation normalization (`orchestration/stage1_workflow.py`) and approval guards (`hitl/approval_record.py`). Its default orchestrator automatic budget is three, so the study must explicitly override it to two. The older `experiments/ablation_runner.py` is a different variant collection, not a ready implementation of this protocol. Actual installed 5.42.95 bytes remain to be qualified.

Reference design patterns: weather routing, section 5.5.1 (controlled component removal); LLM-VD, section 5.2.4 (direct versus repair-mediated success); LLM4STP, section 4.6 (module removal); delivery-demand study, section 6.4.1 (module removal/replacement). These motivate controlled comparisons, not a presumption of expert-review superiority.

## Reporting template

Main table: A0/A1/A2/A2+/A3; n=27; mathematically valid n; accepted n; invalid admitted n; valid blocked n; unresolved n; mean final CVR; automatic repairs; human mathematical revisions; representation revisions; input/output/total tokens; machine time; review time. Pairwise table: rescues, regressions, unchanged-valid and unchanged-invalid for each prespecified comparison. Publish the paired manifest and evidence lineage with the study.

Suggested manuscript wording:

A paired formulation ablation uses MH2, MH9 and MH17 under standard operation, hub failure and route blockage, with three fresh initial candidates per profile-scenario cell. Each of the 27 candidates is evaluated through raw generation (A0), verification without repair (A1), up to two automatic repairs (A2), one additional automatic-repair opportunity from the terminal A2 endpoint (A2+), and expert review of the same A2 endpoint and history with at most one human-guided repair (A3). The design yields 135 dependent branch evaluations from 27 initial draws. A1-A0 measures detection and blocking, A2-A1 automatic correction, A2+-A2 the value of an extra automatic attempt, and A3-A2+ the incremental contribution of expert review under an equal additional repair allowance. Mathematical validity, workflow acceptance and representation-only corrections are reported separately, with comparisons paired by initial candidate.
