"""Pack and check handoff ZIPs locally."""
import argparse
import json
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent / "resume-check" / "scripts"))
from archive_check import inspect_zip
from check import read_json
from pack_handoff import pack


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("pack", help="zip only the files you name")
    make.add_argument("output", type=Path)
    make.add_argument("--root", type=Path, default=Path("."))
    make.add_argument("--file", action="append", required=True, help="relative to --root; repeat for each file")
    make.add_argument("--evidence", action="append", nargs=4, default=[],
                      metavar=("CHECK", "KIND", "RESULT", "FILE"))
    make.add_argument("--jobs-finished", action="store_true", help="declare no jobs are pending")
    verify = commands.add_parser("verify", help="check a ZIP without extracting it")
    verify.add_argument("archive", type=Path)
    verify.add_argument("--policy", type=Path, help="use a separate policy chosen by the receiver")
    verify.add_argument("--expected-archive-sha256")
    verify.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "pack":
            count = pack(args.root, args.output, args.file, args.evidence, args.jobs_finished)
            print(f"Wrote {args.output} ({count} selected files).")
            return 0
        report, code = inspect_zip(
            args.archive, read_json(args.policy) if args.policy else None,
            args.expected_archive_sha256,
        )
    except (ValueError, OSError, RuntimeError, NotImplementedError, zipfile.BadZipFile) as err:
        if args.command == "verify" and args.json:
            print(json.dumps({"status": "invalid_input", "issues": [str(err)]}))
        else:
            print(f"Error: {err}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report))
    else:
        info, evidence = report["integrity"], report["evidence"]
        if "listed" in info:
            print(f"Files: {info['matched']}/{info['listed']} checksums match.")
        for label in ("missing", "modified", "unlisted", "issues"):
            for item in info.get(label, []):
                print(f"  {label}: {item}")
        label = {"not_assessed": "not checked", "hold": "hold",
                 "declared_evidence_matched": "declared results match"}[evidence["status"]]
        print(f"Evidence: {label}.")
        for item in evidence["issues"]:
            print(f"  {item}")
    return code


if __name__ == "__main__":
    sys.exit(main())
