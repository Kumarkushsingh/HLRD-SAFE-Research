# M0 and M1 Supplementary Results

## Table S4. Standalone LLM (M0) Formulation Outcomes and Recorded Computational Cost

| Case | Scenario | FCVR (%) | Final outcome | Validated feasible | Runtime (s) | Total tokens |
| --- | --- | --- | --- | --- | --- | --- |
| MH1 | Standard | 15.00 | Invalid formulation | No | 109.46 | 11,891 |
| MH1 | Hub Failure | 12.90 | Invalid formulation | No | 135.08 | 12,737 |
| MH1 | Route Blockage | 9.84 | Invalid formulation | No | 122.62 | 12,343 |
| MH2 | Standard | 13.33 | Invalid formulation | No | 120.41 | 12,247 |
| MH2 | Hub Failure | 9.68 | Invalid formulation | No | 126.35 | 12,746 |
| MH2 | Route Blockage | 6.56 | Invalid formulation | No | 120.75 | 12,294 |
| MH3 | Standard | 8.33 | Invalid formulation | No | 125.88 | 12,560 |
| MH3 | Hub Failure | 8.06 | Invalid formulation | No | 247.20 | 12,940 |
| MH3 | Route Blockage | 6.56 | Invalid formulation | No | 169.00 | 13,308 |
| MH4 | Standard | 6.67 | Invalid formulation | No | 134.94 | 12,470 |
| MH4 | Hub Failure | 11.29 | Invalid formulation | No | 161.43 | 13,245 |
| MH4 | Route Blockage | 6.56 | Invalid formulation | No | 138.07 | 12,902 |
| MH5 | Standard | 8.33 | Invalid formulation | No | 145.66 | 12,943 |
| MH5 | Hub Failure | 8.06 | Invalid formulation | No | 120.18 | 12,206 |
| MH5 | Route Blockage | 6.56 | Invalid formulation | No | 113.01 | 12,188 |
| MH6 | Standard | 10.00 | Invalid formulation | No | 152.61 | 12,987 |
| MH6 | Hub Failure | 11.29 | Invalid formulation | No | 183.42 | 13,787 |
| MH6 | Route Blockage | 9.84 | Invalid formulation | No | 141.84 | 12,897 |
| MH7 | Standard | 10.00 | Invalid formulation | No | 130.92 | 12,427 |
| MH7 | Hub Failure | 11.29 | Invalid formulation | No | 143.29 | 12,799 |
| MH7 | Route Blockage | 11.48 | Invalid formulation | No | 138.35 | 12,733 |
| MH8 | Standard | 8.33 | Invalid formulation | No | 116.42 | 12,006 |
| MH8 | Hub Failure | 8.06 | Invalid formulation | No | 135.09 | 12,714 |
| MH8 | Route Blockage | 8.20 | Invalid formulation | No | 128.28 | 12,429 |
| MH9 | Standard | 6.67 | Invalid formulation | No | 134.50 | 12,567 |
| MH9 | Hub Failure | 6.45 | Invalid formulation | No | 124.44 | 12,341 |
| MH9 | Route Blockage | 9.84 | Invalid formulation | No | 127.27 | 12,462 |
| MH10 | Standard | 11.67 | Invalid formulation | No | 128.55 | 12,362 |
| MH10 | Hub Failure | 6.45 | Invalid formulation | No | 126.78 | 12,400 |
| MH10 | Route Blockage | 8.20 | Invalid formulation | No | 136.44 | 12,683 |
| MH11 | Standard | 8.33 | Invalid formulation | No | 121.70 | 12,127 |
| MH11 | Hub Failure | 8.06 | Invalid formulation | No | 141.00 | 12,640 |
| MH11 | Route Blockage | 8.20 | Invalid formulation | No | 147.54 | 12,807 |
| MH12 | Standard | 6.67 | Invalid formulation | No | 134.23 | 12,422 |
| MH12 | Hub Failure | 6.45 | Invalid formulation | No | 136.27 | 12,544 |
| MH12 | Route Blockage | 8.20 | Invalid formulation | No | 152.78 | 12,984 |
| MH13 | Standard | 8.33 | Invalid formulation | No | 88.24 | 12,156 |
| MH13 | Hub Failure | 6.45 | Invalid formulation | No | 97.63 | 12,374 |
| MH13 | Route Blockage | 6.56 | Invalid formulation | No | 142.60 | 12,950 |
| MH14 | Standard | 6.67 | Invalid formulation | No | 161.24 | 13,464 |
| MH14 | Hub Failure | 8.06 | Invalid formulation | No | 105.60 | 12,555 |
| MH14 | Route Blockage | 9.84 | Invalid formulation | No | 122.33 | 13,440 |
| MH15 | Standard | 8.33 | Invalid formulation | No | 115.48 | 11,984 |
| MH15 | Hub Failure | 11.29 | Invalid formulation | No | 125.30 | 12,309 |
| MH15 | Route Blockage | 8.20 | Invalid formulation | No | 139.89 | 12,762 |
| MH16 | Standard | 18.33 | Invalid formulation | No | 154.88 | 12,892 |
| MH16 | Hub Failure | 8.06 | Invalid formulation | No | 119.72 | 12,166 |
| MH16 | Route Blockage | 11.48 | Invalid formulation | No | 129.22 | 12,388 |
| MH17 | Standard | 6.67 | Invalid formulation | No | 129.25 | 12,474 |
| MH17 | Hub Failure | 8.06 | Invalid formulation | No | 123.42 | 12,302 |
| MH17 | Route Blockage | 9.84 | Invalid formulation | No | 130.98 | 12,494 |
| MH18 | Standard | 6.67 | Invalid formulation | No | 117.72 | 13,206 |
| MH18 | Hub Failure | 4.84 | Invalid formulation | No | 94.73 | 12,683 |
| MH18 | Route Blockage | 11.48 | Invalid formulation | No | 79.06 | 12,188 |

FCVR is measured on the unrepaired formulation; initial and final values coincide. All 54 recorded attempts terminate with the invalid-formulation classification. No formulation or code repairs were performed. Runtime and tokens cover each recorded attempt through termination. MH1 was previously used for development and qualification.

## Table S5. M1 Formulation Verification and Repair Progression

| Case | Scenario | Initial FCVR (%) | After repair 1 (%) | After repair 2 (%) | Formulation repairs used | Final FCVR (%) |
| --- | --- | --- | --- | --- | --- | --- |
| MH1 | Standard | 5.00 | 0.00 | — | 1 | 0.00 |
| MH1 | Hub Failure | 1.61 | 0.00 | — | 1 | 0.00 |
| MH1 | Route Blockage | 11.48 | 0.00 | — | 1 | 0.00 |
| MH2 | Standard | 1.67 | 0.00 | — | 1 | 0.00 |
| MH2 | Hub Failure | 1.61 | 0.00 | — | 1 | 0.00 |
| MH2 | Route Blockage | 1.64 | 0.00 | — | 1 | 0.00 |
| MH3 | Standard | 3.33 | 0.00 | — | 1 | 0.00 |
| MH3 | Hub Failure | 3.23 | 1.61 | 3.23 | 2 | 3.23 |
| MH3 | Route Blockage | 11.48 | 1.64 | 0.00 | 2 | 0.00 |
| MH4 | Standard | 6.67 | 1.67 | 0.00 | 2 | 0.00 |
| MH4 | Hub Failure | 11.29 | 0.00 | — | 1 | 0.00 |
| MH4 | Route Blockage | 1.64 | 0.00 | — | 1 | 0.00 |
| MH5 | Standard | 3.33 | 0.00 | — | 1 | 0.00 |
| MH5 | Hub Failure | 4.84 | 0.00 | — | 1 | 0.00 |
| MH5 | Route Blockage | 3.28 | 0.00 | — | 1 | 0.00 |
| MH6 | Standard | 3.33 | 0.00 | — | 1 | 0.00 |
| MH6 | Hub Failure | 1.61 | 0.00 | — | 1 | 0.00 |
| MH6 | Route Blockage | 1.64 | 0.00 | — | 1 | 0.00 |
| MH7 | Standard | 6.67 | 1.67 | 0.00 | 2 | 0.00 |
| MH7 | Hub Failure | 3.23 | 1.61 | 0.00 | 2 | 0.00 |
| MH7 | Route Blockage | 9.84 | 0.00 | — | 1 | 0.00 |
| MH8 | Standard | 3.33 | 1.67 | 1.67 | 2 | 1.67 |
| MH8 | Hub Failure | 11.29 | 1.61 | 1.61 | 2 | 1.61 |
| MH8 | Route Blockage | 1.64 | 0.00 | — | 1 | 0.00 |
| MH9 | Standard | 1.67 | 0.00 | — | 1 | 0.00 |
| MH9 | Hub Failure | 1.61 | 0.00 | — | 1 | 0.00 |
| MH9 | Route Blockage | 3.28 | 1.64 | 0.00 | 2 | 0.00 |
| MH10 | Standard | 1.67 | 0.00 | — | 1 | 0.00 |
| MH10 | Hub Failure | 1.61 | 0.00 | — | 1 | 0.00 |
| MH10 | Route Blockage | 3.28 | 1.64 | 0.00 | 2 | 0.00 |
| MH11 | Standard | 1.67 | 0.00 | — | 1 | 0.00 |
| MH11 | Hub Failure | 6.45 | 0.00 | — | 1 | 0.00 |
| MH11 | Route Blockage | 1.64 | 0.00 | — | 1 | 0.00 |
| MH12 | Standard | 6.67 | 0.00 | — | 1 | 0.00 |
| MH12 | Hub Failure | 1.61 | 0.00 | — | 1 | 0.00 |
| MH12 | Route Blockage | 6.56 | 0.00 | — | 1 | 0.00 |
| MH13 | Standard | 0.00 | — | — | 0 | 0.00 |
| MH13 | Hub Failure | 1.61 | 0.00 | — | 1 | 0.00 |
| MH13 | Route Blockage | 1.64 | 0.00 | — | 1 | 0.00 |
| MH14 | Standard | 1.67 | 0.00 | — | 1 | 0.00 |
| MH14 | Hub Failure | 4.84 | 0.00 | — | 1 | 0.00 |
| MH14 | Route Blockage | 1.64 | 0.00 | — | 1 | 0.00 |
| MH15 | Standard | 1.67 | 0.00 | — | 1 | 0.00 |
| MH15 | Hub Failure | 1.61 | 0.00 | — | 1 | 0.00 |
| MH15 | Route Blockage | 3.28 | 0.00 | — | 1 | 0.00 |
| MH16 | Standard | 5.00 | 1.67 | 0.00 | 2 | 0.00 |
| MH16 | Hub Failure | 3.23 | 0.00 | — | 1 | 0.00 |
| MH16 | Route Blockage | 1.64 | 0.00 | — | 1 | 0.00 |
| MH17 | Standard | 5.00 | 0.00 | — | 1 | 0.00 |
| MH17 | Hub Failure | 1.61 | 0.00 | — | 1 | 0.00 |
| MH17 | Route Blockage | 1.64 | 0.00 | — | 1 | 0.00 |
| MH18 | Standard | 1.67 | 0.00 | — | 1 | 0.00 |
| MH18 | Hub Failure | 1.61 | 0.00 | — | 1 | 0.00 |
| MH18 | Route Blockage | 3.28 | 0.00 | — | 1 | 0.00 |

FCVR is reconstructed from required failed plus non-evaluable atomic checks, using frozen denominators of 60 (standard), 62 (hub failure) and 61 (route blockage). Each required check is counted once. A dash marks an unattempted repair. Rows follow the final published M1 run identities, including the three corrective executions; earlier histories are not spliced into those rows. Separate full-precision CSVs retain source values; display uses two decimals.

## Table S6. M1 Code-generation and Repair Progression

| Case | Scenario | Initial | Repair 1 | Repair 2 | Repair 3 | Code repairs used | Accepted candidate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MH1 | Standard | FAIL (3) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH1 | Hub Failure | FAIL (3) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH1 | Route Blockage | FAIL (1) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH2 | Standard | FAIL (3) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH2 | Hub Failure | FAIL (2) | PASS (0) | FAIL (1) | PASS (0) | 3 | llm_repair_3 |
| MH2 | Route Blockage | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH3 | Standard | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH3 | Hub Failure | — | — | — | — | 0 | — |
| MH3 | Route Blockage | FAIL (3) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH4 | Standard | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH4 | Hub Failure | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH4 | Route Blockage | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH5 | Standard | FAIL (3) | FAIL (2) | FAIL (1) | PASS (0) | 3 | llm_repair_3 |
| MH5 | Hub Failure | FAIL (1) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH5 | Route Blockage | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH6 | Standard | FAIL (2) | FAIL (1) | PASS (0) | — | 2 | llm_repair_2 |
| MH6 | Hub Failure | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH6 | Route Blockage | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH7 | Standard | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH7 | Hub Failure | FAIL (3) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH7 | Route Blockage | FAIL (1) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH8 | Standard | — | — | — | — | 0 | — |
| MH8 | Hub Failure | — | — | — | — | 0 | — |
| MH8 | Route Blockage | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH9 | Standard | FAIL (2) | FAIL (1) | PASS (0) | — | 2 | llm_repair_2 |
| MH9 | Hub Failure | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH9 | Route Blockage | FAIL (3) | FAIL (1) | PASS (0) | — | 2 | llm_repair_2 |
| MH10 | Standard | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH10 | Hub Failure | FAIL (3) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH10 | Route Blockage | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH11 | Standard | FAIL (2) | PASS (0) | PASS (0) | — | 2 | llm_repair_2 |
| MH11 | Hub Failure | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH11 | Route Blockage | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH12 | Standard | FAIL (3) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH12 | Hub Failure | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH12 | Route Blockage | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH13 | Standard | FAIL (3) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH13 | Hub Failure | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH13 | Route Blockage | FAIL (3) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH14 | Standard | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH14 | Hub Failure | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH14 | Route Blockage | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH15 | Standard | FAIL (4) | FAIL (1) | PASS (0) | — | 2 | llm_repair_2 |
| MH15 | Hub Failure | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH15 | Route Blockage | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH16 | Standard | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH16 | Hub Failure | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH16 | Route Blockage | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH17 | Standard | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH17 | Hub Failure | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH17 | Route Blockage | FAIL (3) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH18 | Standard | FAIL (3) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH18 | Hub Failure | FAIL (2) | PASS (0) | — | — | 1 | llm_repair_1 |
| MH18 | Route Blockage | FAIL (3) | PASS (0) | — | — | 1 | llm_repair_1 |

Entries give the saved code-validation status and failed-check count. A code-validation PASS can precede a downstream failure and another repair. Dashes mark stages not reached or repairs not attempted. Accepted candidates are bound to saved validation reports and executed-code identities. These are saved report checks, not a fresh code-validator execution.

## Table S7. M1 Solver Outcomes and Final Validation

| Case | Scenario | Solver status | Solution validation | Validated feasible | Objective value | Reference objective | Deviation (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MH1 | Standard | OPTIMAL | PASS | Yes | 12648.61 | 12648.61 | 0.00 |
| MH1 | Hub Failure | OPTIMAL | PASS | Yes | 10779.47 | 10779.47 | 0.00 |
| MH1 | Route Blockage | OPTIMAL | PASS | Yes | 10709.23 | 10709.23 | 0.00 |
| MH2 | Standard | OPTIMAL | PASS | Yes | 12331.98 | 12331.98 | 0.00 |
| MH2 | Hub Failure | OPTIMAL | PASS | Yes | 11840.30 | 11840.30 | 0.00 |
| MH2 | Route Blockage | OPTIMAL | PASS | Yes | 11123.91 | 11123.91 | 0.00 |
| MH3 | Standard | OPTIMAL | PASS | Yes | 12718.35 | 12718.35 | 0.00 |
| MH3 | Hub Failure | NOT_RUN | NOT_RUN | No | — | — | — |
| MH3 | Route Blockage | OPTIMAL | PASS | Yes | 10540.93 | 10540.93 | 0.00 |
| MH4 | Standard | OPTIMAL | PASS | Yes | 12221.37 | 12221.37 | 0.00 |
| MH4 | Hub Failure | OPTIMAL | PASS | Yes | 11879.95 | 11879.95 | 0.00 |
| MH4 | Route Blockage | OPTIMAL | PASS | Yes | 11575.57 | 11575.57 | 0.00 |
| MH5 | Standard | OPTIMAL | PASS | Yes | 11315.38 | 11315.38 | 0.00 |
| MH5 | Hub Failure | OPTIMAL | PASS | Yes | 10801.91 | 10801.91 | 0.00 |
| MH5 | Route Blockage | OPTIMAL | PASS | Yes | 10801.91 | 10801.91 | 0.00 |
| MH6 | Standard | OPTIMAL | PASS | Yes | 12065.30 | 12065.30 | 0.00 |
| MH6 | Hub Failure | OPTIMAL | PASS | Yes | 11843.42 | 11843.42 | 0.00 |
| MH6 | Route Blockage | OPTIMAL | PASS | Yes | 11431.93 | 11431.93 | 0.00 |
| MH7 | Standard | OPTIMAL | PASS | Yes | 15358.12 | 15358.12 | 0.00 |
| MH7 | Hub Failure | OPTIMAL | PASS | Yes | 12188.57 | 12188.57 | 0.00 |
| MH7 | Route Blockage | OPTIMAL | PASS | Yes | 12040.94 | 12040.94 | 0.00 |
| MH8 | Standard | NOT_RUN | NOT_RUN | No | — | — | — |
| MH8 | Hub Failure | NOT_RUN | NOT_RUN | No | — | — | — |
| MH8 | Route Blockage | OPTIMAL | PASS | Yes | 13261.67 | 13261.67 | 0.00 |
| MH9 | Standard | OPTIMAL | PASS | Yes | 15352.76 | 15348.12 | 0.03 |
| MH9 | Hub Failure | OPTIMAL | PASS | Yes | 12691.21 | 12691.21 | 0.00 |
| MH9 | Route Blockage | OPTIMAL | PASS | Yes | 11730.79 | 11730.79 | 0.00 |
| MH10 | Standard | OPTIMAL | PASS | Yes | 15988.55 | 15988.55 | 0.00 |
| MH10 | Hub Failure | OPTIMAL | PASS | Yes | 13363.68 | 13363.68 | 0.00 |
| MH10 | Route Blockage | OPTIMAL | PASS | Yes | 13157.06 | 13157.06 | 0.00 |
| MH11 | Standard | OPTIMAL | PASS | Yes | 16529.99 | 16525.69 | 0.03 |
| MH11 | Hub Failure | OPTIMAL | PASS | Yes | 12257.44 | 12257.44 | 0.00 |
| MH11 | Route Blockage | OPTIMAL | PASS | Yes | 11230.29 | 11230.29 | 0.00 |
| MH12 | Standard | OPTIMAL | PASS | Yes | 14401.33 | 14401.33 | 0.00 |
| MH12 | Hub Failure | OPTIMAL | PASS | Yes | 13311.46 | 13311.46 | 0.00 |
| MH12 | Route Blockage | OPTIMAL | PASS | Yes | 12286.73 | 12286.73 | 0.00 |
| MH13 | Standard | OPTIMAL | PASS | Yes | 17510.69 | 17510.69 | 0.00 |
| MH13 | Hub Failure | OPTIMAL | PASS | Yes | 14738.27 | 14738.27 | 0.00 |
| MH13 | Route Blockage | OPTIMAL | PASS | Yes | 14738.27 | 14738.27 | 0.00 |
| MH14 | Standard | OPTIMAL | PASS | Yes | 17815.77 | 17815.77 | 0.00 |
| MH14 | Hub Failure | OPTIMAL | PASS | Yes | 14463.04 | 14463.04 | 0.00 |
| MH14 | Route Blockage | OPTIMAL | PASS | Yes | 14463.04 | 14463.04 | 0.00 |
| MH15 | Standard | OPTIMAL | PASS | Yes | 17347.73 | 17347.73 | 0.00 |
| MH15 | Hub Failure | OPTIMAL | PASS | Yes | 14884.75 | 14884.75 | 0.00 |
| MH15 | Route Blockage | OPTIMAL | PASS | Yes | 14982.27 | 14982.27 | 0.00 |
| MH16 | Standard | OPTIMAL | PASS | Yes | 17592.29 | 17592.29 | 0.00 |
| MH16 | Hub Failure | OPTIMAL | PASS | Yes | 14785.71 | 14785.71 | 0.00 |
| MH16 | Route Blockage | OPTIMAL | PASS | Yes | 14202.13 | 14202.13 | 0.00 |
| MH17 | Standard | OPTIMAL | PASS | Yes | 19959.44 | 19903.65 | 0.28 |
| MH17 | Hub Failure | OPTIMAL | PASS | Yes | 14419.15 | 14419.15 | 0.00 |
| MH17 | Route Blockage | OPTIMAL | PASS | Yes | 14419.15 | 14419.15 | 0.00 |
| MH18 | Standard | OPTIMAL | PASS | Yes | 16475.60 | 16475.60 | 0.00 |
| MH18 | Hub Failure | OPTIMAL | PASS | Yes | 14127.35 | 14127.35 | 0.00 |
| MH18 | Route Blockage | OPTIMAL | PASS | Yes | 14368.34 | 14368.34 | 0.00 |

Deviation is 100 × |objective − reference objective| / |reference objective|. NOT_RUN denotes an unreached solver or solution-validation stage; a dash denotes an unavailable value. Objective values, reference objectives and deviations use two decimal places. Small nonzero deviations can display as 0.00%; the separate full-precision CSV retains unrounded values. OPTIMAL is subject to recorded solver tolerances.
