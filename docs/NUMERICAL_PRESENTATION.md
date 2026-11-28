# Numerical Presentation

Display measured numerical results with one decimal place in main paper tables, figure annotations and report summaries. Supplementary Tables S4–S10 use two decimal places for measured results, including percentages, objective values and runtimes; repair/check counts, token totals and IDs remain integers. Apply this convention after calculations, never before aggregation or comparison.

| Quantity | Presentation |
|---|---|
| Transportation cost | 15,352.8 |
| Percentage | 4.5% |
| Cost-neutral change | 0.0% |
| Runtime in seconds | 1138.9 |
| Counts and IDs | 54 runs; 3 hubs; MH6 |

Canonical source CSV/JSON, calculations, hashes and saved solver values retain their full precision. Rounded supplementary table CSVs are accompanied by separate full-precision CSVs where rounding is applied. Input coordinates and model coefficients are data, so their precision is preserved. Exact solver settings, numerical tolerances, version identifiers and verbatim evidence retain their necessary precision. A rounded 0.0% can represent a small nonzero value; consult full-precision data when interpreting small differences. Suppress the minus sign when a presentation value rounds to zero.

The current network-design table exporter, sensitivity figure and overview, supporting-paper descriptive charts and final-report summaries follow this convention. Regenerate manuscript tables from the supplied LaTeX, and use the updated vector figure. Existing PDFs and historical evidence are preserved rather than rewritten.
