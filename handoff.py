"""Pack and check handoff ZIPs locally."""
import argparse
import json
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent / "resume-check" / "scripts"))
from archive_check import MAX_MEMBERS, inspect_zip
from check import read_json
from pack_handoff import pack


MAX_SELECTION_BYTES = 1024 * 1024


def selected_names(explicit, lists):
    names = list(explicit)
    remaining = MAX_SELECTION_BYTES
    for path in lists:
        if not path.is_file():
            raise ValueError(f"--files-from needs a regular text file: {path}")
        with path.open("rb") as stream:
            data = stream.read(remaining + 1)
        if len(data) > remaining:
            raise ValueError(f"--files-from lists exceed {MAX_SELECTION_BYTES} bytes combined")
        remaining -= len(data)
        try:
            lines = data.decode("utf-8-sig").replace("\r\n", "\n").split("\n")
        except UnicodeDecodeError as err:
            raise ValueError(f"--files-from is not UTF-8: {path}") from err
        names.extend(line for line in lines if line.strip())
        if len(names) >= MAX_MEMBERS:
            raise ValueError("too many selected files")
    if not names:
        raise ValueError("select at least one file with --file or --files-from")
    return names


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("pack", help="zip only the files you name")
    make.add_argument("output", type=Path)
    make.add_argument("--root", type=Path, default=Path("."))
    make.add_argument("--file", action="append", default=[], help="relative to --root; repeat for each file")
    make.add_argument("--files-from", action="append", type=Path, default=[],
                      help="UTF-8 text list; one path relative to --root per line; repeatable")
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
            count = pack(args.root, args.output, selected_names(args.file, args.files_from), args.evidence, args.jobs_finished)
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
