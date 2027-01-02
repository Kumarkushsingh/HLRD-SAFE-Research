#!/usr/bin/env python3
"""Read-only CAB-10 monitor (M0, M1, M2). Python standard library only.

No repository imports, network calls, solver calls, approvals, writes or campaign
commands. Defaults to GPT-6.2 legacy M0 and scope-v6 M1/M2. Observed file state
is not process liveness or an independent scientific certification.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import hashlib
import math
from pathlib import Path
import re
import sys
import time

ROOT = Path.home() / "HLRD-SAFE-CAB10"
SYSTEMS = ("M0","M1","M2")
SCENARIOS = {"standard":"Standard", "hub_failure":"Hub Failure", "route_blockage":"Route Blockage"}
CURRENT_WORKSPACE = "gpt62_sol_scope_v6"
LEGACY_M0 = "gpt62_sol"
RUN_RE = re.compile(r"cab10_(m[012])_(cab(?:[1-9]|1[0-8]))_(standard|hub_failure|route_blockage)_(.+)",re.I)
FINAL_OUTCOMES = {"accepted_solution","invalid_formulation","invalid_code","expected_strict_infeasible","solver_or_solution_failure"}
NUMERICAL_FAILURES = {"unexplained_model_infeasibility","solution_validation_failure","generated_solution_output_validation_error","invalid_solution","time_limit_no_incumbent","no_feasible_solution","solver_or_solution_failure"}
NUMERICAL_STATUSES = {"INFEASIBLE","TIME_LIMIT","TIME_LIMIT_NO_INCUMBENT","UNBOUNDED","INF_OR_UNBD"}
PAUSE_ACTIONS = {"await_hitl_review","await_human_repair_feedback","await_human_clarification"}
STAGES = {'extract_pir': 'Extracting problem', 'ground_instance': 'Grounding instance',
          'check_pir_context_compatibility': 'Checking grounded request', 'compile_formulation_package': 'Preparing formulation package',
          'plan_formulation': 'Planning formulation', 'generate_formulation': 'Generating formulation',
          'render_formulation': 'Rendering formulation', 'verify_rendering': 'Checking human-readable rendering',
          'render_human_readable_formulation': 'Rendering formulation',
          'verify_semantics': 'Semantic verification', 'verify_structure': 'Structural verification',
          'repair_formulation': 'Formulation repair', 'await_hitl_review': 'Human approval review required',
          'await_human_repair_feedback': 'Human repair guidance required (not approval)',
          'await_human_clarification': 'Human clarification required', 'freeze_formulation': 'Freezing approved formulation',
          'generate_code': 'Generating solver code', 'validate_code': 'Validating code',
          'repair_code': 'Code repair', 'execute_code': 'Isolated code / native solver',
          'validate_solution': 'Validating solution', 'complete': 'Workflow complete', 'failed': 'Workflow stopped'}


def read_json(path):
    try:
        value = json.loads(path.read_text(encoding='utf-8'))
        return value if isinstance(value, dict) else None
    except (OSError, ValueError):
        return None


def integer(value):
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def duration(value):
    if not number(value) or value < 0:
        return '-'
    seconds = int(value)
    return f'{seconds//3600}h {(seconds%3600)//60:02d}m {seconds%60:02d}s' if seconds >= 3600 else f'{seconds//60}m {seconds%60:02d}s'


def num(value):
    return f'{value:,.2f}' if isinstance(value, float) else f'{value:,}' if integer(value) is not None else '-'


def event_tail(path):
    try:
        with path.open('rb') as stream:
            stream.seek(0, 2)
            stream.seek(max(0, stream.tell() - 131072))
            lines = stream.read().decode('utf-8', errors='replace').splitlines()
        for line in reversed(lines):
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and event.get('action'):
                return event
    except OSError:
        pass
    return {}


def result_state(result):
    """Mirror campaign terminal conditions without importing or running it."""
    if not result:
        return "INCOMPLETE"
    if result.get("status") == "AWAITING_HITL" or result.get("next_action") in PAUSE_ACTIONS:
        return "HUMAN REVIEW"
    if result.get("status") == "AWAITING_RETRY" or result.get("execution_status") == "AWAITING_RETRY":
        return "RETRY REQUIRED"
    outcome = result.get("experimental_outcome")
    if (result.get("execution_status") != "COMPLETED" or
        result.get("status") not in ("PASS","FAIL") or result.get("next_action") != "complete" or
        outcome not in FINAL_OUTCOMES):
        return "UNRESOLVED"
    if outcome == "accepted_solution":
        obj = result.get("objective_value")
        if (result.get("status") == "PASS" and result.get("validated_feasible") is True
            and result.get("solution_validation_status") == "PASS"
            and number(obj) and math.isfinite(obj)):
            return "FEASIBLE"
        return "UNRESOLVED"
    if result.get("validated_feasible") is not False:
        return "UNRESOLVED"
    if outcome == "invalid_formulation" and (result.get("status") != "FAIL" or
        result.get("failure_classification") not in ("invalid_formulation","invalid_pir")):
        return "UNRESOLVED"
    if outcome == "invalid_code" and (result.get("status") != "FAIL" or
        result.get("failure_classification") != "invalid_code"):
        return "UNRESOLVED"
    if outcome == "solver_or_solution_failure" and (
        result.get("failure_classification") not in NUMERICAL_FAILURES or
        (result.get("solver_status") not in NUMERICAL_STATUSES and
         result.get("solution_validation_status") != "FAIL")):
        return "UNRESOLVED"
    return "NOT VALIDATED"


def terminal(status):
    return status in ("FEASIBLE","NOT VALIDATED")


def ordinal(path):
    match = re.search(r"repair_(\d+)",path.name)
    return int(match[1]) if match else 0


def latest_report(art, repair_glob, *fallbacks):
    for path in sorted(art.glob(repair_glob), key=ordinal, reverse=True):
        if (report := read_json(path)):
            return report
    for name in fallbacks:
        if (report := read_json(art/name)):
            return report
    return {}


def status_of(report, fallback=None):
    return str((report.get("status") if isinstance(report,dict) else None) or fallback or "-").upper()


def age(path):
    try:
        return max(0,time.time() - path.stat().st_mtime)
    except OSError:
        return None


def latest_file(folder):
    """Only saved artifact timestamps, not a claim about an active process."""
    try:
        candidates = [p for p in folder.rglob("*") if p.is_file() and not p.is_symlink()]
        return max(candidates,key=lambda p:p.stat().st_mtime) if candidates else None
    except OSError:
        return None


def safe_relative(path, parent):
    try:
        return str(path.relative_to(parent))
    except (ValueError,TypeError):
        return "-"


def leaves(paths):
    """Exclude superseded infrastructure attempts; refuse ambiguous lineages."""
    by_name = {p.name:p for p in paths}
    parents = {}
    for p in paths:
        receipt = p/"cab_restart_receipt.json"
        if receipt.exists():
            prev = (read_json(receipt) or {}).get("previous_run_id")
            if prev not in by_name or prev == p.name:
                return None
            parents[p.name] = prev
    live = [p for p in paths if p.name not in parents.values()]
    if len(live)!=1:
        return None
    visited = set()
    cur = live[0].name
    while cur not in visited:
        visited.add(cur)
        if cur not in parents:
            return live[0] if len(visited)==len(paths) else None
        cur = parents[cur]
    return None


def infer_stage(art, state, event, result, status):
    if terminal(status):
        return "Workflow complete"
    action = event.get("action") or state.get("current_stage") or state.get("next_action")
    if action and action in STAGES:
        return STAGES[action]
    if status in ("HUMAN REVIEW","RETRY REQUIRED","UNRESOLVED","INTEGRITY / INCIDENT"):
        return STAGES.get(result.get("next_action"), status)
    code_reports = sorted(art.glob("14_code_validation_*.json"),key=ordinal,reverse=True)
    code_dirs = art/"codegen"
    repairs = sorted((p for p in code_dirs.glob("repair_*") if p.is_dir()),key=ordinal,reverse=True)
    if list(art.glob("15*solver_result*.json")) or list(art.glob("16*solution_validation*.json")):
        return "Solver result / solution validation recorded"
    if (art/"strict_solver_ready_context.json").exists():
        # A newer repair directory may supersede the earlier execution context.
        if not repairs or not code_reports or ordinal(repairs[0]) <= ordinal(code_reports[0]):
            return "Solver context prepared / execution or validation"
    if repairs and (not code_reports or ordinal(repairs[0])>ordinal(code_reports[0])):
        return f"Code repair {ordinal(repairs[0])}: artifact created"
    if code_reports:
        v = read_json(code_reports[0]) or {}
        return f"Code validation {status_of(v)} (last saved; next action may be in progress)"
    if (art/"13_coding_prompt.json").exists():
        return "Generating solver code"
    fs = sorted(art.glob("08_formulation_repair_*_prompt.json"),key=ordinal,reverse=True)
    fm = sorted(art.glob("12_metrics_after_repair_*.json"),key=ordinal,reverse=True)
    if fs and (not fm or ordinal(fs[0])>ordinal(fm[0])):
        return f"Formulation repair {ordinal(fs[0])}"
    if fm or (art/"07_initial_verification_metrics.json").exists():
        return "Formulation verification recorded"
    if (art/"04_initial_formulation.json").exists():
        return "Verifying formulation"
    if (art/"03_formulation_prompt.json").exists():
        return "Generating formulation"
    if (art/"02_strict_context.json").exists():
        return "Grounded context prepared"
    return "Case initialized"


def row_for(system, profile, scenario, paths, saved, incident_count=0):
    row = dict(system=system,profile=profile,scenario=scenario,status="PENDING",attempts=len(paths),
               result={},state={},event={},metrics={},usage={},folder=None,stage="Not started",
               gates={},repair_counts=(None,None,None),budget={},last_file=None,age=None,code_failures=[])
    if not paths:
        if incident_count or saved.get("run_id") or saved.get("state") not in (None,"PENDING"):
            row.update(status="INTEGRITY / INCIDENT",stage="Saved run missing from workspace")
        return row
    run = leaves(paths)
    if run is None:
        row.update(status="INTEGRITY / INCIDENT",stage="Ambiguous infrastructure attempt lineage")
        return row
    spec = read_json(run/"run_spec.json") or {}
    result = read_json(run/"run_result.json") or {}
    state = read_json(run/"state"/(run.name+".json")) or {}
    art = run/"artifacts"
    event = event_tail(art/"event_log.jsonl")
    status = result_state(result)
    if result and (result.get("run_id")!=run.name or result.get("instance_id")!=profile or result.get("scenario")!=scenario or result.get("evidence_mode")!="live_api" or result.get("measured_live_evidence") is not True):
        status = "INTEGRITY / INCIDENT"
    if incident_count or (saved.get("run_id")==run.name and saved.get("state") in ("PAUSED_INCIDENT","PAUSED_INTEGRITY")):
        status = "INTEGRITY / INCIDENT"
    elif not terminal(status) and status!="INTEGRITY / INCIDENT":
        action = event.get("action") or state.get("current_stage") or state.get("next_action")
        if state.get("status")=="paused" and action in PAUSE_ACTIONS:
            status="HUMAN REVIEW"
        elif status=="HUMAN REVIEW" and state and state.get("status")!="paused" and action not in PAUSE_ACTIONS:
            status="INCOMPLETE" # old pause result superseded by new state
        elif state.get("status")=="provider_transport_retry_required":
            status="RETRY REQUIRED"
    metrics=state.get("verification_metrics") or latest_report(art,"12_metrics_after_repair_*.json",
                  "12_final_verification_metrics.json","initial_verification/metrics.json","07_initial_verification_metrics.json")
    if not isinstance(metrics,dict): metrics={}
    sem=state.get("semantic_report") or latest_report(art,"10_semantic_after_repair_*.json","10_final_semantic_report.json","05_initial_semantic_report.json")
    struct=state.get("structural_report") or latest_report(art,"11_structural_after_repair_*.json","11_final_structural_report.json","06_initial_structural_report.json")
    rendering=state.get("human_readable_render_report") or {}
    code=state.get("code_validation_report") or latest_report(art,"14_code_validation_repair_*.json","14_code_validation_initial.json")
    if not isinstance(code,dict): code={}
    gates={"semantic":status_of(sem,result.get("final_semantic_status")),
           "structural":status_of(struct,result.get("final_structural_status")),
           "render":status_of(rendering),
           "code":status_of(code,result.get("code_validation_status")),
           "solution":status_of({}, result.get("solution_validation_status"))}
    total=integer(result.get("formulation_repairs"))
    human=integer(result.get("human_guided_formulation_repairs"))
    code_count=integer(result.get("code_repairs"))
    if not terminal(status):
        attempts=state.get("repair_attempts")
        if isinstance(attempts,list):
            total=len(attempts)
            human=sum(bool(a.get("human_feedback")) for a in attempts if isinstance(a,dict))
        elif (attempts:=list(art.glob("09_repaired_formulation_*.json"))):
            total=max(map(ordinal,attempts));human=0
        attempts=state.get("code_repair_attempts")
        if isinstance(attempts,list):code_count=len(attempts)
        elif (attempts:=list(art.glob("14_code_validation_repair_*.json"))):
            code_count=max(map(ordinal,attempts))
    auto=max(0,total-human) if total is not None and human is not None else total
    usage=(read_json(art/"llm_usage.json") or {}).get("totals") or {}
    last=(run/"run_result.json") if terminal(status) else latest_file(run)
    row.update(status=status,folder=run,result=result,state=state,event=event,metrics=metrics,usage=usage,
               stage=infer_stage(art,state,event,result,status),gates=gates,repair_counts=(auto,human,code_count),
               budget=spec.get("repair_budget") or {},last_file=last,age=age(last) if last else age(run),
               code_failures=code.get("failed_checks") or result.get("final_failed_check_ids") or [],saved=saved)
    return row


def snapshot(workspace, system):
    summary=read_json(workspace/"campaigns"/system/"progress.json") or {}
    saved={(r.get("profile"),r.get("scenario")):r for r in summary.get("cells",[]) if isinstance(r,dict)}
    grouped={}
    for path in sorted((workspace/"runs").glob(f"cab10_{system.lower()}_*")):
        match=RUN_RE.fullmatch(path.name)
        if match and path.is_dir() and not path.is_symlink() and match[1].upper()==system:
            grouped.setdefault((match[2].upper(),match[3].lower()),[]).append(path)
    # Retained accepted cases are displayed using their original audited bytes.
    # Never infer retention from an old workspace merely having a PASS file.
    receipt=read_json(workspace/"retention_v6.json") or read_json(workspace/"retention_v5.json") or {}
    if system=="M1" and receipt.get("status") in ("PASS_OFFLINE_41_OF_41","PASS_OFFLINE_18_OF_18") and receipt.get("target_workspace")==workspace.name:
        for entry in receipt.get("runs",[]):
            key=(entry.get("profile"),entry.get("scenario"))
            source=entry.get("source_workspace"); rid=entry.get("run_id")
            if source not in ("gpt62_sol_scope_v2","gpt62_sol_scope_v3","gpt62_sol_scope_v5") or not isinstance(rid,str) or not RUN_RE.fullmatch(rid) or key in grouped:
                continue
            run=workspace.parent/source/"runs"/rid
            try:
                valid=all((run/name).resolve().is_relative_to(run.resolve()) and
                          hashlib.sha256((run/name).read_bytes()).hexdigest()==digest
                          for name,digest in entry["files"].items())
                if valid and entry["files"]["run_result.json"]==entry["result_sha256"]:
                    grouped[key]=[run]
            except (OSError,KeyError,TypeError):
                pass
    rows=[row_for(system,"CAB"+str(i),s,grouped.get(("CAB"+str(i),s),[]),saved.get(("CAB"+str(i),s),{}), len(list((workspace/"incidents").glob(f"cab10_{system.lower()}_cab{i}_{s}_*.json"))))
          for s in SCENARIOS for i in range(1,19)]
    return summary,rows


def latest_cvr(row):
    result=row["result"]; metrics=row["metrics"]
    value=result.get("final_atomic_cvr_percent") if terminal(row["status"]) else None
    if value is None: value=metrics.get("official_atomic_cvr")
    if value is None: value=(metrics.get("fixed_profile_metrics") or {}).get("cvr_percent")
    if value is None: value=result.get("final_atomic_cvr_percent")
    return f"{value:.2f}%" if number(value) and math.isfinite(value) else "-"


def totals(rows):
    finished=[r for r in rows if terminal(r["status"])]
    return (len(finished),sum(r["status"]=="FEASIBLE" for r in finished),
            sum(r["status"]=="NOT VALIDATED" for r in finished),
            sum(r["status"] not in ("PENDING","FEASIBLE","NOT VALIDATED") for r in rows))


def count_budget(row):
    counts=row["repair_counts"]; budget=row["budget"]
    return [f"{c}/{budget.get(k,'-')}" if c is not None else "-" for c,k in
            zip(counts,("formulation_repairs","hitl_repairs","code_repairs"))]


def show(args):
    base=args.root/"outputs"/"cab10_reviewer"
    selected=SYSTEMS if args.system=="all" else (args.system,)
    data={}
    for system in selected:
        name=args.m0_workspace if system=="M0" else args.workspace
        workspace=base/name
        summary,rows=snapshot(workspace,system)
        data[system]=(workspace,summary,rows)
    print("="*122)
    print("HLRD-SAFE | CAB-10 LIVE MONITOR | READ ONLY")
    print(datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z"), "| root:",args.root)
    print("-"*122)
    overall=[0,0,0,0]
    for system,(workspace,summary,rows) in data.items():
        f,v,n,p=totals(rows)
        overall=[a+b for a,b in zip(overall,(f,v,n,p))]
        bar="#"*int(30*f/54)+"-"*(30-int(30*f/54))
        print(f"{system} [{bar}] {f:2}/54  feasible {v:2}  other terminal {n:2}  started/unresolved {p:2}  | {workspace.name}")
        if not workspace.is_dir():print("   Workspace not created yet.")
        if summary and summary.get("finalized")!=f:print("   Saved campaign summary differs from observed run files:",summary.get("finalized"),"vs",f)
    print(f"TOTAL {overall[0]}/{54*len(selected)} | FEASIBLE {overall[1]} | failures/other {overall[2]} | unresolved {overall[3]}")
    print("Protocol note: arm workspaces shown above; defaults preserve original M0 and revised scope-v6 M1/M2 separately.")
    for system,(workspace,summary,rows) in data.items():
        f,v,n,p=totals(rows)
        if args.system=="all" and f==54 and not args.all and not args.details:
            continue
        if args.system=="all" and all(r["status"]=="PENDING" for r in rows) and not args.all:
            continue
        print("-"*122)
        print(system,"|",workspace.name)
        print(f"{'CASE':<23} {'CVR':<8} {'SEM':<6} {'STRUCT':<7} {'RENDER':<7} {'CODE':<7} {'AUTO':<6} {'HUMAN':<6} {'CREP':<6} STATUS / STAGE")
        visible=rows if args.all else [r for r in rows if r["status"]!="PENDING"]+[r for r in rows if r["status"]=="PENDING"][:args.next]
        for r in visible:
            g=r["gates"]; a,h,c=count_budget(r)
            label=f"{r['profile']} {SCENARIOS[r['scenario']]}"
            why=r["result"].get("failure_classification") or r["result"].get("experimental_outcome")
            stage=why if terminal(r["status"]) else r["stage"]
            print(f"{label:<23} {latest_cvr(r):<8} {g.get('semantic','-'):<6} {g.get('structural','-'):<7} {g.get('render','-'):<7} {g.get('code','-'):<7} {a:<6} {h:<6} {c:<6} {r['status']} | {stage or '-'}")
        for r in rows:
            if r["status"] in ("PENDING","FEASIBLE","NOT VALIDATED"):continue
            if r["folder"] is None:continue
            print("OBSERVED:",r["folder"].name,"|",r["stage"],"| artifact age:",duration(r["age"]))
            print("  Last file:",safe_relative(r["last_file"],r["folder"]) if r["last_file"] else "-",
                  "| tokens:",num(r["usage"].get("total_tokens")))
            failed=r["metrics"].get("atomic_failed_check_ids") or r["metrics"].get("mandatory_failed_check_ids") or []
            if failed:print("  Formulation findings:",", ".join(map(str,failed[:12])))
            if r["code_failures"]:print("  Code findings:",", ".join(map(str,r["code_failures"][:12])))
            dossier=r["state"].get("hitl_dossier_path") or r["result"].get("hitl_dossier_path")
            if r["status"]=="HUMAN REVIEW" and dossier:print("  Human-review dossier:",dossier)
            if r["attempts"]>1:print("  Infrastructure attempts:",r["attempts"],"(one experimental cell)")
        done=[r for r in rows if terminal(r["status"])]
        if args.details:
            for r in done:
                res=r["result"]; saved=r.get("saved",{})
                print(f"  {r['profile']} {r['scenario']} | {r['status']} | objective {num(res.get('objective_value'))} | reference {num(saved.get('reference_incumbent'))} | abs. deviation % {num(saved.get('absolute_reference_incumbent_deviation_percent'))} | {duration(res.get('runtime_seconds'))} | tokens {num(res.get('total_tokens'))}")
        runtime=[r["result"].get("runtime_seconds") for r in done]
        tokens=[r["result"].get("total_tokens") for r in done]
        print("  Finalized workflow runtime:",duration(sum(x for x in runtime if number(x))),
              "| recorded tokens:",num(sum(x for x in tokens if number(x))),
              f"| metrics coverage: runtime {sum(map(number,runtime))}/{len(done)}, tokens {sum(map(number,tokens))}/{len(done)}")
    print("-"*122)
    print("Read-only observation. File writes may lag. INCOMPLETE does not establish process liveness or a hang.")
    print("No solver calls, provider calls or campaign actions. Ctrl+C stops only this monitor.")
    print("="*122)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--system",choices=["all",*SYSTEMS],default="all")
    parser.add_argument("--workspace",default=CURRENT_WORKSPACE,help="M1/M2 protocol directory name")
    parser.add_argument("--m0-workspace",default=LEGACY_M0,help="M0 protocol directory name")
    parser.add_argument("--interval",type=int,default=10)
    parser.add_argument("--once",action="store_true")
    parser.add_argument("--all",action="store_true",help="Show all 54 cells per selected arm")
    parser.add_argument("--next",type=int,default=3)
    parser.add_argument("--details",action="store_true",help="Finalized objective/reference/runtime/token details")
    args=parser.parse_args()
    if args.interval<1 or args.next<0:parser.error("interval must be positive and next nonnegative")
    for name in (args.workspace,args.m0_workspace):
        if Path(name).name!=name or name in ("",".",".."):parser.error("workspace must be a directory name, not a path")
    args.root=args.root.expanduser().resolve()
    try:
        while True:
            if not args.once and sys.stdout.isatty():print("\033[2J\033[H",end="")
            try:show(args)
            except (OSError,ValueError,TypeError) as exc:print("Snapshot temporarily unavailable:",exc)
            if args.once:return 0
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nMonitor stopped. Campaign untouched.")
        return 0


if __name__=="__main__":
    raise SystemExit(main())
