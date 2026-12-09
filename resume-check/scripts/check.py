"""Read-only, offline checks of declared handoff evidence. Not an attestation."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import zipfile
from archive_check import inspect_zip


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


def read_json(path):
    with path.open(encoding="utf-8") as f:
        data = json.load(f, object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    return data


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", str(repo), "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
        stderr=subprocess.DEVNULL, timeout=15, text=True,
    ).strip()


def evidence(root, rel):
    if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel:
        raise ValueError("expected a portable relative evidence path")
    path = PurePosixPath(rel)
    if path.is_absolute() or any(x in {"", ".", ".."} for x in rel.split("/")):
        raise ValueError("evidence path must stay inside the bundle")
    candidate = root
    for part in path.parts:
        candidate = candidate / part
        if candidate.is_symlink():
            raise ValueError("symbolic links are not evidence")
    if not candidate.resolve().is_relative_to(root) or not candidate.is_file():
        raise ValueError("evidence file missing or outside bundle")
    with candidate.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check(repo, bundle, policy):
    issues = []
    required = policy.get("required")
    kinds = {"live", "fixture", "unit"}
    if (policy.get("version") != 1 or not isinstance(required, dict)
            or not required or any(not k or not isinstance(v, str) or v not in kinds
                                   for k, v in required.items())):
        raise ValueError("trusted policy needs version 1 and nonempty required gate map")
    receipts = read_json(bundle / "receipts.json")
    if receipts.get("version") != 1 or not isinstance(receipts.get("checks"), dict):
        raise ValueError("bundle needs version 1 and a checks object")
    head = git(repo, "rev-parse", "--verify", "HEAD")
    if receipts.get("commit") != head:
        issues.append("bundle commit differs from checkout HEAD")
    if git(repo, "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none"):
        issues.append("checkout has unstaged, staged, or untracked changes")
    if receipts.get("pending_jobs") != []:
        issues.append("pending jobs are present or not explicitly reported")
    for label, kind in sorted(required.items()):
        proof = receipts["checks"].get(label)
        if not isinstance(proof, dict):
            issues.append(f"{label}: missing receipt")
            continue
        if proof.get("result") != "pass":
            issues.append(f"{label}: no declared pass")
        if proof.get("kind") != kind:
            issues.append(f"{label}: expected {kind} evidence, found {proof.get('kind')!r}")
        expected = proof.get("sha256")
        if not isinstance(expected, str) or not re.fullmatch("[a-f0-9]{64}", expected):
            issues.append(f"{label}: invalid SHA-256")
            continue
        try:
            if evidence(bundle, proof.get("file")) != expected:
                issues.append(f"{label}: evidence SHA-256 mismatch")
        except (ValueError, OSError) as e:
            issues.append(f"{label}: {e}")
    return issues


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--repo", type=Path)
    mode.add_argument("--archive", type=Path)
    p.add_argument("--bundle", type=Path)
    p.add_argument("--policy", type=Path, help="policy supplied by the receiver")
    p.add_argument("--expected-archive-sha256")
    args = p.parse_args()
    if args.archive:
        if args.bundle:
            p.error("--bundle applies only to --repo")
        try:
            report, code = inspect_zip(args.archive,
                read_json(args.policy) if args.policy else None, args.expected_archive_sha256)
        except (ValueError, OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as e:
            print(json.dumps({"status": "invalid_input", "issues": [str(e)],
                              "integrity": {"status": "invalid_input"},
                              "evidence": {"status": "not_assessed", "release_approved": False}}))
            return 2
        print(json.dumps(report))
        return code
    if not args.bundle or not args.policy or args.expected_archive_sha256:
        p.error("--repo needs --bundle and --policy; archive digest applies only to --archive")
    try:
        bundle = args.bundle.resolve()
        policy = args.policy.resolve()
        if policy.is_relative_to(bundle):
            raise ValueError("policy must be independently supplied outside the bundle")
        issues = check(args.repo.resolve(), bundle, read_json(policy))
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        print(json.dumps({"status": "invalid_input", "issues": [str(e)]}))
        return 2
    print(json.dumps({"status": "hold" if issues else "checks_matched",
                      "issues": issues,
                      "notice": "Does not prove a test ran, authenticate provenance or authorize release."}))
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
