"""CAB-only process worker: original binding, plus bounded representation adapter."""
from __future__ import annotations
import os
from pathlib import Path
import sys

import cab_worker as base
from prepare import require, read, sha
from cab_repr_policy import install
from cab_scope_v4_policy import install as install_scope
from cab_scope_v5_policy import install_sources, install_accounting
from cab_precision_policy import install_precision


def execute_bound(engine, run_dir):
    # Same immutable run checks as cab_worker.execute_bound. This worker has
    # its own hash and cannot be used to resume any earlier protocol run.
    require(Path(os.environ["HLRD_SAFE_EXPERIMENT_RUN_DIR"]).resolve() == run_dir and
            Path(os.environ["HLRD_SAFE_EXPERIMENT_RUN_SPEC"]).resolve() == run_dir/"run_spec.json",
            "Native invocation paths differ")
    binding = read(run_dir / "cab_binding.json")
    ident = read(run_dir / "reviewer96_run.json")
    require(ident["cab_binding_sha256"] == sha(run_dir / "cab_binding.json"), "CAB binding changed")
    require(ident["spec_sha256"] == sha(run_dir / "run_spec.json"), "Run spec changed")
    require(binding["worker_sha256"] == sha(Path(__file__)), "CAB candidate-hub scope worker changed")
    require(binding["engine_identity_sha256"] == sha(engine / "reviewer96_identity.json"), "Engine changed")
    for name, item in binding["inputs"].items():
        require(sha(Path(item["path"])) == item["sha256"], f"Input changed: {name}")
    install_precision(engine, ident["system"])
    install_sources(engine, ident["system"])
    case = base.install_dataset_binding(engine, binding["inputs"])
    if ident["system"] in ("M1", "M2"):
        install_accounting(case)
    run = case.load_run_spec(run_dir / "run_spec.json")
    require(run.evidence_mode == "live_api" and run.instance.instance_id == binding["profile"]
            and run.scenario == binding["scenario"], "Frozen CAB run identity mismatch")
    case.experiment_information_artifact(run)
    _, ctx = case.build_context(run, run.primary_access_policy)
    solver_context = case.build_solver_context(ctx)
    manifest = case.build_manifest_record(solver_context)
    require(manifest["manifest_sha256"] == binding["benchmark_manifest_sha256"],
            "Native CAB benchmark identity differs from offline audit")
    os.environ.pop("HLRD_SAFE_PRIVATE_DISRUPTION_ORACLE", None)
    if run.scenario != "standard":
        oracle = run_dir / ".private/disruption_oracle.json"
        require(sha(oracle) == binding["oracle_sha256"], "CAB private oracle changed")
        os.environ["HLRD_SAFE_PRIVATE_DISRUPTION_ORACLE"] = str(oracle)
        case.load_private_disruption_oracle(run)
    # Only baseline agent calls get the adapter. All native gates and budgets
    # are still executed. M2 keeps its native package-aware normalization.
    if ident["system"] in ("M0", "M1"):
        install()
    if ident["system"] in ("M1", "M2"):
        install_scope(run_dir, solver_context, binding["scenario"])
    case.main()


def audit(engine, staged, system, snapshot, destination):
    install_precision(engine, system)
    install_sources(engine, system)
    return native_audit(engine, staged, system, snapshot, destination)

native_audit = base.native_audit

if __name__ == "__main__":
    base.native_audit = audit
    base.execute_bound = execute_bound
    base.main()
