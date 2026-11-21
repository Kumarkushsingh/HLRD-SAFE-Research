"""Command-line entry point for offline inspection of published evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RESULTS = ROOT / "results" / "published" / "results_summary.json"
DEFAULT_MANIFEST = ROOT / "results" / "published" / "sha256-manifest.json"


def _load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"Required evidence file is missing: {path}")
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {path}: {exc}")


def cmd_doctor(_args: argparse.Namespace) -> int:
    print(f"HLRD-SAFE Research package: {__import__('hlrd_safe').__version__}")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Repository root: {ROOT}")
    print(f"Published results present: {DEFAULT_RESULTS.is_file()}")
    print(f"Evidence manifest present: {DEFAULT_MANIFEST.is_file()}")
    if not DEFAULT_RESULTS.is_file() or not DEFAULT_MANIFEST.is_file():
        print("STATUS: BOOTSTRAP ONLY — audited evidence has not yet been imported.")
        return 2
    print("STATUS: evidence files detected; run verify-evidence.")
    return 0


def cmd_show_results(args: argparse.Namespace) -> int:
    data = _load_json(Path(args.file))
    print(json.dumps(data, indent=2, sort_keys=True))
    return 0


def cmd_verify_evidence(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    manifest = _load_json(manifest_path)
    entries = manifest.get("files")
    if not isinstance(entries, list):
        raise SystemExit("Manifest schema error: 'files' must be a list.")
    failures = []
    checked = 0
    base = manifest_path.parent
    for entry in entries:
        rel = entry.get("path")
        expected = entry.get("sha256")
        if not isinstance(rel, str) or not isinstance(expected, str):
            failures.append(f"Malformed manifest entry: {entry!r}")
            continue
        target = (base / rel).resolve()
        if base.resolve() not in target.parents and target != base.resolve():
            failures.append(f"Path escapes manifest directory: {rel}")
            continue
        if not target.is_file():
            failures.append(f"Missing: {rel}")
            continue
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        checked += 1
        if actual.lower() != expected.lower():
            failures.append(f"SHA-256 mismatch: {rel}")
    print(f"Checked: {checked}")
    print(f"Failures: {len(failures)}")
    for failure in failures:
        print(f"- {failure}")
    return 1 if failures else 0


def cmd_reproduce(_args: argparse.Namespace) -> int:
    if not DEFAULT_RESULTS.is_file():
        print("Cannot regenerate publication outputs: canonical audited result data is not imported.")
        print("No experiment has been run. Import and verify the audit evidence first.")
        return 2
    print("Result data is present, but the publication renderer has not yet been implemented.")
    return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hlrd-safe", description="HLRD-SAFE research evidence tools")
    sub = parser.add_subparsers(dest="command", required=True)

    doctor = sub.add_parser("doctor", help="Check package and evidence availability")
    doctor.set_defaults(func=cmd_doctor)

    show = sub.add_parser("show-results", help="Print the canonical published result summary")
    show.add_argument("--file", default=str(DEFAULT_RESULTS))
    show.set_defaults(func=cmd_show_results)

    verify = sub.add_parser("verify-evidence", help="Verify SHA-256 entries in an evidence manifest")
    verify.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    verify.set_defaults(func=cmd_verify_evidence)

    reproduce = sub.add_parser("reproduce-results", help="Regenerate publication tables and figures offline")
    reproduce.set_defaults(func=cmd_reproduce)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
