#!/usr/bin/env python3
"""New CAB-only GPT-6.2 representation and candidate-hub scope protocol, isolated from all prior runs."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import sys
import subprocess

import cab_gpt62 as g
import prepare as p
import cab_campaign as campaign
from cab_scope_v5_policy import clarify_draft

HERE = Path(__file__).resolve().parent
WORK = g.WORK.parent / "gpt62_sol_scope_v6"
NEW_WORKER = HERE / "cab_scope_v6_worker.py"


@contextmanager
def isolated():
    with g.isolated() as c:
        old_worker, old_hashes = c.WORKER, c.integration_hashes
        old_order = campaign.require_order
        old_adapt, old_cadapt = p.adapt, c.adapt
        def adapt(*args):
            return clarify_draft(old_adapt(*args))

        def hashes():
            return old_hashes() | {str(path): p.sha(p.ROOT / path) for path in ("reviewer96/engine_overlay.py", "reviewer96/overlays/route_arc_copy_proof.py")} | {name: p.sha(HERE / name) for name in
                ("cab_gpt62_scope_v6.py", "cab_scope_v6_worker.py", "cab_precision_native.py", "cab_precision_policy.py", "cab_gpt62_scope_v5.py", "cab_scope_v5_worker.py", "cab_gpt62_continue_v5.py", "cab_scope_v5_audit.py", "cab_scope_v5_policy.py", "cab_scope_v3_policy.py", "cab_repr_policy.py", "cab_gpt62_continue_v6.py", "cab_scope_v6_audit.py", "cab_scope_v4_policy.py", "cab_gpt62_continue_v4.py", "cab_scope_v4_audit.py")}

        def order(controller, stage, pf, system):
            # Preserve prior M0 instead of copying it into a revised protocol.
            # If a new matched M0 sensitivity arm has begun, require its full
            # completion. Otherwise revalidate the original M0 run identities
            # with the original worker, stage and workspace, read-only.
            if system == "M0" or any((WORK/"runs").glob("cab10_m0_*")):
                return old_order(controller, stage, pf, system)
            if system == "M2":
                rows = campaign.scan(controller, stage, pf, "M1")
                p.require(all(r["state"] == "FINALIZED" for r in rows),
                          "Complete all 54 revised M1 cases before M2")
            original_stage = Path(p.read(g.WORK/"campaigns/M0/progress.json")["stage"]).resolve()
            try:
                c.l.WORK, c.WORKER, c.integration_hashes = g.WORK, old_worker, old_hashes
                p.adapt, c.adapt = old_adapt, old_cadapt
                old_pf, model_provider = campaign.stage_info(c, original_stage)
                p.require(model_provider == (g.MODEL, g.ENDPOINT), "Original M0 model differs")
                rows = campaign.scan(c, original_stage, old_pf, "M0")
                p.require(len(rows) == 54 and all(r["state"] == "FINALIZED" for r in rows),
                          "Original M0 evidence is incomplete or changed")
                for old, new in zip(old_pf["systems"]["M0"], pf["systems"]["M0"]):
                    for field in ("profile", "scenario", "grounding_signature_sha256",
                                  "benchmark_manifest_sha256"):
                        p.require(old[field] == new[field], "Original M0 benchmark differs")
                print(json.dumps({"legacy_M0": "54/54 verified, untouched",
                                  "comparison_scope": "legacy M0 vs revised M1/M2; "
                                  "matched revised M0 is a separate sensitivity arm"}), flush=True)
            finally:
                c.l.WORK, c.WORKER, c.integration_hashes = WORK, NEW_WORKER, hashes
                p.adapt = c.adapt = adapt

        c.l.WORK, c.WORKER, c.integration_hashes = WORK, NEW_WORKER, hashes
        campaign.require_order = order
        p.adapt = c.adapt = adapt
        try:
            yield c
        finally:
            campaign.require_order = old_order
            p.adapt, c.adapt = old_adapt, old_cadapt
            c.WORKER, c.integration_hashes = old_worker, old_hashes
            c.l.WORK = g.WORK


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help"):
        print("CAB candidate-hub scope v6: prepare, preflight, setup, campaign {run,status}, "
              "recovery {inspect,restart,incident}, status, review, decide, clarify, "
              "resume, feedback, recover, report")
        return 0
    action, rest = args[0], args[1:]
    print("CAB candidate-hub scope v6 workspace: " + str(WORK), flush=True)
    with isolated() as c:
        if action == "prepare":
            parser = argparse.ArgumentParser(description="Stage separate CAB candidate-hub scope v6")
            parser.add_argument("--cab", type=Path, required=True)
            parser.add_argument("--output", type=Path, required=True)
            opt = parser.parse_args(rest)
            p.require(not opt.output.exists(), "Use a fresh stage directory")
            print(json.dumps(p.prepare(opt.cab, opt.output, with_templates=True), indent=2))
            return 0
        if action == "campaign":
            return g.call_cli(campaign.main, rest)
        if action == "recovery":
            import cab_recovery
            return g.call_cli(cab_recovery.main, rest)
        if action in ("preflight", "setup", "status", "review", "decide", "clarify",
                      "resume", "feedback", "recover", "report"):
            return g.call_cli(c.main, [action, *rest])
        raise ValueError("Unsupported scope-v6 command; use campaign run for live cases")


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError,
            RuntimeError, KeyboardInterrupt) as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc)}), file=sys.stderr)
        raise SystemExit(2)
