#!/usr/bin/env python3
"""CAB trusted native entry point. Original M1/M2 data-only workers, fixed precision.

No generated source is imported. The archived settings allowlist, model validation,
M2 capacity authority/readback, and worker error handling remain authoritative.
"""
import json
import sys
from pathlib import Path

PRECISION = {"FeasibilityTol": 1e-9, "IntFeasTol": 1e-9, "IntegralityFocus": 1}

def install(worker):
    original = worker.validate_settings
    def validate(value):
        return {**original(value), **PRECISION}
    worker.validate_settings = validate
    return original

def main():
    src = Path(sys.argv[1]).resolve()
    sys.path.insert(0,str(src))
    from hlrd_safe.security import named_native_worker as worker
    sys.argv = [str(worker.__file__), *sys.argv[2:]]
    original = install(worker)
    try:
        code = worker.main()
    finally:
        worker.validate_settings = original
    if code == 0:
        out = Path(sys.argv[3])
        payload = json.loads(out.read_text())
        # The original worker calls validate_settings immediately before setting
        # every validated key on the new Gurobi model.
        payload["cab_trusted_solver_precision"] = PRECISION
        out.write_text(json.dumps(payload, allow_nan=False))
    return code

if __name__ == "__main__":
    raise SystemExit(main())
