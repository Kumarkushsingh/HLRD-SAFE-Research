#!/usr/bin/env python3
"""CAB scope v2->v3 audited continuation. Never copies or edits historical runs."""
from __future__ import annotations
import copy
import json
import sys
from pathlib import Path
from contextlib import contextmanager

import prepare as p
import cab_campaign as campaign
import cab_gpt62_scope as v2
import cab_gpt62_scope_v3 as v3

HERE=Path(__file__).resolve().parent
RECEIPT=HERE/"cab_m1_retention_audit.json"
KEYS={(f"CAB{i}","standard") for i in range(1,18)}


def merge_rows(rows, retained):
    """The native scan still checks every new v3 cell; overlay only 17 audited rows."""
    p.require(len(rows)==54 and len(retained)==17 and set(retained)==KEYS,
              "Unexpected continuation cell count")
    output=[]
    for row in rows:
        key=(row["profile"],row["scenario"])
        if key in retained:
            p.require(row["state"]=="PENDING" and not row.get("run_id")
                      and row.get("attempts")==0 and not row.get("incidents"),
                      "A retained cell already has new scope-v3 evidence: "+str(key))
            output.append(copy.deepcopy(retained[key]))
        else:
            output.append(dict(row,source_protocol="scope_v3",source_workspace=v3.WORK.name))
    p.require(len({(r["profile"],r["scenario"]) for r in output})==54,
              "Duplicate or missing continuation cell")
    return output


def checked_retention():
    receipt=p.read(RECEIPT)
    p.require(receipt["status"]=="PASS_OFFLINE_17_OF_17" and
              receipt["source_workspace"]==v2.WORK.name and receipt["target_workspace"]==v3.WORK.name
              and len(receipt["runs"])==17, "Invalid retention audit receipt")
    expected={(r["profile"],r["scenario"]):r for r in receipt["runs"]}
    p.require(set(expected)==KEYS,"Unexpected retention audit profiles")
    with v2.isolated() as c:
        stage=Path(p.read(v2.WORK/"campaigns/M1/progress.json")["stage"]).resolve()
        pf,_=campaign.stage_info(c,stage)
        c.check_stage(stage,"M1")
        rows=campaign.scan(c,stage,pf,"M1")
        retained={}
        for row in rows:
            key=(row["profile"],row["scenario"])
            if key not in expected:continue
            e=expected[key]
            p.require(row["state"]=="FINALIZED" and row["status"]=="PASS"
                      and row["validated_feasible"] is True and row["run_id"]==e["run_id"]
                      and row["result_sha256"]==e["result_sha256"],
                      "Prior audited result changed: "+str(key))
            run=v2.WORK/"runs"/row["run_id"]
            for name,digest in e["files"].items():
                path=(run/name).resolve()
                p.require(path.is_relative_to(run.resolve()) and path.is_file()
                          and p.sha(path)==digest,"Audited artifact changed: "+str(path))
            result=p.read(run/"run_result.json")
            p.require(result["generated_solver_sha256"]==e["code_sha256"],
                      "Audited executable identity changed")
            retained[key]=dict(row,source_protocol="scope_v2_audited",
                               source_workspace=v2.WORK.name,
                               source_run_directory=str(run),
                               retention_audit_sha256=p.sha(RECEIPT))
        p.require(set(retained)==KEYS,"Not all 17 audited cases are available")
        return retained,pf


@contextmanager
def continuation(retained,old_pf):
    original_scan=campaign.scan
    def scan(c,stage,pf,system):
        rows=original_scan(c,stage,pf,system)
        if system!="M1" or c.l.WORK!=v3.WORK:return rows
        # Verify same reference benchmark and grounding before carrying any case.
        old={(x["profile"],x["scenario"]):x for x in old_pf["systems"]["M1"]}
        new={(x["profile"],x["scenario"]):x for x in pf["systems"]["M1"]}
        for key in KEYS:
            for field in ("benchmark_manifest_sha256","grounding_signature_sha256","reference_sha256"):
                p.require(old[key][field]==new[key][field],
                          "Retained benchmark differs under new preflight: "+str(key))
        return merge_rows(rows,retained)
    campaign.scan=scan
    try:yield
    finally:campaign.scan=original_scan


def main():
    args=sys.argv[1:]
    if not args or args[0] in ("-h","--help"):
        print("CAB audited continuation: same commands as cab_gpt62_scope_v3.py; use this launcher for campaign run/status after preparing and qualifying v3.")
        return 0
    if args[0]!="campaign":
        return v3.main(args)
    retained,pf=checked_retention()
    print(json.dumps({"retained_M1_standard":17,"source_protocol":"scope_v2_audited",
                      "remaining_M1_scope_v3":37,"historical_runs_modified":False}),flush=True)
    with continuation(retained,pf):
        return v3.main(args)

if __name__=="__main__":
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError,TypeError,RuntimeError,KeyboardInterrupt) as exc:
        print(json.dumps({"status":"BLOCKED","reason":str(exc)}),file=sys.stderr)
        raise SystemExit(2)
