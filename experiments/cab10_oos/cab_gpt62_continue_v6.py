#!/usr/bin/env python3
"""CAB precision continuation: retain audited accepted runs, rerun CAB6 onward."""
import copy,json,sys,subprocess,tempfile
from pathlib import Path
from contextlib import contextmanager
import prepare as p
import cab_campaign as campaign
import cab_gpt62_scope_v5 as v5
import cab_gpt62_continue_v5 as prior
import cab_gpt62_scope_v6 as v6

HERE=Path(__file__).resolve().parent
KEYS={(f"CAB{i}",s) for s in ("standard","hub_failure") for i in range(1,19)} | {(f"CAB{i}","route_blockage") for i in range(1,6)}
STD={(f"CAB{i}","standard") for i in range(1,19)}
RECEIPT=v6.WORK/"retention_v6.json"

def checked_retention():
    standard,old,mid=prior.checked_retention()
    old_stage=Path(p.read(v5.WORK/"campaigns/M1/progress.json")["stage"]).resolve()
    with prior.continuation(standard,old,mid), v5.isolated() as c:
        pf,model_provider=campaign.stage_info(c,old_stage)
        rows=campaign.scan(c,old_stage,pf,"M1")
        keep={(r["profile"],r["scenario"]):r for r in rows if (r["profile"],r["scenario"]) in KEYS}
        p.require(set(keep)==KEYS and all(r["state"]=="FINALIZED" and r["validated_feasible"] is True for r in keep.values()),
                  "The 41 accepted M1 cases are incomplete or no longer valid")
        target=next(r for r in rows if (r["profile"],r["scenario"])==("CAB6","route_blockage"))
        p.require(target["state"]=="PAUSED_UNRESOLVED" and target["failure_classification"]=="executable_constraint_realization_error",
                  "Expected the original paused CAB6 numerical failure")
        p.require(all(r["state"]=="PENDING" for r in rows if (r["profile"],r["scenario"]) not in KEYS|{("CAB6","route_blockage")}),
                  "Unexpected additional v5 cases; review manually")
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/"accepted.json"
            p.dump(src,[keep[k] for k in sorted(KEYS-STD)])
            process=subprocess.run([str(c.l.python_path()),str(HERE/"cab_scope_v6_audit.py"),
                    str(c.l.engine("M1")),str(v5.WORK),str(src)],capture_output=True,text=True,check=True)
            new_entries=json.loads(process.stdout)
    entries=p.read(prior.RECEIPT)["runs"]+new_entries
    p.require(len(entries)==41 and {(e["profile"],e["scenario"]) for e in entries}==KEYS,"Unexpected retention evidence")
    record={"status":"PASS_OFFLINE_41_OF_41","system":"M1","target_workspace":v6.WORK.name,
            "prior_receipt_sha256":p.sha(prior.RECEIPT),"source_preflight_sha256":p.sha(old_stage/"native_preflight.json"),
            "source_failed_run_id":target["run_id"],"source_failed_result_sha256":target["result_sha256"],
            "retained_solver_settings":"original scope-v5 or audited earlier standard settings",
            "prospective_solver_precision":{"FeasibilityTol":1e-9,"IntFeasTol":1e-9,"IntegralityFocus":1},
            "runs":entries}
    RECEIPT.parent.mkdir(parents=True,exist_ok=True)
    if RECEIPT.exists():p.require(p.read(RECEIPT)==record,"Retention receipt changed")
    else:campaign.atomic_json(RECEIPT,record)
    by_key={(e["profile"],e["scenario"]):e for e in entries}
    for key,row in keep.items():
        e=by_key[key]
        row.update(source_workspace=e["source_workspace"],source_protocol="audited_pre_precision",
                   retention_audit_sha256=p.sha(RECEIPT))
    return keep,pf

def merge_rows(rows,retained):
    p.require(len(rows)==54 and set(retained)==KEYS,"Unexpected retention coverage")
    output=[]
    for row in rows:
        key=(row["profile"],row["scenario"])
        if key in retained:
            p.require(row["state"]=="PENDING" and not row.get("run_id") and row["attempts"]==0 and not row["incidents"],
                      "Duplicate retained cell: "+str(key))
            output.append(copy.deepcopy(retained[key]))
        else:output.append(dict(row,source_workspace=v6.WORK.name,source_protocol="scope_v6_precision"))
    p.require(len({(r["profile"],r["scenario"]) for r in output})==54,"Duplicate cell")
    return output

@contextmanager
def continuation(retained,source_pf):
    original=campaign.scan
    def scan(c,stage,pf,system):
        rows=original(c,stage,pf,system)
        if system!="M1" or c.l.WORK!=v6.WORK:return rows
        old={(r["profile"],r["scenario"]):r for r in source_pf["systems"]["M1"]}
        new={(r["profile"],r["scenario"]):r for r in pf["systems"]["M1"]}
        for key in KEYS:
            for field in ("benchmark_manifest_sha256","grounding_signature_sha256","reference_sha256"):
                p.require(old[key][field]==new[key][field],"Retained benchmark differs: "+str(key))
        return merge_rows(rows,retained)
    campaign.scan=scan
    try:yield
    finally:campaign.scan=original

def main():
    args=sys.argv[1:]
    if not args or args[0] in ("-h","--help"):
        print("CAB v6 precision: prepare, preflight, setup, campaign {status,run}, review/decide/resume")
        return 0
    if args[0]!="campaign":return v6.main(args)
    retained,pf=checked_retention()
    print(json.dumps({"retained_M1":41,"remaining_M1":13,"first_remaining":"CAB6 route_blockage",
                      "historical_runs_modified":False}),flush=True)
    with continuation(retained,pf):return v6.main(args)

if __name__=="__main__":
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,TypeError,RuntimeError,subprocess.SubprocessError,KeyboardInterrupt) as exc:
        if isinstance(exc,subprocess.CalledProcessError):print(exc.stderr[-2000:],file=sys.stderr)
        print(json.dumps({"status":"BLOCKED","reason":str(exc)}),file=sys.stderr)
        raise SystemExit(2)
