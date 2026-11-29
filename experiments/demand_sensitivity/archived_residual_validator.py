"""Post-solve residual validation for Compact HLRD solutions.

This module recomputes residuals from the exported solver solution and the
solver-ready deterministic context.  It is intentionally independent from the
MILP model object: it validates the JSON artifacts that are saved for evidence.
"""

from __future__ import annotations

import ast
import math
from collections import defaultdict
from typing import Any, Dict, Iterable, List, Mapping, MutableMapping, Optional, Tuple


FEASIBLE_STATUSES = {"OPTIMAL", "FEASIBLE", "SUBOPTIMAL", "TIME_LIMIT", "TIME_LIMIT_FEASIBLE"}
INFEASIBLE_STATUSES = {"INFEASIBLE", "INF_OR_UNBD"}
DEFAULT_TOLERANCE = 1e-5


def build_residual_validation_report(
    solution_record: Dict[str, Any],
    solver_context: Dict[str, Any],
    tolerance: float = DEFAULT_TOLERANCE,
) -> Dict[str, Any]:
    """Return a full post-solve residual report.

    The report validates the solved JSON against the Compact HLRD constraint
    families.  For infeasible solutions it returns a SKIP report because no
    primal residual can be computed; expected strict infeasibility is handled by
    the higher-level solution validator and infeasibility certificate builder.
    """
    solution = extract_solution_payload(solution_record)
    solver_status = normalize_status(
        solution.get("solver_status") or solution.get("status") or solution_record.get("solver_status") or solution_record.get("status")
    )

    base_report = {
        "validator": "compact_hlrd_post_solve_residual_validator",
        "status": "PASS",
        "solver_status": solver_status,
        "tolerance": tolerance,
        "checks": {},
        "failed_checks": [],
        "aggregate": {
            "total_constraint_families": 0,
            "failed_constraint_families": 0,
            "total_violations": 0,
            "max_residual": 0.0,
            "constraint_violation_rate_percent": 0.0,
        },
        "summary": "All recomputed Compact HLRD residual checks passed.",
    }

    if solver_status in INFEASIBLE_STATUSES:
        base_report["status"] = "SKIP_INFEASIBLE"
        base_report["summary"] = (
            "Primal residual validation was skipped because the solver did not "
            "return a feasible solution. Use the infeasibility certificate for "
            "strict disruption cases."
        )
        return base_report

    if solver_status not in FEASIBLE_STATUSES:
        base_report["status"] = "FAIL"
        base_report["failed_checks"] = ["solver_status"]
        base_report["checks"]["solver_status"] = fail_family(
            "Solver Status Error",
            f"Cannot compute residuals for solver status {solver_status!r}.",
        )
        recompute_aggregate(base_report)
        return base_report

    if "y_nonzero" not in solution and "f_nonzero" not in solution:
        base_report["status"] = "SKIP_MISSING_PRIMAL_EXPORT"
        base_report["summary"] = (
            "Residual validation was skipped because the solution artifact does "
            "not export y_nonzero/f_nonzero primal values. Stage 2 paper evidence "
            "should use generated solvers that export these fields."
        )
        return base_report

    for field, arity in (("y_nonzero", 4), ("f_nonzero", 3)):
        data = solution.get(field)
        if not isinstance(data, Mapping) or any(
            len(parse_tuple_key(key)) != arity or isinstance(value, bool)
            or not isinstance(value, (int, float)) or not math.isfinite(value)
            for key, value in (data.items() if isinstance(data, Mapping) else [])
        ):
            base_report["status"] = "FAIL"
            base_report["failed_checks"] = ["primal_export_schema"]
            base_report["checks"]["primal_export_schema"] = fail_family("Primal Export Error", "Both sparse flow mappings must contain finite numeric values and correctly sized keys.")
            recompute_aggregate(base_report)
            return base_report

    selected_hubs = normalize_node_list(solution.get("selected_hubs", []))
    selected_access_routes = list(solution.get("selected_access_routes") or solution.get("access_routes") or [])
    vehicle_counts = normalize_vehicle_counts(solution.get("vehicle_counts", {}), solution.get("vehicle_assignments", []))
    y_values = parse_sparse_tuple_dict(solution.get("y_nonzero", {}))
    f_values = parse_sparse_tuple_dict(solution.get("f_nonzero", {}))

    assignments = infer_assignments(
        selected_hubs=selected_hubs,
        selected_access_routes=selected_access_routes,
        solver_context=solver_context,
    )

    checks = {
        "node_assignment": check_node_assignment(assignments, solver_context, tolerance),
        "hub_activation": check_hub_activation(assignments, selected_hubs, tolerance),
        "hub_selection": check_hub_selection(selected_hubs, solver_context),
        "candidate_hub_eligibility": check_candidate_hub_eligibility(assignments, selected_hubs, solver_context),
        "access_route_consistency": check_access_route_consistency(assignments, selected_access_routes, solver_context),
        "flow_entry": check_flow_entry(assignments, y_values, solver_context, tolerance),
        "flow_exit": check_flow_exit(assignments, y_values, solver_context, tolerance),
        "hub_route_flow_assignment": check_hub_route_flow_assignment(y_values, f_values, solver_context, tolerance),
        "arc_wise_route_capacity": check_arc_wise_route_capacity(f_values, vehicle_counts, solver_context, tolerance),
        "failed_hub_exclusion": check_failed_hub_exclusion(assignments, selected_hubs, solver_context),
        "blocked_arc_exclusion": check_blocked_arc_exclusion(selected_access_routes, f_values, solver_context),
        "vehicle_compatibility": check_vehicle_compatibility(vehicle_counts, solver_context, tolerance),
        "hub_route_realizability": check_hub_route_realizability(
            selected_hubs, vehicle_counts, solver_context, tolerance
        ),
    }

    base_report["checks"] = checks
    base_report["failed_checks"] = [name for name, check in checks.items() if check["status"] != "PASS"]
    recompute_aggregate(base_report)

    if base_report["failed_checks"]:
        base_report["status"] = "FAIL"
        base_report["summary"] = (
            "Post-solve residual validation failed for: "
            + ", ".join(base_report["failed_checks"])
        )

    return base_report


def extract_solution_payload(solution_record: Dict[str, Any]) -> Dict[str, Any]:
    if isinstance(solution_record.get("solution"), dict):
        return solution_record["solution"]
    return solution_record


def normalize_status(value: Any) -> str:
    return str(value or "").upper()


def pass_family(max_residual: float = 0.0, details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return {
        "status": "PASS",
        "max_residual": float(max_residual or 0.0),
        "violation_count": 0,
        "violations": [],
        "details": details or {},
    }


def fail_family(violation_type: str, message: str, residual: float = 0.0, details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return {
        "status": "FAIL",
        "max_residual": float(abs(residual or 0.0)),
        "violation_count": 1,
        "violations": [{"type": violation_type, "message": message, "residual": float(abs(residual or 0.0))}],
        "details": details or {},
    }


def family_from_violations(violations: List[Dict[str, Any]], details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    max_residual = max([float(abs(v.get("residual", 0.0) or 0.0)) for v in violations] or [0.0])
    return {
        "status": "PASS" if not violations else "FAIL",
        "max_residual": max_residual,
        "violation_count": len(violations),
        "violations": violations,
        "details": details or {},
    }


def recompute_aggregate(report: Dict[str, Any]) -> None:
    checks = report.get("checks", {})
    total = len(checks)
    failed = len([c for c in checks.values() if c.get("status") != "PASS"])
    total_violations = sum(int(c.get("violation_count", 0) or 0) for c in checks.values())
    max_residual = max([float(c.get("max_residual", 0.0) or 0.0) for c in checks.values()] or [0.0])

    report["aggregate"] = {
        "total_constraint_families": total,
        "failed_constraint_families": failed,
        "total_violations": total_violations,
        "max_residual": max_residual,
        "constraint_violation_rate_percent": (100.0 * failed / total if total else 0.0),
    }


def normalize_node(value: Any) -> Any:
    try:
        if isinstance(value, str) and value.strip().isdigit():
            return int(value)
        if isinstance(value, float) and value.is_integer():
            return int(value)
    except Exception:
        pass
    return value


def normalize_node_list(values: Iterable[Any]) -> List[Any]:
    return [normalize_node(v) for v in values]


def pair_key(i: Any, j: Any) -> str:
    return f"{normalize_node(i)},{normalize_node(j)}"


def parse_tuple_key(raw_key: Any) -> Tuple[Any, ...]:
    if isinstance(raw_key, tuple):
        return raw_key
    if isinstance(raw_key, list):
        return tuple(raw_key)
    if not isinstance(raw_key, str):
        return (raw_key,)

    text = raw_key.strip()
    try:
        parsed = ast.literal_eval(text)
        if isinstance(parsed, tuple):
            return parsed
        if isinstance(parsed, list):
            return tuple(parsed)
        return (parsed,)
    except Exception:
        if "," in text:
            return tuple(part.strip().strip("'\"") for part in text.split(","))
        return (text,)


def parse_sparse_tuple_dict(data: Mapping[Any, Any]) -> Dict[Tuple[Any, ...], float]:
    parsed: Dict[Tuple[Any, ...], float] = {}
    if not isinstance(data, Mapping):
        return parsed
    for key, value in data.items():
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            continue
        if abs(numeric) <= 1e-12:
            continue
        tuple_key = tuple(normalize_node(part) for part in parse_tuple_key(key))
        parsed[tuple_key] = numeric
    return parsed


def normalize_vehicle_counts(vehicle_counts: Mapping[Any, Any], vehicle_assignments: Iterable[Mapping[str, Any]]) -> Dict[Tuple[str, str], float]:
    counts: Dict[Tuple[str, str], float] = {}
    if isinstance(vehicle_counts, Mapping):
        for key, value in vehicle_counts.items():
            vehicle, route = parse_vehicle_route_key(key)
            try:
                numeric = float(value)
            except (TypeError, ValueError):
                numeric = 0.0
            if numeric > 1e-12:
                counts[(str(vehicle), str(route))] = numeric
    if not counts and isinstance(vehicle_assignments, Iterable):
        for assignment in vehicle_assignments:
            if not isinstance(assignment, Mapping):
                continue
            vehicle = assignment.get("vehicle")
            route = assignment.get("route")
            if vehicle is None or route is None:
                continue
            try:
                numeric = float(assignment.get("count", 0.0))
            except (TypeError, ValueError):
                numeric = 0.0
            if numeric > 1e-12:
                counts[(str(vehicle), str(route))] = numeric
    return counts


def parse_vehicle_route_key(key: Any) -> Tuple[str, str]:
    if isinstance(key, tuple) and len(key) == 2:
        return str(key[0]), str(key[1])
    if isinstance(key, list) and len(key) == 2:
        return str(key[0]), str(key[1])
    if isinstance(key, str) and "," in key:
        vehicle_id, route_id = key.split(",", 1)
        return vehicle_id.strip(), route_id.strip()
    raise ValueError(f"Cannot parse vehicle-route key: {key}")


def infer_assignments(selected_hubs: List[Any], selected_access_routes: List[str], solver_context: Dict[str, Any]) -> Dict[Any, Any]:
    selected_hub_set = set(selected_hubs)
    assignments: Dict[Any, Any] = {hub: hub for hub in selected_hubs}
    access_routes = solver_context.get("access_routes", {})
    for route_id in selected_access_routes:
        route = access_routes.get(str(route_id), {})
        hub = normalize_node(route.get("hub"))
        for node in route.get("nodes", []):
            node = normalize_node(node)
            if node == hub:
                continue
            assignments[node] = hub
    # Keep selected hubs self-assigned even if they appear in a route.
    for hub in selected_hub_set:
        assignments[hub] = hub
    return assignments


def x_value(assignments: Mapping[Any, Any], i: Any, k: Any) -> float:
    return 1.0 if assignments.get(normalize_node(i)) == normalize_node(k) else 0.0


def y_value(y_values: Mapping[Tuple[Any, ...], float], i: Any, j: Any, k: Any, l: Any) -> float:
    return float(y_values.get((normalize_node(i), normalize_node(j), normalize_node(k), normalize_node(l)), 0.0))


def f_value(f_values: Mapping[Tuple[Any, ...], float], k: Any, l: Any, pi: str) -> float:
    return float(f_values.get((normalize_node(k), normalize_node(l), str(pi)), 0.0))


def context_nodes(solver_context: Dict[str, Any]) -> List[Any]:
    return normalize_node_list(solver_context.get("N", []))


def context_demands(solver_context: Dict[str, Any]) -> Dict[Tuple[Any, Any], float]:
    demands: Dict[Tuple[Any, Any], float] = {}
    for key, value in solver_context.get("w", {}).items():
        parts = parse_tuple_key(key)
        if len(parts) != 2:
            continue
        try:
            demands[(normalize_node(parts[0]), normalize_node(parts[1]))] = float(value)
        except (TypeError, ValueError):
            continue
    return demands


def check_node_assignment(assignments: Mapping[Any, Any], solver_context: Dict[str, Any], tolerance: float) -> Dict[str, Any]:
    violations = []
    for i in context_nodes(solver_context):
        assigned = 1.0 if i in assignments else 0.0
        residual = assigned - 1.0
        if abs(residual) > tolerance:
            violations.append({
                "type": "Node Assignment Residual",
                "message": f"Node {i} is assigned {assigned} times; expected exactly 1.",
                "residual": residual,
            })
    return family_from_violations(violations, {"assigned_nodes": len(assignments)})


def check_hub_activation(assignments: Mapping[Any, Any], selected_hubs: List[Any], tolerance: float) -> Dict[str, Any]:
    selected_hub_set = set(selected_hubs)
    violations = []
    for i, k in assignments.items():
        residual = 1.0 if k not in selected_hub_set else 0.0
        if residual > tolerance:
            violations.append({
                "type": "Hub Activation Residual",
                "message": f"Node {i} is assigned to hub {k}, but hub {k} is not selected.",
                "residual": residual,
            })
    return family_from_violations(violations)


def check_hub_selection(selected_hubs: List[Any], solver_context: Dict[str, Any]) -> Dict[str, Any]:
    p = int(solver_context.get("p", 0) or 0)
    residual = len(selected_hubs) - p
    if residual != 0:
        return fail_family("Hub Selection Residual", f"Expected {p} hubs, found {len(selected_hubs)}.", residual)
    return pass_family()


def check_candidate_hub_eligibility(assignments: Mapping[Any, Any], selected_hubs: List[Any], solver_context: Dict[str, Any]) -> Dict[str, Any]:
    candidate_hubs = set(normalize_node_list(solver_context.get("candidate_hubs", context_nodes(solver_context))))
    violations = []
    invalid_selected = sorted(set(selected_hubs) - candidate_hubs)
    if invalid_selected:
        violations.append({
            "type": "Candidate Hub Eligibility Error",
            "message": f"Selected hubs are not candidate hubs: {invalid_selected}",
            "residual": float(len(invalid_selected)),
        })
    invalid_assignments = sorted({k for k in assignments.values() if k not in candidate_hubs})
    if invalid_assignments:
        violations.append({
            "type": "Candidate Hub Assignment Error",
            "message": f"Assignments use non-candidate hubs: {invalid_assignments}",
            "residual": float(len(invalid_assignments)),
        })
    return family_from_violations(violations, {"candidate_hub_count": len(candidate_hubs)})


def check_access_route_consistency(assignments: Mapping[Any, Any], selected_access_routes: List[str], solver_context: Dict[str, Any]) -> Dict[str, Any]:
    route_cover_count: MutableMapping[Tuple[Any, Any], int] = defaultdict(int)
    access_routes = solver_context.get("access_routes", {})
    violations = []
    for route_id in selected_access_routes:
        route = access_routes.get(str(route_id))
        if not isinstance(route, Mapping):
            violations.append({"type": "Access Route Unknown", "message": f"Selected route {route_id} is not in P.", "residual": 1.0})
            continue
        hub = normalize_node(route.get("hub"))
        for node in route.get("nodes", []):
            node = normalize_node(node)
            if node != hub:
                route_cover_count[(node, hub)] += 1
    for i, k in assignments.items():
        if i == k:
            continue
        count = route_cover_count.get((i, k), 0)
        residual = count - 1
        if residual != 0:
            violations.append({
                "type": "Access Route Consistency Residual",
                "message": f"x[{i},{k}]=1 but selected access routes covering node {i} to hub {k} = {count}.",
                "residual": residual,
            })
    for (i, k), count in route_cover_count.items():
        if assignments.get(i) != k:
            violations.append({
                "type": "Access Route Consistency Residual",
                "message": f"Selected access route implies x[{i},{k}]=1 but assignment is {assignments.get(i)}.",
                "residual": 1.0,
            })
    return family_from_violations(violations, {"selected_access_routes": len(selected_access_routes)})


def check_flow_entry(assignments: Mapping[Any, Any], y_values: Mapping[Tuple[Any, ...], float], solver_context: Dict[str, Any], tolerance: float) -> Dict[str, Any]:
    N = context_nodes(solver_context)
    demands = context_demands(solver_context)
    violations = []
    max_residual = 0.0
    for (i, j), demand in demands.items():
        for k in N:
            lhs = sum(y_value(y_values, i, j, k, l) for l in N)
            rhs = demand * x_value(assignments, i, k)
            residual = lhs - rhs
            max_residual = max(max_residual, abs(residual))
            if abs(residual) > tolerance:
                violations.append({
                    "type": "Flow Entry Residual",
                    "message": f"sum_l y[{i},{j},{k},l] = {lhs}, expected {rhs}.",
                    "residual": residual,
                })
    report = family_from_violations(violations, {"demand_pairs": len(demands)})
    report["max_residual"] = max(report["max_residual"], max_residual)
    return report


def check_flow_exit(assignments: Mapping[Any, Any], y_values: Mapping[Tuple[Any, ...], float], solver_context: Dict[str, Any], tolerance: float) -> Dict[str, Any]:
    N = context_nodes(solver_context)
    demands = context_demands(solver_context)
    violations = []
    max_residual = 0.0
    for (i, j), demand in demands.items():
        for l in N:
            lhs = sum(y_value(y_values, i, j, k, l) for k in N)
            rhs = demand * x_value(assignments, j, l)
            residual = lhs - rhs
            max_residual = max(max_residual, abs(residual))
            if abs(residual) > tolerance:
                violations.append({
                    "type": "Flow Exit Residual",
                    "message": f"sum_k y[{i},{j},k,{l}] = {lhs}, expected {rhs}.",
                    "residual": residual,
                })
    report = family_from_violations(violations, {"demand_pairs": len(demands)})
    report["max_residual"] = max(report["max_residual"], max_residual)
    return report


def routes_for_hub_pair(
    solver_context: Dict[str, Any],
    f_values: Mapping[Tuple[Any, ...], float],
    k: Any,
    l: Any,
) -> List[str]:
    """Return hub-route IDs for pair (k,l) using robust key formats.

    Solver contexts produced by different stages may serialize Pi_kl keys as
    "k,l", "(k, l)", "k|l", JSON-like lists, or tuple/list keys.  The residual
    validator must therefore not assume only the compact "k,l" key.  As a
    final fallback, infer route IDs directly from exported positive f values.
    """

    kk = normalize_node(k)
    ll = normalize_node(l)
    Pi_kl = solver_context.get("Pi_kl", {}) or {}

    candidate_keys = [
        pair_key(kk, ll),
        f"{kk},{ll}",
        f"{kk}, {ll}",
        f"({kk}, {ll})",
        f"({kk},{ll})",
        f"[{kk}, {ll}]",
        f"[{kk},{ll}]",
        f"{kk}|{ll}",
        f"{kk}->{ll}",
        str((kk, ll)),
        str([kk, ll]),
    ]

    route_ids: List[str] = []
    if isinstance(Pi_kl, Mapping):
        for key in candidate_keys:
            value = Pi_kl.get(key)
            if value:
                if isinstance(value, Mapping):
                    route_ids.extend(str(v) for v in value.keys())
                elif isinstance(value, Iterable) and not isinstance(value, (str, bytes)):
                    route_ids.extend(str(v) for v in value)
                else:
                    route_ids.append(str(value))

        # Also handle non-string tuple/list keys if present.
        for raw_key, value in Pi_kl.items():
            parts = parse_tuple_key(raw_key)
            if len(parts) != 2:
                continue
            if normalize_node(parts[0]) == kk and normalize_node(parts[1]) == ll:
                if isinstance(value, Mapping):
                    route_ids.extend(str(v) for v in value.keys())
                elif isinstance(value, Iterable) and not isinstance(value, (str, bytes)):
                    route_ids.extend(str(v) for v in value)
                else:
                    route_ids.append(str(value))

    # Fallback: infer route IDs from positive exported f[k,l,pi].
    for f_key, value in f_values.items():
        if len(f_key) < 3:
            continue
        if normalize_node(f_key[0]) == kk and normalize_node(f_key[1]) == ll and abs(float(value)) > 1e-12:
            route_ids.append(str(f_key[2]))

    # Preserve order while removing duplicates.
    seen = set()
    unique = []
    for route_id in route_ids:
        if route_id not in seen:
            unique.append(route_id)
            seen.add(route_id)
    return unique


def check_hub_route_flow_assignment(y_values: Mapping[Tuple[Any, ...], float], f_values: Mapping[Tuple[Any, ...], float], solver_context: Dict[str, Any], tolerance: float) -> Dict[str, Any]:
    N = context_nodes(solver_context)
    demands = context_demands(solver_context)
    violations = []
    max_residual = 0.0
    for k in N:
        for l in N:
            if k == l:
                continue
            y_total = sum(y_value(y_values, i, j, k, l) for (i, j) in demands)
            route_ids = routes_for_hub_pair(solver_context, f_values, k, l)
            f_total = sum(f_value(f_values, k, l, pi) for pi in route_ids)
            residual = f_total - y_total
            max_residual = max(max_residual, abs(residual))
            if abs(residual) > tolerance:
                violations.append({
                    "type": "Hub Route Flow Assignment Residual",
                    "message": f"sum_pi f[{k},{l},pi] = {f_total}, expected y total {y_total}.",
                    "residual": residual,
                    "route_ids_checked": route_ids,
                })
    report = family_from_violations(violations)
    report["max_residual"] = max(report["max_residual"], max_residual)
    return report


def route_arcs_for_pi(solver_context: Dict[str, Any], pi: str) -> List[Tuple[Any, Any]]:
    arcs = solver_context.get("route_arcs", {}).get(pi)
    if arcs is None:
        route = solver_context.get("hub_routes", {}).get(pi, {})
        arcs = route.get("arcs", []) if isinstance(route, Mapping) else []
    return [tuple(normalize_node(part) for part in arc) for arc in arcs]


def check_arc_wise_route_capacity(f_values: Mapping[Tuple[Any, ...], float], vehicle_counts: Mapping[Tuple[str, str], float], solver_context: Dict[str, Any], tolerance: float) -> Dict[str, Any]:
    Q_v = {str(k): float(v) for k, v in solver_context.get("Q_v", {}).items()}
    V_pi = solver_context.get("V_pi", {})
    subpath_arcs = solver_context.get("subpath_arcs", {}) or {}
    violations = []
    max_residual = 0.0
    arcs_checked = 0
    missing_subpath_keys = set()

    for pi in (str(value) for value in solver_context.get("Pi", [])):
        allowed = set(str(v) for v in V_pi.get(pi, []))
        capacity = sum(
            Q_v.get(vehicle, 0.0) * float(count)
            for (vehicle, route), count in vehicle_counts.items()
            if route == pi and (not allowed or vehicle in allowed)
        )
        for arc in route_arcs_for_pi(solver_context, pi):
            arcs_checked += 1
            load = 0.0
            for key, value in f_values.items():
                if len(key) < 3 or str(key[2]) != pi:
                    continue
                k, l = normalize_node(key[0]), normalize_node(key[1])
                if k == l:
                    continue
                candidate_keys = [
                    (pi, k, l),
                    (str(pi), str(k), str(l)),
                    f"{pi},{k},{l}",
                ]
                path_arcs = None
                for subpath_key in candidate_keys:
                    if subpath_key in subpath_arcs:
                        path_arcs = subpath_arcs[subpath_key]
                        break
                if path_arcs is None:
                    missing_key = (str(pi), str(k), str(l))
                    if abs(float(value)) > tolerance and missing_key not in missing_subpath_keys:
                        missing_subpath_keys.add(missing_key)
                        violations.append({
                            "type": "Missing Subpath Grounding",
                            "message": (
                                f"Positive f[{k},{l},{pi}] has no grounded k-to-l "
                                "subpath arc set; arc-wise capacity cannot be certified."
                            ),
                            "residual": abs(float(value)),
                        })
                    continue
                normalized_path = {normalize_arc(item) for item in path_arcs}
                if normalize_arc(arc) in normalized_path:
                    load += float(value)
            residual = load - capacity
            max_residual = max(max_residual, max(0.0, residual))
            if residual > tolerance:
                violations.append({
                    "type": "Arc-wise Capacity Residual",
                    "message": (
                        f"Route {pi} arc {arc} carries {load} but compatible "
                        f"vehicle capacity is {capacity}."
                    ),
                    "residual": residual,
                })
    report = family_from_violations(violations, {"arcs_checked": arcs_checked})
    report["max_residual"] = max(report["max_residual"], max_residual)
    return report


def check_hub_route_realizability(
    selected_hubs: List[Any],
    vehicle_counts: Mapping[Tuple[str, str], float],
    solver_context: Dict[str, Any],
    tolerance: float,
) -> Dict[str, Any]:
    selected = {normalize_node(value) for value in selected_hubs}
    routes = solver_context.get("hub_routes", {}) or {}
    raw_bounds = solver_context.get("U_v_pi", {}) or {}
    bounds: Dict[Tuple[str, str], float] = {}
    for key, value in raw_bounds.items():
        try:
            vehicle, route = parse_vehicle_route_key(key)
        except ValueError:
            if isinstance(key, tuple) and len(key) == 2:
                vehicle, route = str(key[0]), str(key[1])
            else:
                continue
        bounds[(str(vehicle), str(route))] = float(value)

    violations = []
    for (vehicle, route), count in vehicle_counts.items():
        if count <= tolerance:
            continue
        route_data = routes.get(route, {}) or routes.get(str(route), {}) or {}
        if not route_data:
            violations.append({
                "type": "Missing Route Grounding",
                "message": f"Positive u[{vehicle},{route}] has no grounded hub-route record.",
                "residual": float(count),
            })
        route_nodes = {normalize_node(value) for value in route_data.get("nodes", [])}
        unopened = sorted(route_nodes - selected, key=str)
        if unopened:
            violations.append({
                "type": "Route Open-Hub Residual",
                "message": (
                    f"Positive vehicle allocation u[{vehicle},{route}]={count} uses "
                    f"route nodes that are not selected hubs: {unopened}."
                ),
                "residual": float(len(unopened)),
            })
        bound = bounds.get((vehicle, route))
        if bound is None:
            violations.append({
                "type": "Missing Route Activation Bound",
                "message": (
                    f"Positive u[{vehicle},{route}] has no grounded U_v_pi bound."
                ),
                "residual": float(count),
            })
        elif count - bound > tolerance:
            violations.append({
                "type": "Route Activation Bound Residual",
                "message": (
                    f"u[{vehicle},{route}]={count} exceeds grounded U_v_pi={bound}."
                ),
                "residual": count - bound,
            })
    return family_from_violations(
        violations, {"positive_vehicle_assignments": len(vehicle_counts)}
    )


def check_failed_hub_exclusion(assignments: Mapping[Any, Any], selected_hubs: List[Any], solver_context: Dict[str, Any]) -> Dict[str, Any]:
    failed_hubs = set(normalize_node_list(solver_context.get("scenario", {}).get("failed_hubs", [])))
    violations = []
    bad_selected = sorted(set(selected_hubs).intersection(failed_hubs))
    if bad_selected:
        violations.append({"type": "Failed Hub Selected", "message": f"Failed hubs selected: {bad_selected}", "residual": float(len(bad_selected))})
    bad_assignments = sorted({k for k in assignments.values() if k in failed_hubs})
    if bad_assignments:
        violations.append({"type": "Failed Hub Assignment", "message": f"Nodes assigned to failed hubs: {bad_assignments}", "residual": float(len(bad_assignments))})
    return family_from_violations(violations, {"failed_hubs": sorted(failed_hubs)})


def normalize_arc(arc: Iterable[Any]) -> Tuple[Any, Any]:
    values = list(arc)
    if len(values) != 2:
        return tuple(values)  # type: ignore[return-value]
    return normalize_node(values[0]), normalize_node(values[1])


def blocked_arc_set(solver_context: Dict[str, Any]) -> set[Tuple[Any, Any]]:
    scenario = solver_context.get("scenario", {})
    direction = scenario.get("arc_direction", "directed") if isinstance(scenario, Mapping) else "directed"
    blocked = set()
    for arc in (scenario.get("blocked_arcs", []) if isinstance(scenario, Mapping) else []):
        if isinstance(arc, str):
            parts = parse_tuple_key(arc)
        else:
            parts = tuple(arc)
        if len(parts) != 2:
            continue
        a, b = normalize_node(parts[0]), normalize_node(parts[1])
        blocked.add((a, b))
        if direction == "undirected":
            blocked.add((b, a))
    return blocked


def check_blocked_arc_exclusion(selected_access_routes: List[str], f_values: Mapping[Tuple[Any, ...], float], solver_context: Dict[str, Any]) -> Dict[str, Any]:
    blocked = blocked_arc_set(solver_context)
    if not blocked:
        return pass_family(details={"blocked_arcs": []})
    violations = []
    access_route_arcs = solver_context.get("access_route_arcs", {})
    for route_id in selected_access_routes:
        for arc in access_route_arcs.get(str(route_id), []):
            if normalize_arc(arc) in blocked:
                violations.append({"type": "Blocked Access Arc", "message": f"Selected access route {route_id} uses blocked arc {arc}.", "residual": 1.0})
    for key, value in f_values.items():
        if len(key) < 3 or abs(value) <= 1e-12:
            continue
        pi = str(key[2])
        for arc in route_arcs_for_pi(solver_context, pi):
            if arc in blocked:
                violations.append({"type": "Blocked Hub Arc", "message": f"Positive-flow hub route {pi} uses blocked arc {arc}.", "residual": 1.0})
    return family_from_violations(violations, {"blocked_arcs": sorted(blocked)})


def check_vehicle_compatibility(vehicle_counts: Mapping[Tuple[str, str], float], solver_context: Dict[str, Any], tolerance: float) -> Dict[str, Any]:
    vehicles = set(str(v) for v in solver_context.get("vehicles", {}).keys())
    Pi = set(str(pi) for pi in solver_context.get("Pi", []))
    V_pi = {str(pi): set(str(v) for v in values) for pi, values in solver_context.get("V_pi", {}).items()}
    violations = []
    for (vehicle, route), count in vehicle_counts.items():
        if count <= 1e-12:
            continue
        if vehicle not in vehicles:
            violations.append({"type": "Unknown Vehicle", "message": f"Unknown vehicle {vehicle} on route {route}.", "residual": 1.0})
        if route not in Pi:
            violations.append({"type": "Unknown Hub Route", "message": f"Unknown hub route {route} for vehicle {vehicle}.", "residual": 1.0})
        if route in V_pi and vehicle not in V_pi[route]:
            violations.append({"type": "Vehicle Route Compatibility", "message": f"Vehicle {vehicle} is not feasible on route {route}.", "residual": 1.0})
        if abs(count - round(count)) > tolerance:
            violations.append({"type": "Vehicle Integrality", "message": f"Vehicle count for {vehicle},{route} is not integer: {count}.", "residual": abs(count - round(count))})
    return family_from_violations(violations, {"positive_vehicle_assignments": len(vehicle_counts)})
