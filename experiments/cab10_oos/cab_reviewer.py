#!/usr/bin/env python3
"""CAB-only launch adapter around the existing reviewer96 interface.

No existing engine or reviewer file is changed. Native setup, qualification,
HITL, recovery, provider call, code sandbox and solver are delegated unchanged.
"""
from __future__ import annotations
import argparse
from contextlib import contextmanager
import copy
import datetime as dt
import json
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from prepare import (ROOT, SYSTEMS, SCENARIOS, PROFILES, adapt, source_plans,
                     validate_cab, schedule, require, read, sha, digest, dump)
from cab_worker import input_binding, make_oracle, exposure_sensitivity

HERE = Path(__file__).resolve().parent
WORKER = HERE / "cab_worker.py"
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from reviewer96 import launcher as l

# No mixing with existing published/MH reviewer runs.
l.WORK = ROOT / "outputs" / "cab10_reviewer"
ORIGINAL_CALL = l.call
ORIGINAL_VERIFY_ENGINE = l.verify_engine

def archive_engine(system):
    require(system in SYSTEMS,"Unknown CAB engine")
    return l.WORK/"engines"/(system+"_exact_archive")

def archive_identity(system):
    # Read the actual immutable source manifest, not a self-reported working checksum.
    _,catalog=l.asset()
    group=l.SYSTEMS[system][0]
    source={r["path"]:r["sha256"] for r in catalog["groups"][group]["files"]}
    provenance=read(ROOT/"release/5.42.96/input_provenance.json")
    for r in provenance["files"]:
        if r["path"].startswith("data/"):
            require(r["path"] not in source or source[r["path"]]==r["sha256"],
                    "Archived runtime data conflicts")
            source[r["path"]]=r["sha256"]
    return {"version":"5.42.96","system":system,"source_group":group,
            "overlays":[],"files":[{"path":p,"sha256":d} for p,d in sorted(source.items())],
            "historical_evidence_modified":False,"checker_revision":"archived",
            "cab_source_policy":"exact_archived_engine_bytes"}

def verify_archived_engine(system):
    expected=archive_identity(system)
    observed=ORIGINAL_VERIFY_ENGINE(system)
    require(observed==expected,"Engine identity does not match immutable archive")
    return observed

def restore_archived_engine(system):
    from hlrd_safe.evidence import materialize
    engine=archive_engine(system)
    if engine.exists():
        return verify_archived_engine(system)
    expected=archive_identity(system)
    group=expected["source_group"]
    materialize(ROOT,group,engine)
    for r in expected["files"]:
        if not r["path"].startswith("data/"): continue
        p=engine/r["path"]
        if p.exists():
            require(sha(p)==r["sha256"],"Conflicting archived input")
        else:
            src=ROOT/"release/5.42.96/runtime_inputs"/r["path"]
            require(sha(src)==r["sha256"],"Packaged original runtime input changed")
            p.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,p)
    dump(engine/"reviewer96_identity.json",expected)
    return verify_archived_engine(system)

@contextmanager
def archive_bound_engine(ident):
    require(ident["system"] in SYSTEMS and ident["engine_revision"]=="archived"
            and ident.get("cab_binding_sha256"),"Non-archival or non-CAB run refused")
    verify_archived_engine(ident["system"])
    yield

# Existing reviewer setup/qualification/continuation still perform their normal
# checks, but the CAB-only launcher selects a byte-exact archived source group.
# No prospective checker overlay is applied and no original file is edited.
l.engine=archive_engine
l.restore=restore_archived_engine
l.verify_engine=verify_archived_engine
l.bound_engine=archive_bound_engine

STAGE_FILES = ("status.json","schedule.json","draft_specs.json","private_reference_registry.json",
               "inputs/city_info_cab_10.csv","inputs/demand_cab_10.csv","inputs/cab_selection.json")

def integration_hashes():
    return {name: sha(HERE / name) for name in ("prepare.py","cab_worker.py","cab_reviewer.py")}

def stage_hashes(stage):
    return {p: sha(stage / p) for p in STAGE_FILES}

def process(args, **kwargs):
    subprocess.run([str(x) for x in args], check=True, **kwargs)

def preflight(cab, stage):
    """Full local native grounding and primal-witness audit, no paid calls."""
    stage, cab = stage.resolve(), cab.resolve()
    target = stage / "native_preflight.json"
    require(not target.exists(), "Preflight already exists; use a new stage")
    bundle = validate_cab(cab)
    require(read(stage / "private_reference_registry.json") == bundle,
            "Staged reference registry does not match local original")
    cells = schedule(bundle)
    require(read(stage / "schedule.json") == cells, "Staged schedule changed")
    plans = source_plans()
    drafts = read(stage / "draft_specs.json")
    regenerated = []
    for c in cells:
        system = c["system"]
        plan_sha, rows = plans[system]
        found = [r for r in rows if r["instance"]["instance_id"] == "MH"+c["profile"][3:]
                 and r["scenario"] == c["scenario"]]
        require(len(found) == 1, "Source spec missing")
        regenerated.append({"source_plan_sha256":plan_sha, "source_run_id":found[0]["run_id"],
                            "draft":adapt(found[0],system,c,bundle,stage/"inputs")})
    require(regenerated == drafts, "Staged drafts differ from independently adapted archival plans")
    stage_before = stage_hashes(stage)
    hashes = integration_hashes()
    records, identities = {}, {}
    # Use the original reviewer's venv if it has been prepared; otherwise use
    # the current Python for offline-only checks. Never install or call provider here.
    python = l.python_path() if l.python_path().is_file() else Path(sys.executable)
    clean = l.clean_env()
    clean["PYTHONDONTWRITEBYTECODE"]="1"
    clean.pop("OPENAI_API_KEY",None)
    with tempfile.TemporaryDirectory(prefix="cab10_preflight_") as tmp:
        tmp = Path(tmp)
        snapshot = tmp/"reference_snapshot.json"
        process([python,WORKER,"reference","--cab",cab,"--stage",stage,"--output",snapshot],env=clean)
        for system in SYSTEMS:
            l.restore(system)
            identities[system]=l.sha(l.engine(system)/"reviewer96_identity.json")
            out=tmp/(system+".json")
            print(f"Auditing {system}: 54 cells, no provider or solver calls",flush=True)
            process([python,WORKER,"audit","--engine",l.engine(system),"--stage",stage,
                     "--system",system,"--snapshot",snapshot,"--output",out],env=clean)
            records[system]=read(out)
            l.verify_engine(system)
    for i in range(54):
        a,b,c=(records[s][i] for s in SYSTEMS)
        require(a["profile"]==b["profile"]==c["profile"] and
                a["scenario"]==b["scenario"]==c["scenario"] and
                a["grounding_signature_sha256"]==b["grounding_signature_sha256"]==c["grounding_signature_sha256"] and
                a["benchmark_manifest_sha256"]==b["benchmark_manifest_sha256"]==c["benchmark_manifest_sha256"],
                "Cross-system native grounding differs")
    require(stage_before==stage_hashes(stage) and hashes==integration_hashes(),
            "Inputs/integration changed during audit")
    sensitivity=exposure_sensitivity(cab,bundle)
    document={"status":"PASS_NATIVE_OFFLINE","systems":records,"planned_cells":162,
              "stage_hashes":stage_before,"integration_hashes":hashes,
              "engine_identity_sha256":identities,"provider_calls":0,"solver_runs":0,
              "live_backend_qualified":False,"source_policy":"exact_archived_engine_bytes",
              "frozen_exposure_sensitivity":sensitivity}
    dump(target,document)
    print(json.dumps({"status":document["status"],"cells":162,
                      "native_reference_witness_pass":sum(len(v) for v in records.values()),
                      "raw_primal_pass":sum(r["original_primal_validation"]=="PASS" for v in records.values() for r in v),
                      "frozen_blockage_links_changed_in_one_witness":sum(r["changed"] for r in sensitivity),
                      "preflight":str(target)},indent=2))

def check_stage(stage, system):
    pf=read(stage/"native_preflight.json")
    require(pf["status"]=="PASS_NATIVE_OFFLINE" and pf["planned_cells"]==162 and
            pf["source_policy"]=="exact_archived_engine_bytes" and
            pf["integration_hashes"]==integration_hashes() and pf["stage_hashes"]==stage_hashes(stage),
            "CAB preflight absent, changed or incomplete")
    l.verify_engine(system)
    require(pf["engine_identity_sha256"][system]==l.sha(l.engine(system)/"reviewer96_identity.json"),
            "Engine differs from offline preflight")
    return pf

def run_bound_call(cmd, **kwargs):
    # Intercept ONLY the native single-case command, not qualification, licence
    # probes, Docker backend, review, continuation or generated-solver calls.
    if len(cmd)==2 and str(cmd[1]).endswith("/scripts/run_three_configuration_case.py"):
        env=kwargs["env"]
        run=Path(env["HLRD_SAFE_EXPERIMENT_RUN_DIR"]).resolve()
        ident=l.read(run/"reviewer96_run.json")
        require(run.parent==(l.WORK/"runs").resolve() and ident.get("cab_binding_sha256"),
                "Non-CAB run refused")
        binding=read(run/"cab_binding.json")
        stage=Path(binding["stage"])
        require(sha(run/"cab_binding.json")==ident["cab_binding_sha256"] and
                sha(stage/"native_preflight.json")==binding["preflight_sha256"],
                "CAB identity changed")
        check_stage(stage,ident["system"])
        return ORIGINAL_CALL([cmd[0],WORKER,"execute","--engine",l.engine(ident["system"]),
                              "--run-dir",run],**kwargs)
    return ORIGINAL_CALL(cmd,**kwargs)

def start(a):
    require(a.live, "Explicit --live required")
    if a.scenario=="route_blockage":
        require(a.accept_frozen_exposure_targets,
                "Review the exposure sensitivity report and explicitly accept the original frozen targets")
    stage=a.stage.resolve()
    pf=check_stage(stage,a.system)
    source=next(x for x in read(stage/"draft_specs.json")
                if x["draft"]["configuration"]==SYSTEMS[a.system][1] and
                x["draft"]["instance"]["instance_id"]==a.profile and x["draft"]["scenario"]==a.scenario)
    audit=next(x for x in pf["systems"][a.system] if x["profile"]==a.profile and x["scenario"]==a.scenario)
    require(audit["draft_sha256"]==digest(source["draft"]), "Draft differs from audited cell")
    # Model/endpoint/temperature are not silently changed.
    spec=copy.deepcopy(source["draft"])
    require(a.model==spec["model_name"] and a.endpoint==spec["provider_base_url"],
            "Use the frozen paper model and provider; a different model needs a separate protocol")
    q=Path(l.read(l.WORK/("settings_"+a.system+".json"))["qualification"])
    l.qualification_env(a.system,q)
    rid="cab10_"+a.system.lower()+"_"+a.profile.lower()+"_"+a.scenario+"_"+dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid.uuid4().hex[:8]
    spec.update(run_id=rid,experiment_id=rid,evidence_mode="live_api")
    spec["metadata"].update(candidate_id="candidate_"+rid,plan_role="cab10_prospective",
                            cohort_role="cab10_oos", execution_authorized=False,
                            confirmatory_execution_authorized=False)
    spec["data_paths"]["manual_root"]=str(l.engine(a.system)/"manual_baseline/HLRD_paper_aligned")
    run=l.WORK/"runs"/rid
    # Prevent silently replacing a measured cell. Explicit recovery continues
    # a saved M2 run; repeated independent attempts need a new protocol.
    for p in (l.WORK/"runs").glob(f"cab10_{a.system.lower()}_{a.profile.lower()}_{a.scenario}_*"):
        raise ValueError(f"Cell already has a run: {p}; inspect status/recover instead")
    run.mkdir(parents=True,exist_ok=False)
    dump(run/"source_spec_template.json",source)
    dump(run/"run_spec.json",spec)
    bundle=read(stage/"private_reference_registry.json")
    binding={"profile":a.profile,"scenario":a.scenario,"stage":str(stage),
             "preflight_sha256":sha(stage/"native_preflight.json"),
             "worker_sha256":sha(WORKER),"engine_identity_sha256":pf["engine_identity_sha256"][a.system],
             "inputs":input_binding(stage,bundle),
             "benchmark_manifest_sha256":audit["benchmark_manifest_sha256"],
             "frozen_exposure_targets_accepted":bool(a.accept_frozen_exposure_targets)}
    if a.scenario!="standard":
        oracle=run/".private/disruption_oracle.json";oracle.parent.mkdir()
        dump(oracle,make_oracle(a.profile,a.scenario,audit["reference_sha256"],
                                audit["benchmark_manifest_sha256"],bundle["reference_manifest_sha256"]))
        binding["oracle_sha256"]=sha(oracle)
    dump(run/"cab_binding.json",binding)
    ident={"version":"5.42.96","system":a.system,"run_id":rid,
           "source_run_id":source["source_run_id"],"source_plan_sha256":source["source_plan_sha256"],
           "spec_sha256":sha(run/"run_spec.json"),"qualification":str(q),
           "qualification_sha256":sha(q),"included_in_published_results":False,
           "engine_revision":l.read(l.engine(a.system)/"reviewer96_identity.json")["checker_revision"],
           "cab_binding_sha256":sha(run/"cab_binding.json")}
    dump(run/"reviewer96_run.json",ident)
    return l.execute(run,ident)

def main():
    l.call=run_bound_call
    args=sys.argv[1:]
    if not args or args[0] in ("-h","--help"):
        print("CAB commands: preflight, setup, run, status, review, decide, clarify, resume, feedback, recover, report, fetch-evidence")
        print("Use --help after preflight/run or any native reviewer command.")
        return 0
    if args[0]=="preflight":
        p=argparse.ArgumentParser(description="Offline CAB native qualification")
        p.add_argument("--cab",type=Path,required=True);p.add_argument("--stage",type=Path,required=True)
        a=p.parse_args(args[1:]);preflight(a.cab,a.stage)
        return 0
    if args[0]=="run":
        p=argparse.ArgumentParser(description="Run one audited CAB cell using the original engine")
        p.add_argument("--stage",type=Path,required=True);p.add_argument("--system",choices=SYSTEMS,required=True)
        p.add_argument("--profile",choices=PROFILES,required=True);p.add_argument("--scenario",choices=SCENARIOS,required=True)
        p.add_argument("--model",required=True);p.add_argument("--endpoint",required=True);p.add_argument("--live",action="store_true")
        p.add_argument("--accept-frozen-exposure-targets",action="store_true",
                       help="Explicitly retain original route blockage targets after reviewing sensitivity")
        a=p.parse_args(args[1:])
        result=start(a)
        print(json.dumps(result,indent=2,default=str).replace("reviewer.py","experiments/cab10_oos/cab_reviewer.py"))
        return 0
    require(args[0] in ("setup","status","review","decide","clarify","resume","feedback","recover","report","fetch-evidence"),
            "Unsupported CAB command")
    print("Use experiments/cab10_oos/cab_reviewer.py for every continuation, even if native instructions say reviewer.py.",flush=True)
    return l.main(args)

if __name__=="__main__":
    try:
        raise SystemExit(main())
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as exc:
        print(json.dumps({"status":"BLOCKED","reason":str(exc)}),file=sys.stderr)
        raise SystemExit(2)
