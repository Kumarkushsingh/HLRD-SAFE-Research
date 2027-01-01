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
import cab_gpt62_scope_v5 as v5
import cab_gpt62_continue_v4 as previous

HERE=Path(__file__).resolve().parent
KEYS={(f"CAB{i}","standard") for i in range(1,19)}
RECEIPT=v5.WORK/"retention_v5.json"

def checked_retention():
    rows,old_pf,pf=previous.checked_retention()
    entries=p.read(previous.RECEIPT)["runs"]
    # The prior receipt checks numerical residuals, objective and exact code.
    # Re-evaluate the same bytes with the newly reused existing validator.
    with v3.isolated() as c:
        proc=subprocess.run([str(c.l.python_path()),str(HERE/"cab_scope_v5_audit.py"),
            str(c.l.engine("M1")),str(v5.WORK.parent),str(previous.RECEIPT)],
            capture_output=True,text=True,check=True)
        check=json.loads(proc.stdout)
        p.require(check=={"status":"PASS","rechecked":18,"validation_only":True},
                  "Revised validator compatibility audit failed")
    record={"status":"PASS_OFFLINE_18_OF_18","system":"M1","target_workspace":v5.WORK.name,
            "prior_receipt_sha256":p.sha(previous.RECEIPT),"revised_static_audit":check,"runs":entries}
    RECEIPT.parent.mkdir(parents=True,exist_ok=True)
    if RECEIPT.exists():
        p.require(p.read(RECEIPT)==record,"Retained evidence changed after v5 audit")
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
        else:output.append(dict(row,source_workspace=v5.WORK.name,source_protocol="scope_v5"))
    p.require(len({(r["profile"],r["scenario"]) for r in output})==54,"Duplicate or missing cell")
    return output

@contextmanager
def continuation(retained,old_pf,v3_pf):
    original=campaign.scan
    def scan(c,stage,pf,system):
        rows=original(c,stage,pf,system)
        if system!="M1" or c.l.WORK!=v5.WORK:return rows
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
        print("CAB v5: prepare, preflight, setup, campaign {status,run}, review/decide/resume; use this entry point.")
        return 0
    if args[0]!="campaign":return v5.main(args)
    retained,old,mid=checked_retention()
    print(json.dumps({"retained_M1_standard":18,"remaining_M1":36,"historical_runs_modified":False}),flush=True)
    with continuation(retained,old,mid):return v5.main(args)

if __name__=="__main__":
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,TypeError,RuntimeError,subprocess.SubprocessError,KeyboardInterrupt) as exc:
        if isinstance(exc,subprocess.CalledProcessError):print(exc.stderr[-2000:],file=sys.stderr)
        print(json.dumps({"status":"BLOCKED","reason":str(exc)}),file=sys.stderr)
        raise SystemExit(2)
