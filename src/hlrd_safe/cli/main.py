import argparse
import json
import platform
import sys
from .. import __version__
from ..research_audit import audit_usage_archive, audit_m2_controller
from ..registry import load_results, policies, data_root
from ..evidence import repository_root, verify_evidence, materialize
from ..reproduction import reproduce
from ..replay import replay_published
from ..case_export import export_case, verify_case_export
from ..ablation import audit_ablation, audit_packaged_adjudications
from ..ablation_source import audit_archives


def build_parser():
    parser = argparse.ArgumentParser(
        prog="hlrd-safe",
        description="Offline scientific reproduction; never starts a live experiment.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    doctor = sub.add_parser("doctor")
    doctor.add_argument("--repository")

    show = sub.add_parser("show-results")
    show.add_argument("--system", choices=["M0", "M1", "M2"], required=True)
    show.add_argument("--view", choices=["original", "reconciled"])
    selection = show.add_mutually_exclusive_group()
    selection.add_argument("--cases", action="store_true")
    selection.add_argument("--case-id")

    rep = sub.add_parser("reproduce-results")
    rep.add_argument("--output", default="reproduced-results")

    replay = sub.add_parser(
        "replay-evidence",
        help="Verify saved bytes and outcome coverage; no generated code is executed.",
    )
    replay.add_argument("--suite", choices=["published"], default="published")
    replay.add_argument("--repository")

    verify = sub.add_parser(
        "verify-evidence",
        help="Verify archived byte hashes without native-model replay.",
    )
    verify.add_argument("--repository")

    mat = sub.add_parser("materialize-historical")
    mat.add_argument("--group", required=True)
    mat.add_argument("--output", required=True)
    mat.add_argument("--repository")

    export = sub.add_parser(
        "export-case",
        help="Create a self-contained, data-only evidence ZIP for one published case.",
    )
    export.add_argument("--system", choices=["M0", "M1", "M2"], required=True)
    export.add_argument("--view", choices=["original", "reconciled"])
    export.add_argument("--case-id", required=True)
    export.add_argument("--output", required=True)
    export.add_argument("--repository")

    verify_export = sub.add_parser(
        "verify-case-export",
        help="Verify a case evidence ZIP's exact inventory, sizes and SHA-256 values.",
    )
    verify_export.add_argument("--archive", required=True)

    adjudication = sub.add_parser("audit-adjudications", help="Verify all packaged sealed assessments, branch links and source provenance.")
    ablation = sub.add_parser("audit-ablation", help="Verify the historical handoff and completed paired-ablation assessments; no experiment or solver execution.")
    ablation.add_argument("--repository")

    source = sub.add_parser("audit-ablation-source", help="Verify recovered launcher/study and engine ZIPs without executing them.")
    source.add_argument("--launcher-archive", required=True)
    source.add_argument("--engine-archive", required=True)
    source.add_argument("--repository", required=True)

    maintenance = sub.add_parser("audit-research-records", help="Reconcile saved usage and current M2 controller bytes; retain historical gaps.")
    maintenance.add_argument("--launcher-archive", required=True)
    maintenance.add_argument("--repository")

    sub.add_parser("show-policies")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "doctor":
            for system in ("M0", "M1", "M2"):
                load_results(system)
            load_results("M1", "original")
            try:
                root = str(repository_root(args.repository))
                asset = (repository_root(args.repository) / "artifacts/published-evidence.zip").is_file()
            except ValueError:
                root = None
                asset = False
            result = dict(
                status="PASS",
                scope="offline_result_package",
                python=platform.python_version(),
                platform=platform.platform(),
                repository=root,
                evidence_asset_present=asset,
                live_solver_qualification="NOT_PERFORMED",
                historical_engines_imported=False,
            )
        elif args.command == "show-results":
            if args.system != "M1" and args.view:
                raise ValueError("--view applies only to M1")
            rows = load_results(args.system, args.view)
            if args.case_id:
                rows = [row for row in rows if row.get("case_id") == args.case_id]
                if len(rows) != 1:
                    raise ValueError("CASE_NOT_FOUND_OR_NOT_UNIQUE:" + args.case_id)
            result = dict(
                system=args.system,
                view=args.view or ("reconciled" if args.system == "M1" else "original"),
                cases=len(rows),
                validated_feasible=sum(row.get("validated_feasible") is True for row in rows),
                comparison_note="M2 has additional code-acceptance gates; differences cannot be attributed exclusively to HITL.",
            )
            if args.cases or args.case_id:
                result["records"] = rows
        elif args.command == "reproduce-results":
            result = reproduce(args.output)
        elif args.command == "replay-evidence":
            for system in ("M0", "M1", "M2"):
                load_results(system)
            load_results("M1", "original")
            result = replay_published(repository_root(args.repository))
        elif args.command == "audit-ablation-source":
            result = audit_archives(args.launcher_archive, args.engine_archive, args.repository)
        elif args.command == "audit-adjudications":
            result = audit_packaged_adjudications(data_root().joinpath("ablation"))
        elif args.command == "audit-research-records":
            result = dict(status="PASS_WITH_QUALIFICATIONS", usage=audit_usage_archive(args.launcher_archive), controller=audit_m2_controller(repository_root(args.repository)))
        elif args.command == "audit-ablation":
            result = audit_ablation(repository_root(args.repository))
        elif args.command == "verify-evidence":
            result = verify_evidence(repository_root(args.repository))
        elif args.command == "materialize-historical":
            result = materialize(repository_root(args.repository), args.group, args.output)
        elif args.command == "export-case":
            if args.system != "M1" and args.view:
                raise ValueError("--view applies only to M1")
            result = export_case(
                repository_root(args.repository),
                args.system,
                args.case_id,
                args.output,
                args.view,
            )
        elif args.command == "verify-case-export":
            result = verify_case_export(args.archive)
        else:
            result = policies()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (ValueError, OSError, KeyError) as exc:
        print(json.dumps(dict(status="BLOCKED", error=str(exc)), ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
