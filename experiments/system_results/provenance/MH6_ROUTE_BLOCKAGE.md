# MH6 Route-Blockage Provenance

MH6 retains the same cost to reported precision after closure of link 1–6.

| Measure | Recorded result |
|---|---|
| Relaxed-normal cost | 11,431.9 |
| M2 route-blockage cost | 11,431.9 |
| Cost increase | 0.0% |
| Selected hubs in both records | 1,5,6,10 |
| Closed connection | 1–6, both traversal directions |

The comparison uses the relaxed-normal baseline. The strict standard-operation cost of 12,065.3 belongs to a different access policy.

## Observed Disrupted Solution

The saved M2 disrupted solution allocates vehicles to these routes:

| Route | Vehicle | Allocated quantity |
|---|---|---:|
| 1 → 5 | Truck | 1 |
| 1 → 10 → 6 | Freight train | 1 |
| 5 → 6 → 10 | Truck | 1 |
| 6 → 5 → 1 | Freight train | 1 |
| 10 → 5 → 1 | Truck | 1 |

The closed connection is absent from the grounded access-route and inter-hub route pools. The saved native primal passes the retained model's feasibility checks. Its cost consists of access cost 4,866.1 and inter-hub cost 6,565.8; the inter-hub subtotal comprises truck cost 2,029.4 and freight-train cost 4,536.4.

These are observations about the disrupted solution. They do not establish which routes the original baseline used or explain causally why the cost stayed unchanged.

## Baseline Routing Not Available

The original relaxed-normal flow/context pair is not present in the packaged evidence. Consequently, a route-by-route comparison cannot establish whether the baseline already avoided 1–6 or used another equal-cost routing. The earlier archived exposure-ranking routes include node 9, outside the reported baseline's open hubs; the [selection audit](../../../supplementary/paper31/route_blockage/ROUTE_BLOCKAGE_AUDIT.md) retains that separate provenance limitation.

The [audit record](../tables/AUDIT.json), under `mh6_route_blockage`, contains exact costs, observed disrupted routes, closure checks and native validation for run `rep1_m2_0018_mh6_route_blockage_rep01`. The [reproduction command](../README.md#reproduce-the-tables) regenerates those observations. Cost equality is an observed outcome; the missing baseline routing limits its explanation.
