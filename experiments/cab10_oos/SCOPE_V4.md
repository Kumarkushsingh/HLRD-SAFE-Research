# CAB-10 hub-failure representation
The v4 worker changes only generation and repair prompts for hub failure in M1/M2. It explains the original full-node zero-extension of x and y with complete marginals and pair balance. No native gates, engine bytes, repair budgets, solver/reference data or MH results are changed. Prior CAB files are not edited.
Use cab_gpt62_continue_v4.py for every command:
- prepare --cab ~/HLRD_CAB10_unified --output ~/cab10_oos_stage_gpt62_scope_v4
- preflight --cab ~/HLRD_CAB10_unified --stage ~/cab10_oos_stage_gpt62_scope_v4
- setup --system M1
- campaign status --stage ~/cab10_oos_stage_gpt62_scope_v4 --system M1
The status command checks the existing 17 standard runs using their original audit and independently audits CAB18 from its local v3 artifacts, including native static, fidelity and residual evaluation. If any audit fails, it stops instead of retaining unverified results. At 18/54 run campaign with the standard GPT-6.2 Sol endpoint and flags, first with --max-new 1. The first new cell is CAB1 hub_failure. Retain previous attempt evidence internally. The old failure and interrupted CAB2 do not enter the new campaign; no evidence is deleted.
The monitor reads one consolidated summary. Distinguish the legacy M0 comparison from a matched M0 sensitivity arm and disclose development/qualification scope in the method; do not present results from different protocol versions as identical experimental conditions without qualification.
Offline checks do not certify future live LLM responses or solver execution.
