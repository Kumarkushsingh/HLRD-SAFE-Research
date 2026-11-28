"""Deterministic benchmark-equivalence manifests for HLRD experiments.

Objective gaps are meaningful only when the candidate run and reference solve use
exactly the same grounded instance, route universe, cost coefficients, vehicle
eligibility, activation bounds, scenario, and formulation semantics.  This
module canonicalizes those elements independently of route-id spelling and
produces a stable SHA-256 profile identifier.
"""
from __future__ import annotations

import ast
import hashlib
import json
from collections.abc import Mapping
from typing import Any, Dict, Iterable, List, Tuple


BENCHMARK_MANIFEST_VERSION = "hlrd_benchmark_manifest_v1"
VERIFIED_REFERENCE_STATUSES = frozenset(
    {
        "VALIDATED_EQUIVALENT_PROFILE",
        "VALIDATED_OPTIMAL_REFERENCE",
    }
)


def _atom(value: Any) -> Any:
    if isinstance(value, str):
        text = value.strip()
        if text and text.lstrip("-").isdigit():
            return int(text)
        try:
            number = float(text)
        except ValueError:
            return text
        return int(number) if number.is_integer() else number
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _tuple_key(value: Any) -> Tuple[Any, ...]:
    if isinstance(value, tuple):
        return tuple(_atom(item) for item in value)
    if isinstance(value, list):
        return tuple(_atom(item) for item in value)
    if not isinstance(value, str):
        return (_atom(value),)
    text = value.strip()
    try:
        parsed = ast.literal_eval(text)
    except Exception:
        parsed = None
    if isinstance(parsed, (tuple, list)):
        return tuple(_atom(item) for item in parsed)
    for separator in ("|", "->", ","):
        if separator in text:
            return tuple(
                _atom(item.strip().strip("()[]"))
                for item in text.split(separator)
            )
    return (_atom(text.strip("()[]")),)


def _pair(value: Any) -> Tuple[Any, Any]:
    parsed = _tuple_key(value)
    if len(parsed) != 2:
        raise ValueError(f"Expected pair key, received {value!r}.")
    return parsed[0], parsed[1]


def _round_number(value: Any) -> Any:
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float)):
        number = float(value)
        rounded = round(number, 12)
        return int(rounded) if rounded.is_integer() else rounded
    return _atom(value)


def _sorted(values: Iterable[Any]) -> List[Any]:
    return sorted(values, key=lambda item: json.dumps(item, sort_keys=True, default=str))


def _mapping_value(mapping: Mapping[Any, Any], key: Any, default: Any = None) -> Any:
    candidates = [key, str(key)]
    if isinstance(key, tuple):
        candidates.extend(
            [
                ",".join(str(item) for item in key),
                str(tuple(key)),
            ]
        )
    for candidate in candidates:
        if candidate in mapping:
            return mapping[candidate]
    return default


def _route_nodes(route: Mapping[str, Any]) -> Tuple[Any, ...]:
    raw = route.get("nodes") or route.get("path") or route.get("route") or []
    return tuple(_atom(node) for node in raw)


def _access_records(context: Mapping[str, Any]) -> tuple[List[Dict[str, Any]], Dict[Any, str]]:
    routes = context.get("access_routes") or {}
    costs = context.get("c_rho") or {}
    records: List[Dict[str, Any]] = []
    aliases: Dict[Any, str] = {}
    iterable = routes.items() if isinstance(routes, Mapping) else enumerate(routes)
    for raw_id, raw_route in iterable:
        route = raw_route if isinstance(raw_route, Mapping) else {}
        route_id = route.get("id", raw_id)
        nodes = _route_nodes(route)
        record = {
            "nodes": list(nodes),
            "hub": _atom(route.get("hub", nodes[-1] if nodes else None)),
            "travel_time": _round_number(route.get("travel_time")),
            "cost": _round_number(_mapping_value(costs, route_id, route.get("cost"))),
            "vehicle": route.get("vehicle"),
            "required_capacity": _round_number(route.get("required_capacity")),
            "vehicle_multiplier": _round_number(route.get("vehicle_multiplier")),
        }
        signature = json.dumps(record, sort_keys=True, separators=(",", ":"))
        aliases[raw_id] = signature
        aliases[route_id] = signature
        aliases[str(raw_id)] = signature
        aliases[str(route_id)] = signature
        records.append(record)
    return _sorted(records), aliases


def _hub_records(context: Mapping[str, Any]) -> tuple[List[Dict[str, Any]], Dict[Any, str]]:
    routes = context.get("hub_routes") or {}
    records: List[Dict[str, Any]] = []
    aliases: Dict[Any, str] = {}
    iterable = routes.items() if isinstance(routes, Mapping) else enumerate(routes)
    for raw_id, raw_route in iterable:
        route = raw_route if isinstance(raw_route, Mapping) else {}
        route_id = route.get("id", raw_id)
        vehicles = route.get("feasible_vehicles") or route.get("vehicles") or []
        record = {
            "nodes": list(_route_nodes(route)),
            "travel_time": _round_number(route.get("travel_time")),
            "distance": _round_number(route.get("distance")),
            "feasible_vehicles": sorted(str(vehicle) for vehicle in vehicles),
        }
        signature = json.dumps(record, sort_keys=True, separators=(",", ":"))
        aliases[raw_id] = signature
        aliases[route_id] = signature
        aliases[str(raw_id)] = signature
        aliases[str(route_id)] = signature
        records.append(record)
    return _sorted(records), aliases


def _route_signature(route_id: Any, aliases: Mapping[Any, str]) -> str:
    for candidate in (route_id, str(route_id)):
        if candidate in aliases:
            return aliases[candidate]
    raise ValueError(f"Route id {route_id!r} is not present in the grounded route universe.")


def _canonical_demand(context: Mapping[str, Any]) -> List[Dict[str, Any]]:
    demand = context.get("w") or {}
    records = []
    if isinstance(demand, Mapping):
        for raw_pair, value in demand.items():
            i, j = _pair(raw_pair)
            records.append({"i": i, "j": j, "value": _round_number(value)})
    return _sorted(records)


def _canonical_pair_route_map(
    raw: Any,
    aliases: Mapping[Any, str],
) -> List[Dict[str, Any]]:
    records = []
    if not isinstance(raw, Mapping):
        return records
    for raw_pair, route_ids in raw.items():
        i, j = _pair(raw_pair)
        records.append(
            {
                "i": i,
                "j": j,
                "routes": sorted(
                    _route_signature(route_id, aliases)
                    for route_id in (route_ids or [])
                ),
            }
        )
    return _sorted(records)


def _canonical_hub_route_vehicle_values(
    raw: Any,
    aliases: Mapping[Any, str],
    *,
    value_name: str,
) -> List[Dict[str, Any]]:
    records = []
    if not isinstance(raw, Mapping):
        return records
    for raw_key, value in raw.items():
        parsed = _tuple_key(raw_key)
        if len(parsed) != 2:
            continue
        vehicle, route_id = parsed
        records.append(
            {
                "vehicle": str(vehicle),
                "route": _route_signature(route_id, aliases),
                value_name: _round_number(value),
            }
        )
    return _sorted(records)


def _canonical_v_pi(raw: Any, aliases: Mapping[Any, str]) -> List[Dict[str, Any]]:
    records = []
    if not isinstance(raw, Mapping):
        return records
    for route_id, vehicles in raw.items():
        records.append(
            {
                "route": _route_signature(route_id, aliases),
                "vehicles": sorted(str(vehicle) for vehicle in (vehicles or [])),
            }
        )
    return _sorted(records)


def _canonical_subpaths(raw: Any, aliases: Mapping[Any, str]) -> List[Dict[str, Any]]:
    records = []
    if not isinstance(raw, Mapping):
        return records
    for raw_key, arcs in raw.items():
        parsed = _tuple_key(raw_key)
        if len(parsed) != 3:
            continue
        # solver_context_v2 stores subpaths as (pi,k,l), while older
        # artifacts may use (k,l,pi). Resolve by locating the route id.
        if parsed[0] in aliases or str(parsed[0]) in aliases:
            route_id, k, l = parsed
        else:
            k, l, route_id = parsed
        normalized_arcs = [list(_pair(arc)) for arc in (arcs or [])]
        records.append(
            {
                "k": k,
                "l": l,
                "route": _route_signature(route_id, aliases),
                "arcs": normalized_arcs,
            }
        )
    return _sorted(records)


def default_formulation_profile() -> Dict[str, Any]:
    return {
        "profile": "compact_IPHLRD_verified_v1",
        "single_allocation": True,
        "access_route_assignment": "equality_for_non_diagonal_assignments",
        "flow_entry": "equality",
        "flow_exit": "equality",
        "same_hub_od_flow": "allowed_without_interhub_route",
        "hub_pair_flow_assignment": "equality_for_all_distinct_pairs",
        "empty_Pi_kl_semantics": "forces_assigned_pair_flow_to_zero",
        "hub_route_capacity": "arc_wise_grounded_subpath",
        "route_activation": "vehicle_specific_U_v_pi_times_all_visited_hub_openings",
        "objective": "access_route_cost_plus_hub_route_vehicle_cost",
    }


def build_benchmark_manifest(
    solver_context: Mapping[str, Any],
    *,
    formulation_profile: Mapping[str, Any] | None = None,
) -> Dict[str, Any]:
    """Build the canonical benchmark manifest from a solver-ready context."""
    access_routes, access_aliases = _access_records(solver_context)
    hub_routes, hub_aliases = _hub_records(solver_context)
    vehicles = solver_context.get("vehicles") or {}
    vehicle_records = []
    if isinstance(vehicles, Mapping):
        for vehicle_id, raw in vehicles.items():
            vehicle = raw if isinstance(raw, Mapping) else {}
            vehicle_records.append(
                {
                    "id": str(vehicle_id),
                    "capacity": _round_number(vehicle.get("capacity")),
                    "speed": _round_number(vehicle.get("speed")),
                    "fixed_cost": _round_number(vehicle.get("fixed_cost")),
                    "variable_cost": _round_number(vehicle.get("variable_cost")),
                    "roles": sorted(str(role) for role in vehicle.get("roles", [])),
                    "rail_only": bool(vehicle.get("rail_only", False)),
                }
            )

    q_v = solver_context.get("Q_v") or {}
    q_records = []
    if isinstance(q_v, Mapping):
        q_records = _sorted(
            {"vehicle": str(vehicle), "capacity": _round_number(value)}
            for vehicle, value in q_v.items()
        )

    scenario = solver_context.get("scenario") or {}
    manifest = {
        "manifest_version": BENCHMARK_MANIFEST_VERSION,
        "instance": {
            "instance_id": solver_context.get("instance_id"),
            "N": _sorted(_atom(node) for node in solver_context.get("N", [])),
            "D": _sorted(list(_pair(pair)) for pair in solver_context.get("D", [])),
            "demand": _canonical_demand(solver_context),
            "p": int(solver_context.get("p")),
            "candidate_hubs": _sorted(
                _atom(hub) for hub in solver_context.get("candidate_hubs", [])
            ),
            "access_policy": solver_context.get("access_policy"),
            "scenario": {
                "type": scenario.get("type"),
                "variant": scenario.get("variant"),
                "failed_hubs": _sorted(_atom(hub) for hub in scenario.get("failed_hubs", [])),
                "blocked_arcs": _sorted(list(_pair(arc)) for arc in scenario.get("blocked_arcs", [])),
                "arc_direction": scenario.get("arc_direction"),
            },
        },
        "access_network": {
            "route_count": len(access_routes),
            "routes": access_routes,
            "P_k": _canonical_pair_route_map(
                {
                    (hub, hub): route_ids
                    for hub, route_ids in (solver_context.get("P_k") or {}).items()
                },
                access_aliases,
            ),
        },
        "hub_network": {
            "route_count": len(hub_routes),
            "routes": hub_routes,
            "Pi_kl": _canonical_pair_route_map(solver_context.get("Pi_kl") or {}, hub_aliases),
            "V_pi": _canonical_v_pi(solver_context.get("V_pi") or {}, hub_aliases),
            "subpath_arcs": _canonical_subpaths(
                solver_context.get("subpath_arcs") or {}, hub_aliases
            ),
        },
        "vehicle_and_cost_data": {
            "vehicles": _sorted(vehicle_records),
            "Q_v": q_records,
            "c_v_pi": _canonical_hub_route_vehicle_values(
                solver_context.get("c_v_pi") or {}, hub_aliases, value_name="cost"
            ),
            "U_v_pi": _canonical_hub_route_vehicle_values(
                solver_context.get("U_v_pi") or {}, hub_aliases, value_name="bound"
            ),
        },
        "formulation_profile": dict(formulation_profile or default_formulation_profile()),
    }
    return manifest


def stable_manifest_sha256(manifest: Mapping[str, Any]) -> str:
    payload = json.dumps(
        manifest,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def build_manifest_record(
    solver_context: Mapping[str, Any],
    *,
    formulation_profile: Mapping[str, Any] | None = None,
) -> Dict[str, Any]:
    manifest = build_benchmark_manifest(
        solver_context,
        formulation_profile=formulation_profile,
    )
    return {
        "status": "PASS",
        "manifest_sha256": stable_manifest_sha256(manifest),
        "manifest": manifest,
    }


def compare_benchmark_manifests(
    left: Mapping[str, Any], right: Mapping[str, Any]
) -> Dict[str, Any]:
    left_hash = stable_manifest_sha256(left)
    right_hash = stable_manifest_sha256(right)
    mismatched_sections = [
        section
        for section in sorted(set(left) | set(right))
        if left.get(section) != right.get(section)
    ]
    return {
        "status": "PASS" if left_hash == right_hash else "FAIL",
        "equivalent": left_hash == right_hash,
        "left_sha256": left_hash,
        "right_sha256": right_hash,
        "mismatched_sections": mismatched_sections,
    }


def reference_entry_is_verified(entry: Any) -> bool:
    if not isinstance(entry, Mapping):
        return False
    status = str(entry.get("status") or "").upper()
    objective = entry.get("objective")
    manifest_hash = entry.get("benchmark_manifest_sha256")
    infeasible_5420 = (
        status == "VALIDATED_INFEASIBLE"
        and entry.get("feasibility_class") == "infeasible"
        and entry.get("certificate_status") == "PASS"
        and entry.get("independent_validation") == "PASS"
    )
    return (
        (status in VERIFIED_REFERENCE_STATUSES or infeasible_5420)
        and (objective is not None or infeasible_5420)
        and isinstance(manifest_hash, str)
        and len(manifest_hash) == 64
    )
