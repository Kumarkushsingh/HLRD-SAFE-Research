#!/usr/bin/env python3
"""Isolated CAB-10 GPT-6.2 Sol study; no original launcher or engine edits."""
from __future__ import annotations
import argparse
from contextlib import contextmanager
import getpass
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import prepare as p

MODEL = "gpt-6.2-sol"
ORIGINAL_MODEL = "gpt-5.6-terra"
ENDPOINT = "https://api.scalemax.pro/token/v1"
HERE = Path(__file__).resolve().parent
WORK = p.ROOT / "outputs" / "cab10_reviewer" / "gpt62_sol"
ORIGINAL_ADAPT = p.adapt


def adapt(source, system, cell, bundle, input_dir):
    """Require the historical source, then change just the model identifier."""
    draft = ORIGINAL_ADAPT(source, system, cell, bundle, input_dir)
    p.require(draft["model_name"] == ORIGINAL_MODEL and
              draft["provider_base_url"] == ENDPOINT and
              draft["metadata"].get("reasoning_effort") == "medium",
              "Unexpected historical model/provider/reasoning policy")
    draft["model_name"] = MODEL
    return draft


@contextmanager
def isolated():
    # Both preparation and independent native preflight import adapt; bind them
    # identically for this process, including the new protocol in the fingerprint.
    import cab_reviewer as c
    old_work, old_adapt, old_cadapt = c.l.WORK, p.adapt, c.adapt
    old_hashes, old_call = c.integration_hashes, c.l.call
    def hashes():
        return old_hashes() | {n: p.sha(HERE / n) for n in
                              ("cab_gpt62.py", "cab_campaign.py", "cab_recovery.py")}
    p.adapt = adapt
    c.adapt = adapt
    c.integration_hashes = hashes
    c.l.WORK = WORK
    c.l.call = c.run_bound_call
    try:
        yield c
    finally:
        p.adapt, c.adapt = old_adapt, old_cadapt
        c.integration_hashes, c.l.WORK, c.l.call = old_hashes, old_work, old_call


def call_cli(func, args):
    old = sys.argv
    sys.argv = [old[0], *args]
    try:
        return func()
    finally:
        sys.argv = old


def probe():
    """One explicit paid strict-schema streaming diagnostic, never a campaign run."""
    from openai import OpenAI
    key = os.environ.get("OPENAI_API_KEY") or getpass.getpass("Provider API key (hidden): ")
    p.require(bool(key), "No API key")
    client = OpenAI(api_key=key, base_url=ENDPOINT, max_retries=0)
    schema = {"type":"json_schema", "name":"hlrd_probe", "strict":True,
              "schema":{"type":"object", "properties":{"status":{"type":"string","enum":["ok"]}},
                        "required":["status"], "additionalProperties":False}}
    started = time.monotonic()
    try:
        with client.responses.stream(model=MODEL,
             input='Reply with only this JSON: {"status":"ok"}',
             reasoning={"effort":"medium"}, text={"format":schema}, max_output_tokens=1024, timeout=60) as stream:
            for _ in stream:
                pass
            response = stream.get_final_response()
        content = json.loads(response.output_text)
        ok = response.status == "completed" and content == {"status": "ok"}
        print(json.dumps({"status":"PASS_PROVIDER_PROBE" if ok else "FAIL_PROVIDER_PROBE",
                          "model":MODEL, "provider_response_status":response.status,
                          "elapsed_seconds":round(time.monotonic()-started,2),
                          "strict_json_schema_requested":True, "valid_json_response":ok, "campaign_cells_executed":0},indent=2))
        return 0 if ok else 2
    except Exception as exc:
        # Avoid printing credentials or raw upstream responses.
        print(json.dumps({"status":"FAIL_PROVIDER_PROBE", "model":MODEL,
                          "error_type":type(exc).__name__, "http_status":getattr(exc,"status_code",None),
                          "error":str(exc).replace(key,"[REDACTED]")[:800]},indent=2))
        return 2
    finally:
        client.close()


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h","--help"):
        print("GPT-6.2 Sol CAB commands: prepare, preflight, setup, probe --live, campaign {run,status}, recovery {inspect,restart,incident}, run, status, review, decide, clarify, resume, feedback, recover, report")
        return 0
    action, rest = args[0], args[1:]
    if action == "probe":
        parser = argparse.ArgumentParser(description="Explicit one-request provider diagnostic")
        parser.add_argument("--live", action="store_true", required=True)
        parser.parse_args(rest)
        return probe()
    # No mutations to archived files, prior runs, or GPT-5.6/GPT-6.1 workspaces.
    with isolated() as c:
        if action == "prepare":
            parser = argparse.ArgumentParser(description="Stage the GPT-6.2 Sol protocol")
            parser.add_argument("--cab", type=Path, required=True)
            parser.add_argument("--output", type=Path, required=True)
            options = parser.parse_args(rest)
            print(json.dumps(p.prepare(options.cab, options.output, with_templates=True),indent=2))
            return 0
        if action == "campaign":
            import cab_campaign
            print("GPT-6.2 workspace: "+str(WORK)+". Use cab_gpt62.py for all continuation commands.",flush=True)
            return call_cli(cab_campaign.main, rest)
        if action == "recovery":
            import cab_recovery
            return call_cli(cab_recovery.main, rest)
        if action in ("preflight", "setup", "run", "status", "review", "decide",
                      "clarify", "resume", "feedback", "recover", "report"):
            print("GPT-6.2 workspace: "+str(WORK)+". Use cab_gpt62.py instead of cab_reviewer.py or reviewer.py for any follow-up.",flush=True)
            return call_cli(c.main, [action,*rest])
        raise ValueError("Unsupported GPT-6.2 Sol CAB command: "+action)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, subprocess.SubprocessError, RuntimeError, KeyboardInterrupt) as exc:
        print(json.dumps({"status":"BLOCKED","reason":str(exc)}),file=sys.stderr)
        raise SystemExit(2)
