"""Narrow CAB-only native runner overlay; no changes to the archived engines."""
import sys
from pathlib import Path
from cab_scope_v5_policy import _Sources, require
from cab_precision_native import PRECISION

HERE=Path(__file__).resolve().parent
REL="src/hlrd_safe/security/named_native_runner.py"
COMMAND="str(Path(__file__).with_name('named_native_worker.py')),"
NATIVE="    native = load_bounded(result_path)\n"
META="        'native_solver_attributes': native['attributes'],\n"

def runner_source(engine, system):
    require(system in ("M1","M2"), "Precision applies only to M1/M2")
    original=(engine/REL).read_text()
    require(all(original.count(x)==1 for x in (COMMAND,NATIVE,META)),
            "Unknown archived native runner structure")
    # Use the existing -I subprocess, clean env, time budget, local licence,
    # validated JSON and (M2 only) guard_path argument, all unchanged.
    changed=original.replace(COMMAND,repr(str(HERE/"cab_precision_native.py"))+
                             ", str(Path(__file__).resolve().parents[2]),")
    changed=changed.replace(NATIVE,NATIVE+
        "    if native.get('cab_trusted_solver_precision') != "+repr(PRECISION)+":\n"
        "        raise ValueError('CAB trusted solver precision not applied')\n")
    changed=changed.replace(META,META+
        "        'cab_trusted_solver_precision': native['cab_trusted_solver_precision'],\n")
    return changed.encode()

def install_precision(engine,system):
    if system not in ("M1","M2"):
        return
    hook=_Sources(engine,{REL:runner_source(engine,system)})
    require(not set(hook.sources).intersection(sys.modules),"Install precision before native imports")
    sys.meta_path.insert(0,hook)
    return hook
