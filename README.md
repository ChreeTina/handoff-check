# Resume Check

English · [简体中文](README.zh-CN.md) · v0.2 preview

Check a ZIP left by an AI coding agent. If the notes say “browser export done” but there's no export in the ZIP, Resume Check lets you see which files match the checksum list and which results you still need.

## Try the example

Download this repo, then run this from the repo folder:

```sh
python3 demo_archive.py
```

You need Python 3.11 or later. On Windows, use `py -3 demo_archive.py`. No packages to install or network access needed.

The demo makes a ZIP with a note that says “browser export done” and a checksum list, but no export. Here's the short version of what comes back:

```text
integrity.status = checksums_matched
evidence.status  = hold
```

The note matches its checksum. There still isn't evidence that the export happened. If you only want to check the files, leave out the policy.

## Check a ZIP

No extraction, Git checkout, or network is needed for ZIP mode:

```sh
python3 resume-check/scripts/check.py --archive handoff.zip
python3 resume-check/scripts/check.py --archive handoff.zip --policy trusted-policy.json
```

The ZIP must contain one SHA256SUMS.txt at the root or under one wrapper
directory. Entries are standard SHA-256 checksum lines with member paths
relative to the manifest. The manifest must cover every file except itself.
Nested archives are checked as bytes, not recursively opened.

- integrity reports missing, modified and unlisted files. Optionally supply
  --expected-archive-sha256 from an independent receiver record. A matching
  embedded manifest alone cannot authenticate the archive.
- evidence is not_assessed without a policy. With an independent policy,
  a ZIP that matches all hashes but has no receipts returns evidence hold.
  Matching declared evidence does not verify a checkout, prove a test ran
  or approve release.

Exit 0 means requested mechanical checks matched (integrity only if no
policy); 1 means hold; 2 means invalid or unsupported input. The archive
reader rejects ambiguous manifests, duplicate or unsafe names, links and
encrypted entries. Limits: 10,000 entries, 512 MiB of declared uncompressed
data, 1 MiB per metadata file. It does not parse prose as proof.

## Check a Git checkout

This mode also requires Git. Use the checked-out repo, an already unpacked evidence directory outside the repo, and a policy from the receiver. On Windows use `py -3` instead of `python3` if needed.

```sh
python3 resume-check/scripts/check.py --repo /path/to/project --bundle /path/to/evidence --policy /path/to/trusted-policy.json
python3 demo.py
python3 -m unittest -v
```

Policy: `{"version":1,"required":{"browser-export":"live"}}`.
Accepted kinds: `live`, `fixture`, `unit`. The receiving team defines the meaning of each gate.

The bundle's `receipts.json` has `version: 1`, `commit` (full Git HEAD), `pending_jobs` (an array, empty if none are reported), and `checks` (gate name to object). Each gate object has `kind`, `result`, `file` (relative to the bundle), and `sha256` (lowercase hex for the exact file). The passing result must be `pass`. See `test_resume_check.py` for a complete generated example.

Exit codes: 0 = checks matched, 1 = hold, 2 = invalid input. Output is JSON.

Hashes detect drift against a supplied receipt, not who made it. This CLI checks declared evidence type and reported jobs; it cannot prove a site was visited, verify a claimed job state, or catch a malicious sender who replaces both an artifact and its digest. It does not inspect ignored working-tree files or promise reproducibility. Use stable directories you control, and never use a receipt alone to authorize a release.


[MIT License](LICENSE)
