from typing import Dict, Any, Optional
import gurobipy as gp
from gurobipy import GRB

FORMULATION_SHA256 = "0d1613c573bf66f8ef4043c0ed4b482c7c88191d0235e4e5375e52482b6a7b71"


def _require(context: Dict[str, Any], key: str):
    if key not in context:
        raise KeyError(f"GROUNDING_ESCALATION_REQUIRED: missing verified context key {key}")
    return context[key]


def _tuple_key(key, arity):
    if isinstance(key, tuple):
        return key
    if isinstance(key, list):
        return tuple(key)
    if isinstance(key, str):
        parts = tuple(key.split(","))
        if len(parts) == arity:
            result = []
            for part in parts:
                try:
                    result.append(int(part))
                except ValueError:
                    result.append(part)
            return tuple(result)
    return key


def _normalize_pair_map(mapping):
    return {_tuple_key(key, 2): value for key, value in mapping.items()}


def _normalize_scalar_map(mapping):
    return dict(mapping)


def _value(mapping, key):
    if key in mapping:
        return mapping[key]
    if isinstance(key, tuple):
        text = ",".join(str(part) for part in key)
        if text in mapping:
            return mapping[text]
    raise KeyError(key)


def build_compact_hlrd_model(
    context: Dict[str, Any],
    solver_config: Optional[Dict[str, Any]] = None,
    solver_params: Optional[Dict[str, Any]] = None,
):
    N = list(_require(context, "N"))
    D = [_tuple_key(pair, 2) for pair in _require(context, "D")]
    P = list(_require(context, "P"))
    P_k = _normalize_scalar_map(_require(context, "P_k"))
    Pi = list(_require(context, "Pi"))

    # Mandatory verified scenario-grounding inputs are read fail-closed before normalization.
    candidate_hubs_from_verified_context = _require(context, "candidate_hubs")
    route_arcs_from_verified_context = _require(context, "route_arcs")
    Pi_kl_from_verified_context = _require(context, "Pi_kl")
    subpath_arcs_from_verified_context = _require(context, "subpath_arcs")
    route_nodes_from_verified_context = _require(context, "route_nodes")

    candidate_hubs = list(candidate_hubs_from_verified_context)
    route_arcs = _normalize_scalar_map(route_arcs_from_verified_context)
    Pi_kl = Pi_kl_from_verified_context
    subpath_arcs = subpath_arcs_from_verified_context
    route_nodes = _normalize_scalar_map(route_nodes_from_verified_context)
    route_members = _normalize_scalar_map(_require(context, "route_members"))
    V_pi = _normalize_scalar_map(_require(context, "V_pi"))
    Q_v = _normalize_scalar_map(_require(context, "Q_v"))
    U_v_pi = _normalize_pair_map(_require(context, "U_v_pi"))
    c_rho = _normalize_scalar_map(_require(context, "c_rho"))
    c_v_pi = _normalize_pair_map(_require(context, "c_v_pi"))
    w = _normalize_pair_map(_require(context, "w"))
    if not candidate_hubs:
        raise ValueError("GROUNDING_ESCALATION_REQUIRED: candidate_hubs is empty")
    p = _require(context, "p")

    model = gp.Model("compact_IPHLRD")
    if solver_config:
        for key, value in solver_config.items():
            if hasattr(model.Params, key):
                setattr(model.Params, key, value)
    if solver_params:
        for key, value in solver_params.items():
            if hasattr(model.Params, key):
                setattr(model.Params, key, value)

    # REQ_VARIABLE_DOMAINS
    x = model.addVars(N, N, vtype=GRB.BINARY, name="x")
    z = model.addVars(P, vtype=GRB.BINARY, name="z")
    y = model.addVars(D, N, N, lb=0.0, vtype=GRB.CONTINUOUS, name="y")
    f = model.addVars(
        [(k, l, pi) for k in N for l in N if k != l for pi in Pi_kl.get((k, l), [])],
        lb=0.0, vtype=GRB.CONTINUOUS, name="f"
    )
    u = model.addVars(
        [(v, pi) for pi in Pi for v in V_pi[pi]],
        lb=0.0, vtype=GRB.INTEGER, name="u"
    )

    variables = {"x": x, "z": z, "y": y, "f": f, "u": u}
    constraints = {}
    constraints["node_assignment"] = []
    constraints["hub_activation"] = []
    constraints["hub_selection"] = []
    constraints["access_route_consistency"] = []
    constraints["flow_entry"] = []
    constraints["flow_exit"] = []
    constraints["hub_route_flow_assignment"] = []
    constraints["arc_wise_route_capacity"] = []
    constraints["hub_route_realizability"] = []
    constraints["variable_domains"] = []

    # REQ_NODE_ASSIGNMENT
    for i in N:
        constraints["node_assignment"].append(
            model.addConstr(
                gp.quicksum(x[i, k] for k in N) == 1,
                name=f"REQ_NODE_ASSIGNMENT[{i}]"
            )
        )

    # REQ_HUB_ACTIVATION
    for i in N:
        for k in N:
            constraints["hub_activation"].append(
                model.addConstr(
                    x[i, k] <= x[k, k],
                    name=f"REQ_HUB_ACTIVATION[{i},{k}]"
                )
            )

    non_candidate_hubs = set(N) - set(candidate_hubs)
    for k in non_candidate_hubs:
        constraints["hub_activation"].append(
            model.addConstr(
                x[k, k] == 0,
                name=f"CANDIDATE_HUB_ELIGIBILITY_DIAGONAL[{k}]"
            )
        )
        for i in N:
            constraints["hub_activation"].append(
                model.addConstr(
                    x[i, k] == 0,
                    name=f"CANDIDATE_HUB_ELIGIBILITY_ASSIGNMENT[{i},{k}]"
                )
            )

    # REQ_HUB_SELECTION
    constraints["hub_selection"].append(
        model.addConstr(
            gp.quicksum(x[k, k] for k in candidate_hubs) == p,
            name="REQ_HUB_SELECTION"
        )
    )

    # REQ_ACCESS_ROUTE_CONSISTENCY
    for i in N:
        for k in N:
            if i != k:
                constraints["access_route_consistency"].append(
                    model.addConstr(
                        x[i, k] == gp.quicksum(
                            z[rho] for rho in P_k.get(k, [])
                            if i in route_members[rho]
                        ),
                        name=f"REQ_ACCESS_ROUTE_CONSISTENCY[{i},{k}]"
                    )
                )

    # REQ_FLOW_ENTRY and REQ_FLOW_EXIT
    for i, j in D:
        for k in N:
            constraints["flow_entry"].append(
                model.addConstr(
                    gp.quicksum(y[i, j, k, l] for l in N) ==
                    _value(w, (i, j)) * x[i, k],
                    name=f"REQ_FLOW_ENTRY[{i},{j},{k}]"
                )
            )
        for l in N:
            constraints["flow_exit"].append(
                model.addConstr(
                    gp.quicksum(y[i, j, k, l] for k in N) ==
                    _value(w, (i, j)) * x[j, l],
                    name=f"REQ_FLOW_EXIT[{i},{j},{l}]"
                )
            )

    # REQ_HUB_ROUTE_FLOW
    for k in N:
        for l in N:
            if k != l:
                constraints["hub_route_flow_assignment"].append(
                    model.addConstr(
                        gp.quicksum(
                            f[k, l, pi] for pi in Pi_kl.get((k, l), [])
                        ) == gp.quicksum(
                            y[i, j, k, l] for i, j in D
                        ),
                        name=f"REQ_HUB_ROUTE_FLOW[{k},{l}]"
                    )
                )

    # REQ_ARC_CAPACITY
    for pi in Pi:
        for a, b in route_arcs[pi]:
            arc_load = gp.quicksum(
                f[k, l, grounded_pi]
                for k in N for l in N if k != l
                for grounded_pi in Pi_kl.get((k, l), [])
                if grounded_pi == pi
                and (a, b) in subpath_arcs.get((pi, k, l), [])
            )
            capacity = gp.quicksum(
                Q_v[v] * u[v, pi] for v in V_pi[pi]
            )
            constraints["arc_wise_route_capacity"].append(
                model.addConstr(
                    arc_load <= capacity,
                    name=f"REQ_ARC_CAPACITY[{pi},{a},{b}]"
                )
            )

    # REQ_HUB_ROUTE_REALIZABILITY
    for pi in Pi:
        for v in V_pi[pi]:
            for h in route_nodes[pi]:
                constraints["hub_route_realizability"].append(
                    model.addConstr(
                        u[v, pi] <= U_v_pi[(v, pi)] * x[h, h],
                        name=f"REQ_HUB_ROUTE_REALIZABILITY[{v},{pi},{h}]"
                    )
                )

    constraints["variable_domains"].append("enforced_by_gurobi_vtypes")
    constraints["hub_route_realizability"].append(
        "enforced_by_u_U_v_pi_x_and_grounded_route_nodes"
    )

    # OBJ_ACCESS_ROUTE_COST and OBJ_HUB_ROUTE_VEHICLE_COST
    access_route_selection_cost = gp.quicksum(
        c_rho[rho] * z[rho] for rho in P
    )
    hub_route_vehicle_cost = gp.quicksum(
        c_v_pi[(v, pi)] * u[v, pi]
        for pi in Pi for v in V_pi[pi]
    )
    model.setObjective(
        access_route_selection_cost + hub_route_vehicle_cost,
        GRB.MINIMIZE
    )
    model.update()
    return model, variables, constraints


def _status_name(code):
    names = {
        GRB.LOADED: "LOADED", GRB.OPTIMAL: "OPTIMAL", GRB.INFEASIBLE: "INFEASIBLE",
        GRB.INF_OR_UNBD: "INF_OR_UNBD", GRB.UNBOUNDED: "UNBOUNDED",
        GRB.CUTOFF: "CUTOFF", GRB.ITERATION_LIMIT: "ITERATION_LIMIT",
        GRB.NODE_LIMIT: "NODE_LIMIT", GRB.TIME_LIMIT: "TIME_LIMIT",
        GRB.SOLUTION_LIMIT: "SOLUTION_LIMIT", GRB.INTERRUPTED: "INTERRUPTED",
        GRB.SUBOPTIMAL: "SUBOPTIMAL", GRB.NUMERIC: "NUMERIC",
        GRB.USER_OBJ_LIMIT: "USER_OBJ_LIMIT"
    }
    return names.get(code, str(code))


def solve_compact_hlrd(
    context: Dict[str, Any],
    solver_config: Optional[Dict[str, Any]] = None,
    time_limit: float | None = None,
    mip_gap: float | None = None,
    output_flag: int = 0,
    **kwargs
):
    solver_config = dict(solver_config or {})
    solver_config["OutputFlag"] = output_flag
    if time_limit is not None:
        solver_config["TimeLimit"] = time_limit
    if mip_gap is not None:
        solver_config["MIPGap"] = mip_gap
    solver_params = kwargs.pop("solver_params", None)
    model, variables, constraints = build_compact_hlrd_model(
        context, solver_config=solver_config, solver_params=solver_params
    )
    model.optimize()
    solution = extract_solution(model, variables, constraints, context)
    return {
        "model": model,
        "variables": variables,
        "constraints": constraints,
        "solution": solution
    }


def extract_solution(
    model,
    variables: Dict[str, Any],
    constraints: Optional[Dict[str, Any]] = None,
    context: Optional[Dict[str, Any]] = None,
    **kwargs
):
    status_code = int(model.Status)
    feasible = model.SolCount > 0
    objective_value = float(model.ObjVal) if feasible else None
    objective_breakdown = {
        "access_route_selection_cost": 0.0,
        "hub_route_vehicle_cost": 0.0
    }
    selected_hubs = []
    selected_access_routes = []
    vehicle_assignments = []
    vehicle_counts = {}
    y_nonzero = {}
    f_nonzero = {}

    if feasible:
        for key in variables["x"]:
            if key[0] == key[1] and variables["x"][key].X > 0.5:
                selected_hubs.append(key[0])
        for rho in variables["z"]:
            value = variables["z"][rho].X
            if value > 0.5:
                selected_access_routes.append(rho)
                if context is not None:
                    objective_breakdown["access_route_selection_cost"] += (
                        _normalize_scalar_map(context["c_rho"])[rho] * value
                    )
        for key in variables["u"]:
            value = variables["u"][key].X
            if value > 1e-9:
                v, pi = key
                count = int(round(value))
                vehicle_assignments.append({
                    "vehicle": v,
                    "route": pi,
                    "count": count
                })
                vehicle_counts[f"{v},{pi}"] = count
                if context is not None:
                    coefficient = _normalize_pair_map(context["c_v_pi"])[(v, pi)]
                    objective_breakdown["hub_route_vehicle_cost"] += coefficient * value
        for key in variables["y"]:
            value = variables["y"][key].X
            if value > 1e-9:
                i, j, k, l = key
                y_nonzero[f"{i},{j},{k},{l}"] = value
        for key in variables["f"]:
            value = variables["f"][key].X
            if value > 1e-9:
                k, l, pi = key
                f_nonzero[f"{k},{l},{pi}"] = value

    return {
        "solver_status": _status_name(status_code),
        "solver_status_code": status_code,
        "objective_value": objective_value,
        "objective_breakdown": objective_breakdown,
        "selected_hubs": selected_hubs,
        "selected_access_routes": selected_access_routes,
        "vehicle_assignments": vehicle_assignments,
        "vehicle_counts": vehicle_counts,
        "y_nonzero": y_nonzero,
        "f_nonzero": f_nonzero
    }
