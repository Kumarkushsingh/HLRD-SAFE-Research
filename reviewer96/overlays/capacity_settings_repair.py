def _capacity_settings_repair(diagnostics):
    """Tailor repair guidance to the recorded capacity-proof blocker."""
    name = "executable_capacity_orientation_fidelity"
    fidelity = diagnostics.get(f"fidelity:{name}") or {}
    check = (fidelity.get("nonpassing_checks") or fidelity.get("checks") or {}).get(name) or {}
    proofs = (check.get("evidence") or {}).get("capacity_proofs") or {}
    reason = "data normalization depends on unbound execution settings"
    if not any((proof.get("evidence") or {}).get("reason") == reason for proof in proofs.values()):
        return ""

    return (
        "The capacity proof stopped before inspecting the arc-capacity rows because "
        "the pre-model block reads solver execution settings. In build_compact_hlrd_model, "
        "move the settings-only block (for example config = dict(solver_config or {}) "
        "and config.update(solver_params or {})) immediately after Model(...) and "
        "before the parameter application loop. Preserve merge precedence. Keep "
        "those settings confined to solver parameter application; never use them "
        "for grounded data or model rows. Preserve the current passing sparse-map "
        "and arc-scope code. Do not flip the capacity inequality or rewrite its "
        "operands to address this blocker. Resolve any other independently reported "
        "failures using their own diagnostics."
    )
