# Execution entry points and policy preservation

| System | Original pathway | Source identity |
|---|---|---|
| M0 | `scripts/run_three_configuration_experiment.py` → `src/hlrd_safe/experiments/three_configuration_runner.py` → direct `scripts/run_three_configuration_case.py`; configuration `standalone_llm` | Exact recorded 5.42.64 freeze: 2,015 files recovered |
| Original M1 | Same experiment dispatcher and direct case runner; configuration `llm_plus_verification`; automatic formulation and code repairs; no HITL | Original 5.42.74 S4-corrected freeze: 2,020 matching files |
| Corrective M1 | 5.42.75 corrective plan/authorization and `release_tools_5_42_74/run_corrective_campaign.py`; three selected cases; evidence preserved in 5.42.76 | Recorded 5.42.75 freeze: 2,023 matching source files |
| M2 continuation | `M2_54295.sh` → `release_tools_5_42_95/m2.py` → corrective campaign wrapper → three-configuration runner → agentic workflow | Baseline/export/supplement/overlay reconstructed; 2,140/2,142 installed freeze entries match, two generated egg-info differences |

The 5.42.76 acceptance extension must not be backdated as the online M1 acceptance mechanism. Later retrospective checks and traceability materialization are separate from the recorded historical repair trajectory. The M2 wrapper's current plan/source metadata must not relabel all 30 carried successes as 5.42.95 executions.
