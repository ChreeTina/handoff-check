"""Audit a ZIP against its checksum list without extracting or executing files."""
import hashlib
import json
from pathlib import PurePosixPath
import re
import stat
import zipfile

MAX_MEMBERS = 10000
MAX_UNCOMPRESSED = 512 * 1024 * 1024
MAX_METADATA = 1024 * 1024
HASH = re.compile(r"[0-9a-f]{64}")
KINDS = {"fixture", "live", "unit"}


def safe_name(name):
    return (isinstance(name, str) and bool(name) and "\\" not in name
            and ":" not in name and not any(ord(c) < 32 for c in name)
            and all(part not in {"", ".", ".."} for part in name.split("/")))


def validate_policy(policy):
    req = policy.get("required")
    if (policy.get("version") != 1 or not isinstance(req, dict) or not req
            or any(not k or not isinstance(v, str) or v not in KINDS
                   for k, v in req.items())):
        raise ValueError("policy must declare version 1 and nonempty required gate map")
    return req


def inspect_zip(path, policy=None, expected_sha=None):
    required = validate_policy(policy) if policy is not None else None
    if expected_sha is not None and not HASH.fullmatch(expected_sha):
        raise ValueError("expected archive SHA-256 must be 64 lowercase hex characters")
    with path.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
        f.seek(0)
        if expected_sha is not None and expected_sha != actual:
            return _result({"status": "hold", "archive_sha256": actual,
                            "issues": ["archive SHA-256 does not match receiver's digest"]},
                           "not_assessed", ["Archive integrity did not pass."], 1)
        with zipfile.ZipFile(f) as z:
            return _inspect(z, actual, expected_sha is not None, required)


def _result(integrity, status, issues, code):
    return {"integrity": integrity,
            "evidence": {"status": status, "issues": issues,
                         "checkout_verified": False, "release_approved": False}}, code


def _inspect(z, actual, pinned, required):
    members = z.infolist()
    if len(members) > MAX_MEMBERS or sum(i.file_size for i in members) > MAX_UNCOMPRESSED:
        raise ValueError("archive exceeds member count or uncompressed size limit")
    files, seen = {}, set()
    for i in members:
        name = i.orig_filename.rstrip("/") if i.is_dir() else i.orig_filename
        key = name.casefold()
        kind = stat.S_IFMT(i.external_attr >> 16)
        allowed = (0, stat.S_IFDIR) if i.is_dir() else (0, stat.S_IFREG)
        if not safe_name(name) or key in seen or kind not in allowed or i.flag_bits & 1:
            raise ValueError("unsafe, duplicate, non-regular or encrypted ZIP member")
        seen.add(key)
        if not i.is_dir():
            files[name] = i
    manifests = [n for n in files if PurePosixPath(n).name == "SHA256SUMS.txt"]
    if len(manifests) != 1:
        raise ValueError("expected exactly one SHA256SUMS.txt at root or in one wrapper folder")
    manifest = manifests[0]
    root = manifest.removesuffix("SHA256SUMS.txt")
    if root.count("/") > 1:
        raise ValueError("checksum manifest is nested too deeply")
    checksums = _manifest(_small_text(z, files[manifest]), root, manifest)
    missing = sorted(set(checksums) - set(files))
    unlisted = sorted(set(files) - set(checksums) - {manifest})
    modified = []
    for name in sorted(set(checksums) & set(files)):
        with z.open(files[name]) as member:
            if hashlib.file_digest(member, "sha256").hexdigest() != checksums[name]:
                modified.append(name)
    bad = missing or unlisted or modified
    integrity = {"status": "hold" if bad else "checksums_matched", "archive_sha256": actual,
                 "expected_digest_checked": pinned, "listed": len(checksums),
                 "matched": len(checksums) - len(missing) - len(modified),
                 "missing": missing, "unlisted": unlisted, "modified": modified}
    receipt_name = root + "receipts.json"
    integrity["receipts_present"] = receipt_name in files
    if bad:
        return _result(integrity, "not_assessed", ["Archive integrity did not pass."], 1)
    if required is None:
        return _result(integrity, "not_assessed", ["No receiver-supplied evidence policy."], 0)
    if receipt_name not in checksums:
        return _result(integrity, "hold",
                       ["No checksummed receipts.json; required gates cannot be assessed.",
                        *[f"{gate}: no receipt" for gate in sorted(required)]], 1)
    try:
        receipts = json.loads(_small_text(z, files[receipt_name]), object_pairs_hook=_unique)
        issues = _receipts(receipts, required, root, checksums)
    except ValueError as e:
        issues = [f"Invalid receipts: {e}"]
    return _result(integrity, "hold" if issues else "declared_evidence_matched", issues,
                   1 if issues else 0)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _small_text(z, member):
    if member.file_size > MAX_METADATA:
        raise ValueError("archive metadata exceeds size limit")
    return z.read(member).decode("utf-8-sig")


def _manifest(text, root, manifest):
    checksums = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        m = re.fullmatch(r"([0-9a-fA-F]{64}) [ *](.+)", line)
        if not m or not safe_name(m[2]):
            raise ValueError("invalid checksum manifest entry")
        name = root + m[2]
        if name in checksums or name == manifest:
            raise ValueError("repeated or self-referencing checksum manifest entry")
        checksums[name] = m[1].lower()
    if not checksums:
        raise ValueError("empty checksum manifest")
    return checksums


def _receipts(receipts, required, root, checksums):
    if (not isinstance(receipts, dict) or receipts.get("version") != 1
            or not isinstance(receipts.get("checks"), dict)):
        raise ValueError("expected version 1 and a checks object")
    issues = []
    if receipts.get("pending_jobs") != []:
        issues.append("Jobs are pending or their status is undeclared.")
    for gate, want in sorted(required.items()):
        item = receipts["checks"].get(gate)
        if not isinstance(item, dict):
            issues.append(f"{gate}: no receipt")
            continue
        if item.get("result") != "pass":
            issues.append(f"{gate}: no declared pass")
        if item.get("kind") != want:
            issues.append(f"{gate}: expected declared {want} evidence")
        name = item.get("file")
        if (not safe_name(name) or root + name == root + "receipts.json"
                or root + name not in checksums or item.get("sha256") != checksums[root + name]):
            issues.append(f"{gate}: no matching checksummed evidence file")
    return issues
