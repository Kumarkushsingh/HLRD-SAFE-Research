#!/usr/bin/env python3
"""CAB Scope v6 M2 document automation; original reviewer96 renderers only.

Use this entry point instead of cab_gpt62_continue_v6.py for M2 campaign,
resume, feedback, clarify, recovery, decide and review. Use sync to backfill
missing documents without an LLM call or solve. No qualification, stage,
engine, prompt or experiment result files are rewritten by this wrapper.
"""
from contextlib import contextmanager
import argparse
import json
from pathlib import Path
import subprocess
import sys

import cab_gpt62_continue_v6 as continuation
import cab_gpt62_scope_v6 as scope
import cab_campaign
from cab_reviewer import l
from reviewer96 import final_report, questionnaire

PAUSES = {"await_hitl_review", "await_human_repair_feedback",
          "await_human_clarification"}
PREFIX = "cab10_m2_"


def emit(value):
    print(json.dumps(value, default=str), flush=True)


def valid_final_report(run):
    """Reuse only the original renderer's hash-bound, current completed PDF."""
    for path in sorted((l.WORK / "reports").glob(run.name + "_*/REPORT_MANIFEST.json")):
        try:
            if path.is_symlink() or path.parent.is_symlink():
                continue
            doc = l.read(path)
            if (doc.get("run_id") != run.name or
                    doc.get("compilation", {}).get("status") != "COMPILED"):
                continue
            result_path = run / "run_result.json"
            if doc.get("input_files", {}).get("run_result.json") != l.sha(result_path):
                continue
            if doc.get("run_status") != l.read(result_path).get("status"):
                continue
            pdf = path.parent / "FINAL_RUN_REPORT.pdf"
            if (pdf.is_symlink() or not pdf.is_file() or
                    l.sha(pdf) != doc.get("compilation", {}).get("pdf_sha256") or
                    l.sha(pdf) != doc.get("outputs", {}).get(pdf.name) or
                    not pdf.read_bytes().startswith(b"%PDF-")):
                continue
            for name, digest in doc["outputs"].items():
                target = path.parent / name
                if Path(name).name != name or target.is_symlink() or l.sha(target) != digest:
                    raise ValueError("Report output changed")
            for name, digest in doc["input_files"].items():
                target = run / name
                if not target.resolve().is_relative_to(run.resolve()) or target.is_symlink() or l.sha(target) != digest:
                    raise ValueError("Report input changed")
            return pdf
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return None


def ensure(run, *, final=True):
    run, ident = l.checked_run(Path(run))
    if ident.get("system") != "M2" or not run.name.startswith(PREFIX):
        raise ValueError("Only Scope v6 CAB M2 runs are supported")
    if ident.get("cab_binding_sha256") != l.sha(run / "cab_binding.json"):
        raise ValueError("CAB binding changed")
    result_path = run / "run_result.json"
    if not result_path.is_file():
        return {"status": "NO_SAVED_RESULT", "run_id": run.name}
    result = l.read(result_path)
    action = result.get("next_action")
    if action in PAUSES:
        if action == "await_human_clarification":
            # The original clarification renderer checks for an existing bound view.
            from reviewer96.clarification import prepare
            view = prepare(argparse.Namespace(run_dir=run, open=False))
            return {"status": "CLARIFICATION_ONLY", "run_id": run.name,
                    "view": view, "approval_permitted": False}
        kind = "decision" if action == "await_hitl_review" else "feedback"
        view = questionnaire.find_view(run, kind)
        if view is None:
            l.review(argparse.Namespace(run_dir=run, open=False))
            view = questionnaire.find_view(run, kind)
        if view is None:
            raise ValueError("Original reviewer did not produce a valid current review bundle")
        return {"status": "DOSSIER_READY" if kind == "decision" else "GUIDANCE_ONLY",
                "run_id": run.name,
                "document": str(view / "COMPLETE_DOSSIER.pdf" if kind == "decision" else view)}
    if final and cab_campaign.result_state(result) == "FINALIZED":
        pdf = valid_final_report(run)
        if pdf is None:
            final_report.generate(run, pdf_engine="docker", open_view=False)
            pdf = valid_final_report(run)
        if pdf is None:
            raise ValueError("Final report compilation or integrity check failed")
        return {"status": "FINAL_REPORT_READY", "run_id": run.name, "document": str(pdf)}
    return {"status": "NO_FINAL_DOCUMENT_YET", "run_id": run.name}


def sync(run_dir=None):
    """Check all saved M2 results; never change a run outcome."""
    with scope.isolated():
        runs = [Path(run_dir)] if run_dir else sorted((l.WORK / "runs").glob(PREFIX + "*"))
        for run in runs:
            if not (run / "run_result.json").is_file():
                continue
            emit(ensure(run))


@contextmanager
def automatic(*, final):
    original = l.execute
    def execute(run, ident, *args, **kwargs):
        result = original(run, ident, *args, **kwargs)
        if ident.get("system") == "M2":
            try:
                emit(ensure(run, final=final))
            except Exception as exc:
                # Never classify document errors as model failures; campaign
                # preserves the saved run and pauses on this execution error.
                emit({"status": "DOCUMENT_PENDING", "run_id": Path(run).name,
                      "reason": str(exc), "scientific_outcome_unchanged": True})
                raise ValueError("Document generation pending; run sync before continuing") from exc
        return result
    l.execute = execute
    try:
        yield
    finally:
        l.execute = original


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if args[0] == "sync":
        parser = argparse.ArgumentParser(description="Render or verify saved M2 documents")
        parser.add_argument("--run-dir", type=Path)
        opts = parser.parse_args(args[1:])
        sync(opts.run_dir)
        return 0
    if args[0] not in {"campaign", "resume", "feedback", "clarify", "recover",
                        "recovery", "decide", "review", "status", "report"}:
        raise ValueError("Use the original Scope v6 command for setup/preflight")
    if args[0] == "campaign":
        if "--system" not in args or args[args.index("--system")+1] != "M2":
            raise ValueError("This document wrapper is for M2 only")
        if len(args) > 1 and args[1] == "run":
            sync()
    # Campaign and recovery bypass launcher.main's final-report hook. Ordinary
    # resume/feedback/clarify/recover use it; sync after these checks its PDF.
    direct = args[0] in {"campaign", "recovery"}
    with automatic(final=direct):
        code = continuation.main()
    if args[0] in {"resume", "feedback", "clarify", "recover"}:
        if "--run-dir" in args:
            sync(args[args.index("--run-dir")+1])
    return code or 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
        emit({"status": "DOCUMENT_OR_COMMAND_PAUSED", "reason": str(exc),
              "scientific_outcomes_unchanged_by_reporting": True})
        raise SystemExit(2)
