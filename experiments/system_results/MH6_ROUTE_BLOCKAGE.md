# MH6 Route-Blockage Result

Closing the physical connection between nodes 1 and 6 does not increase the saved MH6 transportation cost. A feasible solution remains available at the same recorded cost, with the same selected hubs.

| Measure | Result |
|---|---|
| Relaxed-normal cost | 11,431.9 |
| M2 route-blockage cost | 11,431.9 |
| Cost increase | 0.0% |
| Selected hubs before and after | 1,5,6,10 |
| Closed connection | 1–6, both traversal directions |

The strict standard-operation cost of 12,065.3 uses a different access policy. The disruption percentage compares against the relaxed-normal cost of 11,431.9.

## How the Network Remains Connected

The saved disrupted solution allocates vehicles to these inter-hub routes:

| Route | Vehicle | Allocated quantity |
|---|---|---:|
| 1 → 5 | Truck | 1 |
| 1 → 10 → 6 | Freight train | 1 |
| 5 → 6 → 10 | Truck | 1 |
| 6 → 5 → 1 | Freight train | 1 |
| 10 → 5 → 1 | Truck | 1 |

The connection 1–6 is absent from both the grounded access-route and inter-hub route pools. Nodes 1 and 6 can still exchange freight through eligible paths via hubs 10 or 5. The saved native primal passes the retained model's feasibility checks. Its cost consists of access cost 4,866.1 and inter-hub cost 6,565.8; the inter-hub subtotal comprises truck cost 2,029.4 and freight-train cost 4,536.4.

Removing a link restricts route choices, but does not necessarily increase the best attainable cost: alternative feasible routes can preserve the same objective. Here the saved baseline and disrupted costs differ only at floating-point precision. This explains the reported 0.0% increase; it is not evidence that the closure was ignored.

## Evidence and Interpretation

The [audit record](tables/AUDIT.json), under `mh6_route_blockage`, retains exact costs, route allocations, closure checks and native validation. The [table reproduction command](README.md#reproduce-the-tables) regenerates that record from run `rep1_m2_0018_mh6_route_blockage_rep01`.

The original relaxed-normal flow/context pair is not present in the packaged evidence. Therefore, the available records do not establish whether that baseline already avoided 1–6 or used a different equal-cost routing. The earlier archived exposure-ranking routes also include node 9, which is not among the reported baseline's open hubs. The [existing selection audit](../../supplementary/paper31/route_blockage/ROUTE_BLOCKAGE_AUDIT.md) records this provenance limitation. These limits concern the original selection/baseline comparison; they do not invalidate the verified cost-neutral disrupted solution or justify changing the frozen closure.
