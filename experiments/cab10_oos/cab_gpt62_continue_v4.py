#!/usr/bin/env python3
"""CAB-only audited continuation; original files/results are never edited."""
from __future__ import annotations
import copy, json, sys, subprocess
from pathlib import Path
from contextlib import contextmanager
import prepare as p
import cab_campaign as campaign
import cab_gpt62_continue as earlier
import cab_gpt62_scope_v3 as v3
import cab_gpt62_scope_v4 as v4

HERE=Path(__file__).resolve().parent
KEYS={(f"CAB{i}","standard") for i in range(1,19)}
RECEIPT=v4.WORK/"retention_v4.json"

def checked_retention():
    rows, old_pf=earlier.checked_retention()
    old_entries=p.read(earlier.RECEIPT)["runs"]
    entries=[dict(e,source_workspace=v3.WORK.parent.joinpath("gpt62_sol_scope_v2").name) for e in old_entries]
    with v3.isolated() as c:
        stage=Path(p.read(v3.WORK/"campaigns/M1/progress.json")["stage"]).resolve()
        pf,_=campaign.stage_info(c,stage)
        c.check_stage(stage,"M1")
        row=campaign.inspect_cell(c,stage,pf,"M1","CAB18","standard")
        p.require(row["state"]=="FINALIZED" and row["status"]=="PASS" and row["validated_feasible"] is True and row["run_id"]=="cab10_m1_cab18_standard_20270101T163728Z_8a915831","CAB18 must pass its native original identity audit")
        run=v3.WORK/"runs"/row["run_id"]
        proc=subprocess.run([str(c.l.python_path()),str(HERE/"cab_scope_v4_audit.py"),str(run),str(c.l.engine("M1"))],capture_output=True,text=True,check=True)
        entry=json.loads(proc.stdout)
        p.require(entry["result_sha256"]==row["result_sha256"] and entry["run_id"]==row["run_id"],"CAB18 local evidence differs")
        entries.append(dict(entry,source_workspace=v3.WORK.name))
        rows[("CAB18","standard")]=dict(row,source_run_directory=str(run))
    # No new standard cells may be executed; persistent receipt binds the exact
    # historical results and is immutable once recorded.
    record={"status":"PASS_OFFLINE_18_OF_18","system":"M1","target_workspace":v4.WORK.name,"runs":entries}
    RECEIPT.parent.mkdir(parents=True,exist_ok=True)
    if RECEIPT.exists():
        p.require(p.read(RECEIPT)==record,"Retained evidence changed after initial v4 audit")
    else:
        campaign.atomic_json(RECEIPT,record)
    digest=p.sha(RECEIPT)
    by_key={(e["profile"],e["scenario"]):e for e in entries}
    p.require(set(rows)==set(by_key)==KEYS,"Missing or duplicate retained standard results")
    for key,row in rows.items():
        row.update(source_protocol="audited_standard",source_workspace=by_key[key]["source_workspace"],retention_audit_sha256=digest)
    return rows,old_pf,pf

def merge_rows(rows, retained):
    p.require(len(rows)==54 and set(retained)==KEYS,"Unexpected continuation cell count")
    output=[]
    for row in rows:
        key=(row["profile"],row["scenario"])
        if key in retained:
            p.require(row["state"]=="PENDING" and not row.get("run_id") and row["attempts"]==0 and not row["incidents"],"Duplicate retained standard cell: "+str(key))
            output.append(copy.deepcopy(retained[key]))
        else:output.append(dict(row,source_workspace=v4.WORK.name,source_protocol="scope_v4"))
    p.require(len({(r["profile"],r["scenario"]) for r in output})==54,"Duplicate or missing cell")
    return output

@contextmanager
def continuation(retained,old_pf,v3_pf):
    original=campaign.scan
    def scan(c,stage,pf,system):
        rows=original(c,stage,pf,system)
        if system!="M1" or c.l.WORK!=v4.WORK:return rows
        new={(x["profile"],x["scenario"]):x for x in pf["systems"]["M1"]}
        old={(x["profile"],x["scenario"]):x for x in old_pf["systems"]["M1"]}
        mid={(x["profile"],x["scenario"]):x for x in v3_pf["systems"]["M1"]}
        for key in KEYS:
            prior=mid if key[0]=="CAB18" else old
            for field in ("benchmark_manifest_sha256","grounding_signature_sha256","reference_sha256","draft_sha256"):
                # Draft paths may differ between stages; staged scientific controls
                # are separately checked by native preflight/inspect_cell.
                if field=="draft_sha256":continue
                p.require(prior[key][field]==new[key][field],"Retained benchmark differs: "+str(key))
        return merge_rows(rows,retained)
    campaign.scan=scan
    try:yield
    finally:campaign.scan=original

def main():
    args=sys.argv[1:]
    if not args or args[0] in ("-h","--help"):
        print("CAB v4: prepare, preflight, setup, campaign {status,run}, review/decide/resume; use this entry point.")
        return 0
    if args[0]!="campaign":return v4.main(args)
    retained,old,mid=checked_retention()
    print(json.dumps({"retained_M1_standard":18,"remaining_M1":36,"historical_runs_modified":False}),flush=True)
    with continuation(retained,old,mid):return v4.main(args)

if __name__=="__main__":
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,TypeError,RuntimeError,subprocess.SubprocessError,KeyboardInterrupt) as exc:
        if isinstance(exc,subprocess.CalledProcessError):print(exc.stderr[-2000:],file=sys.stderr)
        print(json.dumps({"status":"BLOCKED","reason":str(exc)}),file=sys.stderr)
        raise SystemExit(2)
