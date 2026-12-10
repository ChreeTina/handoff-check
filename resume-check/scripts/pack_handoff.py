"""Build a handoff ZIP from explicitly selected files."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import zipfile

from archive_check import KINDS, MAX_MEMBERS, MAX_METADATA, MAX_UNCOMPRESSED, safe_name

MANIFEST = "SHA256SUMS.txt"
RECEIPTS = "receipts.json"


def source(root, name):
    if (not safe_name(name) or len(name) > 1024 or name.splitlines() != [name]
            or any(c in name for c in '*?"<>|')):
        raise ValueError(f"invalid relative file name: {name!r}")
    parts = PurePosixPath(name).parts
    if (parts[-1].casefold() in {MANIFEST.casefold(), RECEIPTS.casefold()}
            or any(p.casefold() == ".git" or p.casefold() == ".env"
                   or p.casefold().startswith(".env.") for p in parts)):
        raise ValueError(f"file is reserved or excluded: {name}")
    path = root
    for part in parts:
        if part.endswith((" ", ".")):
            raise ValueError(f"nonportable file name: {name}")
        path = path / part
        if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
            raise ValueError(f"links are not packed: {name}")
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(root) or not stat.S_ISREG(path.stat().st_mode):
        raise ValueError(f"choose a regular file inside the source folder: {name}")
    return resolved


def pack(root, output, names, records, jobs_finished):
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("--root must be a directory")
    if not names:
        raise ValueError("select at least one file with --file")
    paths, seen = {}, set()
    for name in names:
        if name.casefold() in seen:
            raise ValueError(f"file selected more than once: {name}")
        seen.add(name.casefold())
        paths[name] = source(root, name)
    checks = {}
    for gate, kind, result, name in records:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", gate):
            raise ValueError(f"invalid check name: {gate!r}")
        if gate in checks or kind not in KINDS or result not in {"pass", "fail"}:
            raise ValueError(f"duplicate check or invalid kind/result: {gate}")
        if name not in paths:
            raise ValueError(f"select the evidence file with --file or --files-from: {name}")
        checks[gate] = {"kind": kind, "result": result, "file": name}
    add_receipts = bool(checks or jobs_finished)
    if len(paths) + 1 + add_receipts > MAX_MEMBERS:
        raise ValueError("too many selected files")
    if output.resolve() in paths.values():
        raise ValueError("output is one of the selected files")

    # Exclusive creation: never overwrite an existing ZIP.
    out = output.open("xb")
    try:
        with out, zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
            hashes = {}
            total = 0
            for name, path in paths.items():
                digest = hashlib.sha256()
                if source(root, name) != path:
                    raise ValueError(f"source path changed: {name}")
                with path.open("rb") as src:
                    before = os.fstat(src.fileno())
                    if not stat.S_ISREG(before.st_mode):
                        raise ValueError(f"source is not a regular file: {name}")
                    with z.open(name, "w") as dest:
                        for chunk in iter(lambda: src.read(1024 * 1024), b""):
                            total += len(chunk)
                            if total > MAX_UNCOMPRESSED:
                                raise ValueError("selected files exceed ZIP size limit")
                            digest.update(chunk)
                            dest.write(chunk)
                    after = os.fstat(src.fileno())
                    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                        raise ValueError(f"source changed while packing: {name}")
                hashes[name] = digest.hexdigest()
            records_bytes = b""
            if add_receipts:
                for item in checks.values():
                    item["sha256"] = hashes[item["file"]]
                receipts = {"version": 1, "checks": checks}
                if jobs_finished:
                    receipts["pending_jobs"] = []
                records_bytes = (json.dumps(receipts, ensure_ascii=False, indent=2) + "\n").encode()
                hashes[RECEIPTS] = hashlib.sha256(records_bytes).hexdigest()
            manifest = "".join(f"{digest}  {name}\n" for name, digest in sorted(hashes.items())).encode()
            if max(len(manifest), len(records_bytes)) > MAX_METADATA:
                raise ValueError("generated ZIP metadata exceeds size limit")
            if total + len(manifest) + len(records_bytes) > MAX_UNCOMPRESSED:
                raise ValueError("ZIP exceeds unpacked size limit including metadata")
            if add_receipts:
                z.writestr(RECEIPTS, records_bytes)
            z.writestr(MANIFEST, manifest)
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    return len(paths)
